"""knife_placed_start (feedback round 1, Issue #26): registration, start box, timeline length and QA."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SIM_SRC = ROOT / "packages" / "simulator" / "src"
for p in (SIM_SRC, ROOT / "scripts" / "team"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import validate_dataset as vd  # noqa: E402
from simulator.datagen import selection as sel  # noqa: E402
from simulator.datagen import start_ranges as sr  # noqa: E402

MODULE = SIM_SRC / "simulator" / "datagen" / "state_machine" / "variants" / "knife_placed_start.py"
BASE = SIM_SRC / "simulator" / "datagen" / "state_machine" / "cutlery_arrangement.py"
UNRECORDED_STEPS_AFTER_RESET = 5  # SCRIPTED_EPISODE_FRAMES = 2 x 725 - 5


def _constant(path: Path, name: str):
    for node in ast.parse(path.read_text()).body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if any(isinstance(t, ast.Name) and t.id == name for t in targets):
                return ast.literal_eval(node.value)
    raise KeyError(name)


def test_registered_as_a_method_without_parameters():
    entry = sel.SCRIPTED_POLICIES["knife_placed_start"]
    assert entry.factory == "simulator.datagen.state_machine.variants.knife_placed_start:KnifePlacedStartStateMachine"
    assert entry.tasks == (sel.CUTLERY_TASK,) and entry.counts_as_method and not entry.params


def test_qa_frame_count_matches_the_timeline():
    half = sum(_constant(BASE, "_PHASE_DURATIONS_PER_OBJECT"))
    pre = sum(_constant(MODULE, "PRE_PHASE_DURATIONS"))
    assert vd.KNIFE_PLACED_FRAMES == pre + half - UNRECORDED_STEPS_AFTER_RESET
    assert vd.SCRIPTED_EPISODE_FRAMES == 2 * half - UNRECORDED_STEPS_AFTER_RESET
    assert vd.KNIFE_PLACED_POLICY == _constant(MODULE, "POLICY_NAME") == "knife_placed_start"


def test_placed_box_lies_in_the_knife_square_and_away_from_the_fork_box():
    box = sr.knife_placed_box()
    cx, cy = vd.PLATE_XY[0] + vd.SIDE_OFFSET_M, vd.PLATE_XY[1]
    for x in box["x"]:
        for y in box["y"]:
            assert vd.in_square((x, y), (cx, cy))
    assert sr.PLATE_XY[sr.CUTLERY_TASK] == vd.PLATE_XY
    fork = sr.STANDARD_START_BOXES[sr.CUTLERY_TASK]["fork"]
    gap_y = fork["y"][0] - box["y"][1]
    assert gap_y >= sr.MIN_DISTANCE_M[sr.CUTLERY_TASK] - 0.01  # resting knife never inside the fork's start box


def test_qa_uses_the_placed_box_for_the_knife():
    cfg = {"policy": "knife_placed_start", "sampling": {"distribution": "standard", "targets": []}}
    boxes = vd.start_boxes(cfg)
    assert boxes["knife"] == sr.knife_placed_box()
    assert boxes["fork"] == {a: sr.STANDARD_START_BOXES[sr.CUTLERY_TASK]["fork"][a] for a in ("x", "y")}


def _track(knife_shift: float) -> dict[str, np.ndarray]:
    n = vd.KNIFE_PLACED_FRAMES
    knife = np.tile([7.105, 2.918, 0.71], (n, 1))
    knife[n // 2 :, 0] += knife_shift
    fork = np.tile([7.05, 3.05, 0.71], (n, 1))
    fork[n // 2 :, :2] = [6.90, 2.90]
    return {"fork": fork, "knife": knife}


def test_one_at_a_time_checks_the_placed_knife():
    ok = vd.one_at_a_time(_track(0.005))
    assert ok["ok"] and ok["checked"] and ok["timeline"] == "knife_placed_start"
    bad = vd.one_at_a_time(_track(0.03))
    assert not bad["ok"] and bad["knife_moved_m"] == 0.03
