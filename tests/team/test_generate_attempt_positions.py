"""generate.py logs start and final object positions per attempt (static check; the simulator is not needed)."""

from __future__ import annotations

import ast
from pathlib import Path

GENERATE = Path(__file__).resolve().parents[2] / "scripts" / "datagen" / "generate.py"


def _main_source() -> str:
    tree = ast.parse(GENERATE.read_text())
    return ast.unparse(next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main"))


def test_final_positions_are_read_before_the_reset_and_start_positions_before_the_first_step():
    src = _main_source()
    assert src.index("final_positions = _positions()") < src.index("_on_episode_done(env")
    start = src.index("if episode_steps == 0:\n")
    assert src.index("start_positions = _positions()", start) < src.index("sm.pre_step(env)", start)
    assert "start_pos={n: v[env_id] for n, v in (start_positions or {}).items()}" in src
    assert "final_pos={n: v[env_id] for n, v in (final_positions or {}).items()}" in src


def test_positions_are_skipped_without_an_attempt_log():
    src = _main_source()
    body = src[src.index("def _positions():"):]
    assert body.index("if attempt_log is None or not logged_objects:") < body.index("object_positions(")
