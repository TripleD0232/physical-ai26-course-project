"""Build a curated training dataset by merging pinned source datasets, then verify it episode by episode.

    .venv/bin/python scripts/team/build_dataset.py configs/datasets/builds/<name>.yaml --work <scratch dir> [--push]

General shell (LeRobot 0.4.4). Each source is downloaded at its pinned Hub revision into ``<work>/sources``
(never the local recording folder), merged in config order with LeRobot's ``merge_datasets`` into
``<work>/<output repo id>``, and checked: episode count per source, frame count, features, and for every output
episode its length, task, actions and states equal to the source episode's. ``<work>/<name>_manifest.json`` maps each
output episode to its source (repo ID, revision, source episode index), the episode identity of team/INTERFACES.md.
A source may list ``exclude``: source episode indices to leave out (LeRobot's ``delete_episodes`` makes a filtered
copy under ``<work>/filtered`` first); the manifest keeps the original source indices.
``--push`` uploads the verified result privately (creates the ``v3.0`` tag); without it nothing leaves the machine.
Sources are only read. Exit code 0 when verified (and pushed), 1 on a failed check, 2 for a bad config.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

REQUIRED = ("name", "output", "sources")
COMPARED = ("action", "observation.state")


def load_config(path: str | Path) -> dict:
    cfg = yaml.safe_load(Path(path).read_text())
    if not isinstance(cfg, dict) or any(k not in cfg for k in REQUIRED):
        raise ValueError(f"config needs {REQUIRED}")
    if cfg["name"] != Path(path).stem:
        raise ValueError("config name must equal the file name")
    if not isinstance(cfg["output"], str) or cfg["output"].count("/") != 1:
        raise ValueError("output must be <org>/<name>")
    if not cfg["sources"]:
        raise ValueError("sources must not be empty")
    seen = set()
    for s in cfg["sources"]:
        if not {"repo_id", "revision", "episodes"} <= set(s) <= {"repo_id", "revision", "episodes", "exclude"}:
            raise ValueError(f"each source needs repo_id, revision, episodes (and optionally exclude): {s}")
        if len(str(s["revision"])) != 40:
            raise ValueError(f"revision must be a full 40-character commit: {s['repo_id']}")
        if not isinstance(s["episodes"], int) or s["episodes"] < 1:
            raise ValueError(f"episodes must be a positive integer: {s['repo_id']}")
        ex = s.get("exclude", [])
        if (not isinstance(ex, list) or not all(isinstance(i, int) and not isinstance(i, bool) for i in ex)
                or len(set(ex)) != len(ex) or any(not 0 <= i < s["episodes"] for i in ex)):
            raise ValueError(f"exclude must be distinct episode indices within 0..episodes-1: {s['repo_id']}")
        if len(ex) >= s["episodes"]:
            raise ValueError(f"exclude leaves no episodes: {s['repo_id']}")
        if s["repo_id"] in seen or s["repo_id"] == cfg["output"]:
            raise ValueError(f"duplicate source or source equals output: {s['repo_id']}")
        seen.add(s["repo_id"])
    return cfg


def lineage(sources: list[dict]) -> list[dict]:
    """Output episode i -> (source repo ID, revision, source episode index), in config order."""
    out = []
    for s in sources:
        skip = set(s.get("exclude", []))
        for k in range(s["episodes"]):
            if k in skip:
                continue
            out.append({"episode_index": len(out), "source_repo_id": s["repo_id"],
                        "source_revision": s["revision"], "source_episode_index": k})
    return out


def _episode_frames(ds, idx: int):
    """Rows of one episode as a pandas frame (data only, no video decoding)."""
    hf = ds.hf_dataset
    rows = hf.filter(lambda e: e == idx, input_columns="episode_index")
    return rows.to_pandas()


def verify(merged, sources: dict, lin: list[dict]) -> list[str]:
    errors = []
    if merged.meta.total_episodes != len(lin):
        errors.append(f"episodes {merged.meta.total_episodes} != {len(lin)}")
    want_frames = sum(int(len(_episode_frames(sources[r["source_repo_id"]], r["source_episode_index"])))
                      for r in lin)
    if merged.meta.total_frames != want_frames:
        errors.append(f"frames {merged.meta.total_frames} != {want_frames}")
    for rid, ds in sources.items():
        if set(ds.meta.features) != set(merged.meta.features):
            errors.append(f"features differ from {rid}")
    import numpy as np

    for rec in lin:
        src = sources[rec["source_repo_id"]]
        a, b = _episode_frames(merged, rec["episode_index"]), _episode_frames(src, rec["source_episode_index"])
        tag = f"episode {rec['episode_index']} ({rec['source_repo_id']} #{rec['source_episode_index']})"
        if len(a) != len(b):
            errors.append(f"{tag}: length {len(a)} != {len(b)}")
            continue
        for col in COMPARED:
            if not np.array_equal(np.stack(a[col].to_numpy()), np.stack(b[col].to_numpy())):
                errors.append(f"{tag}: {col} differs")
        ta = merged.meta.tasks.index[a["task_index"].iloc[0]] if hasattr(merged.meta.tasks, "index") else None
        tb = src.meta.tasks.index[b["task_index"].iloc[0]] if hasattr(src.meta.tasks, "index") else None
        if ta != tb:
            errors.append(f"{tag}: task {ta!r} != {tb!r}")
    return errors


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("config")
    p.add_argument("--work", required=True, help="scratch directory for sources, output and manifest")
    p.add_argument("--push", action="store_true", help="upload the verified dataset privately")
    args = p.parse_args(argv)
    try:
        cfg = load_config(args.config)
    except (ValueError, OSError, yaml.YAMLError) as e:
        print(f"bad config: {e}", file=sys.stderr)
        return 2

    from lerobot.datasets.dataset_tools import delete_episodes, merge_datasets
    from lerobot.datasets.lerobot_dataset import LeRobotDataset

    work = Path(args.work)
    out_dir = work / cfg["output"]
    if out_dir.exists():
        print(f"{out_dir} exists; use a fresh --work", file=sys.stderr)
        return 2
    sources = {}
    for s in cfg["sources"]:
        ds = LeRobotDataset(s["repo_id"], root=work / "sources" / s["repo_id"], revision=s["revision"])
        if ds.meta.total_episodes != s["episodes"]:
            print(f"{s['repo_id']}: {ds.meta.total_episodes} episodes, config says {s['episodes']}", file=sys.stderr)
            return 1
        sources[s["repo_id"]] = ds
    single_filtered = len(cfg["sources"]) == 1 and bool(cfg["sources"][0].get("exclude"))
    parts = []
    for s in cfg["sources"]:
        ds = sources[s["repo_id"]]
        if s.get("exclude"):
            target = out_dir if single_filtered else work / "filtered" / s["repo_id"]
            rid = cfg["output"] if single_filtered else f"{s['repo_id']}_filtered"
            ds = delete_episodes(ds, sorted(s["exclude"]), output_dir=target, repo_id=rid)
        parts.append(ds)
    if not single_filtered:
        merge_datasets(parts, output_repo_id=cfg["output"], output_dir=out_dir)
    merged = LeRobotDataset(cfg["output"], root=out_dir)  # reopen from disk
    lin = lineage(cfg["sources"])
    errors = verify(merged, sources, lin)
    manifest = {"name": cfg["name"], "output": cfg["output"], "config": str(args.config),
                "total_episodes": merged.meta.total_episodes, "total_frames": merged.meta.total_frames,
                "fps": merged.meta.fps, "verified": not errors, "errors": errors, "episodes": lin}
    man_path = work / f"{cfg['name']}_manifest.json"
    man_path.write_text(json.dumps(manifest, indent=1))
    print(f"{cfg['output']}: {merged.meta.total_episodes} episodes, {merged.meta.total_frames} frames, "
          f"{'verified' if not errors else f'{len(errors)} errors'}; manifest {man_path}")
    for e in errors[:20]:
        print("  " + e)
    if errors:
        return 1
    if args.push:
        merged.push_to_hub(private=True)
        print(f"pushed {cfg['output']} (private)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
