"""Trajectory variation: zero offset is the original, the offset changes only the carry height, offsets are
reproducible and bounded, invalid values are rejected, and episodes do not leak into each other.

Runs in the general environment without Isaac Sim. ``isaaclab`` and ``leisaac`` are replaced by small stubs
for the import only, and the IK step is replaced by a "teleport" that puts the end effector on its target, so
the state machine's targets (and the variant's measurements) can be compared step by step.
"""

from __future__ import annotations

import importlib
import inspect
import json
import math
import sys
import types
from pathlib import Path
from types import SimpleNamespace

import pytest
import torch

ROOT = Path(__file__).resolve().parents[2]
SIM_SRC = ROOT / "packages" / "simulator" / "src"
if str(SIM_SRC) not in sys.path:
    sys.path.insert(0, str(SIM_SRC))

ORIGINAL_MOD = "simulator.datagen.state_machine.cutlery_arrangement"
VARIANT_MOD = "simulator.datagen.state_machine.variants.trajectory_variation"


def _stub_modules() -> dict[str, types.ModuleType]:
    def _unused(*_a, **_k):  # the teleport below replaces every caller
        raise AssertionError("IK helper called in a unit test")

    def quat_from_euler_xyz(roll, pitch, yaw):
        return torch.stack([torch.ones_like(yaw), roll, pitch, yaw], dim=-1)

    math_mod = types.ModuleType("isaaclab.utils.math")
    for name in ("axis_angle_from_quat", "matrix_from_quat", "quat_apply", "quat_inv", "quat_mul"):
        setattr(math_mod, name, _unused)
    math_mod.quat_from_euler_xyz = quat_from_euler_xyz
    base_mod = types.ModuleType("leisaac.datagen.state_machine.base")
    base_mod.StateMachineBase = object
    mods = {"isaaclab.utils.math": math_mod, "leisaac.datagen.state_machine.base": base_mod}
    for name in ("isaaclab", "isaaclab.utils", "leisaac", "leisaac.datagen", "leisaac.datagen.state_machine"):
        mods[name] = types.ModuleType(name)
    return mods


@pytest.fixture(scope="module")
def mods():
    """(original module, variant module), imported with stubs that are removed again afterwards."""
    saved = dict(sys.modules)
    try:
        try:
            importlib.import_module("isaaclab.utils.math")
            importlib.import_module("leisaac.datagen.state_machine.base")
        except ImportError:
            sys.modules.update(_stub_modules())
        for name in (ORIGINAL_MOD, VARIANT_MOD):
            sys.modules.pop(name, None)
        yield importlib.import_module(ORIGINAL_MOD), importlib.import_module(VARIANT_MOD)
    finally:
        sys.modules.clear()
        sys.modules.update(saved)


# ---------------------------------------------------------------- a minimal env with a teleporting arm

JOINTS = [f"panda_joint{i}" for i in range(1, 8)] + ["panda_finger_joint1", "panda_finger_joint2"]
ROBOT_ROOT = (6.80, 2.40, 0.78)
PLATE = (6.80, 3.00, 0.80)
FORK = (6.62, 3.05, 0.80)
FAR_KNIFE = (6.92, 3.19, 0.80)  # y 3.17-3.20: the far-knife starts where the team reach cap is active


class _Scene(dict):
    def __init__(self, n):
        super().__init__()
        self.env_origins = torch.zeros(n, 3)

    def update(self, dt=None):  # env.scene.update(dt=...) in setup(); nothing to simulate
        pass


def _body(pos, n):
    return SimpleNamespace(data=SimpleNamespace(
        root_pos_w=torch.tensor(pos).repeat(n, 1), root_quat_w=torch.tensor([1.0, 0, 0, 0]).repeat(n, 1)))


def make_env(n=2, seed=1001):
    robot = SimpleNamespace(
        is_fixed_base=True,
        find_bodies=lambda name: ([0], [name]),
        write_joint_state_to_sim=lambda **_: None,
        data=SimpleNamespace(
            joint_names=list(JOINTS),
            root_pos_w=torch.tensor(ROBOT_ROOT).repeat(n, 1),
            root_quat_w=torch.tensor([1.0, 0, 0, 0]).repeat(n, 1),
            body_pos_w=torch.tensor([6.80, 2.80, 1.20]).repeat(n, 1, 1),
        ),
    )
    scene = _Scene(n)
    dict.update(scene, {"robot": robot, "plate": _body(PLATE, n), "fork": _body(FORK, n), "knife": _body(FAR_KNIFE, n)})
    return SimpleNamespace(num_envs=n, device="cpu", cfg=SimpleNamespace(seed=seed), scene=scene,
                           sim=SimpleNamespace(step=lambda render=False: None), physics_dt=1 / 120)


def _teleport(self, env, target_pos_w, target_quat_w, gripper_cmd):
    env.scene["robot"].data.body_pos_w[:, 0, :] = target_pos_w
    return torch.cat([target_pos_w, target_quat_w, gripper_cmd], dim=-1)


def run_episode(sm, env, max_steps=5000):
    """One full episode; returns (actions (T, n, 8), phase index per step)."""
    actions, phases = [], []
    for _ in range(max_steps):
        if sm.is_episode_done:
            break
        phases.append(sm._event % 7)
        sm.pre_step(env)
        actions.append(sm.get_action(env))
        sm.advance()
    assert sm.is_episode_done
    return torch.stack(actions), phases


def build(mods, cls_name, *args, n=2, seed=1001, monkeypatch=None, **kwargs):
    original, variant = mods
    cls = getattr(original, cls_name) if cls_name == "CutleryArrangementStateMachine" else getattr(variant, cls_name)
    monkeypatch.setattr(original.CutleryArrangementStateMachine, "_joint_position_franka_action", _teleport)
    env = make_env(n, seed)
    sm = cls(*args, **kwargs)
    sm.setup(env)
    sm.reset()
    return sm, env


ORIG = "CutleryArrangementStateMachine"
VAR = "TrajectoryVariationStateMachine"


# ---------------------------------------------------------------- equivalence and the one change


def test_zero_offset_reproduces_the_original_exactly(mods, monkeypatch):
    torch.manual_seed(7)
    sm0, env0 = build(mods, ORIG, monkeypatch=monkeypatch)
    ref, _ = run_episode(sm0, env0)
    ref_next = torch.rand(5)

    torch.manual_seed(7)
    sm1, env1 = build(mods, VAR, monkeypatch=monkeypatch)
    assert sm1.is_identity
    out, _ = run_episode(sm1, env1)
    assert torch.equal(out, ref)
    assert torch.equal(torch.rand(5), ref_next)  # same global draws: start positions would not shift


@pytest.mark.parametrize("offset", [-0.05, -0.02, 0.01, 0.03])
def test_fixed_offset_changes_only_the_lift_and_transport_height(mods, monkeypatch, offset):
    torch.manual_seed(11)
    sm0, env0 = build(mods, ORIG, monkeypatch=monkeypatch)
    ref, phases = run_episode(sm0, env0)

    torch.manual_seed(11)
    sm1, env1 = build(mods, VAR, offset, offset, monkeypatch=monkeypatch)
    out, phases1 = run_episode(sm1, env1)
    assert phases1 == phases  # same timeline, same number of steps

    diff = out - ref
    in_offset_phase = torch.tensor([p in (3, 4) for p in phases])
    assert torch.allclose(diff[in_offset_phase][..., 2], torch.full_like(diff[in_offset_phase][..., 2], offset),
                          atol=1e-6)
    assert torch.count_nonzero(diff[~in_offset_phase]) == 0  # approach, grasp, release, retreat untouched
    assert torch.count_nonzero(diff[..., [0, 1, 3, 4, 5, 6, 7]]) == 0  # x, y (reach cap), yaw and gripper


def test_reach_cap_still_holds_in_the_lift(mods, monkeypatch):
    original, _ = mods
    sm, env = build(mods, VAR, 0.03, 0.03, monkeypatch=monkeypatch)
    out, phases = run_episode(sm, env)
    lift = torch.tensor([p == 3 for p in phases])
    assert (out[lift][..., 1] <= ROBOT_ROOT[1] + original._LIFT_MAX_FORWARD_M + 1e-6).all()


def test_sampled_offsets_never_touch_the_global_generator(mods, monkeypatch):
    torch.manual_seed(3)
    sm0, env0 = build(mods, ORIG, monkeypatch=monkeypatch)
    run_episode(sm0, env0)
    ref_next = torch.rand(5)

    torch.manual_seed(3)
    sm1, env1 = build(mods, VAR, -0.05, 0.03, monkeypatch=monkeypatch)
    run_episode(sm1, env1)
    assert torch.equal(torch.rand(5), ref_next)


# ---------------------------------------------------------------- sampling


def _offsets_over_episodes(sm, env, episodes):
    out = []
    for _ in range(episodes):
        sm.get_action(env)
        out.append(sm.episode_info()["lift_offset_m"])
        sm.reset()
    return out


def test_offsets_are_reproducible_bounded_and_vary(mods, monkeypatch):
    a, env_a = build(mods, VAR, -0.04, 0.03, n=4, seed=2001, monkeypatch=monkeypatch)
    b, env_b = build(mods, VAR, -0.04, 0.03, n=4, seed=2001, monkeypatch=monkeypatch)
    c, env_c = build(mods, VAR, -0.04, 0.03, n=4, seed=2002, monkeypatch=monkeypatch)
    oa, ob, oc = (_offsets_over_episodes(s, e, 5) for s, e in ((a, env_a), (b, env_b), (c, env_c)))
    assert oa == ob
    assert oa != oc
    flat = [v for ep in oa for v in ep]
    assert all(-0.04 <= v <= 0.03 for v in flat)
    assert len({tuple(ep) for ep in oa}) == 5  # a new draw every episode
    assert len(set(oa[0])) == 4  # and per env


def test_offsets_do_not_depend_on_global_torch_state(mods, monkeypatch):
    torch.manual_seed(0)
    a, env_a = build(mods, VAR, -0.05, 0.03, n=3, seed=5, monkeypatch=monkeypatch)
    torch.manual_seed(999)
    b, env_b = build(mods, VAR, -0.05, 0.03, n=3, seed=5, monkeypatch=monkeypatch)
    assert _offsets_over_episodes(a, env_a, 3) == _offsets_over_episodes(b, env_b, 3)


def test_equal_bounds_give_one_fixed_offset(mods, monkeypatch):
    sm, env = build(mods, VAR, 0.02, 0.02, n=3, monkeypatch=monkeypatch)
    for ep in _offsets_over_episodes(sm, env, 3):
        assert ep == [0.02, 0.02, 0.02]


# ---------------------------------------------------------------- parameters


@pytest.mark.parametrize(
    "kwargs, match",
    [
        ({"lift_offset_low_m": -0.06}, "outside the allowed range"),
        ({"lift_offset_high_m": 0.031}, "outside the allowed range"),
        ({"lift_offset_high_m": 0.05}, "outside the allowed range"),
        ({"lift_offset_low_m": 0.02, "lift_offset_high_m": 0.01}, "must not exceed"),
        ({"lift_offset_high_m": True}, "must be a number"),
        ({"lift_offset_high_m": "0.02"}, "must be a number"),
        ({"lift_offset_high_m": None}, "must be a number"),
        ({"lift_offset_high_m": math.nan}, "must be finite"),
        ({"lift_offset_low_m": -math.inf}, "must be finite"),
    ],
)
def test_invalid_parameters_are_rejected(mods, kwargs, match):
    _, variant = mods
    with pytest.raises(ValueError, match=match):
        variant.TrajectoryVariationStateMachine(**kwargs)


def test_unknown_parameter_is_rejected(mods):
    _, variant = mods
    with pytest.raises(TypeError):
        variant.TrajectoryVariationStateMachine(lift_offset_m=0.02)


def test_limits_accept_their_edges_and_integers(mods):
    _, variant = mods
    low, high = variant.LIFT_OFFSET_LIMITS_M
    sm = variant.TrajectoryVariationStateMachine(lift_offset_low_m=low, lift_offset_high_m=high)
    assert (sm.lift_offset_low_m, sm.lift_offset_high_m) == (low, high)
    assert variant.TrajectoryVariationStateMachine(0, 0).is_identity


def test_registration_data_matches_the_class(mods):
    _, variant = mods
    params = inspect.signature(variant.TrajectoryVariationStateMachine.__init__).parameters
    assert set(variant.PARAMETERS) == set(params) - {"self"}
    for name, spec in variant.PARAMETERS.items():
        assert (spec["low"], spec["high"]) == variant.LIFT_OFFSET_LIMITS_M
        assert spec["default"] == params[name].default == 0.0
    assert variant.TrajectoryVariationStateMachine.POLICY_NAME == "trajectory_variation"


# ---------------------------------------------------------------- logging and reset isolation


def test_episode_info_is_json_and_measures_the_carry(mods, monkeypatch):
    sm0, env0 = build(mods, VAR, monkeypatch=monkeypatch)
    run_episode(sm0, env0)
    base = sm0.episode_info()
    sm1, env1 = build(mods, VAR, 0.03, 0.03, monkeypatch=monkeypatch)
    run_episode(sm1, env1)
    info = sm1.episode_info()

    json.dumps(info)
    assert info["policy"] == "trajectory_variation"
    assert info["lift_offset_m"] == [0.03, 0.03]
    assert info["rng_episode"] == 0 and isinstance(info["rng_seed"], int)
    for key in ("peak_ee_z_m", "transport_end_ee_z_m", "carry_path_m"):
        assert set(info[key]) == {"fork", "knife"}
    for obj in ("fork", "knife"):
        for z0, z1 in zip(base["peak_ee_z_m"][obj], info["peak_ee_z_m"][obj]):
            assert z1 == pytest.approx(z0 + 0.03, abs=2e-4)
        for z0, z1 in zip(base["transport_end_ee_z_m"][obj], info["transport_end_ee_z_m"][obj]):
            assert z1 == pytest.approx(z0 + 0.03, abs=2e-4)
        assert all(p > 0 for p in info["carry_path_m"][obj])


def test_reset_clears_the_episode_and_draws_anew(mods, monkeypatch):
    sm, env = build(mods, VAR, -0.05, 0.03, n=2, monkeypatch=monkeypatch)
    run_episode(sm, env)
    first = sm.episode_info()
    sm.reset()
    cleared = sm.episode_info()
    assert cleared["lift_offset_m"] is None and cleared["peak_ee_z_m"] == {} and cleared["carry_path_m"] == {}
    assert cleared["transport_end_ee_z_m"] == {}
    assert cleared["rng_episode"] == 1
    assert not sm.is_episode_done and sm._event == 0 and sm._current_object_idx == 0
    run_episode(sm, env)
    second = sm.episode_info()
    assert second["lift_offset_m"] != first["lift_offset_m"]
    assert set(second["peak_ee_z_m"]) == {"fork", "knife"}


def test_offset_needs_setup_only_when_sampling(mods):
    _, variant = mods
    env = make_env(2)
    with pytest.raises(RuntimeError, match="setup"):
        variant.TrajectoryVariationStateMachine(-0.01, 0.01)._sample_offsets(2, "cpu")
    fixed = variant.TrajectoryVariationStateMachine(0.01, 0.01)._sample_offsets(2, "cpu")
    assert fixed.tolist() == pytest.approx([0.01, 0.01])
    variant.TrajectoryVariationStateMachine().reset()  # reset before setup is harmless
    assert env.num_envs == 2
