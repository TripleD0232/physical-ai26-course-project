"""evaluate.py: config checks, exact rollout commands, checkpoint lookup and the manifest, against a fake rollout (no simulator)."""

from __future__ import annotations

import ast
import copy
import json
import os
import signal
import sys
import textwrap
import threading
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "team"))

import evaluate  # noqa: E402

DEV = ROOT / "configs" / "experiments" / "baseline_standard_development.yaml"
FINAL = ROOT / "configs" / "experiments" / "baseline_standard_final.yaml"
REV = "0123456789abcdef0123456789abcdef01234567"

# Writes its log with the real RolloutLogWriter and prints what rollout.py prints.
FAKE_ROLLOUT = textwrap.dedent(
    """
    import os, signal, sys, time
    sys.path.insert(0, os.environ["SIM_SRC"])
    from simulator.utils.rollout_log import RolloutLogWriter
    args = dict(a[2:].split("=", 1) for a in sys.argv[1:] if "=" in a)
    seed, rounds = int(args["seed"]), int(args["eval_rounds"])
    stop = {"flag": False}
    signal.signal(signal.SIGINT, lambda *_: stop.__setitem__("flag", True))
    path = os.path.join("outputs", "rollout", f"fake-{seed}-{time.time_ns()}.jsonl")
    log = RolloutLogWriter(path, {"eval_file": args["task"], "eval_sha256": os.environ["EVAL_SHA"], "task": "t",
                                  "seed": seed, "checkpoint": args["policy_checkpoint_path"],
                                  "num_envs": int(args["num_envs"]), "episode_length_s": 40,
                                  "robot_base": {}, "fixed_objects": {}})
    print(f"[rollout] per-episode log: {log.path}", flush=True)
    ok = 0
    for e in range(rounds):
        time.sleep(float(os.environ.get("FAKE_SLEEP", "0")))
        status = "aborted" if stop["flag"] else ("succeeded" if e % 2 == 0 else "failed")
        ok += status == "succeeded"
        log.write_episode(e, status, {"object_position": {"fork": [7.05, 3.05, 0.75], "knife": [6.95, 3.15, 0.75]},
                                      "lighting": {"rect_light": [5000.0, 4000.0]}}, "place the fork on the left")
        log.flush()
        if stop["flag"]:
            break
    print(f"[Evaluation] Final success rate: {ok / rounds:.3f}  [{ok}/{rounds}]", flush=True)
    log.close()
    if os.environ.get("FAKE_DIAG"):  # what diagnose_rollout.py adds next to the log
        log.path.with_suffix(".diag.jsonl").write_text('{"type": "header"}\\n')
    """
)


def _cfg(path=DEV, **changes):
    cfg = copy.deepcopy(evaluate.load(path))
    cfg.update(status="approved", policy_type="lerobot-act",
               checkpoint={"repo_id": "pai-test/baseline_act", "revision": REV})
    cfg["evaluation"]["num_envs"] = 1  # exact-flag tests must not follow the committed throughput setting
    for k, v in changes.items():
        if k in evaluate.EVAL_KEYS:
            cfg["evaluation"][k] = v
        else:
            cfg[k] = v
    return cfg


# ---- config ------------------------------------------------------------------------------------


def test_committed_copies_are_valid_with_disjoint_seeds():
    for p in (DEV, FINAL):
        cfg = evaluate.load(p)
        assert evaluate.validate(cfg, evaluate.reserved_final_seeds(skip=p)) == []
    assert evaluate.load(FINAL)["status"] == "template"  # held out until the final checkpoint is chosen
    reserved = evaluate.reserved_final_seeds()
    assert set(reserved) >= {9101, 9102} and 7101 not in reserved


def test_approved_copy_needs_a_resolved_checkpoint_and_policy_type():
    assert evaluate.validate(_cfg()) == []
    errs = evaluate.validate(_cfg(checkpoint={"repo_id": None, "revision": None}, policy_type=None))
    assert any("checkpoint must be resolved" in e for e in errs) and any("policy_type" in e for e in errs)
    errs = evaluate.validate(_cfg(checkpoint={"repo_id": "pai-test/x", "revision": "main"}))
    assert any("40-character" in e for e in errs)


@pytest.mark.parametrize("change, message", [
    ({"episode_length_s": 30}, "graded 40"),
    ({"episode_length_s": 40.5}, "graded 40"),
    ({"task_file": "eval/other_eval.py"}, "unchanged official"),
    ({"policy_type": "lerobot-sac"}, "not supported"),
    ({"policy_type": "diffusion"}, "policy_type must be"),
    ({"rounds_per_seed": 0}, "rounds_per_seed"),
    ({"num_envs": 0}, "num_envs"),
    ({"seeds": []}, "seeds"),
    ({"seeds": [7101, 7101]}, "duplicates"),
    ({"action_horizon": 0}, "action_horizon"),
    ({"phase": "tuning"}, "phase"),
    ({"extra_flag": "--foo"}, "unknown field"),
])
def test_refusals(change, message):
    errs = evaluate.validate(_cfg(**change))
    assert any(message in e for e in errs), errs


def test_development_may_not_use_held_out_seeds_and_final_needs_a_hub_checkpoint():
    errs = evaluate.validate(_cfg(seeds=[7101, 9101]), {9101: "baseline_standard_final"})
    assert any("held out" in e for e in errs)
    local = {"path": "outputs/train/x/checkpoints/last/pretrained_model"}
    assert evaluate.validate(_cfg(checkpoint=local)) == []
    errs = evaluate.validate(_cfg(FINAL, checkpoint=local))
    assert any("final evaluation needs a Hub checkpoint" in e for e in errs)


def test_policy_types_follow_rollout_py():
    tree = ast.parse((ROOT / "scripts" / "rollout.py").read_text())
    listed = next(ast.literal_eval(n.value) for n in ast.walk(tree)
                  if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "POLICY_TYPES")
    assert sorted(listed) == sorted(evaluate.POLICY_TYPES + evaluate.UNSUPPORTED_POLICY_TYPES)


# ---- commands --------------------------------------------------------------------------------------


def test_command_has_exactly_the_documented_flags():
    cmd = evaluate.build_command(_cfg(), 7101, 50, "checkpoints/c/pretrained_model", python="py", rollout=Path("scripts/rollout.py"))
    assert cmd == ["py", "scripts/rollout.py", "--task=eval/cutlery_arrangement_eval.py", "--policy_type=lerobot-act",
                   "--policy_checkpoint_path=checkpoints/c/pretrained_model", "--device=cuda", "--enable_cameras",
                   "--headless", "--eval_rounds=50", "--seed=7101", "--num_envs=1"]
    cmd = evaluate.build_command(_cfg(action_horizon=20, num_envs=2), 7101, 50, "c", python="py")
    assert cmd[-2:] == ["--num_envs=2", "--policy_action_horizon=20"]
    assert not any("episode_length" in c for c in cmd)  # graded length comes from the eval file


def test_plan_and_smoke():
    cfg = _cfg(FINAL)
    assert evaluate.plan(cfg, None) == [(9101, 50), (9102, 50)]
    assert evaluate.plan(_cfg(), 3) == [(7101, 3)]


def _write(tmp_path, cfg, name=None):
    p = tmp_path / f"{name or cfg['name']}.yaml"
    p.write_text(yaml.safe_dump(cfg))
    return p


def test_cli_refuses_templates_and_smoke_on_final(tmp_path, capsys):
    template = _write(tmp_path, _cfg(status="template", checkpoint={"repo_id": None, "revision": None}))
    assert evaluate.main([str(template)]) == 1
    assert "template" in capsys.readouterr().err
    assert evaluate.main([str(template), "--dry-run"]) == 0
    assert evaluate.main([str(_write(tmp_path, _cfg(FINAL))), "--smoke", "3", "--dry-run"]) == 1
    assert "held-out" in capsys.readouterr().err
    assert evaluate.main([str(_write(tmp_path, _cfg(episode_length_s=60))), "--dry-run"]) == 1
    assert "graded 40" in capsys.readouterr().err


def test_cli_dry_run_prints_exact_commands_and_starts_nothing(tmp_path, capsys):
    before = set((ROOT / "outputs").rglob("*")) if (ROOT / "outputs").exists() else set()
    assert evaluate.main([str(_write(tmp_path, _cfg())), "--dry-run", "--smoke", "3"]) == 0
    out = capsys.readouterr().out
    assert "SMOKE" in out and out.count("scripts/rollout.py") == 1
    assert "--eval_rounds=3 --seed=7101 --num_envs=1" in out and "--headless" in out
    assert "git-ignored: True" in out
    after = set((ROOT / "outputs").rglob("*")) if (ROOT / "outputs").exists() else set()
    assert after == before


# ---- checkpoint --------------------------------------------------------------------------------------


def _model(d: Path) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    (d / "config.json").write_text(json.dumps({"type": "act"}))
    (d / "model.safetensors").write_bytes(b"weights")
    return d


def test_checkpoint_folder_is_git_ignored():
    d = evaluate.checkpoint_dir({"repo_id": "pai-test/x", "revision": REV})
    assert d.parent == ROOT / "checkpoints" and evaluate.is_git_ignored(d)


def test_find_pretrained_model_layouts(tmp_path):
    assert evaluate.find_pretrained_model(_model(tmp_path / "a")) == tmp_path / "a"  # push_to_hub: repo root
    _model(tmp_path / "b" / "pretrained_model")
    assert evaluate.find_pretrained_model(tmp_path / "b") == tmp_path / "b" / "pretrained_model"
    _model(tmp_path / "c" / "checkpoints" / "last" / "pretrained_model")
    _model(tmp_path / "c" / "checkpoints" / "005000" / "pretrained_model")
    assert evaluate.find_pretrained_model(tmp_path / "c") == tmp_path / "c" / "checkpoints" / "last" / "pretrained_model"
    _model(tmp_path / "d" / "x" / "pretrained_model")
    _model(tmp_path / "d" / "y" / "pretrained_model")
    with pytest.raises(evaluate.EvaluateError, match="several"):
        evaluate.find_pretrained_model(tmp_path / "d")
    (tmp_path / "e").mkdir()
    with pytest.raises(evaluate.EvaluateError, match="no folder"):
        evaluate.find_pretrained_model(tmp_path / "e")


# ---- runs against a fake rollout ---------------------------------------------------------------------


@pytest.fixture
def fake(tmp_path, monkeypatch):
    script = tmp_path / "fake_rollout.py"
    script.write_text(FAKE_ROLLOUT)
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.setenv("SIM_SRC", str(ROOT / "packages" / "simulator" / "src"))
    monkeypatch.setenv("EVAL_SHA", evaluate.sha256(ROOT / evaluate.TASK_FILE))
    model = _model(tmp_path / "model")
    cfg_path = _write(tmp_path, _cfg())

    def run(cfg, smoke=None):
        cfg_path.write_text(yaml.safe_dump(cfg))
        run_dir = evaluate.new_run_dir(work / "outputs" / "evaluation" / cfg["name"], smoke=smoke is not None)
        return evaluate.run_all(cfg, cfg_path, run_dir, model, str(model), smoke, rollout=script, cwd=work, poll_s=0.02,
                                grace_s=20), run_dir
    return run, work


def test_manifest_records_runs_logs_and_provenance(fake):
    run, work = fake
    m, run_dir = run(_cfg(seeds=[7101, 7102], rounds_per_seed=4))
    assert m["complete"] and m["errors"] == [] and not m["smoke"]
    assert [r["seed"] for r in m["runs"]] == [7101, 7102] and all(r["exit_code"] == 0 for r in m["runs"])
    assert m["totals"] == {"succeeded": 4, "failed": 4, "aborted": 0}
    r = m["runs"][0]
    assert r["counts"] == {"succeeded": 2, "failed": 2, "aborted": 0} and r["header_seed"] == 7101
    assert r["printed_final"] == {"rate": 0.5, "successes": 2, "episodes": 4}
    assert (run_dir / r["rollout_log_copy"]).is_file() and r["rollout_log"].startswith("outputs/rollout/")
    assert r["command"][-3:] == ["--eval_rounds=4", "--seed=7101", "--num_envs=1"]
    for key in ("code", "versions", "hardware", "eval_file", "checkpoint", "policy_type", "seeds", "rounds_per_seed",
                "num_envs", "action_horizon", "rollout_logs", "created_utc", "finished_utc", "config_sha256", "phase"):
        assert key in m, key
    assert m["eval_file"]["sha256"] == evaluate.sha256(ROOT / evaluate.TASK_FILE)
    assert m["checkpoint"]["repo_id"] == "pai-test/baseline_act" and m["checkpoint"]["config_type"] == "act"
    assert json.loads((run_dir / "manifest.json").read_text())["totals"] == m["totals"]


def test_diagnostics_file_is_copied_next_to_the_manifest(fake, monkeypatch):
    run, _ = fake
    monkeypatch.setenv("FAKE_DIAG", "1")
    m, run_dir = run(_cfg(rounds_per_seed=2))
    r = m["runs"][0]
    assert m["complete"] and r["diagnostics_copy"] == "diagnostics_seed7101.jsonl"
    assert (run_dir / r["diagnostics_copy"]).is_file() and r["rollout_log"].endswith(".jsonl")
    assert not r["rollout_log"].endswith(".diag.jsonl")


def test_cli_diagnose_dry_run_uses_the_wrapper(tmp_path, capsys):
    assert evaluate.main([str(_write(tmp_path, _cfg())), "--dry-run", "--diagnose"]) == 0
    out = capsys.readouterr().out
    assert "scripts/team/diagnose_rollout.py" in out and "scripts/rollout.py" not in out


def test_smoke_run_is_marked_and_uses_one_seed(fake):
    run, work = fake
    m, run_dir = run(_cfg(seeds=[7101, 7102]), smoke=3)
    assert m["smoke"] and run_dir.name.startswith("smoke-") and m["seeds"] == [7101] and m["rounds_per_seed"] == 3
    assert m["totals"] == {"succeeded": 2, "failed": 1, "aborted": 0}


def test_fresh_run_ids_never_overwrite(tmp_path):
    a = evaluate.new_run_dir(tmp_path, smoke=False)
    b = evaluate.new_run_dir(tmp_path, smoke=False)
    assert a != b and a.is_dir() and b.is_dir()


def test_ctrl_c_is_forwarded_and_later_seeds_are_skipped(fake, monkeypatch):
    run, _ = fake
    monkeypatch.setenv("FAKE_SLEEP", "0.2")
    threading.Timer(1.0, lambda: os.kill(os.getpid(), signal.SIGINT)).start()
    m, _ = run(_cfg(seeds=[7101, 7102], rounds_per_seed=40))
    first = m["runs"][0]
    assert first["interrupted"] and first["exit_code"] == 0  # the fake exits cleanly after SIGINT
    assert first["counts"]["aborted"] == 1 and sum(first["counts"].values()) < 40
    assert len(m["runs"]) == 1 and any("7102 skipped" in e for e in m["errors"]) and not m["complete"]


def test_temporal_ensemble_coeff():
    from pathlib import Path as _P
    cfg = _cfg()
    cfg["policy_type"] = "lerobot-act"
    cfg["evaluation"]["temporal_ensemble_coeff"] = 0.01
    assert not [e for e in evaluate.validate(cfg, {}) if "temporal" in e or "evaluation needs" in e]
    cmd = evaluate.build_command(cfg, 7101, 50, "c", python="py", rollout=_P("scripts/team/diagnose_rollout.py"))
    assert cmd[-1] == "--temporal_ensemble_coeff=0.01"
    with pytest.raises(evaluate.EvaluateError):
        evaluate.build_command(cfg, 7101, 50, "c", python="py", rollout=_P("scripts/rollout.py"))
    cfg["evaluation"]["action_horizon"] = 8
    assert any("action_horizon null or 1" in e for e in evaluate.validate(cfg, {}))
    cfg["evaluation"]["action_horizon"] = None
    cfg["policy_type"] = "lerobot-diffusion"
    assert any("lerobot-act only" in e for e in evaluate.validate(cfg, {}))
