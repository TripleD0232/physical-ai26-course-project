"""Policy wrapper checks run without credentials, CUDA, or LeRobot."""
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/team"))
import train  # noqa: E402

TEMPLATE = ROOT / "configs/experiments/baseline_pilot_training.yaml"


@pytest.fixture
def approved():
    config = yaml.safe_load(TEMPLATE.read_text())
    config.update(status="approved", minutes_cap=3)
    config["dataset"]["revision"] = "a" * 40
    config["wandb"] = {"entity": "team", "project": "pilot"}
    return config


def test_approved_launch(approved, tmp_path, monkeypatch):
    config = tmp_path / "approved.yaml"
    config.write_text(yaml.safe_dump(approved))
    monkeypatch.setattr(train, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["train", "--config", str(config)])
    monkeypatch.setattr(train, "version", lambda _: "0.4.4")
    calls = []

    def fake_run(argv, cwd):
        calls.append(argv)
        assert cwd == tmp_path
        return subprocess.CompletedProcess(argv, 124)

    monkeypatch.setattr(train.subprocess, "run", fake_run)
    assert train.main() == 124
    argv, = calls
    assert argv[:3] == ["timeout", "--kill-after=5s", "3m"]
    assert "--policy.type=diffusion" in argv
    assert "--dataset.revision=" + "a" * 40 in argv
    assert "--policy.drop_n_last_frames=7" in argv
    assert "--policy.push_to_hub=false" in argv
    run = tmp_path / "outputs/train/baseline_diffusion_pilot"
    assert yaml.safe_load((run / "training.yaml").read_text()) == approved
    assert f"--dataset.root={run / 'dataset'}" in argv
    assert f"--output_dir={run / 'trainer'}" in argv
    with pytest.raises(ValueError, match="fresh"):
        train.command(approved, tmp_path, False)


def test_template_preview(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(train, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["train", "--config", str(TEMPLATE), "--dry-run"])
    assert train.main() == 0
    output = capsys.readouterr().out
    assert "--dataset.revision=1032924b207ee9b7f4e3f0a11b97eed2838eb5d0" in output
    assert "<minutes_cap>" in output
    assert not list(tmp_path.iterdir())
    with pytest.raises(ValueError, match="approved"):
        train.command(yaml.safe_load(TEMPLATE.read_text()), tmp_path, False)


@pytest.mark.parametrize("section,key,value", [
    ("dataset", "revision", "main"),
    ("dataset", "revision", None),
    ("recipe", "horizon", 15),
    ("recipe", "n_action_steps", 16),
    ("recipe", "typo", 1),
    ("training", "steps", False),
    ("wandb", "entity", None),
    (None, "minutes_cap", 0),
    (None, "credit_cap", 1),
    (None, "name", "../outside"),
])
def test_invalid_settings(approved, tmp_path, section, key, value):
    target = approved["training"]["recipe"] if section == "recipe" else approved.get(section, approved)
    target[key] = value
    with pytest.raises(ValueError):
        train.command(approved, tmp_path, dry_run=True)
