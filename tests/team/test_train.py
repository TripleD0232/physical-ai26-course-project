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
    config["wandb"].update(entity="team", project="pilot")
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
    assert "--dataset.video_backend=pyav" in argv
    assert "--wandb.mode=offline" in argv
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
    ("wandb", "mode", "invalid"),
    (None, "minutes_cap", 0),
    (None, "credit_cap", 1),
    (None, "name", "../outside"),
])
def test_invalid_settings(approved, tmp_path, section, key, value):
    target = approved["training"]["recipe"] if section == "recipe" else approved.get(section, approved)
    target[key] = value
    with pytest.raises(ValueError):
        train.command(approved, tmp_path, dry_run=True)


@pytest.mark.parametrize("policy", ["diffusion", "act", "pi05"])
def test_glows_recipe(policy, tmp_path):
    config = yaml.safe_load((TEMPLATE.parent / f"glows_{policy}_training.yaml").read_text())
    run, args = train.command(config, tmp_path, True)
    assert f"--policy.type={policy}" in args
    assert "--dataset.video_backend=pyav" in args
    assert "--wandb.mode=online" in args
    assert f"--dataset.root={run / 'dataset'}" in args
    assert args.count(f"--save_freq={config['training']['save_freq']}") == 1
    assert not run.exists()
    with pytest.raises(ValueError, match="approved"):
        train.command(config, tmp_path, False)


def test_cloud_budget_is_bound_to_rental_start(monkeypatch):
    config = dict(minutes_cap=60, hourly_credits=0.5, credit_cap=0.5,
                  rental_started_at="2026-12-17T00:00:00+00:00")
    start = train.datetime.fromisoformat(config["rental_started_at"]).timestamp()
    monkeypatch.setattr(train.time, "time", lambda: start + 300)
    assert train.cloud_deadline(config) == start + 3600
    config["credit_cap"] = 0.25
    with pytest.raises(ValueError, match="credit cap"):
        train.cloud_deadline(config)


def test_cloud_requires_datadrive(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["train", "--config", str(TEMPLATE.parent / "glows_act_training.yaml")])
    with pytest.raises(SystemExit) as exc:
        train.main()
    assert exc.value.code == 2


def test_cloud_persists_run_link_and_reuses_checkpoint_config(tmp_path, monkeypatch):
    import json
    from types import SimpleNamespace

    config = yaml.safe_load((TEMPLATE.parent / "glows_act_training.yaml").read_text())
    config.update(status="approved", credit_cap=1, hourly_credits=1, minutes_cap=10,
                  rental_started_at=train.datetime.now().astimezone().isoformat())
    config["wandb"]["entity"] = "course-team"
    run, argv = train.command(config, tmp_path, False)
    cuda = SimpleNamespace(device_count=lambda: 1, get_device_name=lambda _: "NVIDIA GeForce RTX 4090")
    monkeypatch.setitem(sys.modules, "torch", SimpleNamespace(cuda=cuda))
    monkeypatch.setattr(train.subprocess, "check_output", lambda *a, **k: "abc123")
    invocations = []
    def fake_run(args, **kwargs):
        invocations.append(args)
        assert kwargs["env"]["WANDB_MODE"] == "online"
        return subprocess.CompletedProcess(args, 0)
    monkeypatch.setattr(train.subprocess, "run", fake_run)
    assert train.cloud_run(run, config, argv, "start") == 0
    run_id = (run / "wandb-url.txt").read_text().strip().split("/")[-1]
    assert f"--wandb.run_id={run_id}" in invocations[0]
    checkpoint = run / "trainer/checkpoints/last"
    trainer_config = checkpoint / "pretrained_model/train_config.json"
    trainer_config.parent.mkdir(parents=True)
    trainer_config.write_text(json.dumps({"wandb": {"run_id": run_id}}))
    (checkpoint / "training_state").mkdir()
    (checkpoint / "training_state/training_step.json").write_text('{"step": 1}')
    assert train.cloud_run(run, config, argv, "resume") == 0
    assert f"--config_path={trainer_config}" in invocations[2]
    assert "--resume=true" in invocations[2]
    assert (run / "wandb-url.txt").read_text().strip().endswith("/" + run_id)


def test_instance_disk_requires_explicit_team_model(tmp_path, monkeypatch):
    cfg = yaml.safe_load((TEMPLATE.parent / "glows_diffusion_training.yaml").read_text())
    config_path = tmp_path / "config.yaml"
    args = ["train", "--config", str(config_path), "--instance-disk", str(tmp_path), "--dry-run"]
    monkeypatch.setattr(sys, "argv", args)
    for dest in (None, "somewhere/public-model"):
        cfg["model_destination"] = dest
        config_path.write_text(yaml.safe_dump(cfg))
        with pytest.raises(SystemExit) as exc:
            train.main()
        assert exc.value.code == 2
    cfg["model_destination"] = "pai26NTUteam1/cutlery-diffusion-baseline-v2-full"
    config_path.write_text(yaml.safe_dump(cfg))
    assert train.main() == 0


def test_final_model_publish_and_retry(tmp_path, monkeypatch):
    import hashlib
    import json
    from types import SimpleNamespace
    from unittest.mock import Mock

    source = tmp_path / "pretrained_model"
    source.mkdir()
    names = ["model.safetensors", "config.json", "train_config.json",
             "policy_preprocessor.json", "policy_postprocessor.json"]
    for name in names + ["unrelated.json"]:
        (source / name).write_bytes(name.encode())
    entries = [SimpleNamespace(rfilename=n, lfs=SimpleNamespace(sha256=hashlib.sha256(n.encode()).hexdigest()))
               for n in names]
    repo = "pai26NTUteam1/test-private"
    api = Mock()
    empty = SimpleNamespace(sha="initial", private=True)
    final = SimpleNamespace(sha="published", private=True, siblings=entries)
    api.model_info.side_effect = [empty, empty, final, final, final]
    api.upload_folder.return_value.oid = "published"
    module = SimpleNamespace(HfApi=lambda:api, hf_hub_download=Mock())
    monkeypatch.setitem(sys.modules, "huggingface_hub", module)
    config = {"model_destination":repo, "dataset":{"repo_id":"example/pilot","revision":"a"*40}}
    record = {"checkpoint":str(source), "policy":"diffusion", "step":100}
    for _ in range(2):
        train.publish_verified_model(tmp_path, config, record)
    api.create_repo.assert_called_once_with(repo, repo_type="model", private=True)
    assert api.upload_folder.call_count == 1
    assert set(api.upload_folder.call_args.kwargs["allow_patterns"]) == set(names)
    assert json.loads((tmp_path / "model_release.json").read_text())["revision"] == "published"
