"""Team change to the course cutlery state machine: cutlery is placed at the evaluation square centres."""

from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SM = ROOT / "packages" / "simulator" / "src" / "simulator" / "datagen" / "state_machine" / "cutlery_arrangement.py"
EVAL = ROOT / "eval" / "cutlery_arrangement_eval.py"


def _module_consts(path):
    return {n.targets[0].id: ast.literal_eval(n.value) for n in ast.parse(path.read_text()).body
            if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and isinstance(n.value, ast.Constant)}


def _eval_side_offset():
    for node in ast.walk(ast.parse(EVAL.read_text())):
        if isinstance(node, ast.Dict):
            for k, v in zip(node.keys, node.values):
                if isinstance(k, ast.Constant) and k.value == "side_offset":
                    return ast.literal_eval(v)
    raise AssertionError("side_offset not found in the evaluation file")


def test_place_offset_matches_the_evaluation_square_centre():
    assert _module_consts(SM)["_PLACE_OFFSET"] == _eval_side_offset() == 0.12


def test_place_target_uses_the_current_plate_and_both_sides():
    src = SM.read_text()
    assert "place_target_w = plate_pos_w.clone()" in src
    assert "place_target_w[:, 0] += x_sign * _PLACE_OFFSET" in src
    assert "_PLACE_X_SIGNS = (+1.0, -1.0)" in src
