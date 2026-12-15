"""Run one approved collection config through scripts/datagen/generate.py and stop at its limits.

    source scripts/sim_env.sh          # simulator shell: sets HF_LEROBOT_HOME=<repo>/datasets
    python scripts/team/collect.py configs/collection/<approved>.yaml --dry-run    # print the plan
    python scripts/team/collect.py configs/collection/<approved>.yaml [--num_envs N]

The config must pass scripts/team/collection_config.py and be ``status: approved``. Its seeds run one after
another into one local dataset, ``$HF_LEROBOT_HOME/<destination>``: the first seed creates it and later
seeds use --resume. Each seed gets an even share of ``attempt_cap``. The batch stops when the accepted
episodes reach ``success_target``, the attempts reach ``attempt_cap`` or the wall time reaches
``minutes_cap``. To stop, the generator gets SIGINT, the same as Ctrl+C: it discards the unfinished episode
and finalizes the dataset. This script never kills the generator.

Outputs go to ``outputs/collection/<name>/``: one attempt log and one console log per seed, plus
``manifest.json`` with the config, commands, counts, times and code revision. Publishing to Hugging Face
is a separate, reviewed step.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shlex
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "team"))
sys.path.insert(0, str(ROOT / "packages" / "simulator" / "src"))

import collection_config  # noqa: E402
from simulator.datagen.attempt_log import code_revision  # noqa: E402

GENERATOR = ROOT / "scripts" / "datagen" / "generate.py"
POLL_S = 2.0


class CollectError(RuntimeError):
    pass


def seed_shares(attempt_cap: int, seeds: list[int], num_envs: int) -> list[int]:
    """Attempts per seed: an even share of the cap in whole rounds of num_envs, never above the cap in total."""
    share = math.ceil(attempt_cap / len(seeds))
    shares, left = [], attempt_cap
    for _ in seeds:
        n = min(share, left)
        n -= n % num_envs  # generate.py rounds --num_demos up to whole rounds
        shares.append(n)
        left -= n
    if sum(shares) == 0:
        raise CollectError(f"attempt_cap {attempt_cap} is smaller than one round of {num_envs} envs")
    return shares


def build_command(cfg: dict, seed: int, num_demos: int, num_envs: int, attempt_log: Path, resume: bool,
                  python: str = sys.executable, generator: Path = GENERATOR) -> list[str]:
    cmd = [python, str(generator), "--task", cfg["task"], "--num_demos", str(num_demos), "--num_envs", str(num_envs),
           "--seed", str(seed), "--device", "cuda", "--enable_cameras", "--headless",
           "--record", "--use_lerobot_recorder", "--lerobot_dataset_repo_id", cfg["destination"],
           "--scripted_policy", cfg["policy"], "--accept_on", cfg.get("accept_on", "state_machine"),
           "--attempt_log", str(attempt_log)]
    if cfg["parameters"]:
        cmd += ["--scripted_policy_params", json.dumps(cfg["parameters"], sort_keys=True)]
    request = collection_config.start_ranges_request(cfg)
    if request:
        cmd += ["--start_ranges", json.dumps(request)]
    if resume:
        cmd.append("--resume")
    return cmd


def _read_lines(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            break  # a line being written right now
    return out


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def run_batch(cfg: dict, config_path: Path, out_dir: Path, dataset_dir: Path, num_envs: int = 1,
              python: str = sys.executable, generator: Path = GENERATOR, grace_s: float = 900.0,
              poll_s: float = POLL_S) -> dict:
    target, attempt_cap, minutes_cap = cfg["success_target"], cfg["attempt_cap"], cfg["minutes_cap"]
    shares = seed_shares(attempt_cap, cfg["seeds"], num_envs)
    out_dir.mkdir(parents=True, exist_ok=False)
    manifest = {
        "schema": 1, "created_utc": _now(), "config_path": str(config_path),
        "config_sha256": hashlib.sha256(config_path.read_bytes()).hexdigest(), "config": cfg,
        "code": code_revision(ROOT), "num_envs": num_envs, "dataset_dir": str(dataset_dir),
        "limits": {"success_target": target, "attempt_cap": attempt_cap, "minutes_cap": minutes_cap},
        "runs": [],
    }
    t0, accepted, attempts, stop = time.time(), 0, 0, None
    interrupted = {"flag": False}
    previous = signal.signal(signal.SIGINT, lambda *_: interrupted.__setitem__("flag", True))
    try:
        for i, (seed, share) in enumerate(zip(cfg["seeds"], shares)):
            if share == 0 or stop:
                continue
            log_path = out_dir / f"attempts_seed{seed}.jsonl"
            cmd = build_command(cfg, seed, share, num_envs, log_path, resume=dataset_dir.exists(),
                                python=python, generator=generator)
            run = {"seed": seed, "num_demos": share, "command": cmd, "started_utc": _now()}
            manifest["runs"].append(run)
            with (out_dir / f"generate_seed{seed}.log").open("w") as console:
                child = subprocess.Popen(cmd, cwd=ROOT, stdout=console, stderr=subprocess.STDOUT, start_new_session=True)
                sent = None
                while child.poll() is None:
                    time.sleep(poll_s)
                    lines = _read_lines(log_path)
                    run_acc = sum(1 for d in lines if d.get("type") == "attempt" and d.get("accepted"))
                    run_att = sum(1 for d in lines if d.get("type") == "attempt")
                    reason = None
                    if accepted + run_acc >= target:
                        reason = "success_target"
                    elif attempts + run_att >= attempt_cap:
                        reason = "attempt_cap"
                    elif time.time() - t0 >= minutes_cap * 60:
                        reason = "minutes_cap"
                    elif interrupted["flag"]:
                        reason = "operator_interrupt"
                    if reason and sent is None:
                        child.send_signal(signal.SIGINT)  # generate.py finalizes the dataset on SIGINT
                        sent, stop = time.time(), reason
                    if sent is not None and time.time() - sent > grace_s:
                        raise CollectError(f"generator pid {child.pid} still running {grace_s:.0f}s after SIGINT; "
                                           "check its console log, never kill -9 a recording run")
            lines = _read_lines(log_path)
            run_lines = [d for d in lines if d.get("type") == "attempt"]
            close = next((d for d in lines if d.get("type") == "summary"), {})
            run.update(exit_code=child.returncode, finished_utc=_now(), attempts=len(run_lines),
                       accepted=sum(1 for d in run_lines if d.get("accepted")),
                       generator_stop_reason=close.get("stop_reason"),
                       dataset_total_episodes=close.get("dataset_total_episodes"))
            attempts += run["attempts"]
            accepted += run["accepted"]
            if child.returncode != 0 and stop is None:
                stop = "generator_error"
            if stop is None and accepted >= target:
                stop = "success_target"
    finally:
        signal.signal(signal.SIGINT, previous)
        totals = [r.get("dataset_total_episodes") for r in manifest["runs"] if r.get("dataset_total_episodes") is not None]
        manifest.update(finished_utc=_now(), elapsed_s=round(time.time() - t0, 1), attempts=attempts,
                        accepted=accepted, stop_reason=stop or "seeds_exhausted",
                        dataset_total_episodes=totals[-1] if totals else None,
                        target_met=accepted >= target)
        (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("config", type=Path)
    parser.add_argument("--num_envs", type=int, default=1, help="Parallel envs per round (default 1).")
    parser.add_argument("--dry-run", action="store_true", help="Validate and print the plan; run nothing.")
    args = parser.parse_args(argv)

    cfg = collection_config.load(args.config)
    errors = collection_config.validate(cfg)
    if errors:
        print("\n".join(["INVALID config:"] + [f"  - {e}" for e in errors]), file=sys.stderr)
        return 1
    if cfg["status"] != "approved":
        print(f"{args.config} is a {cfg['status']}; copy it to an approved batch config first", file=sys.stderr)
        return 1
    if args.num_envs < 1:
        parser.error("--num_envs must be at least 1")
    home = os.environ.get("HF_LEROBOT_HOME")
    if not home:
        print("HF_LEROBOT_HOME is not set: run `source scripts/sim_env.sh` first (simulator shell)", file=sys.stderr)
        return 1
    dataset_dir = Path(home) / cfg["destination"]
    out_dir = ROOT / "outputs" / "collection" / cfg["name"]
    if out_dir.exists():
        print(f"{out_dir} exists: every batch gets a fresh name", file=sys.stderr)
        return 1
    if dataset_dir.exists():
        print(f"{dataset_dir} exists: a new batch writes a new local dataset", file=sys.stderr)
        return 1
    shares = seed_shares(cfg["attempt_cap"], cfg["seeds"], args.num_envs)
    print(f"batch {cfg['name']}: policy {cfg['policy']}, target {cfg['success_target']} accepted, "
          f"caps {cfg['attempt_cap']} attempts / {cfg['minutes_cap']} min, seeds {dict(zip(cfg['seeds'], shares))}")
    print(f"dataset {dataset_dir}\nlogs    {out_dir}")
    for seed, share in zip(cfg["seeds"], shares):
        cmd = build_command(cfg, seed, share, args.num_envs, out_dir / f"attempts_seed{seed}.jsonl",
                            resume=seed != cfg["seeds"][0])
        print("  python " + shlex.join(cmd[1:]))
    if args.dry_run:
        return 0
    manifest = run_batch(cfg, args.config, out_dir, dataset_dir, num_envs=args.num_envs)
    print(f"stop: {manifest['stop_reason']}; accepted {manifest['accepted']} / attempts {manifest['attempts']} "
          f"in {manifest['elapsed_s'] / 60:.1f} min; dataset episodes {manifest['dataset_total_episodes']}")
    print(f"manifest {out_dir / 'manifest.json'}")
    return 0 if manifest["target_met"] else 3


if __name__ == "__main__":
    sys.exit(main())
