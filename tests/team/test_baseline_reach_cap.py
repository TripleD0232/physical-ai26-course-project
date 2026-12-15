"""Team change to the course cutlery state machine: the lift is capped in front of the robot (static checks)."""

from __future__ import annotations

import ast
from pathlib import Path

SM = (Path(__file__).resolve().parents[2] / "packages" / "simulator" / "src" / "simulator" / "datagen"
      / "state_machine" / "cutlery_arrangement.py")


def _tree():
    return ast.parse(SM.read_text())


def test_cap_value_is_the_tested_one():
    consts = {n.targets[0].id: ast.literal_eval(n.value) for n in _tree().body
              if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id.isupper()
              and isinstance(n.value, ast.Constant)}
    # robot base y 2.4 + 0.66 = the y <= 3.06 cap of the paired trials (12/12 vs 5/12)
    assert consts["_LIFT_MAX_FORWARD_M"] == 0.66
    assert consts["_LIFT_Z_OFFSET"] == 0.2  # lift height itself unchanged


def test_only_the_lift_target_uses_the_cap():
    cls = next(n for n in _tree().body if isinstance(n, ast.ClassDef))
    users = [f.name for f in cls.body if isinstance(f, ast.FunctionDef) and "_LIFT_MAX_FORWARD_M" in ast.unparse(f)]
    assert users == ["_phase_lift"]
    lift = next(f for f in cls.body if isinstance(f, ast.FunctionDef) and f.name == "_phase_lift")
    src = ast.unparse(lift)
    assert "torch.minimum(target[:, 1], self._robot_root_pos_w[:, 1] + _LIFT_MAX_FORWARD_M)" in src
    assert [a.arg for a in lift.args.args] == ["self", "obj_pos_w", "num_envs", "device"]  # signature unchanged


def test_robot_root_is_stored_before_the_phases_run():
    cls = next(n for n in _tree().body if isinstance(n, ast.ClassDef))
    get_action = ast.unparse(next(f for f in cls.body if isinstance(f, ast.FunctionDef) and f.name == "get_action"))
    assert get_action.index("self._robot_root_pos_w = robot_root_pos_w") < get_action.index("self._phase_lift(")
