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
