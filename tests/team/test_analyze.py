"""analyze.py: statistics, spec binning, pairing and phase separation on synthetic logs written with rollout's own writer."""

from __future__ import annotations

import copy
import csv
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "team"))
sys.path.insert(0, str(ROOT / "packages" / "simulator" / "src"))

import analyze  # noqa: E402
import evaluate  # noqa: E402
from simulator.utils.rollout_log import RolloutLogWriter  # noqa: E402  (the writer scripts/rollout.py uses)

DEV = ROOT / "configs" / "experiments" / "baseline_standard_development.yaml"
FINAL = ROOT / "configs" / "experiments" / "baseline_standard_final.yaml"
SPECS = ["my_specs/object_pose.ttl", "my_specs/image_augmentation.ttl", "my_specs/object_property.ttl"]
NAME_TEXT = "place the fork on the left and the knife on the right of the plate."
COLOR_TEXT = "place the pink object on the left and the orange object on the right of the plate."


def episode(status, fork=(7.05, 3.05), knife=(6.95, 3.15), light=(5000.0, 4000.0), text=NAME_TEXT):
    return status, {"object_position": {"fork": [fork[0], fork[1], 0.75], "knife": [knife[0], knife[1], 0.75]},
                    "lighting": {"rect_light": list(light)}}, text


def write_log(path: Path, seed: int, episodes: list, episode_length_s=40) -> Path:
    w = RolloutLogWriter(path, {"eval_file": "eval/cutlery_arrangement_eval.py",
                                "eval_sha256": evaluate.sha256(ROOT / evaluate.TASK_FILE), "task": "Public-CutleryArrangement-Eval-v0",
                                "seed": seed, "checkpoint": "checkpoints/x/pretrained_model", "num_envs": 1,
                                "episode_length_s": episode_length_s, "robot_base": {"pos": [0, 0, 0], "rot": [1, 0, 0, 0]},
                                "fixed_objects": {"plate": {"pos": [7.0, 3.3, 0.7], "rot": [1, 0, 0, 0]}}})
    for i, (status, factors, text) in enumerate(episodes):
        w.write_episode(i, status, factors, text)
    w.close()
    return path


def source(path, label="a", rounds=None):
    return analyze.Source(label, Path(path), analyze.read_rollout_log(path), rounds)


@pytest.fixture(scope="module")
def specs():
    return analyze.load_specs(SPECS)


def _dev(**ev):
    cfg = copy.deepcopy(evaluate.load(DEV))
    cfg["evaluation"].update(ev)
    return cfg


# ---- statistics --------------------------------------------------------------------------------


@pytest.mark.parametrize("k, n, lo, hi", [(5, 10, 0.2366, 0.7634), (0, 10, 0.0, 0.2775), (10, 10, 0.7225, 1.0),
                                          (40, 50, 0.6696, 0.8876)])
def test_wilson_known_values(k, n, lo, hi):
    a, b = analyze.wilson(k, n)
    assert a == pytest.approx(lo, abs=1e-4) and b == pytest.approx(hi, abs=1e-4)
    assert analyze.wilson(0, 0) is None


def test_newcombe_difference_matches_the_published_example():
    # Newcombe (1998) Stat Med 17:873, example 56/70 vs 48/80: difference 0.2, method 10 interval 0.0524 to 0.3339.
    lo, hi = analyze.newcombe_diff(48, 80, 56, 70)
    assert lo == pytest.approx(0.0524, abs=5e-4) and hi == pytest.approx(0.3339, abs=5e-4)


@pytest.mark.parametrize("b, c, p", [(0, 6, 0.03125), (1, 9, 22 / 1024), (5, 5, 1.0), (0, 0, 1.0), (3, 0, 0.25)])
def test_mcnemar_exact(b, c, p):
    assert analyze.mcnemar_exact(b, c) == pytest.approx(p, rel=1e-12)


# ---- specs and binning -----------------------------------------------------------------------------


def test_specs_are_read_from_the_ttl_files(specs):
    g = {(x.axis, x.name): x for x in specs.grids}
    knife = g[("object_pose", "knife")]
    assert [float(v) for v in knife.y[:2]] == [3.10, 3.20] and knife.y[2] == 3 and knife.min_per_cell == 3
    assert [float(v) for v in g[("object_pose", "fork")].x[:2]] == [7.00, 7.10]
    light = g[("lighting", "rect_light")]
    assert [float(v) for v in light.x[:2]] == [2500, 8000] and [float(v) for v in light.y[:2]] == [3000, 6500]
    assert {(r.obj, r.form, r.phrase) for r in specs.references} == {
        ("fork", "name", "fork"), ("fork", "color", "pink object"),
        ("knife", "name", "knife"), ("knife", "color", "orange object")}


def test_cell_edges_follow_the_verifier(specs):
    knife = next(g for g in specs.grids if g.name == "knife")
    assert knife.cell((6.90, 3.10)) == (0, 0)
    assert knife.cell((7.00, 3.20)) == (2, 2)  # the area's upper edge belongs to the last cell
    assert knife.cell((6.95, 3.1666)) == (1, 1)
    assert knife.cell((6.95, 3.1667)) == (1, 2)  # far-knife row starts at 3.1667
    assert knife.cell((6.95, 3.21)) == (1, 3) and not knife.inside((1, 3))


def test_far_knife_row_empty_cells_and_outside_runs(tmp_path, specs):
    eps = [episode("failed", knife=(6.91, 3.19)), episode("failed", knife=(6.99, 3.20)), episode("succeeded"),
           episode("succeeded", knife=(6.95, 3.25)), episode("aborted", knife=(6.91, 3.19))]
    s = analyze.label_summary([source(write_log(tmp_path / "l.jsonl", 7101, eps))], "a", specs, sparse=5)
    knife = next(t for t in s["grids"] if t["name"] == "knife")
    top = knife["rows"][2]
    assert top["y"] == pytest.approx([3.1667, 3.20], abs=1e-4) and (top["successes"], top["trials"]) == (0, 2)
    cells = {(c["i"], c["j"]): c for c in knife["cells"]}
    assert len([c for c in knife["cells"] if c["inside"]]) == 9
    assert cells[(0, 2)]["trials"] == 1 and cells[(0, 2)]["aborted"] == 1 and cells[(0, 2)]["sparse"]
    assert not cells[(0, 0)]["available"] and analyze.fmt_rate(cells[(0, 0)]) == "unavailable"
    assert cells[(1, 4)]["inside"] is False and cells[(1, 4)]["successes"] == 1
    md = analyze._grid_markdown(knife, 5)
    assert any("top: largest y" in line and "0/2" in line for line in md)


def test_aborted_episodes_are_reported_but_not_counted(tmp_path, specs):
    eps = [episode("succeeded")] * 3 + [episode("failed"), episode("aborted"), episode("aborted")]
    s = analyze.label_summary([source(write_log(tmp_path / "l.jsonl", 7101, eps))], "a", specs, 5)
    assert (s["overall"]["successes"], s["overall"]["trials"], s["overall"]["aborted"]) == (3, 4, 2)
    assert s["overall"]["wilson95"] == pytest.approx(list(analyze.wilson(3, 4)))


def test_wording_split(tmp_path, specs):
    assert analyze.wording(COLOR_TEXT, specs.references) == {"fork": "color", "knife": "color"}
    assert analyze.wording(NAME_TEXT, specs.references) == {"fork": "name", "knife": "name"}
    mixed = "place the fork on the left and the orange object on the right of the plate."
    assert analyze.episode_form(analyze.wording(mixed, specs.references)) == "mixed"
    assert analyze.wording("Forklift", specs.references)["fork"] == "unknown"  # whole words only
    eps = [episode("succeeded", text=NAME_TEXT), episode("failed", text=COLOR_TEXT), episode("succeeded", text=COLOR_TEXT)]
    s = analyze.label_summary([source(write_log(tmp_path / "l.jsonl", 7101, eps))], "a", specs, 5)
    assert (s["wording"]["name"]["successes"], s["wording"]["name"]["trials"]) == (1, 1)
    assert (s["wording"]["color"]["successes"], s["wording"]["color"]["trials"]) == (1, 2)


# ---- pairing ---------------------------------------------------------------------------------------


def _pair(tmp_path, b_statuses, b_change=None):
    base = [(7.01 + 0.01 * k, 3.01 + 0.005 * k) for k in range(8)]
    a = [episode(s, fork=f) for s, f in zip(["succeeded"] * 4 + ["failed"] * 4, base)]
    b = [episode(s, fork=f) for s, f in zip(b_statuses, base)]
    if b_change is not None:
        b[b_change] = episode(b_statuses[b_change], fork=(7.09, 3.09))
    la = write_log(tmp_path / "a.jsonl", 7101, a)
    lb = write_log(tmp_path / "b.jsonl", 7101, b)
    return [source(la, "base"), source(lb, "targeted")]


def test_paired_comparison_with_discordant_counts(tmp_path):
    srcs = _pair(tmp_path, ["succeeded", "failed", "succeeded", "succeeded", "succeeded", "succeeded", "succeeded", "failed"])
    c = analyze.compare_labels(srcs, "base", "targeted")
    assert c["paired"] and c["pairs"] == 8
    assert (c["both_succeeded"], c["reference_only_succeeded"], c["other_only_succeeded"], c["both_failed"]) == (3, 1, 3, 1)
    assert c["mcnemar_exact_p"] == pytest.approx(analyze.mcnemar_exact(1, 3)) == pytest.approx(0.625)
    assert c["difference_pp"] == pytest.approx(25.0)


def test_differing_start_conditions_make_the_comparison_unpaired(tmp_path):
    srcs = _pair(tmp_path, ["succeeded"] * 8, b_change=2)
    c = analyze.compare_labels(srcs, "base", "targeted")
    assert not c["paired"] and c["mismatched_count"] == 1 and "mcnemar_exact_p" not in c
    assert c["difference_ci95_pp_unpaired"] is not None


def test_aborted_pairs_are_dropped(tmp_path):
    srcs = _pair(tmp_path, ["aborted"] + ["succeeded"] * 7)
    c = analyze.compare_labels(srcs, "base", "targeted")
    assert c["paired"] and c["pairs"] == 7 and c["pairs_dropped_aborted"] == 1


# ---- phase separation and inputs --------------------------------------------------------------------


def test_development_summary_refuses_final_seeds(tmp_path):
    log = write_log(tmp_path / "f.jsonl", 9101, [episode("succeeded")])
    reserved = evaluate.reserved_final_seeds()
    with pytest.raises(analyze.AnalyzeError, match="held out"):
        analyze.check_seeds([source(log)], _dev(seeds=[7101, 9101]), reserved)
    with pytest.raises(analyze.AnalyzeError, match="not one of"):
        analyze.check_seeds([source(write_log(tmp_path / "x.jsonl", 1234, [episode("failed")]))], _dev(), reserved)
    final = evaluate.load(FINAL)
    analyze.check_seeds([source(log)], final, reserved)  # allowed in the final summary


def test_reconcile_flags_short_logs_and_wrong_episode_length(tmp_path):
    s = source(write_log(tmp_path / "l.jsonl", 7101, [episode("failed")] * 3, episode_length_s=30), rounds=50)
    s.printed_final = {"rate": 0.02, "successes": 1, "episodes": 50}
    notes = " | ".join(analyze.reconcile(s, _dev(), evaluate.sha256(ROOT / evaluate.TASK_FILE)))
    assert "3 episodes logged, 50 requested" in notes and "episode_length_s 30" in notes
    assert "printed 1 successes" in notes and "printed 50 episodes" in notes


def test_smoke_manifest_needs_allow_smoke(tmp_path):
    log = write_log(tmp_path / "rollout_seed7101.jsonl", 7101, [episode("succeeded")] * 3)
    m = tmp_path / "manifest.json"
    m.write_text(json.dumps({"stage": "evaluation", "name": "baseline_standard_development", "phase": "development",
                             "smoke": True, "runs": [{"seed": 7101, "eval_rounds": 3, "rollout_log_copy": log.name,
                                                      "printed_final": {"rate": 1.0, "successes": 3, "episodes": 3}}]}))
    with pytest.raises(analyze.AnalyzeError, match="smoke"):
        analyze.sources_from_manifest(str(m), "development", allow_smoke=False)
    got = analyze.sources_from_manifest(str(m), "development", allow_smoke=True)
    assert got[0].expected_rounds == 3 and got[0].log.successes == 3
    with pytest.raises(analyze.AnalyzeError, match="development run"):
        analyze.sources_from_manifest(str(m), "final", allow_smoke=True)


def test_dataset_cells_with_excluded_episodes(specs):
    eps = {k: {"fork": (7.01, 3.01), "knife": (6.91, 3.19)} for k in range(4)}
    eps[4] = {"fork": (7.09, 3.09), "knife": (6.99, 3.11)}
    rows = analyze.dataset_cells(specs, eps, exclude={0, 1})
    knife = {(r["i"], r["j"]): r for r in rows if r["object"] == "knife"}
    assert knife[(0, 2)]["episodes_in_store"] == 4 and knife[(0, 2)]["episodes_used"] == 2
    assert knife[(0, 2)]["covered_in_store"] and not knife[(0, 2)]["covered_used"]


# ---- end to end ---------------------------------------------------------------------------------------


def test_cli_writes_summary_json_figures_and_review(tmp_path):
    eps = [episode("succeeded"), episode("failed", knife=(6.91, 3.19), text=COLOR_TEXT), episode("aborted")]
    la = write_log(tmp_path / "a.jsonl", 7101, eps)
    same_starts = [("succeeded",) + e[1:] for e in eps]
    lb = write_log(tmp_path / "b.jsonl", 7101, same_starts)
    out = tmp_path / "results"
    assert analyze.main([str(DEV), "--log", f"base={la}", "--log", f"other={lb}", "--out", str(out), "--name", "t"]) == 0
    d = out / "t"
    md = (d / "summary.md").read_text()
    assert "Failure stage not derivable from the log" in md and "**Paired**" in md and "McNemar" in md
    assert "phase **development**" in md
    report = json.loads((d / "summary.json").read_text())
    assert report["labels"][0]["overall"]["trials"] == 2 and report["labels"][0]["overall"]["aborted"] == 1
    assert (d / "cells_base.png").stat().st_size > 0 and (d / "success_by_label.png").is_file()
    rows = list(csv.DictReader((d / "failure_review_base.csv").open()))
    assert len(rows) == 1 and rows[0]["knife_cell"] == "(0, 2)" and rows[0]["wording"] == "color" and rows[0]["stage"] == ""


def test_cli_refuses_final_seed_in_development(tmp_path, capsys):
    log = write_log(tmp_path / "f.jsonl", 9101, [episode("succeeded")])
    assert analyze.main([str(DEV), "--log", str(log), "--out", str(tmp_path)]) == 2
    assert "held out" in capsys.readouterr().err
