"""Curated dataset build: config checks and episode lineage (no LeRobot, no network)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("build_dataset", ROOT / "scripts" / "team" / "build_dataset.py")
bd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bd)

CONFIGS = sorted((ROOT / "configs" / "datasets" / "builds").glob("*.yaml"))


@pytest.mark.parametrize("path", CONFIGS, ids=lambda p: p.stem)
def test_repo_dataset_configs_are_valid(path):
    cfg = bd.load_config(path)
    assert cfg["output"].startswith("pai26NTUteam1/")


def test_train_v1_is_both_baseline_parts_in_order():
    cfg = bd.load_config(ROOT / "configs" / "datasets" / "builds" / "baseline_train_v1.yaml")
    assert [s["repo_id"] for s in cfg["sources"]] == [
        "pai26NTUteam1/cutlery_baseline_std_20261216_p1", "pai26NTUteam1/cutlery_baseline_std_20261216_p2"]
    assert sum(s["episodes"] for s in cfg["sources"]) == 104


def test_lineage_maps_output_to_source_episodes():
    lin = bd.lineage([{"repo_id": "o/a", "revision": "a" * 40, "episodes": 2},
                      {"repo_id": "o/b", "revision": "b" * 40, "episodes": 3}])
    assert [r["episode_index"] for r in lin] == [0, 1, 2, 3, 4]
    assert [(r["source_repo_id"], r["source_episode_index"]) for r in lin] == [
        ("o/a", 0), ("o/a", 1), ("o/b", 0), ("o/b", 1), ("o/b", 2)]
    assert lin[3]["source_revision"] == "b" * 40


def _write(tmp_path, name, cfg):
    p = tmp_path / f"{name}.yaml"
    p.write_text(yaml.safe_dump(cfg))
    return p


GOOD = {"name": "x", "output": "o/x", "sources": [{"repo_id": "o/a", "revision": "a" * 40, "episodes": 2}]}


@pytest.mark.parametrize("change", [
    {"name": "other"},
    {"output": "no_org"},
    {"sources": []},
    {"sources": [{"repo_id": "o/a", "revision": "main", "episodes": 2}]},
    {"sources": [{"repo_id": "o/a", "revision": "a" * 40, "episodes": 0}]},
    {"sources": [{"repo_id": "o/a", "revision": "a" * 40}]},
    {"sources": [{"repo_id": "o/x", "revision": "a" * 40, "episodes": 1}]},
    {"sources": [{"repo_id": "o/a", "revision": "a" * 40, "episodes": 1}] * 2},
])
def test_bad_configs_are_rejected(tmp_path, change):
    with pytest.raises(ValueError):
        bd.load_config(_write(tmp_path, "x", {**GOOD, **change}))


def test_good_config_loads_and_bad_config_exits_2(tmp_path):
    assert bd.load_config(_write(tmp_path, "x", GOOD))["output"] == "o/x"
    assert bd.main([str(_write(tmp_path, "y", GOOD)), "--work", str(tmp_path / "w")]) == 2


def test_train_v2_is_v1_without_the_three_knocked_episodes():
    v1 = bd.lineage(bd.load_config(ROOT / "configs" / "datasets" / "builds" / "baseline_train_v1.yaml")["sources"])
    v2 = bd.lineage(bd.load_config(ROOT / "configs" / "datasets" / "builds" / "baseline_train_v2.yaml")["sources"])
    key = lambda r: (r["source_repo_id"], r["source_revision"], r["source_episode_index"])  # noqa: E731
    dropped = [r["episode_index"] for r in v1 if key(r) not in {key(x) for x in v2}]
    assert dropped == [71, 81, 96]  # the one_at_a_time rejections named in team/DATASETS.md
    assert len(v2) == 101 and [r["episode_index"] for r in v2] == list(range(101))


def test_lineage_skips_excluded_episodes_and_keeps_source_indices():
    lin = bd.lineage([{"repo_id": "o/a", "revision": "a" * 40, "episodes": 2},
                      {"repo_id": "o/b", "revision": "b" * 40, "episodes": 4, "exclude": [0, 2]}])
    assert [(r["episode_index"], r["source_repo_id"], r["source_episode_index"]) for r in lin] == [
        (0, "o/a", 0), (1, "o/a", 1), (2, "o/b", 1), (3, "o/b", 3)]


@pytest.mark.parametrize("exclude", [[3], [-1], [1, 1], [0, 1, 2], "1", [True], [0.5]])
def test_bad_exclude_is_rejected(tmp_path, exclude):
    cfg = {**GOOD, "sources": [{"repo_id": "o/a", "revision": "a" * 40, "episodes": 3, "exclude": exclude}]}
    with pytest.raises(ValueError):
        bd.load_config(_write(tmp_path, "x", cfg))


def test_good_exclude_loads(tmp_path):
    cfg = {**GOOD, "sources": [{"repo_id": "o/a", "revision": "a" * 40, "episodes": 3, "exclude": [2, 0]}]}
    assert bd.load_config(_write(tmp_path, "x", cfg))["sources"][0]["exclude"] == [2, 0]
