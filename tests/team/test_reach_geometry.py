from scripts.team.reach_geometry import episode_geometry, summarize


def _ep(i, knife_x, hand_x, fork_z, success):
    knife = {"start_rel_plate": [knife_x, 0.25, 0.0], "stage": "placed", "placed_s": 10.0}
    fork = {"start_rel_plate": [0.05, 0.15, 0.0], "stage": "lifted" if success else "not_reached"}
    path = [[hand_x, 0.25, 0.01]] * 20 + [[0.05, 0.15, fork_z]] * 21  # knife phase, then over the fork
    return {"episode": i, "status": "succeeded" if success else "failed", "end_s": 40.0,
            "objects": {"knife": knife, "fork": fork}, "tcp_path_rel_plate": path}


def test_fixed_reach_and_hover():
    eps = [_ep(0, -0.08, -0.07, 0.009, True), _ep(1, -0.03, -0.07, 0.08, False), _ep(2, -0.05, -0.07, 0.09, False)]
    s = summarize([episode_geometry(e) for e in eps])
    assert s["knife_slope_x"] == 0.0  # hand goes to the same x wherever the knife is
    assert s["fork_fail_after_knife"] == 2 and s["fork_fail_hovering"] == 2
    assert s["fork_success_min_z_median"] == 0.009
