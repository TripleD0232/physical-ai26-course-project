"""Standard collection samples what the official evaluation samples (team decision 2026-12-15).

The course ships the cutlery task with narrower collection ranges than eval/cutlery_arrangement_eval.py
(knife and fork start boxes that do not overlap the evaluation's, narrower lighting, 99% name wording).
The team aligned the task configuration with the evaluation file. This static check compares the two
files' scene layout, reset randomization, wording and success term, so a later edit to either one is
caught. The simulator is not needed: both files are read as source.
"""

from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TASK = ROOT / "packages" / "simulator" / "src" / "simulator" / "tasks" / "cutlery_arrangement" / "cutlery_arrangement_env_cfg.py"
EVAL = ROOT / "eval" / "cutlery_arrangement_eval.py"


def _name(func: ast.expr) -> str:
    return func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")


def _kwargs(call: ast.Call) -> dict:
    return {k.arg: ast.literal_eval(k.value) for k in call.keywords if k.arg and _literal(k.value)}


def _literal(node: ast.expr) -> bool:
    try:
        ast.literal_eval(node)
        return True
    except ValueError:
        return False


def facts(path: Path) -> dict:
    tree = ast.parse(path.read_text())
    out: dict = {}
    for node in tree.body:  # module constants
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            target = node.targets[0] if isinstance(node, ast.Assign) else node.target
            if isinstance(target, ast.Name) and target.id.isupper() and target.id.endswith(("_POS", "_ROT")):
                out[target.id] = ast.literal_eval(node.value)
    for node in ast.walk(tree):
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            name = node.target.id
            if name in ("reference_weights", "object_references", "task_description_template",
                        "tracked_object_names", "fixed_object_names", "recorded_light_names"):
                out[name] = ast.literal_eval(node.value)
            if isinstance(node.value, ast.Call) and _name(node.value.func) == "RigidObjectCfg":
                init = next(k.value for k in node.value.keywords if k.arg == "init_state")
                out[f"init_state.{name}"] = _kwargs(init)
        if isinstance(node, ast.Call):
            fname = _name(node.func)
            if fname in ("randomize_objects_apart", "randomize_light_conditions"):
                key = fname + (f"({ast.literal_eval(node.args[0])})" if node.args else "")
                out[key] = _kwargs(node)
            if fname == "DoneTerm":
                out["success"] = ast.unparse(node)
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Attribute):
            attr = ast.unparse(node.targets[0])
            if attr.startswith("self.") and _literal(node.value):
                out[attr] = ast.literal_eval(node.value)
    return out


def test_both_files_are_parsed_completely():
    for path in (TASK, EVAL):
        f = facts(path)
        for key in ("PLATE_WORLD_POS", "init_state.knife", "init_state.fork", "init_state.plate", "reference_weights",
                    "randomize_objects_apart", "randomize_light_conditions(rect_light)", "success",
                    "self.episode_length_s", "self.scene.robot.init_state.pos"):
            assert key in f, f"{key} missing in {path.name}"


def test_collection_samples_what_evaluation_samples():
    task, ev = facts(TASK), facts(EVAL)
    assert task.keys() == ev.keys()
    differing = {k: (task[k], ev[k]) for k in task if task[k] != ev[k]}
    assert differing == {}, f"task config and eval file differ: {differing}"


def test_start_ranges_are_the_evaluation_ranges():
    f = facts(TASK)
    ranges = f["randomize_objects_apart"]["pose_ranges"]
    assert ranges["knife"]["x"] == ranges["fork"]["x"] == (-0.05, 0.05)
    assert f["init_state.knife"]["pos"] == (6.95, 3.15, 0.75)
    assert f["init_state.fork"]["pos"] == (7.05, 3.05, 0.75)
    light = f["randomize_light_conditions(rect_light)"]
    assert light["intensity_range"] == (2500.0, 8000.0) and light["color_temperature_range"] == (3000.0, 6500.0)
    assert f["reference_weights"] == {"name": 0.5, "color": 0.5}
