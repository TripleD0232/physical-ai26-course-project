"""QA one recorded cutlery dataset: per-episode checks, dataset checks and reconciliation with the attempt logs.

    uv run python scripts/team/validate_dataset.py --dataset datasets/<org>/<batch> \\
        [--config configs/collection/<approved>.yaml] [--attempt_log outputs/collection/<batch>/attempts_seed*.jsonl] \\
        [--out outputs/qa/<batch>] [--no-decode]

General shell; reading the videos needs ffmpeg (torchcodec). The dataset is only read, never changed.

Each episode gets a record in ``qa_episodes.jsonl`` with its start and final object positions and these checks:
length (1 frame to the 40 s graded limit), timestamps (contiguous at the dataset fps), action (8 finite values,
gripper in [-1, 1]), state (finite), cameras (first and last frame of every video decode and are not blank),
start_in_box (first recorded object positions inside the config's start box, standard or targeted, within
``START_TOLERANCE_M``), final_in_squares (official success recomputed from the last recorded positions, with the
plate where it ended, as the evaluation does: its final position from the attempt log when the episodes and accepted
attempts pair up, else its fixed start), one_at_a_time (scripted episodes: the utensil handled second moves at most ``OTHER_MOVE_MAX_M`` while the first is
handled, which rejects double grasps and knocks, team decision 2026-12-17; teleop lengths are not checked), lighting (inside the evaluation ranges), colors_constant and task_text (one of the
task's phrasings). An episode is ``accepted`` when every check passes. ``qa_summary.json`` holds the dataset
checks (format version, fps, required features), the counts, failures by check, and the reconciliation with the
attempt logs (accepted attempts = saved episodes; start positions agree in order).

Exit code: 0 when the dataset checks pass, whether or not individual episodes are rejected (see the summary);
1 when a dataset check fails; 2 for usage errors.
"""

from __future__ import annotations

import argparse
import itertools
import math
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "team"))
sys.path.insert(0, str(ROOT / "packages" / "simulator" / "src"))

from simulator.datagen.start_ranges import (  # noqa: E402
    CUTLERY_TASK,
    STANDARD_START_BOXES,
    knife_placed_box,
    parse_start_ranges,
)

# Facts of the cutlery task cfg (= eval file); tests/team/test_validate_dataset.py checks them against the source.
PLATE_XY = (7.0, 2.9)
SIDE_OFFSET_M = 0.12
HALF_SIZE_M = 0.05
EPISODE_LENGTH_S = 40
LIGHT_RANGES = {"intensity": (2500.0, 8000.0), "color_temperature": (3000.0, 6500.0)}
TASK_TEMPLATE = "place the {fork} on the left and the {knife} on the right of the plate."
OBJECT_REFERENCES = {"fork": {"name": "fork", "color": "pink object"}, "knife": {"name": "knife", "color": "orange object"}}
CODEBASE_VERSION = "v3.0"
FPS = 60
ACTION_DIM = 8
START_TOLERANCE_M = 0.01  # objects may settle during the 5 frames skipped after each reset
# one_at_a_time (team decision 2026-12-17, team/PROJECT.md): in a scripted episode, the utensil handled second may
# move at most OTHER_MOVE_MAX_M in xy while the first is handled (rejects double grasps and knocks). The scripted
# timeline is fixed: 2 x sum(_PHASE_DURATIONS_PER_OBJECT) = 1450 steps, minus the 5 unrecorded steps after reset.
SCRIPTED_EPISODE_FRAMES = 1445
FIRST_HALF_FRAMES = 720
OTHER_MOVE_MAX_M = 0.02
# knife_placed_start (Issue #26): 220 pre-phase steps + one baseline half (725) = 945 steps, minus the 5 unrecorded.
# The knife starts placed and must stay within OTHER_MOVE_MAX_M of its start for the whole episode.
KNIFE_PLACED_POLICY = "knife_placed_start"
KNIFE_PLACED_FRAMES = 940
BLANK_STD = 1e-3
REQUIRED_FEATURES = ("action", "observation.state", "object_position.fork", "object_position.knife",
                     "lighting.rect_light", "timestamp", "frame_index", "episode_index", "index", "task_index")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _arr(cell) -> np.ndarray:
    return np.asarray(cell, dtype=np.float64)


def in_square(xy, centre, half=HALF_SIZE_M) -> bool:
    return bool(abs(xy[0] - centre[0]) <= half and abs(xy[1] - centre[1]) <= half)


def _json_default(o):
    """NumPy scalars and arrays in QA records."""
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(f"{type(o).__name__} is not JSON serializable")


def official_success(final_xy: dict[str, tuple[float, float]], plate_xy=PLATE_XY) -> dict[str, bool]:
    fork_c = (plate_xy[0] - SIDE_OFFSET_M, plate_xy[1])
    knife_c = (plate_xy[0] + SIDE_OFFSET_M, plate_xy[1])
    fork_in, knife_in = in_square(final_xy["fork"], fork_c), in_square(final_xy["knife"], knife_c)
    return {"fork_in": fork_in, "knife_in": knife_in, "success": fork_in and knife_in}


def start_boxes(config: dict | None) -> dict[str, dict[str, tuple[float, float]]]:
    std = {n: {a: b[a] for a in ("x", "y")} for n, b in STANDARD_START_BOXES[CUTLERY_TASK].items()}
    if not config:
        return std
    import collection_config

    request = collection_config.start_ranges_request(config)
    boxes = parse_start_ranges(CUTLERY_TASK, request).boxes if request else std
    if config.get("policy") == KNIFE_PLACED_POLICY:  # the reset event moves the knife after the start ranges apply
        boxes = {**boxes, "knife": knife_placed_box(CUTLERY_TASK)}
    return boxes


def task_texts() -> set[str]:
    """Every task text the cutlery cfg can produce (each object by name or by color)."""
    names = list(OBJECT_REFERENCES)
    forms = [list(OBJECT_REFERENCES[n].values()) for n in names]
    return {TASK_TEMPLATE.format(**dict(zip(names, combo))) for combo in itertools.product(*forms)}



def one_at_a_time(pos: dict[str, np.ndarray]) -> dict:
    """pos: {"fork": (n, 3), "knife": (n, 3)} per-frame positions. Scripted episodes run a fixed timeline
    (SCRIPTED_EPISODE_FRAMES frames, first utensil in the first FIRST_HALF_FRAMES). The utensil handled first is the
    one displaced more by the end of the first half; the other must stay within OTHER_MOVE_MAX_M (xy) of its start
    for the whole first half. A double grasp or a knock breaks this. Other lengths (teleop) are not checked.
    How far the first utensil moves during the second half (after it was placed) is reported, not judged."""
    n = len(pos["fork"])
    if n == KNIFE_PLACED_FRAMES:
        moved = float(np.linalg.norm(pos["knife"][:, :2] - pos["knife"][0, :2], axis=1).max())
        return {"ok": moved <= OTHER_MOVE_MAX_M, "checked": True, "first": "fork", "timeline": KNIFE_PLACED_POLICY,
                "knife_moved_m": round(moved, 4)}
    if n != SCRIPTED_EPISODE_FRAMES:
        return {"ok": True, "checked": False, "reason": f"{n} frames, not the scripted timeline"}
    h = FIRST_HALF_FRAMES
    shift = {o: float(np.linalg.norm(pos[o][h - 1, :2] - pos[o][0, :2])) for o in pos}
    first = max(shift, key=shift.get)
    waiting = "knife" if first == "fork" else "fork"
    moved = float(np.linalg.norm(pos[waiting][:h, :2] - pos[waiting][0, :2], axis=1).max())
    after = float(np.linalg.norm(pos[first][h:, :2] - pos[first][h, :2], axis=1).max())
    return {"ok": moved <= OTHER_MOVE_MAX_M, "checked": True, "first": first,
            f"{waiting}_moved_in_first_half_m": round(moved, 4), f"{first}_moved_after_placed_m": round(after, 4)}

def moved_after_placed(record: dict) -> float:
    """How far (xy, m) the first utensil moved after it was placed; 0 when not checked on the scripted timeline."""
    c = record["checks"].get("one_at_a_time", {})
    return float(c.get(f"{c.get('first')}_moved_after_placed_m", 0.0)) if c.get("checked") else 0.0


def check_episode(ep: "pd.DataFrame", fps: int, boxes, video_frames=None, tasks: dict[int, str] | None = None,  # noqa: F821
                  plate_xy: tuple[float, float] | None = None) -> dict:
    """Checks for one episode's rows (sorted by frame_index). video_frames: {key: (first, last)} CHW float arrays."""
    checks: dict[str, dict] = {}
    n = len(ep)
    checks["length"] = {"ok": 1 <= n <= EPISODE_LENGTH_S * fps, "frames": n}
    ts = ep["timestamp"].to_numpy(dtype=np.float64)
    fi = ep["frame_index"].to_numpy()
    steps_ok = n < 2 or bool(np.allclose(np.diff(ts), 1.0 / fps, atol=1e-3))
    checks["timestamps"] = {"ok": steps_ok and bool((fi == np.arange(n)).all())}
    act = np.stack([_arr(a) for a in ep["action"]])
    grip = act[:, -1] if act.ndim == 2 and act.shape[1] == ACTION_DIM else np.array([np.nan])
    checks["action"] = {"ok": act.ndim == 2 and act.shape[1] == ACTION_DIM and bool(np.isfinite(act).all())
                        and bool((np.abs(grip) <= 1.0 + 1e-6).all()), "shape": list(act.shape)}
    state = np.stack([_arr(a) for a in ep["observation.state"]])
    checks["state"] = {"ok": bool(np.isfinite(state).all()), "shape": list(state.shape)}

    first = {o: _arr(ep[f"object_position.{o}"].iloc[0]) for o in ("fork", "knife")}
    last = {o: _arr(ep[f"object_position.{o}"].iloc[-1]) for o in ("fork", "knife")}
    outside = {}
    for o, box in boxes.items():
        for i, a in enumerate(("x", "y")):
            lo, hi = box[a]
            v = first[o][i]
            if not (lo - START_TOLERANCE_M <= v <= hi + START_TOLERANCE_M):
                outside[f"{o}.{a}"] = round(float(v), 4)
    checks["start_in_box"] = {"ok": not outside, "outside": outside}
    track = {o: np.stack([_arr(v) for v in ep[f"object_position.{o}"]]) for o in ("fork", "knife")}
    checks["one_at_a_time"] = one_at_a_time(track)
    # The evaluation measures the squares from the plate's current position (eval file, success term), and the
    # robot can push the plate. The dataset does not record the plate, so its final position comes from the attempt log.
    plate = tuple(plate_xy) if plate_xy is not None else PLATE_XY
    succ = official_success({o: tuple(last[o][:2]) for o in last}, plate)
    checks["final_in_squares"] = {"ok": succ["success"], **succ, "plate_xy": [round(float(v), 4) for v in plate],
                                  "plate_source": "attempt_log" if plate_xy is not None else "fixed_start",
                                  "plate_moved_m": round(math.dist(plate, PLATE_XY), 4)}

    light_cols = [c for c in ep.columns if c.startswith("lighting.")]
    light_bad = {}
    for c in light_cols:
        intensity, temp = _arr(ep[c].iloc[0])[:2]
        if not (LIGHT_RANGES["intensity"][0] <= intensity <= LIGHT_RANGES["intensity"][1]):
            light_bad[f"{c}.intensity"] = float(intensity)
        if not (LIGHT_RANGES["color_temperature"][0] <= temp <= LIGHT_RANGES["color_temperature"][1]):
            light_bad[f"{c}.color_temperature"] = float(temp)
    checks["lighting"] = {"ok": bool(light_cols) and not light_bad, "outside": light_bad}
    color_cols = [c for c in ep.columns if c.startswith("object_color.")]
    changed = [c for c in color_cols if not np.allclose(_arr(ep[c].iloc[0]), _arr(ep[c].iloc[-1]))]
    checks["colors_constant"] = {"ok": not changed, "changed": changed}

    task = None
    if tasks is not None:
        task_ids = set(int(t) for t in ep["task_index"].unique())
        task = tasks.get(next(iter(task_ids))) if len(task_ids) == 1 else None
        checks["task_text"] = {"ok": len(task_ids) == 1 and task in task_texts(), "task": task}
    if video_frames is not None:
        bad = {}
        for key, (f0, fl) in video_frames.items():
            for which, img in (("first", f0), ("last", fl)):
                img = np.asarray(img, dtype=np.float64)
                if img.ndim != 3 or img.shape[0] != 3 or not np.isfinite(img).all() or img.std() < BLANK_STD:
                    bad[f"{key}.{which}"] = {"shape": list(img.shape), "std": float(np.nanstd(img)) if img.size else None}
        checks["cameras"] = {"ok": bool(video_frames) and not bad, "bad": bad, "keys": sorted(video_frames)}
    record = {
        "frames": n, "seconds": round(n / fps, 2), "task": task,
        "start_pos": {o: [round(float(v), 4) for v in first[o]] for o in first},
        "final_pos": {o: [round(float(v), 4) for v in last[o]] for o in last},
        "checks": checks,
    }
    record["accepted"] = all(c["ok"] for c in checks.values())
    return record


def dataset_checks(info: dict) -> dict:
    feats = info.get("features", {})
    videos = sorted(k for k, v in feats.items() if v.get("dtype") == "video")
    missing = [k for k in REQUIRED_FEATURES if k not in feats]
    action_shape = feats.get("action", {}).get("shape")
    return {
        "codebase_version": {"ok": info.get("codebase_version") == CODEBASE_VERSION, "value": info.get("codebase_version")},
        "fps": {"ok": info.get("fps") == FPS, "value": info.get("fps")},
        "features": {"ok": not missing, "missing": missing},
        "action_shape": {"ok": list(action_shape or []) == [ACTION_DIM], "value": action_shape},
        "two_cameras": {"ok": len(videos) == 2, "value": videos},
    }


def reconcile(records: list[dict], attempt_logs: list[Path]) -> dict:
    lines = list(itertools.chain.from_iterable(
        [json.loads(x) for x in p.read_text().splitlines() if x.strip()] for p in attempt_logs))
    attempts = [d for d in lines if d.get("type") == "attempt"]
    accepted = [d for d in attempts if d.get("accepted")]
    out = {"attempt_logs": [str(p) for p in attempt_logs], "attempts": len(attempts), "accepted_attempts": len(accepted),
           "episodes": len(records), "counts_match": len(accepted) == len(records)}
    with_pos = [d for d in accepted if d.get("start_pos")]
    if with_pos and len(with_pos) == len(records):
        diffs = [max(abs(a - b) for o in ("fork", "knife") for a, b in zip(d["start_pos"][o][:2], r["start_pos"][o][:2]))
                 for d, r in zip(with_pos, records)]
        out["start_pos_max_diff_m"] = round(max(diffs), 4)
        out["start_pos_match"] = max(diffs) <= START_TOLERANCE_M
    sm = [d.get("sm_success") for d in attempts]
    task = [d.get("task_success") for d in attempts]
    out["sm_success"], out["task_success"] = sum(bool(x) for x in sm), sum(bool(x) for x in task)
    out["sm_only"] = sum(1 for a, b in zip(sm, task) if a and not b)
    return out


def final_plates(attempt_logs: list[Path], n_episodes: int) -> list[tuple[float, float]] | None:
    """Final plate xy of each accepted attempt, in episode order; None unless they pair up one to one."""
    lines = itertools.chain.from_iterable(
        [json.loads(x) for x in p.read_text().splitlines() if x.strip()] for p in attempt_logs)
    accepted = [d for d in lines if d.get("type") == "attempt" and d.get("accepted")]
    plates = [(d.get("final_pos") or {}).get("plate") for d in accepted]
    if len(plates) != n_episodes or any(p is None for p in plates):
        return None
    return [(float(p[0]), float(p[1])) for p in plates]


def decode_first_last(dataset_dir: Path, repo_id: str, ranges: list[tuple[int, int]],
                      video_backend: str | None = None) -> dict[int, dict]:
    from lerobot.datasets.lerobot_dataset import LeRobotDataset

    ds = LeRobotDataset(repo_id, root=dataset_dir, video_backend=video_backend)
    keys = [k for k, v in ds.meta.features.items() if v.get("dtype") == "video"]
    out = {}
    for e, (lo, hi) in enumerate(ranges):
        f0, fl = ds[lo], ds[hi - 1]
        out[e] = {k: (f0[k].numpy(), fl[k].numpy()) for k in keys}
    return out


def manifest_configs(manifest: dict, batch_dir: Path, overrides: dict[str, dict] | None = None) -> list[dict]:
    """Per output episode of a built dataset (build_dataset.py manifest), the collection config of its source batch,
    found by the config's ``destination``. Each source must have exactly one config in batch_dir, unless ``overrides``
    gives its config by repo id (teleop batches have no batch config; their QA used the standard sampling config)."""
    import collection_config

    overrides = overrides or {}
    by_dest: dict[str, list[dict]] = {}
    for f in sorted(batch_dir.glob("*.yaml")):
        cfg = collection_config.load(f)
        by_dest.setdefault(cfg.get("destination"), []).append(cfg)
    out = []
    for ep in manifest["episodes"]:
        if ep["source_repo_id"] in overrides:
            out.append(overrides[ep["source_repo_id"]])
            continue
        found = by_dest.get(ep["source_repo_id"], [])
        if len(found) != 1:
            raise ValueError(f"{len(found)} collection configs have destination {ep['source_repo_id']}")
        out.append(found[0])
    return out


def validate(dataset_dir: Path, config: dict | None = None, attempt_logs: list[Path] | None = None,
             decode: bool = True, repo_id: str | None = None,
             video_backend: str | None = None, manifest: dict | None = None,
             episode_configs: list[dict] | None = None) -> tuple[dict, list[dict]]:
    """manifest/episode_configs: a built dataset checked episode by episode against its source batch's config
    (start boxes, knife_placed_start), instead of one config for the whole dataset."""
    import pandas as pd

    info = json.loads((dataset_dir / "meta" / "info.json").read_text())
    ds_checks = dataset_checks(info)
    fps = int(info.get("fps") or FPS)
    df = pd.read_parquet(dataset_dir / "data").sort_values("index")
    tasks_df = pd.read_parquet(dataset_dir / "meta" / "tasks.parquet")
    tasks = {int(r.task_index): str(idx) for idx, r in tasks_df.iterrows()} if "task_index" in tasks_df else None
    boxes = start_boxes(config)
    groups = [g.sort_values("frame_index") for _, g in df.groupby("episode_index", sort=True)]
    ranges = [(int(g["index"].iloc[0]), int(g["index"].iloc[-1]) + 1) for g in groups]
    rid = repo_id or f"{dataset_dir.parent.name}/{dataset_dir.name}"
    frames = decode_first_last(dataset_dir, rid, ranges, video_backend) if decode else {}
    plates = final_plates(attempt_logs or [], len(groups))
    if episode_configs is not None and len(episode_configs) != len(groups):
        raise ValueError(f"manifest has {len(episode_configs)} episodes, dataset has {len(groups)}")
    records = []
    for e, g in enumerate(groups):
        ep_boxes = start_boxes(episode_configs[e]) if episode_configs is not None else boxes
        rec = check_episode(g, fps, ep_boxes, frames.get(e) if decode else None, tasks, plates[e] if plates else None)
        if manifest is not None:
            m = manifest["episodes"][e]
            rec = {"source_repo_id": m["source_repo_id"], "source_episode_index": m["source_episode_index"], **rec}
        records.append({"episode_index": int(g["episode_index"].iloc[0]), **rec})
    failures: dict[str, int] = {}
    for r in records:
        for name, c in r["checks"].items():
            if not c["ok"]:
                failures[name] = failures.get(name, 0) + 1
    summary = {
        "schema": 1, "created_utc": _now(), "dataset_dir": str(dataset_dir), "decoded_videos": decode,
        "start_boxes_m": {o: {a: list(b) for a, b in box.items()} for o, box in boxes.items()},
        "dataset_checks": ds_checks, "dataset_ok": all(c["ok"] for c in ds_checks.values()),
        "episodes": len(records), "frames": int(len(df)), "accepted": sum(r["accepted"] for r in records),
        "rejected_episodes": [r["episode_index"] for r in records if not r["accepted"]], "failures_by_check": failures,
        "official_success_recomputed": sum(r["checks"]["final_in_squares"]["ok"] for r in records),
        # Flag, not a rejection (decision 2026-12-18): the first utensil moved more than OTHER_MOVE_MAX_M after it
        # was placed, e.g. the knife levered up by the fork lift. Kept in training; listed so a cleaner set can drop them.
        "flagged_moved_after_placed": [r["episode_index"] for r in records if moved_after_placed(r) > OTHER_MOVE_MAX_M],
    }
    if manifest is not None:
        by_source: dict[str, dict] = {}
        for r in records:
            b = by_source.setdefault(r["source_repo_id"], {"episodes": 0, "accepted": 0, "rejected_source_episodes": [],
                                                           "flagged_source_episodes": []})
            b["episodes"] += 1
            b["accepted"] += bool(r["accepted"])
            if not r["accepted"]:
                b["rejected_source_episodes"].append(r["source_episode_index"])
            if moved_after_placed(r) > OTHER_MOVE_MAX_M:
                b["flagged_source_episodes"].append(r["source_episode_index"])
        summary["by_source"] = by_source
        summary["start_boxes_m"] = "per source batch config (manifest)"
    if attempt_logs:
        summary["reconciliation"] = reconcile(records, attempt_logs)
    return summary, records


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--dataset", type=Path, required=True, help="Local LeRobot v3 dataset directory.")
    parser.add_argument("--repo_id", help="Its repo id (default: the last two path parts).")
    parser.add_argument("--config", type=Path, help="The collection config it was recorded with (start boxes).")
    parser.add_argument("--manifest", type=Path, help="Build manifest of a built dataset (build_dataset.py): check "
                        "each episode against its source batch's collection config instead of --config.")
    parser.add_argument("--batch_dir", type=Path, default=ROOT / "configs" / "collection" / "batches",
                        help="Where --manifest looks up the source batches' configs (by destination).")
    parser.add_argument("--source_config", action="append", default=[], metavar="REPO=PATH",
                        help="With --manifest: the collection config for one source repo, in place of a batch config "
                        "(e.g. a teleop batch with configs/collection/baseline_standard.yaml). Repeatable.")
    parser.add_argument("--attempt_log", type=Path, nargs="*", default=[], help="Attempt logs of the runs, in order.")
    parser.add_argument("--out", type=Path, help="Output directory (default outputs/qa/<dataset name>).")
    parser.add_argument("--no-decode", action="store_true", help="Skip decoding the first and last video frames.")
    parser.add_argument("--video_backend", choices=("torchcodec", "pyav"), default=None,
                        help="LeRobot video decoder (default: LeRobot's choice). Use pyav in the simulator shell, whose "
                        "pinned torchcodec 0.10 does not load with torch 2.7.")
    args = parser.parse_args(argv)
    if not (args.dataset / "meta" / "info.json").exists():
        parser.error(f"{args.dataset} is not a LeRobot dataset (no meta/info.json)")
    if args.manifest and (args.config or args.attempt_log):
        parser.error("--manifest replaces --config and --attempt_log")
    if args.source_config and not args.manifest:
        parser.error("--source_config needs --manifest")
    manifest = episode_configs = None
    if args.manifest:
        manifest = json.loads(args.manifest.read_text())
        try:
            import collection_config

            overrides = {}
            for item in args.source_config:
                repo, sep, path = item.partition("=")
                if not sep or not repo or not path:
                    parser.error(f"--source_config {item!r}: expected REPO=PATH")
                overrides[repo] = collection_config.load(Path(path))
            episode_configs = manifest_configs(manifest, args.batch_dir, overrides)
        except ValueError as e:
            parser.error(str(e))
    config = None
    if args.config:
        import collection_config

        config = collection_config.load(args.config)
    out = args.out or ROOT / "outputs" / "qa" / args.dataset.name
    out.mkdir(parents=True, exist_ok=True)
    summary, records = validate(args.dataset, config, args.attempt_log, decode=not args.no_decode, repo_id=args.repo_id,
                                video_backend=args.video_backend, manifest=manifest, episode_configs=episode_configs)
    (out / "qa_episodes.jsonl").write_text("".join(json.dumps(r, default=_json_default) + "\n" for r in records))
    (out / "qa_summary.json").write_text(json.dumps(summary, indent=1, default=_json_default) + "\n")
    print(f"{args.dataset.name}: {summary['episodes']} episodes, {summary['frames']} frames; "
          f"QA accepted {summary['accepted']}; official success recomputed {summary['official_success_recomputed']}")
    if summary["flagged_moved_after_placed"]:
        print(f"flagged (kept): first utensil moved > {OTHER_MOVE_MAX_M} m after placing in episodes "
              f"{summary['flagged_moved_after_placed']}")
    print(f"dataset checks: {'ok' if summary['dataset_ok'] else 'FAILED'} "
          + json.dumps({k: v for k, v in summary['dataset_checks'].items() if not v['ok']}))
    if summary["failures_by_check"]:
        print(f"failures by check: {summary['failures_by_check']} (episodes {summary['rejected_episodes']})")
    for src, b in summary.get("by_source", {}).items():
        print(f"  {src}: accepted {b['accepted']}/{b['episodes']}"
              + (f"; rejected source episodes {b['rejected_source_episodes']}" if b["rejected_source_episodes"] else "")
              + (f"; flagged {b['flagged_source_episodes']}" if b["flagged_source_episodes"] else ""))
    if "reconciliation" in summary:
        print(f"reconciliation: {json.dumps(summary['reconciliation'])}")
    print(f"wrote {out}/qa_summary.json and qa_episodes.jsonl")
    return 0 if summary["dataset_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
