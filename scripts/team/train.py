"""Launch a bounded local Diffusion Policy training run from a team experiment copy."""
import argparse
import re
import shlex
import subprocess
import sys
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


def command(config, root, dry_run):
    status = config["status"]
    preview = dry_run and status == "template"
    if status != "approved" and not preview:
        raise ValueError("execution requires an approved config")
    if config["assignment"] != "#3" or type(config["credit_cap"]) is not int or config["credit_cap"] != 0:
        raise ValueError("this local trainer requires assignment #3 and zero credit_cap")
    name = text_field(config["name"], "name", r"[a-zA-Z0-9][a-zA-Z0-9_-]*")
    run = root / "outputs" / "train" / name
    if run.exists() or run.is_symlink():
        raise ValueError(f"choose a fresh run name: {run} already exists")
    dataset = config["dataset"]
    repo = text_field(dataset["repo_id"], "dataset repo_id", r"[\w-][\w.-]*/[\w-][\w.-]*")
    sha = text_field(dataset["revision"], "dataset SHA", r"[0-9a-f]{40}", preview)
    minutes = config["minutes_cap"]
    cap = "<minutes_cap>" if preview and minutes is None else integer(minutes, "minutes_cap")
    settings = config["training"]
    if settings["policy_type"] != "diffusion" or settings["checkpoint_rule"] != "final":
        raise ValueError("expected diffusion with final checkpoint selection")
    steps = integer(settings["steps"], "steps")
    batch = integer(settings["batch_size"], "batch_size")
    seed = integer(settings["seed"], "seed", 0)
    recipe = settings["recipe"]
    if set(recipe) != {"n_obs_steps", "horizon", "n_action_steps"}:
        raise ValueError("unexpected or missing diffusion recipe fields")
    obs = integer(recipe["n_obs_steps"], "n_obs_steps")
    horizon = integer(recipe["horizon"], "horizon")
    actions = integer(recipe["n_action_steps"], "n_action_steps")
    if horizon % 8 or obs + actions - 1 > horizon:
        raise ValueError("horizon must be divisible by 8 and cover the observation and action windows")
    wandb = config["wandb"]
    entity = text_field(wandb["entity"], "wandb entity", r"[\w.-]+", preview)
    project = text_field(wandb["project"], "wandb project", r"[\w.-]+", preview)
    # LeRobot will reuse existing local data regardless of the requested revision.
    # Start each run with an empty dataset directory.
    dataset_root = run / "dataset"
    return run, [
        "timeout", "--kill-after=5s", f"{cap}m", sys.executable, "-m", "lerobot.scripts.lerobot_train",
        f"--dataset.repo_id={repo}", f"--dataset.revision={sha}", f"--dataset.root={dataset_root}",
        "--policy.type=diffusion", "--policy.device=cuda", "--policy.push_to_hub=false",
        f"--policy.n_obs_steps={obs}", f"--policy.horizon={horizon}", f"--policy.n_action_steps={actions}",
        f"--policy.drop_n_last_frames={horizon - actions - obs + 1}",
        f"--steps={steps}", f"--batch_size={batch}", f"--seed={seed}", f"--save_freq={steps}",
        "--log_freq=1", "--eval_freq=0", f"--job_name={name}", f"--output_dir={run / 'trainer'}",
        "--wandb.enable=true", "--wandb.disable_artifact=true", f"--wandb.entity={entity}",
        f"--wandb.project={project}",
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        config = yaml.safe_load(args.config.read_text())
        run, argv = command(config, ROOT, args.dry_run)
        print(shlex.join(argv), flush=True)
        if args.dry_run:
            return 0
        if version("lerobot") != "0.4.4":
            raise ValueError("activate the course general environment with lerobot==0.4.4")
        run.mkdir(parents=True, exist_ok=False)
        (run / "training.yaml").write_text(yaml.safe_dump(config))
        return subprocess.run(argv, cwd=ROOT).returncode
    except (KeyError, TypeError, ValueError, OSError, yaml.YAMLError, PackageNotFoundError) as error:
        parser.exit(2, f"training config or environment error: {error}\n")


if __name__ == "__main__":
    sys.exit(main())
