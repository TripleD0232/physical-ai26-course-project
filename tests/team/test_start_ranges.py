"""Targeted start ranges: parsing, rejection, application to a cfg, and the generator hooks."""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "packages" / "simulator" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from simulator.datagen.start_ranges import (  # noqa: E402
    CUTLERY_TASK,
    MIN_DISTANCE_M,
    STANDARD_START_BOXES,
    StartRangeError,
    apply_start_ranges,
    parse_start_ranges,
)
from test_collection_matches_eval import TASK, facts  # noqa: E402

GENERATE = ROOT / "scripts" / "datagen" / "generate.py"


# ---- the static boxes are the task cfg's (and so the evaluation file's) ----------


def test_standard_boxes_match_the_task_cfg():
    f = facts(TASK)
    apart = f["randomize_objects_apart"]
    assert apart["min_distance"] == MIN_DISTANCE_M[CUTLERY_TASK]
    for name, box in STANDARD_START_BOXES[CUTLERY_TASK].items():
        init = f[f"init_state.{name}"]["pos"]
        assert tuple(init[:2]) == box["init"], name
        for i, axis in enumerate(("x", "y")):
            lo, hi = apart["pose_ranges"][name][axis]
            assert box[axis] == pytest.approx((init[i] + lo, init[i] + hi)), (name, axis)
    assert set(apart["pose_ranges"]) == set(STANDARD_START_BOXES[CUTLERY_TASK])


# ---- parsing ---------------------------------------------------------------------


@pytest.mark.parametrize("text", [None, "", "   "])
def test_no_request_means_standard(text):
    assert parse_start_ranges(CUTLERY_TASK, text) is None


def test_narrowing_one_axis_keeps_the_rest_standard():
    r = parse_start_ranges(CUTLERY_TASK, '{"knife": {"x": [6.92, 6.96]}}')
    assert r.targeted == {"knife": ("x",)}
    assert r.boxes["knife"] == {"x": (6.92, 6.96), "y": (3.10, 3.20)}
    assert r.boxes["fork"] == {"x": (7.00, 7.10), "y": (3.00, 3.10)}
    off = r.offsets()
    assert off["knife"]["x"] == pytest.approx((-0.03, 0.01))
    assert off["knife"]["y"] == pytest.approx((-0.05, 0.05))
    assert off["fork"]["x"] == pytest.approx((-0.05, 0.05))
    assert json.loads(r.to_arg()) == {"knife": {"x": [6.92, 6.96]}}
    d = r.describe()
    assert d["targeted"] == {"knife": ["x"]} and d["bounds_m"]["knife"]["x"] == [6.92, 6.96]
    json.dumps(d)


def test_dict_request_and_whole_box_are_accepted():
    r = parse_start_ranges(CUTLERY_TASK, {"fork": {"x": [7.0, 7.1], "y": [3.0, 3.1]}})
    assert r.offsets()["fork"]["x"] == pytest.approx((-0.05, 0.05))


@pytest.mark.parametrize(
    "text, fragment",
    [
        ("{not json", "not valid JSON"),
        ("[]", "non-empty JSON object"),
        ("{}", "non-empty JSON object"),
        ('{"spoon": {"x": [7.0, 7.05]}}', "unknown object"),
        ('{"knife": {}}', "needs at least one"),
        ('{"knife": [6.9, 7.0]}', "needs at least one"),
        ('{"knife": {"z": [0.7, 0.8]}}', "unknown axis"),
        ('{"knife": {"yaw": [0, 1]}}', "unknown axis"),
        ('{"knife": {"x": [6.95]}}', "[low, high]"),
        ('{"knife": {"x": [6.96, 6.92]}}', "low < high"),
        ('{"knife": {"x": [6.95, 6.95]}}', "low < high"),
        ('{"knife": {"x": [true, 7.0]}}', "finite numbers"),
        ('{"knife": {"x": ["6.9", 7.0]}}', "finite numbers"),
        ('{"knife": {"x": [NaN, 7.0]}}', "finite numbers"),
        ('{"knife": {"x": [6.85, 6.95]}}', "leaves the standard"),
        ('{"fork": {"y": [3.05, 3.15]}}', "leaves the standard"),
        ('{"knife": {"x": [0.0, 0.02]}}', "leaves the standard"),  # offsets instead of env-frame metres
    ],
)
def test_bad_requests_are_rejected(text, fragment):
    with pytest.raises(StartRangeError) as err:
        parse_start_ranges(CUTLERY_TASK, text)
    assert fragment in str(err.value)


def test_unsupported_task_is_rejected():
    with pytest.raises(StartRangeError, match="not set up for task"):
        parse_start_ranges("HCIS-CupStacking-SingleArm-v0", '{"cup": {"x": [0, 1]}}')


def test_boxes_that_cannot_keep_objects_apart_are_rejected():
    # knife pinned to its box's right edge strip, fork pinned to its left: at most ~2 cm apart.
    text = json.dumps({"knife": {"x": [6.99, 7.0], "y": [3.10, 3.105]}, "fork": {"x": [7.0, 7.01], "y": [3.095, 3.10]}})
    with pytest.raises(StartRangeError, match="separation"):
        parse_start_ranges(CUTLERY_TASK, text)


# ---- application to a cfg ---------------------------------------------------------


def _fake_cfg(knife_init=(6.95, 3.15, 0.75)):
    pose_ranges = {
        "knife": {"x": (-0.05, 0.05), "y": (-0.05, 0.05), "z": (0.0, 0.0)},
        "fork": {"x": (-0.05, 0.05), "y": (-0.05, 0.05), "z": (0.0, 0.0)},
    }
    events = SimpleNamespace(
        domain_randomize_0=SimpleNamespace(params={"pose_ranges": pose_ranges, "min_distance": 0.08, "max_retries": 5}),
        domain_randomize_1=SimpleNamespace(params={"intensity_range": (2500.0, 8000.0)}),
        reset_scene=None,
    )
    scene = SimpleNamespace(
        knife=SimpleNamespace(init_state=SimpleNamespace(pos=knife_init)),
        fork=SimpleNamespace(init_state=SimpleNamespace(pos=(7.05, 3.05, 0.75))),
    )
    return SimpleNamespace(events=events, scene=scene), pose_ranges


def test_apply_changes_only_the_targeted_axes():
    cfg, pose_ranges = _fake_cfg()
    changes = apply_start_ranges(cfg, parse_start_ranges(CUTLERY_TASK, '{"knife": {"x": [6.92, 6.96]}}'))
    assert pose_ranges["knife"]["x"] == pytest.approx((-0.03, 0.01))
    assert pose_ranges["knife"]["y"] == (-0.05, 0.05) and pose_ranges["knife"]["z"] == (0.0, 0.0)
    assert pose_ranges["fork"] == {"x": (-0.05, 0.05), "y": (-0.05, 0.05), "z": (0.0, 0.0)}
    assert list(changes) == ["knife"] and list(changes["knife"]) == ["x"]
    assert cfg.events.domain_randomize_0.params["min_distance"] == 0.08


def test_apply_refuses_a_cfg_that_drifted_from_the_static_boxes():
    cfg, _ = _fake_cfg(knife_init=(6.80, 3.05, 0.75))  # the course's original knife start
    with pytest.raises(RuntimeError, match="init_state"):
        apply_start_ranges(cfg, parse_start_ranges(CUTLERY_TASK, '{"knife": {"x": [6.92, 6.96]}}'))
    cfg, pose_ranges = _fake_cfg()
    pose_ranges["fork"]["x"] = (0.02, 0.05)
    with pytest.raises(RuntimeError, match="pose range"):
        apply_start_ranges(cfg, parse_start_ranges(CUTLERY_TASK, '{"knife": {"x": [6.92, 6.96]}}'))


def test_apply_needs_exactly_one_pose_range_event():
    cfg, _ = _fake_cfg()
    cfg.events.domain_randomize_0 = None
    with pytest.raises(RuntimeError, match="found 0"):
        apply_start_ranges(cfg, parse_start_ranges(CUTLERY_TASK, '{"knife": {"x": [6.92, 6.96]}}'))


# ---- generator hooks (static: the simulator is not needed) -------------------------


def test_generate_validates_start_ranges_before_the_app_and_applies_them_before_gym_make():
    src = GENERATE.read_text()
    tree = ast.parse(src)
    top = [n for n in tree.body if not isinstance(n, (ast.FunctionDef, ast.ClassDef))]
    top_src = "\n".join(ast.unparse(n) for n in top)
    assert top_src.index("parse_start_ranges(args_cli.task, args_cli.start_ranges)") < top_src.index("AppLauncher(app_launcher_args)")
    main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
    main_src = ast.unparse(main)
    assert main_src.index("apply_start_ranges(env_cfg, start_ranges)") < main_src.index("gym.make(task_name, cfg=env_cfg)")
    assert "'start_ranges': start_ranges.describe() if start_ranges is not None else 'standard'" in main_src
