"""Collection configs: every shipped template is valid, approved copies must be complete, and nothing
unregistered or unknown gets through (scripts/team/collection_config.py)."""

from __future__ import annotations

import copy
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CONFIGS = sorted((ROOT / "configs" / "collection").glob("*.yaml"))


def _load_module():
    spec = importlib.util.spec_from_file_location("collection_config", ROOT / "scripts" / "team" / "collection_config.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


cc = _load_module()


def _approved(base="selector_example.yaml", **changes):
    cfg = copy.deepcopy(cc.load(ROOT / "configs" / "collection" / base))
    cfg.update(
        status="approved",
        name="selector_example_pilot_20261215",
        assignment="#1",
        collector="collector_01",
        seeds=[1001],
        attempt_cap=10,
        minutes_cap=30,
        destination="pai-cutlery/selector_example_pilot_20261215",
    )
    cfg.update(changes)
    return cfg


def test_there_are_collection_templates():
    names = {p.stem for p in CONFIGS}
    assert {"baseline_standard", "selector_example", "trajectory_variation", "sequence_variation",
            "grasp_variation", "additional_standard", "targeted_expansion"} <= names


@pytest.mark.parametrize("path", CONFIGS, ids=lambda p: p.stem)
def test_shipped_templates_are_valid_and_not_runnable(path):
    cfg = cc.load(path)
    assert cc.validate(cfg) == []
    assert cfg["status"] == "template"


def test_a_complete_approved_copy_is_valid():
    assert cc.validate(_approved()) == []
    assert cc.validate(_approved("baseline_standard.yaml", success_target=8)) == []


@pytest.mark.parametrize(
    "changes, message",
    [
        ({"assignment": None}, "assignment is required"),
        ({"seeds": []}, "at least one seed"),
        ({"seeds": [1, 1]}, "unique"),
        ({"attempt_cap": None}, "attempt_cap is required"),
        ({"attempt_cap": 2}, "at least success_target"),
        ({"destination": "no-slash"}, "Hugging Face dataset repo ID"),
        ({"collector": "Alice Wang"}, "neutral collector ID"),
        ({"policy": "bogus"}, "unknown policy"),
        ({"policy": "trajectory_variation"}, "not registered yet"),
        ({"parameters": {"lift_offset_m": 0.02}}, "does not accept"),
        ({"status": "running"}, "status must be"),
        ({"extra_flag": "--headless"}, "unknown field"),
        ({"accept_on": "maybe"}, "accept_on"),
        ({"sampling": {"distribution": "standard", "targets": [{"object": "fork"}]}}, "no targets"),
        ({"sampling": {"distribution": "targeted", "targets": []}}, "at least one target"),
    ],
)
def test_incomplete_or_unsafe_approved_configs_are_rejected(changes, message):
    errors = cc.validate(_approved(**changes))
    assert any(message in e for e in errors), errors


def test_targeted_sampling_needs_bounds_and_evidence_when_approved():
    target = {"object": "knife", "x_bounds_m": None, "y_bounds_m": [3.1, 3.2], "evidence": None}
    def approved(t):
        return _approved("targeted_expansion.yaml", attempt_cap=80, sampling={"distribution": "targeted", "targets": [t]})

    errors = cc.validate(approved(target))
    assert any("x_bounds_m" in e for e in errors) and any("evidence" in e for e in errors)
    good = dict(target, x_bounds_m=[6.95, 7.0], evidence="https://github.com/org/repo/issues/9#issuecomment-1")
    assert cc.validate(approved(good)) == []
    flipped = dict(good, y_bounds_m=[3.2, 3.1])
    assert any("low < high" in e for e in cc.validate(approved(flipped)))


def test_cli_reports_status(capsys):
    assert cc.main([str(p) for p in CONFIGS]) == 0
    out = capsys.readouterr().out
    assert out.count("ok ") == len(CONFIGS)


# ---- targeted configs use the generator's start-range rules ----------------------


def _targeted(**target):
    t = dict({"object": "knife", "x_bounds_m": [6.92, 6.96], "y_bounds_m": [3.10, 3.20], "evidence": "#4 comment"}, **target)
    return _approved("targeted_expansion.yaml", attempt_cap=80, sampling={"distribution": "targeted", "targets": [t]})


def test_targeted_config_inside_the_standard_box_is_valid_and_gives_the_generator_value():
    cfg = _targeted()
    assert cc.validate(cfg) == []
    assert cc.start_ranges_request(cfg) == {"knife": {"x": [6.92, 6.96], "y": [3.10, 3.20]}}


def test_targeted_config_outside_the_standard_box_is_rejected():
    errors = cc.validate(_targeted(x_bounds_m=[6.80, 6.90]))
    assert any("leaves the standard" in e for e in errors), errors


def test_targeted_config_with_one_object_twice_is_rejected():
    cfg = _targeted()
    cfg["sampling"]["targets"].append(dict(cfg["sampling"]["targets"][0]))
    assert any("only one target" in e for e in cc.validate(cfg))


def test_standard_config_has_no_start_ranges_request():
    assert cc.start_ranges_request({"sampling": {"distribution": "standard", "targets": []}}) is None


def test_cli_prints_the_generator_value(tmp_path, capsys):
    import json

    import yaml

    path = tmp_path / "targeted.yaml"
    path.write_text(yaml.safe_dump(_targeted()))
    assert cc.main(["--start-ranges-arg", str(path)]) == 0
    assert json.loads(capsys.readouterr().out) == {"knife": {"x": [6.92, 6.96], "y": [3.1, 3.2]}}


BATCHES = sorted((ROOT / "configs" / "collection" / "batches").glob("*.yaml"))


@pytest.mark.parametrize("path", BATCHES, ids=lambda p: p.stem)
def test_batch_copies_are_approved_valid_and_uniquely_named(path):
    cfg = cc.load(path)
    assert cc.validate(cfg) == []
    assert cfg["status"] == "approved"
    assert cfg["name"] == path.stem


def test_batch_destinations_are_unique():
    dests = [cc.load(p)["destination"] for p in BATCHES]
    assert len(dests) == len(set(dests))
