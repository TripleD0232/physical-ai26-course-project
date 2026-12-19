"""Train a course policy locally or on an approved single-4090 Glows.ai instance."""
import argparse
import fcntl
import hashlib
import json
import math
import os
import re
import shlex
import subprocess
import sys
import time
import uuid
from datetime import datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[2]


def integer(value, label, minimum=1):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{label} must be an integer >= {minimum}")
    return value


def text_field(value, label, pattern, preview=False):
    if preview and value is None:
        return f"<{label}>"
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        raise ValueError(f"invalid {label}")
    return value


def command(config, root, dry_run, existing=False):
    cloud = config.get("platform") == "glows-4090"
    if config.get("platform") not in (None, "glows-4090"):
        raise ValueError("unknown platform")
    status = config["status"]
    preview = dry_run and status == "template"
    if status != "approved" and not preview:
        raise ValueError("execution requires an approved config")
    if config["assignment"] != "#3":
        raise ValueError("expected assignment #3")
    if not cloud and (type(config["credit_cap"]) is not int or config["credit_cap"] != 0):
        raise ValueError("this local trainer requires assignment #3 and zero credit_cap")
    name = text_field(config["name"], "name", r"[a-zA-Z0-9][a-zA-Z0-9_-]*")
    run = root / "outputs" / "train" / name
    if not existing and (run.exists() or run.is_symlink()):
        raise ValueError(f"choose a fresh run name: {run} already exists")
    dataset = config["dataset"]
    repo = text_field(dataset["repo_id"], "dataset repo_id", r"[\w-][\w.-]*/[\w-][\w.-]*")
    sha = text_field(dataset["revision"], "dataset SHA", r"[0-9a-f]{40}", preview)
    minutes = config["minutes_cap"]
    cap = "<minutes_cap>" if preview and minutes is None else integer(minutes, "minutes_cap")
    settings = config["training"]
    policy = settings["policy_type"]
    supported = ("diffusion", "act", "pi05") if cloud else ("diffusion",)
    if policy not in supported or settings["checkpoint_rule"] != "final":
        raise ValueError("unsupported policy or checkpoint rule")
    steps = integer(settings["steps"], "steps")
    batch = integer(settings["batch_size"], "batch_size")
    seed = integer(settings["seed"], "seed", 0)
    recipe = settings["recipe"]
    policy_args = [f"--policy.type={policy}", "--policy.device=cuda", "--policy.push_to_hub=false"]
    if policy == "diffusion":
        if set(recipe) != {"n_obs_steps", "horizon", "n_action_steps"}:
            raise ValueError("unexpected or missing diffusion recipe fields")
        obs = integer(recipe["n_obs_steps"], "n_obs_steps")
        horizon = integer(recipe["horizon"], "horizon")
        actions = integer(recipe["n_action_steps"], "n_action_steps")
        if horizon % 8 or obs + actions - 1 > horizon:
            raise ValueError("horizon must be divisible by 8 and cover the observation and action windows")
        policy_args.extend([f"--policy.n_obs_steps={obs}", f"--policy.horizon={horizon}",
                            f"--policy.n_action_steps={actions}", f"--policy.drop_n_last_frames={horizon-actions-obs+1}"])
    elif policy == "act":
        if set(recipe) != {"chunk_size", "n_action_steps"}:
            raise ValueError("expected ACT chunk_size and n_action_steps")
        chunk = integer(recipe["chunk_size"], "chunk_size")
        actions = integer(recipe["n_action_steps"], "n_action_steps")
        if actions > chunk:
            raise ValueError("ACT action window exceeds chunk size")
        policy_args.extend([f"--policy.chunk_size={chunk}", f"--policy.n_action_steps={actions}"])
    else:
        if recipe != {"dtype": "bfloat16", "gradient_checkpointing": True, "train_expert_only": True}:
            raise ValueError("expected the tested expert-only pi05 recipe")
        policy_args.extend(["--policy.dtype=bfloat16", "--policy.gradient_checkpointing=true",
                            "--policy.train_expert_only=true"])
    wandb = config["wandb"]
    entity = text_field(wandb["entity"], "wandb entity", r"[\w.-]+", preview)
    project = text_field(wandb["project"], "wandb project", r"[\w.-]+", preview)
    wandb_mode = wandb.get("mode", "online")
    if wandb_mode not in ("online", "offline"):
        raise ValueError("wandb mode must be online or offline")
    # LeRobot will reuse existing local data regardless of the requested revision.
    # Start each run with an empty dataset directory.
    dataset_root = run / "dataset"
    save_freq = integer(settings.get("save_freq", steps), "save_freq")
    if save_freq > steps:
        raise ValueError("save_freq exceeds steps")
    if cloud:
        if config.get("model_destination") is not None:
            text_field(config["model_destination"], "private team model destination",
                       r"pai26NTUteam1/[a-zA-Z0-9][a-zA-Z0-9_-]*")
        if wandb_mode != "online":
            raise ValueError("Glows training requires online W&B logging")
        cloud_deadline(config, preview)
    return run, [
        "timeout", "--kill-after=5s", f"{cap}m", sys.executable, "-m", "lerobot.scripts.lerobot_train",
        f"--dataset.repo_id={repo}", f"--dataset.revision={sha}", f"--dataset.root={dataset_root}",
        *policy_args, f"--steps={steps}", f"--batch_size={batch}", f"--seed={seed}", f"--save_freq={save_freq}",
        f"--log_freq={min(20, save_freq) if cloud else 1}", "--eval_freq=0", f"--job_name={name}",
        f"--output_dir={run / 'trainer'}",
        "--dataset.video_backend=pyav", f"--wandb.mode={wandb_mode}",
        "--wandb.enable=true", "--wandb.disable_artifact=true", f"--wandb.entity={entity}",
        f"--wandb.project={project}",
    ]


def cloud_deadline(config, preview=False):
    """Use the same absolute rental window after a restart, including setup time."""
    for key in ("credit_cap", "hourly_credits"):
        value = config[key]
        if preview and value is None:
            continue
        if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
            raise ValueError(f"{key} must be positive")
    if preview:
        return None
    if config["minutes_cap"] * config["hourly_credits"] > 60 * config["credit_cap"] + 1e-9:
        raise ValueError("rental duration exceeds credit cap at configured rate")
    start = datetime.fromisoformat(str(config["rental_started_at"]))
    if start.tzinfo is None or start.timestamp() > time.time():
        raise ValueError("rental_started_at must be the actual timezone-aware rental start")
    return start.timestamp() + 60 * config["minutes_cap"]


def publish_verified_model(run, config, record):
    """Export a verified final inference bundle to its own private team model repo."""
    from huggingface_hub import HfApi, hf_hub_download

    repo = text_field(config["model_destination"], "private team model destination",
                      r"pai26NTUteam1/[a-zA-Z0-9][a-zA-Z0-9_-]*")
    source = Path(record["checkpoint"])
    required = {"config.json", "train_config.json", "model.safetensors",
                "policy_preprocessor.json", "policy_postprocessor.json"}
    files = [p for p in source.iterdir() if p.is_file() and
             (p.name in required or p.name.startswith(("policy_preprocessor", "policy_postprocessor")))]
    if not required.issubset(p.name for p in files):
        raise ValueError("final checkpoint is missing required model, training config or processor files")
    api = HfApi()
    reservation = run / "model-repository.json"
    if not reservation.exists():
        api.create_repo(repo, repo_type="model", private=True)
        initial = {"repo_id": repo, "parent": api.model_info(repo).sha}
        reservation.write_text(json.dumps(initial))
    initial = json.loads(reservation.read_text())
    head = api.model_info(repo)
    if not head.private or initial["repo_id"] != repo:
        raise ValueError("expected the private model destination reserved for this run")
    if head.sha == initial["parent"]:
        revision = api.upload_folder(
            repo_id=repo, repo_type="model", folder_path=source,
            allow_patterns=[p.name for p in files], parent_commit=head.sha,
            commit_message=f"Verified {record['policy']} checkpoint at step {record['step']}",
            commit_description=f"Dataset {config['dataset']['repo_id']} at {config['dataset']['revision']}",
        ).oid
    else:
        # A previous invocation may have committed before it could write its receipt.
        revision = head.sha
    pinned = api.model_info(repo, revision=revision, files_metadata=True)
    if not pinned.private or pinned.sha != revision:
        raise ValueError("pinned model verification requires a private repository and exact revision")
    remote = {item.rfilename: item for item in pinned.siblings}
    for path in files:
        entry = remote[path.name]
        if entry.lfs:
            with path.open("rb") as stream:
                matches = hashlib.file_digest(stream, "sha256").hexdigest() == entry.lfs.sha256
        else:
            copy = Path(hf_hub_download(repo, path.name, revision=revision))
            matches = copy.read_bytes() == path.read_bytes()
        if not matches:
            raise ValueError(f"pinned Hub file differs: {path.name}")
    release = {"repo_id": repo, "revision": revision, "step": record["step"], "dataset": config["dataset"]}
    (run / "model_release.json").write_text(json.dumps(release, indent=2) + "\n")
    print(f"Verified private model: https://huggingface.co/{repo}/tree/{revision}", flush=True)


def verify_checkpoint(run, config):
    import torch
    from lerobot.datasets.lerobot_dataset import LeRobotDataset
    from lerobot.policies.factory import get_policy_class, make_pre_post_processors
    from safetensors import safe_open

    checkpoint = (run / "trainer/checkpoints/last").resolve(strict=True)
    step = json.loads((checkpoint / "training_state/training_step.json").read_text())["step"]
    policy_type = config["training"]["policy_type"]
    model = str(checkpoint / "pretrained_model")
    if step != config["training"]["steps"]:
        raise ValueError(f"final checkpoint expected, found step {step}")
    policy = get_policy_class(policy_type).from_pretrained(model, local_files_only=True)
    # The pinned pi05 loader can catch a loading error and still return a model.
    if policy_type == "pi05":
        state = policy.state_dict()
        with safe_open(model + "/model.safetensors", framework="pt") as saved:
            for key in saved.keys():
                if not torch.equal(saved.get_tensor(key), state[key].cpu()):
                    raise ValueError(f"checkpoint weight mismatch: {key}")
    policy.to("cuda").eval()
    device = {"device_processor": {"device": "cuda"}}
    pre, post = make_pre_post_processors(policy.config, pretrained_path=model,
                                         preprocessor_overrides=device, postprocessor_overrides=device)
    dataset = LeRobotDataset(**config["dataset"], root=run / "dataset", video_backend="pyav")
    row = dataset[0]
    obs = {k: row[k].unsqueeze(0) for k in policy.config.input_features if k in row}
    obs["task"] = [row["task"]]
    with torch.inference_mode():
        action = post(policy.select_action(pre(obs)))
    if list(action.shape) != [1, 8] or not torch.isfinite(action).all():
        raise ValueError("expected one finite eight-value action")
    record = {"checkpoint": model, "step": step, "policy": policy_type, "dataset": config["dataset"],
              "action": action.cpu().tolist(), "code_sha": (run / "code_sha").read_text().strip()}
    (run / "verification.json").write_text(json.dumps(record, indent=2) + "\n")
    if config.get("model_destination"):
        publish_verified_model(run, config, record)


def cloud_run(run, config, argv, mode):
    import torch

    if torch.cuda.device_count() != 1 or torch.cuda.get_device_name(0) != "NVIDIA GeForce RTX 4090":
        raise ValueError("expected one visible NVIDIA GeForce RTX 4090")
    deadline = cloud_deadline(config)
    def remaining():
        seconds = int(deadline - time.time()) - 120  # leave time for instance release
        if seconds <= 0:
            raise ValueError("approved rental window expired or within release reserve")
        return seconds

    remaining()
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if mode == "start":
        run.mkdir(parents=True, exist_ok=False)
    with (run / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        saved = run / "training.yaml"
        if mode == "start":
            run_id = uuid.uuid4().hex[:12]
            wandb = config["wandb"]
            url = f"https://wandb.ai/{wandb['entity']}/{wandb['project']}/runs/{run_id}"
            (run / "wandb-url.txt").write_text(url + "\n")
            argv = [*argv, f"--wandb.run_id={run_id}"]
            saved.write_text(yaml.safe_dump(config))
            (run / "code_sha").write_text(sha + "\n")
        else:
            # A replacement rental has a new clock and price, but must use the same training inputs.
            original = yaml.safe_load(saved.read_text())
            billing = {"minutes_cap", "credit_cap", "rental_started_at", "hourly_credits"}
            if ({k: v for k, v in original.items() if k not in billing} !=
                    {k: v for k, v in config.items() if k not in billing}
                    or (run / "code_sha").read_text().strip() != sha):
                raise ValueError("restore the original recipe, dataset and code revision")
        with (run / "attempts.jsonl").open("a") as history:
            history.write(json.dumps({"mode": mode, "started": time.time(), "deadline": deadline,
                                      "credit_cap": config["credit_cap"], "hourly_credits": config["hourly_credits"]}) + "\n")
        checkpoint = run / "trainer/checkpoints/last"
        if mode == "resume":
            train_config = (checkpoint / "pretrained_model/train_config.json").resolve(strict=True)
            state = json.loads((checkpoint / "training_state/training_step.json").read_text())
            if state["step"] >= config["training"]["steps"]:
                mode = "verify"
            else:
                argv = argv[:3] + [sys.executable, "-m", "lerobot.scripts.lerobot_train",
                                   f"--config_path={train_config}", "--resume=true"]
        with (run / "console.log").open("a", buffering=1) as log:
            env = {**os.environ, "WANDB_MODE": "online", "PYTHONUNBUFFERED": "1"}
            if mode != "verify":
                argv[2] = f"{remaining()}s"
                print(shlex.join(argv), file=log)
                result = subprocess.run(argv, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
                if result.returncode:
                    return result.returncode
            verify = ["timeout", "--kill-after=5s", f"{remaining()}s", sys.executable,
                      str(Path(__file__).resolve()), "--check-saved", str(run)]
            return subprocess.run(verify, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT).returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--config", type=Path)
    source.add_argument("--check-saved", type=Path, help=argparse.SUPPRESS)
    storage = parser.add_mutually_exclusive_group()
    storage.add_argument("--instance-disk", type=Path, help="instance workspace with final private model export")
    storage.add_argument("--datadrive", type=Path, help="actual Glows.ai DataDrive mount point")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--resume", action="store_true")
    modes.add_argument("--verify", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        if args.check_saved:
            verify_checkpoint(args.check_saved, yaml.safe_load((args.check_saved / "training.yaml").read_text()))
            return 0
        config = yaml.safe_load(args.config.read_text())
        cloud = config.get("platform") == "glows-4090"
        existing = args.resume or args.verify
        if cloud:
            storage_path = args.instance_disk or args.datadrive
            if args.instance_disk and not config.get("model_destination"):
                raise ValueError("--instance-disk requires a private team model_destination")
            if not storage_path or not storage_path.is_absolute():
                raise ValueError("supply an absolute storage path")
            root = storage_path.resolve()
            if args.datadrive and not args.dry_run and (root == Path("/") or subprocess.run(
                ["findmnt", "-M", str(root)], stdout=subprocess.DEVNULL).returncode):
                raise ValueError("DataDrive must be mounted at the supplied path")
        else:
            if args.datadrive or args.instance_disk or existing:
                raise ValueError("DataDrive, resume and verify require the Glows profile")
            root = ROOT
        run, argv = command(config, root, args.dry_run, existing)
        if existing:
            print(f"{'Resume' if args.resume else 'Verify'} {run / 'trainer/checkpoints/last'}", flush=True)
        else:
            print(shlex.join(argv), flush=True)
        if args.dry_run:
            return 0
        if version("lerobot") != "0.4.4":
            raise ValueError("activate the course general environment with lerobot==0.4.4")
        if cloud:
            mode = "resume" if args.resume else "verify" if args.verify else "start"
            return cloud_run(run, config, argv, mode)
        run.mkdir(parents=True, exist_ok=False)
        (run / "training.yaml").write_text(yaml.safe_dump(config))
        return subprocess.run(argv, cwd=ROOT).returncode
    except (KeyError, TypeError, ValueError, OSError, yaml.YAMLError, PackageNotFoundError) as error:
        parser.exit(2, f"training config or environment error: {error}\n")


if __name__ == "__main__":
    sys.exit(main())
