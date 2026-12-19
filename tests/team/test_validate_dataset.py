"""validate_dataset.py: constants tied to the task cfg, per-episode checks, dataset checks, reconciliation."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "team"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import validate_dataset as vd  # noqa: E402
from test_collection_matches_eval import TASK, facts  # noqa: E402


def test_constants_are_the_task_cfg_values():
    f = facts(TASK)
    assert tuple(f["PLATE_WORLD_POS"][:2]) == vd.PLATE_XY
    nums = dict(re.findall(r"'(side_offset|half_size)': ([0-9.]+)", f["success"]))
    assert float(nums["side_offset"]) == vd.SIDE_OFFSET_M and float(nums["half_size"]) == vd.HALF_SIZE_M
    assert f["self.episode_length_s"] == vd.EPISODE_LENGTH_S
    assert f["object_references"] == vd.OBJECT_REFERENCES
    assert f["task_description_template"] == vd.TASK_TEMPLATE
    light = f["randomize_light_conditions(rect_light)"]
    assert light["intensity_range"] == vd.LIGHT_RANGES["intensity"]
    assert light["color_temperature_range"] == vd.LIGHT_RANGES["color_temperature"]


def test_task_texts_cover_the_four_phrasings():
    texts = vd.task_texts()
    assert len(texts) == 4
    assert "place the pink object on the left and the knife on the right of the plate." in texts


@pytest.mark.parametrize(
    "fork, knife, ok",
    [((6.88, 2.9), (7.12, 2.9), True), ((6.831, 2.949), (7.169, 2.851), True), ((6.82, 2.9), (7.12, 2.9), False),
     ((7.12, 2.9), (6.88, 2.9), False), ((6.88, 2.96), (7.12, 2.9), False)],
)
def test_official_success(fork, knife, ok):
    assert vd.official_success({"fork": fork, "knife": knife})["success"] is ok


# ---- per episode ---------------------------------------------------------------------


def _episode(n=30, ep=0, start_index=0, **over):
    fork0, knife0 = over.pop("fork0", (7.05, 3.05, 0.75)), over.pop("knife0", (6.95, 3.15, 0.75))
    fork1, knife1 = over.pop("fork1", (6.88, 2.90, 0.75)), over.pop("knife1", (7.12, 2.90, 0.75))
    rows = []

    def carried(p0, p1, i, lo, hi):  # moves (lifted 10 cm) only during frames [lo, hi), as the robot carries it
        t = min(max((i - lo) / max(hi - lo - 1, 1), 0.0), 1.0)
        p = np.add(np.multiply(1 - t, p0), np.multiply(t, p1))
        return list(np.add(p, [0.0, 0.0, 0.10 if lo < i < hi - 1 else 0.0]))

    for i in range(n):
        rows.append({
            "index": start_index + i, "episode_index": ep, "frame_index": i, "timestamp": i / 60, "task_index": 0,
            "action": [0.1] * 7 + [1.0], "observation.state": [0.0] * 9,
            "object_position.fork": carried(fork0, fork1, i, n // 10, n // 2),
            "object_position.knife": carried(knife0, knife1, i, n // 2 + 1, n - 1),
            "lighting.rect_light": [5000.0, 4500.0], "object_color.fork": [1.0, 0.4, 0.7],
        })
    df = pd.DataFrame(rows)
    for key, value in over.items():
        row, col, val = value
        df.at[row, col] = val
    return df


TASKS = {0: "place the fork on the left and the knife on the right of the plate."}
STD = vd.start_boxes(None)


def _frames(ok=True):
    img = np.random.default_rng(0).random((3, 8, 8)) if ok else np.zeros((3, 8, 8))
    return {"observation.images.front": (img, img), "observation.images.wrist": (img, img)}


def test_good_episode_is_accepted():
    r = vd.check_episode(_episode(), 60, STD, _frames(), TASKS)
    assert r["accepted"], {k: v for k, v in r["checks"].items() if not v["ok"]}
    assert r["start_pos"]["knife"][:2] == [6.95, 3.15] and r["final_pos"]["fork"][:2] == [6.88, 2.9]
    json.dumps(r)  # plain JSON types only (no NumPy scalars)


@pytest.mark.parametrize(
    "episode_kwargs, frames_ok, tasks, failing",
    [
        ({"bad": (3, "action", [np.nan] * 8)}, True, TASKS, "action"),
        ({"bad": (3, "action", [0.0] * 7 + [2.0])}, True, TASKS, "action"),
        ({"knife0": (6.80, 3.15, 0.75)}, True, TASKS, "start_in_box"),
        ({"fork1": (7.12, 2.90, 0.75)}, True, TASKS, "final_in_squares"),
        ({"bad": (0, "lighting.rect_light", [9000.0, 4500.0])}, True, TASKS, "lighting"),
        ({"bad": (29, "object_color.fork", [0.0, 0.0, 0.0])}, True, TASKS, "colors_constant"),
        ({"bad": (5, "timestamp", 0.5)}, True, TASKS, "timestamps"),
        ({}, False, TASKS, "cameras"),
        ({}, True, {0: "place the spoon on the left."}, "task_text"),
    ],
)
def test_each_check_rejects_its_failure(episode_kwargs, frames_ok, tasks, failing):
    kwargs = dict(episode_kwargs)
    bad = kwargs.pop("bad", None)
    df = _episode(**kwargs)
    if bad:
        row, col, val = bad
        df.at[row, col] = val
    r = vd.check_episode(df, 60, STD, _frames(frames_ok), tasks)
    assert not r["accepted"]
    assert [k for k, v in r["checks"].items() if not v["ok"]] == [failing]


def test_targeted_config_narrows_the_start_box():
    cfg = {"sampling": {"distribution": "targeted", "targets": [
        {"object": "knife", "x_bounds_m": [6.90, 6.93], "y_bounds_m": [3.17, 3.20], "evidence": "#4"}]}}
    boxes = vd.start_boxes(cfg)
    assert boxes["knife"] == {"x": (6.90, 6.93), "y": (3.17, 3.20)}
    r = vd.check_episode(_episode(), 60, boxes, None, TASKS)  # knife starts at (6.95, 3.15): outside, beyond tolerance
    assert r["checks"]["start_in_box"]["outside"] == {"knife.x": 6.95, "knife.y": 3.15}


def test_too_long_episode_fails_length():
    r = vd.check_episode(_episode(n=40 * 60 + 1), 60, STD, None, TASKS)
    assert not r["checks"]["length"]["ok"]


# ---- dataset level -------------------------------------------------------------------------

INFO = {"codebase_version": "v3.0", "fps": 60, "features": {
    **{k: {"dtype": "float32", "shape": [1]} for k in vd.REQUIRED_FEATURES},
    "action": {"dtype": "float32", "shape": [8]},
    "observation.images.front": {"dtype": "video", "shape": [3, 8, 8]},
    "observation.images.wrist": {"dtype": "video", "shape": [3, 8, 8]},
}}


def test_dataset_checks():
    assert all(c["ok"] for c in vd.dataset_checks(INFO).values())
    bad = vd.dataset_checks({**INFO, "codebase_version": "v2.1", "fps": 30})
    assert not bad["codebase_version"]["ok"] and not bad["fps"]["ok"]
    no_cam = dict(INFO, features={k: v for k, v in INFO["features"].items() if "wrist" not in k})
    assert not vd.dataset_checks(no_cam)["two_cameras"]["ok"]


def _write_dataset(root: Path, episodes: list[pd.DataFrame]) -> Path:
    (root / "data" / "chunk-000").mkdir(parents=True)
    (root / "meta").mkdir()
    pd.concat(episodes).to_parquet(root / "data" / "chunk-000" / "file-000.parquet")
    (root / "meta" / "info.json").write_text(json.dumps(INFO))
    pd.DataFrame({"task_index": [0]}, index=pd.Index([TASKS[0]], name="task")).to_parquet(root / "meta" / "tasks.parquet")
    return root


def test_validate_reads_a_dataset_and_reconciles_with_the_attempt_log(tmp_path):
    root = _write_dataset(tmp_path / "pai" / "batch", [_episode(ep=0), _episode(ep=1, start_index=30, fork1=(7.0, 2.9, 0.75))])
    log = tmp_path / "attempts.jsonl"
    lines = [{"type": "header"},
             {"type": "attempt", "accepted": True, "sm_success": True, "task_success": True,
              "start_pos": {"fork": [7.05, 3.05, 0.75], "knife": [6.95, 3.15, 0.75]}},
             {"type": "attempt", "accepted": False, "sm_success": False, "task_success": False},
             {"type": "attempt", "accepted": True, "sm_success": True, "task_success": False,
              "start_pos": {"fork": [7.051, 3.05, 0.75], "knife": [6.95, 3.15, 0.75]}},
             {"type": "summary", "stop_reason": "completed"}]
    log.write_text("".join(json.dumps(x) + "\n" for x in lines))
    summary, records = vd.validate(root, None, [log], decode=False)
    assert summary["dataset_ok"] and summary["episodes"] == 2 and summary["frames"] == 60
    assert summary["accepted"] == 1 and summary["rejected_episodes"] == [1]
    assert summary["failures_by_check"] == {"final_in_squares": 1}
    rec = summary["reconciliation"]
    assert rec["counts_match"] and rec["attempts"] == 3 and rec["accepted_attempts"] == 2
    assert rec["start_pos_match"] and rec["sm_only"] == 1
    assert records[0]["task"] == TASKS[0]
    json.dumps(summary), json.dumps(records)


def test_success_is_measured_from_where_the_plate_ended():
    # Real case (baseline batch 1, part 2, episode 18): the robot pushed the plate; the evaluation counts a success
    # because its squares follow the plate, while the fixed-start squares would reject the fork.
    final = {"fork": (6.9349, 2.8496), "knife": (7.1548, 2.8647)}
    assert vd.official_success(final, (7.0237, 2.8493))["success"] is True
    assert vd.official_success(final)["success"] is False


def test_final_plates_pair_up_only_one_to_one(tmp_path):
    log = tmp_path / "a.jsonl"
    lines = [{"type": "header"},
             {"type": "attempt", "accepted": True, "final_pos": {"plate": [7.02, 2.85, 0.72]}},
             {"type": "attempt", "accepted": False, "final_pos": {"plate": [6.0, 2.0, 0.72]}},
             {"type": "attempt", "accepted": True, "final_pos": {"plate": [7.0, 2.9, 0.72]}}]
    log.write_text("".join(json.dumps(x) + "\n" for x in lines))
    assert vd.final_plates([log], 2) == [(7.02, 2.85), (7.0, 2.9)]
    assert vd.final_plates([log], 3) is None  # counts differ: fall back to the fixed start
    assert vd.final_plates([], 2) is None


def test_validate_uses_the_logged_plate(tmp_path):
    # Episode 1's fork sits at (7.0, 2.9): outside with the plate at its start, inside if the plate ended at (7.12, 2.9).
    root = _write_dataset(tmp_path / "pai" / "batch", [_episode(ep=0), _episode(ep=1, start_index=30, fork1=(7.0, 2.9, 0.75))])
    log = tmp_path / "attempts.jsonl"
    lines = [{"type": "attempt", "accepted": True, "final_pos": {"plate": [7.0, 2.9, 0.72]}},
             {"type": "attempt", "accepted": True, "final_pos": {"plate": [7.12, 2.9, 0.72]}}]
    log.write_text("".join(json.dumps(x) + "\n" for x in lines))
    summary, records = vd.validate(root, None, [log], decode=False)
    fis = records[1]["checks"]["final_in_squares"]
    assert fis["plate_source"] == "attempt_log" and fis["plate_moved_m"] == 0.12
    assert fis["fork_in"] is True
    json.dumps(records)




def _timeline(double=False, knock=0.0, slide=0.0, n=1445):
    """Scripted timeline: knife handled in frames 0-719, fork in 720-1444 (the original order)."""
    fork = np.tile([7.05, 3.05, 0.75], (n, 1))
    knife = np.tile([6.95, 3.15, 0.75], (n, 1))
    knife[300:700, 0] += np.linspace(0, 0.17, 400)
    knife[700:, 0] = knife[699, 0]
    fork[1000:1400, 0] -= np.linspace(0, 0.17, 400)
    fork[1400:, 0] = fork[1399, 0]
    if double:
        fork[300:700, 0] += np.linspace(0, 0.17, 400)
        fork[700:, 0] = fork[699, 0]
    if knock:
        fork[400:, 1] += knock
    if slide:
        knife[1100:, 1] += slide
    return {"fork": fork, "knife": knife}


def test_scripted_timeline_constants_match_the_state_machine():
    import ast
    sm = (ROOT / "packages/simulator/src/simulator/datagen/state_machine/cutlery_arrangement.py").read_text()
    durs = next(ast.literal_eval(n.value) for n in ast.parse(sm).body if isinstance(n, ast.Assign)
                and getattr(n.targets[0], "id", "") == "_PHASE_DURATIONS_PER_OBJECT")
    cfg = (ROOT / "packages/simulator/src/simulator/tasks/template/single_arm_franka_cfg.py").read_text()
    assert "self.num_rerenders_on_reset = 5" in cfg
    assert vd.FIRST_HALF_FRAMES == sum(durs) - 5 and vd.SCRIPTED_EPISODE_FRAMES == 2 * sum(durs) - 5


def test_one_at_a_time_accepts_the_normal_timeline():
    out = vd.one_at_a_time(_timeline())
    assert out["ok"] and out["checked"] and out["first"] == "knife" and out["fork_moved_in_first_half_m"] == 0.0


def test_one_at_a_time_rejects_a_double_grasp():
    out = vd.one_at_a_time(_timeline(double=True))
    assert not out["ok"]


@pytest.mark.parametrize("knock,ok", [(0.019, True), (0.03, False)])
def test_one_at_a_time_knock_threshold_is_two_cm(knock, ok):
    assert vd.one_at_a_time(_timeline(knock=knock))["ok"] is ok


def test_one_at_a_time_reports_but_does_not_judge_a_placed_utensil_moving():
    out = vd.one_at_a_time(_timeline(slide=0.05))
    assert out["ok"] and out["knife_moved_after_placed_m"] == 0.05


def test_one_at_a_time_skips_teleop_lengths():
    out = vd.one_at_a_time({o: p[:900] for o, p in _timeline(double=True).items()})
    assert out["ok"] and not out["checked"]


def test_moved_after_placed_is_flagged_not_rejected():
    n, h = vd.SCRIPTED_EPISODE_FRAMES, vd.FIRST_HALF_FRAMES
    knife = np.tile([6.95, 3.15, 0.71], (n, 1))
    knife[h - 100 :, :2] = [7.105, 2.918]
    knife[h + 300 :, 1] += 0.05  # levered by the fork lift, still inside its square
    fork = np.tile([7.05, 3.05, 0.71], (n, 1))
    fork[-100:, :2] = [6.90, 2.90]
    check = vd.one_at_a_time({"fork": fork, "knife": knife})
    assert check["ok"] and check["first"] == "knife"
    record = {"checks": {"one_at_a_time": check}}
    assert abs(vd.moved_after_placed(record) - 0.05) < 1e-3
    assert vd.moved_after_placed({"checks": {"one_at_a_time": {"ok": True, "checked": False}}}) == 0.0


def test_manifest_checks_each_episode_against_its_source_batch(tmp_path):
    # Episode 0 comes from a standard batch, episode 1 from a knife_placed_start batch whose knife starts beside the
    # plate: with one config for the whole set, episode 1 would fail start_in_box; per source it passes.
    batches = tmp_path / "batches"
    batches.mkdir()
    real = vd.ROOT / "configs" / "collection" / "batches"
    for name in ("baseline_std_20261216_p1", "knife_placed_20261218"):
        (batches / f"{name}.yaml").write_text((real / f"{name}.yaml").read_text())
    placed_knife = (7.105, 2.918, 0.75)
    root = _write_dataset(tmp_path / "pai" / "built", [
        _episode(ep=0), _episode(ep=1, start_index=30, knife0=placed_knife, knife1=placed_knife)])
    manifest = {"episodes": [
        {"episode_index": 0, "source_repo_id": "pai26NTUteam1/cutlery_baseline_std_20261216_p1", "source_episode_index": 7},
        {"episode_index": 1, "source_repo_id": "pai26NTUteam1/cutlery_knife_placed_20261218", "source_episode_index": 3}]}
    single, _ = vd.validate(root, None, decode=False)
    assert single["rejected_episodes"] == [1] and single["failures_by_check"] == {"start_in_box": 1}
    cfgs = vd.manifest_configs(manifest, batches)
    summary, records = vd.validate(root, decode=False, manifest=manifest, episode_configs=cfgs)
    assert summary["accepted"] == 2 and summary["rejected_episodes"] == []
    assert records[1]["source_episode_index"] == 3
    assert summary["by_source"]["pai26NTUteam1/cutlery_knife_placed_20261218"]["accepted"] == 1
    json.dumps(summary)


def test_manifest_needs_one_config_per_source(tmp_path):
    with pytest.raises(ValueError, match="0 collection configs"):
        vd.manifest_configs({"episodes": [{"source_repo_id": "pai26NTUteam1/unknown"}]}, tmp_path)


def test_manifest_source_config_override(tmp_path):
    # A teleop source has no batch config; an override gives its config by repo id and wins over the batch lookup.
    std = {"name": "standard"}
    manifest = {"episodes": [{"source_repo_id": "pai26NTUteam1/cutlery_teleop_collector01_20261216"}]}
    assert vd.manifest_configs(manifest, tmp_path, {"pai26NTUteam1/cutlery_teleop_collector01_20261216": std}) == [std]
    with pytest.raises(ValueError, match="0 collection configs"):
        vd.manifest_configs(manifest, tmp_path, {"pai26NTUteam1/other": std})


def test_cli_source_config_needs_manifest(tmp_path):
    root = _write_dataset(tmp_path / "pai" / "built", [_episode(ep=0)])
    with pytest.raises(SystemExit):
        vd.main(["--dataset", str(root), "--source_config", "a/b=c.yaml", "--no-decode", "--out", str(tmp_path / "o")])
