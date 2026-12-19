"""diagnose_rollout.Tracker against a fake two-env scene (no simulator)."""

from types import SimpleNamespace as NS

import torch

from scripts.team.diagnose_rollout import Tracker


class FakeScene(dict):
    def keys(self):  # noqa: D102 - the tracker checks for ee_frame like InteractiveScene.keys()
        return list(super().keys())


def _env():
    n = 2
    obj = lambda xyz: NS(data=NS(root_pos_w=torch.tensor([xyz] * n, dtype=torch.float32)))  # noqa: E731
    scene = FakeScene(fork=obj([7.05, 3.05, 0.75]), knife=obj([6.95, 3.15, 0.75]), plate=obj([7.0, 2.9, 0.744]),
                      ee_frame=NS(data=NS(target_pos_w=torch.tensor([[[7.0, 2.8, 1.0]] * 3] * n))),
                      robot=NS(data=NS(joint_pos=torch.zeros(n, 9))))
    cfg = NS(terminations=NS(success=NS(params={"side_offset": 0.12, "half_size": 0.05})))
    return NS(scene=scene, cfg=cfg, num_envs=n, device="cpu", step_dt=1 / 60)


def test_stages_ends_and_path():
    env = _env()
    t = Tracker(env)
    t.start(10, obs={"policy": {"front": torch.zeros(2, 4, 4, 3, dtype=torch.uint8)}})
    no = torch.tensor([False, False])
    knife = env.scene["knife"].data.root_pos_w
    hand = env.scene["ee_frame"].data.target_pos_w
    for step in range(1, 61):
        hand[1, 0] = knife[1] + torch.tensor([0.0, 0.0, 0.01])  # env 1: TCP at the knife
        if step == 20:
            knife[1] = torch.tensor([7.12, 2.9, 0.80])  # env 1: knife carried into its square
        t.after_step(no, torch.tensor([step == 60, False]), obs={"policy": {"front": torch.zeros(2, 4, 4, 3)}})
    r0, r1 = t.record(0), t.record(1)
    assert r0["end_step"] == 60 and not r0["terminated"]
    assert r0["objects"]["knife"]["stage"] == "not_reached" and r0["objects"]["fork"]["stage"] == "not_reached"
    assert r1["objects"]["knife"]["stage"] == "placed" and r1["objects"]["knife"]["in_target"]
    assert r1["objects"]["knife"]["first_move_s"] == round(20 / 60, 2) and r1["objects"]["knife"]["max_lift_m"] > 0.04
    assert r1["objects"]["knife"]["min_hand_dist_m"] <= 0.011
    assert len(r0["tcp_path_rel_plate"]) == 1 and len(r1["tcp_path_rel_plate"]) == 2  # env 0 ended at step 60
    assert r0["objects"]["knife"]["start_rel_plate"] == [-0.05, 0.25, 0.006]
    assert len(r0["joints_end"]) == 9
    assert r0["objects"]["knife"]["placed_s"] is None and r0["objects"]["knife"]["moved_after_placed_m"] is None
    assert r1["objects"]["knife"]["placed_s"] is None  # carried at 0.80 m, never set down


def test_moved_after_placed():
    env = _env()
    t = Tracker(env)
    t.start(0)
    no = torch.tensor([False, False])
    knife = env.scene["knife"].data.root_pos_w
    for step in range(1, 41):
        if step == 10:
            knife[0] = torch.tensor([7.12, 2.9, 0.752])  # env 0: knife set down in its square (within 1 cm of start z)
        if step == 20:
            knife[0] = torch.tensor([7.10, 2.96, 0.83])  # levered up and 6.3 cm along the plane
        if step == 30:
            knife[0] = torch.tensor([7.11, 2.92, 0.75])  # dropped back inside the square
        t.after_step(no, torch.tensor([step == 40, step == 40]))
    r0, r1 = t.record(0), t.record(1)
    k = r0["objects"]["knife"]
    assert k["placed_s"] == round(10 / 60, 2) and k["stage"] == "placed"
    assert abs(k["moved_after_placed_m"] - ((0.02 ** 2 + 0.06 ** 2) ** 0.5)) < 1e-3
    assert r1["objects"]["knife"]["placed_s"] is None


def test_gripper_miss_then_regrasp():
    env = _env()
    t = Tracker(env)
    t.start(0)
    no = torch.tensor([False, False])
    knife = env.scene["knife"].data.root_pos_w
    act = torch.ones(2, 8)
    for step in range(1, 401):
        act[:, 7] = 1.0
        if 10 <= step < 40 or step >= 200:
            act[0, 7] = -1.0  # env 0: close on air at 10, re-open at 40, close again at 200
        if step == 210:
            knife[0] = torch.tensor([6.95, 3.15, 0.80])  # env 0: the second close lifts the knife
        if step == 300:
            knife[0] = torch.tensor([7.12, 2.9, 0.752])  # still closed inside the square: held, not set down
        t.after_step(no, torch.tensor([step == 400, step == 400]), actions=act)
    g0, g1 = t.record(0)["gripper"], t.record(1)["gripper"]
    assert g0 == {"closes": 2, "misses": 1, "regrasp": True}
    assert g1 == {"closes": 0, "misses": 0, "regrasp": False}
    assert t.record(0)["objects"]["knife"]["placed_s"] is None  # never released


def test_pop_temporal_ensemble_coeff():
    from scripts.team import diagnose_rollout as dr
    argv = ["rollout.py", "--policy_type=lerobot-act", "--temporal_ensemble_coeff=0.01", "--seed=7101"]
    assert dr.pop_temporal_ensemble_coeff(argv) == 0.01
    assert argv == ["rollout.py", "--policy_type=lerobot-act", "--seed=7101"]  # rollout.py never sees the flag
    assert dr.pop_temporal_ensemble_coeff(argv) is None
