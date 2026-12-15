"""The phase probe changes nothing: every hook it overrides calls the original, and it draws no random numbers."""

from __future__ import annotations

import ast
from pathlib import Path

PROBE = (Path(__file__).resolve().parents[2] / "packages" / "simulator" / "src" / "simulator" / "datagen"
         / "state_machine" / "variants" / "phase_probe.py")


def _class() -> ast.ClassDef:
    return next(n for n in ast.parse(PROBE.read_text()).body if isinstance(n, ast.ClassDef))


def test_overridden_hooks_delegate_to_the_original():
    hooks = {"__init__", "reset", "get_action", "advance"}
    methods = {f.name: f for f in _class().body if isinstance(f, ast.FunctionDef)}
    assert hooks <= set(methods)
    for name in hooks:
        calls = [n for n in ast.walk(methods[name]) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                 and isinstance(n.func.value, ast.Call) and getattr(n.func.value.func, "id", "") == "super"]
        assert any(c.func.attr == name for c in calls), name
    # get_action returns the original's action unchanged
    ret = [n for n in ast.walk(methods["get_action"]) if isinstance(n, ast.Return)]
    assert len(ret) == 1 and ast.unparse(ret[0].value) == "super().get_action(env)"


def test_probe_never_draws_random_numbers_or_writes_to_the_sim():
    names = set()
    for node in ast.walk(_class()):
        if isinstance(node, ast.Attribute):
            names.add(node.attr)
        elif isinstance(node, ast.Name):
            names.add(node.id)
    banned = [n for n in names if any(b in n.lower() for b in ("rand", "uniform", "normal", "seed", "write", "set_"))]
    assert banned == []


def test_probe_is_never_registered():
    selection = (PROBE.parents[2] / "selection.py").read_text()
    assert "phase_probe" not in selection


def test_reach_fix_trial_changes_only_the_lift_and_is_never_registered():
    path = PROBE.parent / "reach_fix_probe.py"
    cls = next(n for n in ast.parse(path.read_text()).body if isinstance(n, ast.ClassDef))
    methods = [f.name for f in cls.body if isinstance(f, ast.FunctionDef)]
    assert methods == ["_phase_lift"]
    assert "super()._phase_lift(obj_pos_w, num_envs, device)" in ast.unparse(cls)
    assert "reach_fix" not in (PROBE.parents[2] / "selection.py").read_text()
