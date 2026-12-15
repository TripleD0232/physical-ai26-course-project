"""collect.py: plan, generator commands and the stop logic, run against a fake generator (no simulator)."""

from __future__ import annotations

import copy
import json
import sys
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "team"))

import collect  # noqa: E402
import collection_config  # noqa: E402

FAKE_GENERATOR = textwrap.dedent(
    """
    import json, os, signal, sys, time
    sys.path.insert(0, os.environ["SIM_SRC"])
    from simulator.datagen.attempt_log import AttemptLog  # the generator's own log writer
    args = sys.argv[1:]
    get = lambda flag: args[args.index(flag) + 1]
    log, n = get("--attempt_log"), int(get("--num_demos"))
    pattern = os.environ["FAKE_PATTERN"]          # e.g. "10" -> accept, reject, accept, ...
    dataset = os.path.join(os.environ["HF_LEROBOT_HOME"], get("--lerobot_dataset_repo_id"))
    resumed = "--resume" in args
    if os.path.exists(dataset) and not resumed:
        sys.exit("dataset exists")
    os.makedirs(dataset, exist_ok=True)
    stop = {"flag": False}
    signal.signal(signal.SIGINT, lambda *_: stop.__setitem__("flag", True))
    base = int(open(os.path.join(dataset, "count")).read()) if resumed else 0
    saved = 0
    log = AttemptLog(log, {"argv": args})
    reason = "completed"
    for i in range(n):
        time.sleep(0.15)
        if stop["flag"]:
            reason = "interrupted"; break
        ok = pattern[i % len(pattern)] == "1"
        saved += ok
        log.attempt(attempt=i + 1, accepted=ok)
    log.close(stop_reason=reason, dataset_total_episodes=base + saved)
    open(os.path.join(dataset, "count"), "w").write(str(base + saved))
    """
)


def _cfg(**changes):
    cfg = copy.deepcopy(collection_config.load(ROOT / "configs" / "collection" / "baseline_standard.yaml"))
    cfg.update(status="approved", name="baseline_test_batch", assignment="#2", collector="collector_01",
               seeds=[1001, 1002], success_target=3, attempt_cap=8, minutes_cap=5,
               destination="pai-test/baseline_test_batch")
    cfg.update(changes)
    assert collection_config.validate(cfg) == [], collection_config.validate(cfg)
    return cfg


# ---- plan and commands ------------------------------------------------------------


@pytest.mark.parametrize(
    "cap, seeds, envs, expected",
    [(100, [1, 2], 1, [50, 50]), (10, [1, 2, 3], 1, [4, 4, 2]), (10, [1], 4, [8]), (9, [1, 2], 2, [4, 4])],
)
def test_seed_shares_stay_within_the_cap_in_whole_rounds(cap, seeds, envs, expected):
    shares = collect.seed_shares(cap, seeds, envs)
    assert shares == expected and sum(shares) <= cap and all(s % envs == 0 for s in shares)


def test_seed_shares_reject_a_cap_below_one_round():
    with pytest.raises(collect.CollectError):
        collect.seed_shares(3, [1], 4)


def test_standard_command_names_policy_seed_dataset_and_log(tmp_path):
    cmd = collect.build_command(_cfg(), 1001, 4, 1, tmp_path / "a.jsonl", resume=False, python="py")
    s = " ".join(cmd)
    for part in ("--task HCIS-CutleryArrangement-SingleArm-v0", "--num_demos 4", "--seed 1001",
                 "--scripted_policy original_scripted", "--lerobot_dataset_repo_id pai-test/baseline_test_batch",
                 "--record --use_lerobot_recorder", "--enable_cameras --headless", f"--attempt_log {tmp_path / 'a.jsonl'}",
                 "--accept_on state_machine"):
        assert part in s, part
    assert "--resume" not in cmd and "--start_ranges" not in cmd and "--scripted_policy_params" not in cmd


def test_targeted_and_resumed_commands(tmp_path):
    cfg = _cfg(name="targeted_test", accept_on="task", sampling={"distribution": "targeted", "targets": [
        {"object": "knife", "x_bounds_m": [6.92, 6.96], "y_bounds_m": [3.10, 3.20], "evidence": "#4"}]})
    cmd = collect.build_command(cfg, 7, 2, 1, tmp_path / "a.jsonl", resume=True)
    assert cmd[cmd.index("--start_ranges") + 1] == json.dumps({"knife": {"x": [6.92, 6.96], "y": [3.10, 3.20]}})
    assert cmd[cmd.index("--accept_on") + 1] == "task" and cmd[-1] == "--resume"


# ---- stop logic against a fake generator --------------------------------------------


@pytest.fixture
def fake(tmp_path, monkeypatch):
    gen = tmp_path / "fake_generate.py"
    gen.write_text(FAKE_GENERATOR)
    monkeypatch.setenv("HF_LEROBOT_HOME", str(tmp_path / "datasets"))
    monkeypatch.setenv("SIM_SRC", str(ROOT / "packages" / "simulator" / "src"))
    cfg_path = tmp_path / "batch.yaml"
    cfg_path.write_text("name: test\n")

    def run(cfg, pattern):
        monkeypatch.setenv("FAKE_PATTERN", pattern)
        return collect.run_batch(cfg, cfg_path, tmp_path / "out", tmp_path / "datasets" / cfg["destination"],
                                 generator=gen, poll_s=0.02, grace_s=20)
    return run, tmp_path


def test_stops_with_sigint_when_the_success_target_is_reached(fake):
    run, tmp = fake
    m = run(_cfg(success_target=3, attempt_cap=8, seeds=[1001]), "1")
    assert m["stop_reason"] == "success_target" and m["target_met"]
    assert m["accepted"] == 3 and m["attempts"] == 3
    assert m["runs"][0]["generator_stop_reason"] == "interrupted" and m["runs"][0]["exit_code"] == 0
    assert m["dataset_total_episodes"] == 3
    saved = json.loads((tmp / "out" / "manifest.json").read_text())
    assert saved["accepted"] == 3 and saved["config"]["name"] == "baseline_test_batch" and saved["code"]["commit"]


def test_second_seed_resumes_the_same_dataset_and_counts_add_up(fake):
    run, tmp = fake
    m = run(_cfg(success_target=3, attempt_cap=8, seeds=[1001, 1002]), "10")  # 2 of 4 accepted per seed
    assert [r["seed"] for r in m["runs"]] == [1001, 1002]
    assert "--resume" not in m["runs"][0]["command"] and "--resume" in m["runs"][1]["command"]
    assert m["runs"][0]["generator_stop_reason"] == "completed" and m["runs"][0]["accepted"] == 2
    assert m["accepted"] == 3 and m["stop_reason"] == "success_target"
    assert m["dataset_total_episodes"] == 3
    assert (tmp / "out" / "attempts_seed1002.jsonl").exists() and (tmp / "out" / "generate_seed1001.log").exists()


def test_attempt_cap_ends_the_batch_without_meeting_the_target(fake):
    run, _ = fake
    m = run(_cfg(success_target=3, attempt_cap=4, seeds=[1001, 1002]), "0")
    assert m["attempts"] == 4 and m["accepted"] == 0 and not m["target_met"]
    assert m["stop_reason"] in ("attempt_cap", "seeds_exhausted")


# ---- command line --------------------------------------------------------------------


def _write(tmp_path, cfg):
    import yaml

    p = tmp_path / f"{cfg['name']}.yaml"
    p.write_text(yaml.safe_dump(cfg))
    return p


def test_cli_refuses_templates_and_a_missing_simulator_shell(tmp_path, monkeypatch, capsys):
    assert collect.main([str(ROOT / "configs" / "collection" / "baseline_standard.yaml")]) == 1
    assert "template" in capsys.readouterr().err
    monkeypatch.delenv("HF_LEROBOT_HOME", raising=False)
    assert collect.main([str(_write(tmp_path, _cfg())), "--dry-run"]) == 1
    assert "sim_env.sh" in capsys.readouterr().err


def test_cli_dry_run_prints_one_command_per_seed(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("HF_LEROBOT_HOME", str(tmp_path / "datasets"))
    assert collect.main([str(_write(tmp_path, _cfg())), "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert out.count("--seed ") == 2 and out.count("--resume") == 1
    assert not (ROOT / "outputs" / "collection" / "baseline_test_batch").exists()
