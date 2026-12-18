"""Registered scripted variants (data owner's allowlist in selection.py)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

SIM_SRC = Path(__file__).resolve().parents[2] / "packages" / "simulator" / "src"
if str(SIM_SRC) not in sys.path:
    sys.path.insert(0, str(SIM_SRC))

from simulator.datagen import selection as sel  # noqa: E402


def test_sequence_variation_is_registered_without_the_original_order():
    entry = sel.SCRIPTED_POLICIES["sequence_variation"]
    assert entry.factory == "simulator.datagen.state_machine.variants.sequence_variation:SequenceVariationStateMachine"
    assert entry.tasks == (sel.CUTLERY_TASK,) and entry.counts_as_method
    assert entry.params["order"].choices == ("reverse_original",)  # "original" would save baseline data
    assert entry.params["order"].default == "reverse_original"


def test_sequence_variation_rejects_the_original_order():
    with pytest.raises(sel.SelectionError):
        sel.validate_selection(sel.CUTLERY_TASK, "sequence_variation", {"order": "original"})


def test_trajectory_variation_is_registered_with_the_piloted_range():
    entry = sel.SCRIPTED_POLICIES["trajectory_variation"]
    assert entry.factory == (
        "simulator.datagen.state_machine.variants.trajectory_variation:TrajectoryVariationStateMachine"
    )
    assert entry.tasks == (sel.CUTLERY_TASK,) and entry.counts_as_method
    for name in ("lift_offset_low_m", "lift_offset_high_m"):
        spec = entry.params[name]
        assert (spec.low, spec.high, spec.default) == (-0.05, 0.03, 0.0)


def test_trajectory_variation_matches_the_module_parameters():
    import ast

    path = SIM_SRC / "simulator/datagen/state_machine/variants/trajectory_variation.py"
    tree = ast.parse(path.read_text())
    limits = next(
        ast.literal_eval(n.value) for n in tree.body
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "LIFT_OFFSET_LIMITS_M"
    )
    entry = sel.SCRIPTED_POLICIES["trajectory_variation"]
    assert (entry.params["lift_offset_low_m"].low, entry.params["lift_offset_high_m"].high) == limits


@pytest.mark.parametrize("params", [{"lift_offset_low_m": -0.06}, {"lift_offset_high_m": 0.05}])
def test_trajectory_variation_rejects_offsets_outside_the_piloted_range(params):
    with pytest.raises(sel.SelectionError):
        sel.validate_selection(sel.CUTLERY_TASK, "trajectory_variation", params)


def test_trajectory_variation_accepts_the_full_range():
    s = sel.validate_selection(
        sel.CUTLERY_TASK, "trajectory_variation", {"lift_offset_low_m": -0.05, "lift_offset_high_m": 0.03}
    )
    assert s.registered and s.counts_as_method


def test_grasp_variation_is_registered_for_the_piloted_setting_only():
    entry = sel.SCRIPTED_POLICIES["grasp_variation"]
    assert entry.factory == "simulator.datagen.state_machine.variants.grasp_variation:GraspVariationStateMachine"
    assert entry.tasks == (sel.CUTLERY_TASK,) and entry.counts_as_method
    assert entry.params["utensil"].choices == ("knife",)
    spec = entry.params["local_handle_offset_m"]
    assert (spec.low, spec.high, spec.default) == (0.025, 0.025, 0.025)
    for bad in ({"utensil": "fork"}, {"utensil": "both"}, {"local_handle_offset_m": 0.0}):
        with pytest.raises(sel.SelectionError):
            sel.validate_selection(sel.CUTLERY_TASK, "grasp_variation", bad)


def test_knife_regrasp_is_registered_without_parameters():
    entry = sel.SCRIPTED_POLICIES["knife_regrasp"]
    assert entry.factory == "simulator.datagen.state_machine.variants.grasp_variation:KnifeRegraspStateMachine"
    assert entry.tasks == (sel.CUTLERY_TASK,) and entry.counts_as_method and not entry.params
    s = sel.validate_selection(sel.CUTLERY_TASK, "knife_regrasp", {})
    assert s.registered and s.counts_as_method and s.params == {}
    with pytest.raises(sel.SelectionError):
        sel.validate_selection(sel.CUTLERY_TASK, "knife_regrasp", {"local_handle_offset_m": 0.0})


def test_every_pending_variant_is_registered():
    import ast

    src = (Path(__file__).resolve().parents[2] / "scripts" / "team" / "collection_config.py").read_text()
    pending = next(ast.literal_eval(n.value) for n in ast.parse(src).body
                   if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "PENDING_POLICIES")
    assert set(pending) <= set(sel.SCRIPTED_POLICIES)
