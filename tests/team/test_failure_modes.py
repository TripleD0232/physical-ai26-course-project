"""failure_modes.py on synthetic evaluate.py --diagnose outputs (no simulator)."""

import json

from scripts.team import failure_modes as fm


def _obj(stage, offset=(0.4, 0.0), first_move=1.0):
    return {"stage": stage, "in_target": stage == "placed", "target_offset_m": list(offset), "min_hand_dist_m": 0.02,
            "max_lift_m": 0.05 if stage in ("lifted", "placed") else 0.0, "first_move_s": first_move, "moved_m": 0.1}


def _manifest(tmp_path, name, outcomes):
    d = tmp_path / name
    d.mkdir()
    log = [{"type": "header", "seed": 7101}]
    diag = [{"type": "header", "side_offset_m": 0.12, "half_size_m": 0.05, "hand_point": "tcp"}]
    for ep, (status, fork, knife) in enumerate(outcomes):
        log.append({"type": "episode", "episode": ep, "status": status,
                    "factors": {"object_position": {"fork": [7.01, 3.09, 0.75], "knife": [6.95, 3.15, 0.75]},
                                "lighting": {"rect_light": [3000.0, 6000.0]}},
                    "instruction": "place the pink object on the left and the knife on the right of the plate."})
        diag.append({"type": "episode", "episode": ep, "status": status, "end_step": 10, "end_s": 12.0,
                     "terminated": status == "succeeded", "plate_drift_m": 0.03 if ep == 0 else 0.0,
                     "objects": {"fork": fork, "knife": knife}})
    (d / "rollout_seed7101.jsonl").write_text("\n".join(json.dumps(r) for r in log) + "\n")
    (d / "diagnostics_seed7101.jsonl").write_text("\n".join(json.dumps(r) for r in diag) + "\n")
    m = {"runs": [{"seed": 7101, "rollout_log_copy": "rollout_seed7101.jsonl",
                   "diagnostics_copy": "diagnostics_seed7101.jsonl"}]}
    (d / "manifest.json").write_text(json.dumps(m))
    return d / "manifest.json"


def test_stages_patterns_and_common_failures(tmp_path):
    a = _manifest(tmp_path, "a", [("succeeded", _obj("placed", (0, 0)), _obj("placed", (0, 0))),
                                  ("failed", _obj("lifted", (0.06, 0.0)), _obj("not_reached")),
                                  ("failed", _obj("placed", (0, 0)), _obj("reached"))])
    b = _manifest(tmp_path, "b", [("failed", _obj("reached"), _obj("not_reached")),
                                  ("failed", _obj("lifted", (0.24, 0.0)), _obj("not_reached")),
                                  ("succeeded", _obj("placed", (0, 0)), _obj("placed", (0, 0)))])
    out = tmp_path / "out"
    assert fm.main(["--manifest", f"a={a}", "--manifest", f"b={b}", "--out", str(out)]) == 0
    rep = json.loads((out / "failure_modes.json").read_text())
    sa, sb = rep["checkpoints"]
    assert (sa["succeeded"], sa["failed"]) == (1, 2)
    assert sa["stage_counts_failed"]["fork"]["lifted"] == 1 and sa["stage_counts_failed"]["knife"]["not_reached"] == 1
    assert sa["plate_drift_over_2cm"] == 1 and len(sa["near_misses"]) == 1
    assert sb["swapped"] == 1  # fork 0.24 m along +x from its square = inside the knife's square
    assert sa["by_factor"]["wording"]["mixed"] == {"n": 3, "failed": 2, "fork_lifted": 1, "fork_placed": 1,
                                                   "knife_not_reached": 1, "knife_reached": 1}
    c = rep["common"]
    assert c["failed_by_all"] == 1 and c["solved_by_any"] == 2 and c["rows"][0]["episode"] == 1
    assert "fork lifted / knife not_reached" in (out / "failure_modes.md").read_text()


def test_third_cuts_ranges():
    assert [fm.third(v, 0.0, 3.0) for v in (0.0, 1.5, 2.99, 3.0)] == ["low", "mid", "high", "high"]


def test_old_hand_origin_logs_use_object_motion():
    ep = {"geometry": {"move_m": 0.01}, "diag": {"objects": {
        "fork": {**_obj("not_reached"), "moved_m": 0.03}, "knife": {**_obj("reached"), "moved_m": 0.0}}}}
    assert fm.stage(ep, "fork") == "reached" and fm.stage(ep, "knife") == "not_reached"
    ep["geometry"]["hand_point"] = "tcp"
    assert fm.stage(ep, "fork") == "not_reached" and fm.stage(ep, "knife") == "reached"


def test_figures_render(tmp_path):
    from scripts.team import failure_figures as ff

    a = _manifest(tmp_path, "a", [("succeeded", _obj("placed", (0, 0)), _obj("placed", (0, 0))),
                                  ("failed", _obj("lifted"), _obj("not_reached"))])
    out = tmp_path / "fig"
    assert ff.main(["--manifest", f"a={a}", "--out", str(out)]) == 0
    assert (out / "progress.png").is_file() and (out / "knife_progress_by_cell.png").is_file()
    eps = fm.load_run(a)
    assert [ff.level(e) for e in eps] == [5, 2]


def test_disturbed_after_placed():
    def ep(status, knife_after):
        knife = {**_obj("placed"), "placed_s": None if knife_after is None else 8.0, "moved_after_placed_m": knife_after}
        return {"episode": len(eps), "status": status,
                "diag": {"objects": {"fork": {**_obj("lifted"), "placed_s": None, "moved_after_placed_m": None},
                                     "knife": knife}}}
    eps = []
    for status, after in (("succeeded", 0.004), ("failed", 0.07), ("succeeded", 0.03), ("failed", None)):
        eps.append(ep(status, after))
    d = fm.disturbed_after_placed(eps)
    assert d["knife"] == {"placed": 3, "moved": 2, "moved_episodes": [1, 2], "moved_and_failed": 1}
    assert d["fork"]["placed"] == 0
    assert fm.disturbed_after_placed([{"diag": {"objects": {"knife": _obj("placed")}}}]) is None  # older logs


def test_funnel_is_nested():
    def ep(status, knife, fork):
        return {"status": status, "geometry": {"hand_point": "tcp"},
                "diag": {"objects": {"knife": _obj(knife), "fork": _obj(fork)}}}
    eps = [ep("succeeded", "placed", "placed"), ep("failed", "placed", "reached"), ep("failed", "placed", "not_reached"),
           ep("failed", "lifted", "reached"), ep("failed", "not_reached", "lifted")]
    assert fm.funnel(eps) == {"episodes": 5, "knife_lifted": 4, "knife_placed": 3, "fork_reached": 2, "succeeded": 1}


def test_funnel_counts_in_target_as_placed():
    knife = {**_obj("off_table"), "in_target": True}  # resting in its square, but read as off_table on another GPU
    ep = {"status": "failed", "geometry": {"hand_point": "tcp"}, "diag": {"objects": {"knife": knife, "fork": _obj("reached")}}}
    f = fm.funnel([ep])
    assert f["knife_lifted"] == 1 and f["knife_placed"] == 1 and f["fork_reached"] == 1
