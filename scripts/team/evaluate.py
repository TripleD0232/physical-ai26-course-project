"""Run one evaluation config (configs/experiments/*_{development,final}.yaml) through scripts/rollout.py, one run per seed.

    source scripts/sim_env.sh          # simulator shell (rollout.py starts Isaac Sim)
    python scripts/team/evaluate.py configs/experiments/<copy>.yaml --dry-run      # checks and exact commands only
    python scripts/team/evaluate.py configs/experiments/<development copy>.yaml --smoke 3   # phase 0 pipeline check
    python scripts/team/evaluate.py configs/experiments/<copy>.yaml               # every seed, rounds_per_seed each
    python scripts/team/evaluate.py configs/experiments/<copy>.yaml --diagnose    # same, plus where failures stopped

The config must be ``status: approved`` (``--dry-run`` also accepts a template), name its checkpoint and
``lerobot-<type>`` policy, and keep the official task file and its graded 40 s episode length. A Hub
checkpoint is downloaded at its pinned commit into ``checkpoints/<repo>__<revision>/`` (git-ignored); rollout
gets the folder that holds ``config.json`` and ``model.safetensors`` (the repo root when the policy was pushed
with LeRobot's ``push_to_hub``, else ``pretrained_model/`` or ``checkpoints/last/pretrained_model/``).

Seeds run one after another, each ``python scripts/rollout.py ... --eval_rounds <rounds> --seed <seed>``. Config
keys are never passed through as raw flags. Each run's per-episode log is the file rollout announces
(``[rollout] per-episode log: outputs/rollout/<timestamp>.jsonl``); it is copied next to the manifest. Ctrl+C is
forwarded to rollout as SIGINT and this script waits for it to exit; it never kills rollout. Remaining seeds are
skipped after an interrupt.

Outputs: ``outputs/evaluation/<name>/<run id>/`` with ``manifest.json``, one console log and one copied rollout
log per seed (``--diagnose``: also ``diagnostics_seed<seed>.jsonl`` from scripts/team/diagnose_rollout.py, which
runs rollout.py unchanged). Every invocation gets a fresh run id; nothing is overwritten. Analysis is a separate step
(``scripts/team/analyze.py``, general shell).
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import platform
import re
import shlex
import shutil
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "packages" / "simulator" / "src"))

from simulator.datagen.attempt_log import code_revision  # noqa: E402

ROLLOUT = ROOT / "scripts" / "rollout.py"
DIAGNOSE = ROOT / "scripts" / "team" / "diagnose_rollout.py"
TASK_FILE = "eval/cutlery_arrangement_eval.py"
EPISODE_LENGTH_S = 40  # graded length of the cutlery task (docs/rollout.md §1); never changed here
PHASES = ("development", "final")
STATUSES = ("template", "approved")
# rollout.py POLICY_TYPES minus the three docs/rollout.md §3 lists as not supported (vqbet, tdmpc, sac).
# tests/team/test_evaluate.py fails if rollout.py's list changes.
POLICY_TYPES = ("lerobot-diffusion", "lerobot-act", "lerobot-smolvla", "lerobot-pi0", "lerobot-pi05",
                "lerobot-groot", "lerobot-xvla")
UNSUPPORTED_POLICY_TYPES = ("lerobot-vqbet", "lerobot-tdmpc", "lerobot-sac")
REQUIRED_KEYS = ("name", "status", "assignment", "dataset", "training", "checkpoint", "policy_type", "specs",
                 "evaluation", "rollout_log", "minutes_cap", "credit_cap")
EVAL_KEYS = ("phase", "task_file", "episode_length_s", "seeds", "rounds_per_seed", "num_envs", "action_horizon")
# Optional: ACT temporal ensembling coefficient, applied by scripts/team/diagnose_rollout.py (so it needs --diagnose).
OPTIONAL_EVAL_KEYS = ("temporal_ensemble_coeff",)
CHECKPOINT_KEYS = ("repo_id", "revision", "path")  # path: optional local pretrained_model folder (development only)
LOG_LINE = re.compile(r"\[rollout\] per-episode log: (\S+\.jsonl)")
FINAL_LINE = re.compile(r"\[Evaluation\] Final success rate: ([0-9.]+)\s+\[(\d+)/(\d+)\]")
_NAME = re.compile(r"^[a-z][a-z0-9_]*$")
_REPO = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*$")
_SHA = re.compile(r"^[0-9a-f]{40}$")
_ISSUE = re.compile(r"^(#\d+|https://github\.com/[^/]+/[^/]+/issues/\d+)$")


class EvaluateError(RuntimeError):
    pass


def _is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def load(path: str | Path) -> dict:
    cfg = yaml.safe_load(Path(path).read_text())
    if not isinstance(cfg, dict):
        raise EvaluateError(f"{path}: config must be a mapping")
    return cfg


def reserved_final_seeds(config_dir: Path = ROOT / "configs" / "experiments", skip: Path | None = None) -> dict[int, str]:
    """Seed -> config name of every final-phase config in ``config_dir``: held out from development use."""
    out: dict[int, str] = {}
    for p in sorted(config_dir.glob("*.yaml")):
        if skip is not None and p.resolve() == skip.resolve():
            continue
        try:
            cfg = yaml.safe_load(p.read_text())
        except yaml.YAMLError:
            continue
        ev = cfg.get("evaluation") if isinstance(cfg, dict) else None
        if isinstance(ev, dict) and ev.get("phase") == "final":
            for s in ev.get("seeds") or []:
                if _is_int(s):
                    out[s] = cfg.get("name", p.stem)
    return out


def validate(cfg: Any, reserved: dict[int, str] | None = None) -> list[str]:
    """All problems with one evaluation config (empty list when valid). Templates may leave checkpoint fields empty."""
    if not isinstance(cfg, dict):
        return ["config must be a mapping"]
    errors: list[str] = []
    unknown = sorted(set(cfg) - set(REQUIRED_KEYS))
    if unknown:
        errors.append(f"unknown field(s) {unknown}")
    missing = [k for k in REQUIRED_KEYS if k not in cfg]
    if missing:
        return errors + [f"missing field(s) {missing}"]
    approved = cfg["status"] == "approved"
    if cfg["status"] not in STATUSES:
        errors.append(f"status must be one of {STATUSES}, got {cfg['status']!r}")
    if not (isinstance(cfg["name"], str) and _NAME.match(cfg["name"])):
        errors.append(f"name must be lower_snake_case, got {cfg['name']!r}")
    if not (isinstance(cfg["assignment"], str) and _ISSUE.match(cfg["assignment"])):
        errors.append(f"assignment must be an Issue reference like '#4', got {cfg['assignment']!r}")
    ds = cfg["dataset"]
    if not (isinstance(ds, dict) and isinstance(ds.get("repo_id"), str) and _SHA.match(str(ds.get("revision")))):
        errors.append("dataset must be {repo_id, revision} with a full 40-character commit")

    ck = cfg["checkpoint"]
    if not isinstance(ck, dict) or set(ck) - set(CHECKPOINT_KEYS):
        errors.append(f"checkpoint must be a mapping with keys from {CHECKPOINT_KEYS}")
        ck = {}
    repo, rev, path = ck.get("repo_id"), ck.get("revision"), ck.get("path")
    if repo is not None or rev is not None:
        if not (isinstance(repo, str) and _REPO.match(repo)):
            errors.append(f"checkpoint.repo_id must be <org>/<name>, got {repo!r}")
        if not (isinstance(rev, str) and _SHA.match(rev)):
            errors.append(f"checkpoint.revision must be a full 40-character commit, got {rev!r}")
        if path is not None:
            errors.append("checkpoint: give either repo_id + revision or path, not both")
    elif path is not None:
        if not isinstance(path, str) or not path:
            errors.append(f"checkpoint.path must be a folder path, got {path!r}")
    elif approved:
        errors.append("checkpoint must be resolved: repo_id + revision (or path, development only)")

    pt = cfg["policy_type"]
    if pt is not None or approved:
        if pt in UNSUPPORTED_POLICY_TYPES:
            errors.append(f"policy_type {pt} is not supported by rollout.py (docs/rollout.md §3)")
        elif pt not in POLICY_TYPES:
            errors.append(f"policy_type must be one of {POLICY_TYPES}, got {pt!r}")

    specs = cfg["specs"]
    if not (isinstance(specs, list) and specs and all(isinstance(s, str) for s in specs)):
        errors.append("specs must be a non-empty list of .ttl paths")
    else:
        errors += [f"spec {s} not found" for s in specs if not (ROOT / s).is_file()]

    ev = cfg["evaluation"]
    if not isinstance(ev, dict):
        return errors + ["evaluation must be a mapping"]
    if sorted(set(ev) - set(EVAL_KEYS) - set(OPTIONAL_EVAL_KEYS)) or [k for k in EVAL_KEYS if k not in ev]:
        errors.append(f"evaluation needs exactly {EVAL_KEYS} (optional: {OPTIONAL_EVAL_KEYS}), got {sorted(ev)}")
        return errors
    if ev["phase"] not in PHASES:
        errors.append(f"evaluation.phase must be one of {PHASES}, got {ev['phase']!r}")
    if ev["task_file"] != TASK_FILE:
        errors.append(f"evaluation.task_file must be the unchanged official {TASK_FILE}, got {ev['task_file']!r}")
    elif not (ROOT / TASK_FILE).is_file():
        errors.append(f"{TASK_FILE} not found")
    if ev["episode_length_s"] != EPISODE_LENGTH_S or isinstance(ev["episode_length_s"], bool):
        errors.append(f"evaluation.episode_length_s must be the graded {EPISODE_LENGTH_S}, got {ev['episode_length_s']!r}")
    seeds = ev["seeds"]
    if not (isinstance(seeds, list) and seeds and all(_is_int(s) and s >= 0 for s in seeds)):
        errors.append(f"evaluation.seeds must be a non-empty list of non-negative integers, got {seeds!r}")
    elif len(set(seeds)) != len(seeds):
        errors.append(f"evaluation.seeds has duplicates: {seeds}")
    elif ev["phase"] == "development" and reserved:
        clash = {s: reserved[s] for s in seeds if s in reserved}
        if clash:
            errors.append(f"development seeds {sorted(clash)} are held out for the final phase ({clash})")
    for key in ("rounds_per_seed", "num_envs"):
        if not (_is_int(ev[key]) and ev[key] >= 1):
            errors.append(f"evaluation.{key} must be a positive integer, got {ev[key]!r}")
    ah = ev["action_horizon"]
    if ah is not None and not (_is_int(ah) and ah >= 1):
        errors.append(f"evaluation.action_horizon must be null or a positive integer, got {ah!r}")
    te = ev.get("temporal_ensemble_coeff")
    if te is not None:
        if isinstance(te, bool) or not isinstance(te, (int, float)) or te < 0:
            errors.append(f"evaluation.temporal_ensemble_coeff must be null or a number >= 0, got {te!r}")
        if pt != "lerobot-act":
            errors.append(f"evaluation.temporal_ensemble_coeff is for lerobot-act only, policy_type is {pt!r}")
        if ah not in (None, 1):
            errors.append(f"evaluation.temporal_ensemble_coeff needs action_horizon null or 1, got {ah!r}")
    if ev["phase"] == "final" and path is not None:
        errors.append("final evaluation needs a Hub checkpoint (repo_id + revision), not a local path")
    return errors


# ---- checkpoint ------------------------------------------------------------------------------------


def checkpoint_dir(ck: dict, root: Path = ROOT) -> Path:
    """Local download folder of a Hub checkpoint: checkpoints/<org>__<name>__<revision[:12]>/ (git-ignored)."""
    return root / "checkpoints" / f"{ck['repo_id'].replace('/', '__')}__{ck['revision'][:12]}"


def find_pretrained_model(folder: Path) -> Path:
    """The folder rollout loads: the one with config.json and model.safetensors.

    LeRobot's push_to_hub puts them at the repo root; an uploaded training output has them under
    [checkpoints/<step>/]pretrained_model/. Exactly one candidate is accepted ('last' wins over numbered steps).
    """
    def ok(d: Path) -> bool:
        return (d / "config.json").is_file() and (d / "model.safetensors").is_file()

    if ok(folder):
        return folder
    if ok(folder / "pretrained_model"):
        return folder / "pretrained_model"
    found = sorted(d for d in folder.rglob("pretrained_model") if d.is_dir() and ok(d) and ".cache" not in d.parts)
    last = [d for d in found if "last" in d.parts]
    if len(last) == 1:
        return last[0]
    if len(found) == 1:
        return found[0]
    if not found:
        raise EvaluateError(f"no folder with config.json and model.safetensors under {folder}")
    raise EvaluateError(f"several pretrained_model folders under {folder}; give checkpoint.path: "
                        + ", ".join(str(d.relative_to(folder)) for d in found))


def is_git_ignored(path: Path, root: Path = ROOT) -> bool:
    out = subprocess.run(["git", "-C", str(root), "check-ignore", "-q", str(path)], capture_output=True)
    return out.returncode == 0


def download_checkpoint(ck: dict, root: Path = ROOT) -> Path:
    """Download the pinned Hub revision (model repo) into checkpoint_dir and return its pretrained_model folder."""
    dest = checkpoint_dir(ck, root)
    if not is_git_ignored(dest, root):
        raise EvaluateError(f"{dest} is not git-ignored; refusing to download a checkpoint there")
    try:
        from huggingface_hub import snapshot_download
    except ImportError as exc:  # pragma: no cover - both environments ship huggingface_hub
        raise EvaluateError("huggingface_hub is missing; run in the simulator shell") from exc
    snapshot_download(repo_id=ck["repo_id"], revision=ck["revision"], repo_type="model", local_dir=dest)
    return find_pretrained_model(dest)


def sha256(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def checkpoint_record(ck: dict, model_dir: Path | None) -> dict:
    rec = {"repo_id": ck.get("repo_id"), "revision": ck.get("revision"), "path": ck.get("path"),
           "local_dir": None if model_dir is None else str(model_dir)}
    if model_dir is not None:
        # rollout.py may strip training-only keys from config.json in place, so its hash is taken before the runs.
        rec["config_json_sha256_before"] = sha256(model_dir / "config.json")
        rec["model_safetensors_sha256"] = sha256(model_dir / "model.safetensors")
        try:
            rec["config_type"] = json.loads((model_dir / "config.json").read_text()).get("type")
        except (OSError, ValueError):
            rec["config_type"] = None
    return rec


# ---- commands and runs ------------------------------------------------------------------------------


def build_command(cfg: dict, seed: int, rounds: int, checkpoint_path: str, python: str = sys.executable,
                  rollout: Path = ROLLOUT) -> list[str]:
    ev = cfg["evaluation"]
    cmd = [python, str(rollout), f"--task={ev['task_file']}", f"--policy_type={cfg['policy_type']}",
           f"--policy_checkpoint_path={checkpoint_path}", "--device=cuda", "--enable_cameras", "--headless",
           f"--eval_rounds={rounds}", f"--seed={seed}", f"--num_envs={ev['num_envs']}"]
    if ev["action_horizon"] is not None:
        cmd.append(f"--policy_action_horizon={ev['action_horizon']}")
    if ev.get("temporal_ensemble_coeff") is not None:
        if Path(rollout).name == ROLLOUT.name:
            raise EvaluateError("temporal_ensemble_coeff is applied by diagnose_rollout.py: run with --diagnose")
        cmd.append(f"--temporal_ensemble_coeff={ev['temporal_ensemble_coeff']}")
    return cmd


def plan(cfg: dict, smoke: int | None) -> list[tuple[int, int]]:
    """(seed, rounds) per run. A smoke check runs only the first seed with ``smoke`` rounds."""
    ev = cfg["evaluation"]
    if smoke is not None:
        return [(ev["seeds"][0], smoke)]
    return [(s, ev["rounds_per_seed"]) for s in ev["seeds"]]


def gpu_info() -> dict:
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"],
                             capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError) as exc:
        return {"error": str(exc)}
    if out.returncode != 0:
        return {"error": out.stderr.strip() or f"nvidia-smi exit {out.returncode}"}
    gpus = [dict(zip(("name", "driver"), (x.strip() for x in line.split(",", 1)))) for line in out.stdout.splitlines() if line.strip()]
    return {"gpus": gpus}


def versions() -> dict:
    from importlib.metadata import PackageNotFoundError, version

    out = {"python": platform.python_version()}
    for pkg in ("lerobot", "isaacsim", "isaaclab", "torch", "huggingface_hub"):
        try:
            out[pkg] = version(pkg)
        except PackageNotFoundError:
            out[pkg] = None
    return out


def new_run_dir(base: Path, smoke: bool) -> Path:
    """A fresh outputs/evaluation/<name>/<run id>/; never reuses an existing one."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    prefix = f"smoke-{stamp}" if smoke else stamp
    for k in range(100):
        d = base / (prefix if k == 0 else f"{prefix}-{k}")
        try:
            d.mkdir(parents=True, exist_ok=False)
            return d
        except FileExistsError:
            continue
    raise EvaluateError(f"could not create a fresh run folder under {base}")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _pump(stream, console, state: dict) -> None:
    """Copy rollout's output to its console log and our stdout; note the log path and final rate it prints."""
    for line in iter(stream.readline, ""):
        console.write(line)
        console.flush()
        sys.stdout.write(line)
        m = LOG_LINE.search(line)
        if m:
            state["log"] = m.group(1)
        m = FINAL_LINE.search(line)
        if m:
            state["final"] = {"rate": float(m.group(1)), "successes": int(m.group(2)), "episodes": int(m.group(3))}
    stream.close()


def _read_header(path: Path) -> dict | None:
    try:
        with path.open() as f:
            first = json.loads(f.readline())
        return first if first.get("type") == "header" else None
    except (OSError, ValueError):
        return None


def _log_counts(path: Path) -> dict:
    counts = {"succeeded": 0, "failed": 0, "aborted": 0}
    for line in path.read_text().splitlines()[1:]:
        try:
            rec = json.loads(line)
        except ValueError:
            break
        if rec.get("type") == "episode" and rec.get("status") in counts:
            counts[rec["status"]] += 1
    return counts


def run_all(cfg: dict, config_path: Path, run_dir: Path, model_dir: Path | None, checkpoint_path: str,
            smoke: int | None, python: str = sys.executable, rollout: Path = ROLLOUT, cwd: Path = ROOT,
            grace_s: float = 900.0, poll_s: float = 1.0) -> dict:
    task_sha = sha256(ROOT / cfg["evaluation"]["task_file"])
    manifest: dict[str, Any] = {
        "schema": 1, "stage": "evaluation", "name": cfg["name"], "assignment": cfg["assignment"],
        "status": cfg["status"], "phase": cfg["evaluation"]["phase"], "smoke": smoke is not None,
        "run_id": run_dir.name, "created_utc": _now(), "config_path": str(config_path),
        "config_sha256": sha256(config_path), "config": cfg, "code": code_revision(ROOT), "versions": versions(),
        "hardware": gpu_info(), "host": platform.node(),
        "eval_file": {"path": cfg["evaluation"]["task_file"], "sha256": task_sha},
        "episode_length_s": cfg["evaluation"]["episode_length_s"],
        "checkpoint": checkpoint_record(cfg["checkpoint"], model_dir), "policy_type": cfg["policy_type"],
        "seeds": [s for s, _ in plan(cfg, smoke)], "rounds_per_seed": smoke if smoke is not None else cfg["evaluation"]["rounds_per_seed"],
        "num_envs": cfg["evaluation"]["num_envs"], "action_horizon": cfg["evaluation"]["action_horizon"],
        "temporal_ensemble_coeff": cfg["evaluation"].get("temporal_ensemble_coeff"),
        "dataset": cfg["dataset"], "specs": cfg["specs"], "credit_cap": cfg["credit_cap"],
        "runs": [], "errors": [],
    }
    interrupted = {"flag": False}
    child_box: dict[str, Any] = {}

    def on_sigint(*_):
        interrupted["flag"] = True
        child = child_box.get("child")
        if child is not None and child.poll() is None:
            child.send_signal(signal.SIGINT)  # forward Ctrl+C; rollout keeps the rounds it flushed

    previous = signal.signal(signal.SIGINT, on_sigint)
    t0 = time.time()
    try:
        for seed, rounds in plan(cfg, smoke):
            if interrupted["flag"]:
                manifest["errors"].append(f"seed {seed} skipped after operator interrupt")
                continue
            cmd = build_command(cfg, seed, rounds, checkpoint_path, python=python, rollout=rollout)
            run: dict[str, Any] = {"seed": seed, "eval_rounds": rounds, "command": cmd, "started_utc": _now()}
            manifest["runs"].append(run)
            before = set((cwd / "outputs" / "rollout").glob("*.jsonl"))
            state: dict[str, Any] = {}
            console_path = run_dir / f"rollout_seed{seed}.log"
            with console_path.open("w") as console:
                child = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                         bufsize=1, start_new_session=True)
                child_box["child"] = child
                pump = threading.Thread(target=_pump, args=(child.stdout, console, state), daemon=True)
                pump.start()
                sent = None
                while child.poll() is None:
                    time.sleep(poll_s)
                    cap = cfg.get("minutes_cap")
                    if cap and sent is None and time.time() - t0 >= cap * 60:
                        child.send_signal(signal.SIGINT)
                        sent = time.time()
                        manifest["errors"].append(f"minutes_cap {cap} reached during seed {seed}; SIGINT sent")
                        interrupted["flag"] = True
                    if interrupted["flag"] and sent is None:
                        sent = time.time()
                    if sent is not None and time.time() - sent > grace_s:
                        raise EvaluateError(f"rollout pid {child.pid} still running {grace_s:.0f}s after SIGINT; check "
                                            f"{console_path}; never kill -9 it")
                pump.join(timeout=30)
                child_box.pop("child", None)
            run.update(exit_code=child.returncode, finished_utc=_now(), console_log=str(console_path.relative_to(run_dir)),
                       interrupted=interrupted["flag"], printed_final=state.get("final"))
            log = _resolve_log(state.get("log"), before, cwd)
            if log is None:
                run["rollout_log"] = None
                manifest["errors"].append(f"seed {seed}: no rollout log found (exit code {child.returncode})")
            else:
                copy = run_dir / f"rollout_seed{seed}.jsonl"
                shutil.copyfile(log, copy)
                header = _read_header(copy) or {}
                run.update(rollout_log=str(log.relative_to(cwd)) if log.is_relative_to(cwd) else str(log),
                           rollout_log_copy=copy.name, rollout_log_sha256=sha256(copy), counts=_log_counts(copy),
                           header_seed=header.get("seed"), header_eval_sha256=header.get("eval_sha256"),
                           header_episode_length_s=header.get("episode_length_s"))
                diag = log.with_suffix(".diag.jsonl")
                if diag.is_file():
                    shutil.copyfile(diag, run_dir / f"diagnostics_seed{seed}.jsonl")
                    run["diagnostics_copy"] = f"diagnostics_seed{seed}.jsonl"
                frames = log.parent / f"{log.stem}_frames"
                if frames.is_dir():
                    shutil.copytree(frames, run_dir / f"frames_seed{seed}")
                    run["frames_copy"] = f"frames_seed{seed}"
                if header.get("seed") != seed:
                    manifest["errors"].append(f"seed {seed}: log header seed is {header.get('seed')!r}")
                if header.get("eval_sha256") not in (None, task_sha):
                    manifest["errors"].append(f"seed {seed}: log eval_sha256 differs from {TASK_FILE}")
                if header.get("episode_length_s") not in (None, EPISODE_LENGTH_S):
                    manifest["errors"].append(f"seed {seed}: log episode_length_s {header.get('episode_length_s')}")
                done = sum(run["counts"].values())
                if done != rounds:
                    manifest["errors"].append(f"seed {seed}: {done} of {rounds} episodes logged")
            if child.returncode != 0:
                manifest["errors"].append(f"seed {seed}: rollout exit code {child.returncode}")
    except EvaluateError as exc:
        manifest["errors"].append(str(exc))
        raise
    finally:
        signal.signal(signal.SIGINT, previous)
        totals = {"succeeded": 0, "failed": 0, "aborted": 0}
        for r in manifest["runs"]:
            for k, v in (r.get("counts") or {}).items():
                totals[k] += v
        manifest.update(finished_utc=_now(), elapsed_s=round(time.time() - t0, 1), totals=totals,
                        rollout_logs=[r.get("rollout_log") for r in manifest["runs"]],
                        complete=not manifest["errors"])
        (run_dir / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    return manifest


def _resolve_log(announced: str | None, before: set[Path], cwd: Path) -> Path | None:
    """The run's log: the path rollout printed, else the single new file in outputs/rollout/."""
    if announced:
        p = Path(announced)
        p = p if p.is_absolute() else cwd / p
        if p.is_file():
            return p
    new = sorted(p for p in set((cwd / "outputs" / "rollout").glob("*.jsonl")) - before if not p.name.endswith(".diag.jsonl"))
    return new[0] if len(new) == 1 else None


# ---- command line -----------------------------------------------------------------------------------


def main(argv: list[str] | None = None, python: str = sys.executable, rollout: Path = ROLLOUT,
         cwd: Path = ROOT, require_simulator: bool = True) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("config", type=Path)
    parser.add_argument("--dry-run", action="store_true", help="Validate and print the exact commands; start nothing.")
    parser.add_argument("--smoke", type=int, metavar="N",
                        help="Pipeline check: first seed only, N rounds; marked smoke in the manifest (development only).")
    parser.add_argument("--diagnose", action="store_true",
                        help="Run through scripts/team/diagnose_rollout.py: same rollout, plus per-episode failure stages.")
    args = parser.parse_args(argv)
    if args.diagnose and rollout == ROLLOUT:
        rollout = DIAGNOSE

    cfg = load(args.config)
    errors = validate(cfg, reserved_final_seeds(skip=args.config))
    if errors:
        print("\n".join(["INVALID config:"] + [f"  - {e}" for e in errors]), file=sys.stderr)
        return 1
    if cfg["evaluation"].get("temporal_ensemble_coeff") is not None and rollout == ROLLOUT:
        print("evaluation.temporal_ensemble_coeff is applied by scripts/team/diagnose_rollout.py: add --diagnose",
              file=sys.stderr)
        return 1
    if cfg["status"] != "approved" and not args.dry_run:
        print(f"{args.config} is a {cfg['status']}; fill the checkpoint and set status: approved first", file=sys.stderr)
        return 1
    if args.smoke is not None:
        if args.smoke < 1:
            parser.error("--smoke must be at least 1")
        if cfg["evaluation"]["phase"] == "final":
            print("--smoke on a final config would spend held-out seeds; use the development copy", file=sys.stderr)
            return 1

    ev, ck = cfg["evaluation"], cfg["checkpoint"]
    task_sha = sha256(ROOT / ev["task_file"])
    print(f"evaluation {cfg['name']} ({ev['phase']}{', SMOKE' if args.smoke else ''}, status {cfg['status']})")
    print(f"task {ev['task_file']} sha256 {task_sha}, episode_length_s {ev['episode_length_s']} (graded, unchanged)")
    if ck.get("repo_id"):
        dest = checkpoint_dir(ck, cwd)
        ignored = is_git_ignored(dest, cwd)
        print(f"checkpoint {ck['repo_id']}@{ck['revision']} -> {dest.relative_to(cwd)}/ (git-ignored: {ignored})")
        if not ignored:
            print(f"{dest} is not git-ignored", file=sys.stderr)
            return 1
        ckpt_arg = str(dest.relative_to(cwd)) + "/<pretrained_model folder after download>"
    elif ck.get("path"):
        print(f"checkpoint local folder {ck['path']} (not pinned on the Hub)")
        ckpt_arg = ck["path"]
    else:
        print("checkpoint: not filled in (template)")
        ckpt_arg = "<checkpoint>"
    runs = plan(cfg, args.smoke)
    print(f"policy {cfg['policy_type']}, num_envs {ev['num_envs']}, action horizon {ev['action_horizon'] or 'checkpoint default'}, "
          f"trials {sum(r for _, r in runs)} over seeds {[s for s, _ in runs]}")
    print(f"outputs outputs/evaluation/{cfg['name']}/<run id>/")
    shown = {**cfg, "policy_type": cfg["policy_type"] or "<lerobot-type>"}
    for seed, rounds in runs:
        shown_rollout = Path("scripts/team/diagnose_rollout.py") if args.diagnose else Path("scripts/rollout.py")
        cmd = build_command(shown, seed, rounds, ckpt_arg, python="python", rollout=shown_rollout)
        print("  " + shlex.join(cmd))
    if args.dry_run:
        if importlib.util.find_spec("isaaclab") is None:
            print("note: isaaclab is not importable here; run for real from the simulator shell (source scripts/sim_env.sh)")
        return 0

    if require_simulator and importlib.util.find_spec("isaaclab") is None:
        print("isaaclab is not importable: run `source scripts/sim_env.sh` first (simulator shell)", file=sys.stderr)
        return 1
    try:
        if ck.get("repo_id"):
            model_dir = download_checkpoint(ck, cwd)
        else:
            model_dir = find_pretrained_model((cwd / ck["path"]) if not Path(ck["path"]).is_absolute() else Path(ck["path"]))
    except Exception as exc:  # noqa: BLE001 - any download or lookup failure stops before Isaac Sim
        print(f"checkpoint: {exc}", file=sys.stderr)
        return 1
    rec = checkpoint_record(ck, model_dir)
    expected = cfg["policy_type"].split("lerobot-", 1)[1]
    if rec.get("config_type") not in (None, expected):
        print(f"checkpoint config.json type is {rec['config_type']!r}, config says {cfg['policy_type']}", file=sys.stderr)
        return 1
    ckpt_arg = str(model_dir.relative_to(cwd)) if model_dir.is_relative_to(cwd) else str(model_dir)
    run_dir = new_run_dir(cwd / "outputs" / "evaluation" / cfg["name"], smoke=args.smoke is not None)
    print(f"run {run_dir}")
    manifest = run_all(cfg, args.config, run_dir, model_dir, ckpt_arg, args.smoke, python=python, rollout=rollout, cwd=cwd)
    t = manifest["totals"]
    print(f"done: {t['succeeded']} succeeded, {t['failed']} failed, {t['aborted']} aborted; "
          f"errors {len(manifest['errors'])}")
    for e in manifest["errors"]:
        print(f"  - {e}")
    print(f"manifest {run_dir / 'manifest.json'}")
    print(f"next (general shell): uv run python scripts/team/analyze.py {args.config} --manifest {run_dir / 'manifest.json'}")
    return 0 if manifest["complete"] else 3


if __name__ == "__main__":
    sys.exit(main())
