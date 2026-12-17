"""Sequence variation: "original" is the original step for step, the reversed order swaps the utensils but never
their destinations, each utensil is attempted exactly once, bad orders are rejected, and episodes do not leak.

Runs in the general environment without Isaac Sim. ``isaaclab`` and ``leisaac`` are replaced by small stubs for
the import only. The IK step is replaced by a "teleport" that puts the end effector on its target, and a closed
gripper carries the utensil it holds, so targets, placements and the log can be checked over whole episodes.
"""

from __future__ import annotations

import importlib
import inspect
import json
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

from simulator.datagen import selection as sel

ORIGINAL_MOD = "simulator.datagen.state_machine.cutlery_arrangement"
VARIANT_MOD = "simulator.datagen.state_machine.variants.sequence_variation"


def _stub_modules() -> dict[str, types.ModuleType]:
    def _unused(*_a, **_k):  # the teleport below replaces every caller
        raise AssertionError("IK helper called in a unit test")

    math_mod = types.ModuleType("isaaclab.utils.math")
    for name in ("axis_angle_from_quat", "matrix_from_quat", "quat_apply", "quat_inv", "quat_mul"):
        setattr(math_mod, name, _unused)
    math_mod.quat_from_euler_xyz = lambda roll, pitch, yaw: torch.stack([torch.ones_like(yaw), roll, pitch, yaw], -1)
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


# ---------------------------------------------------------------- a minimal env

JOINTS = [f"panda_joint{i}" for i in range(1, 8)] + ["panda_finger_joint1", "panda_finger_joint2"]
ROBOT_ROOT = (7.0, 2.4, 0.6)
PLATE = (7.0, 2.9, 0.744)
FORK = (7.05, 3.05, 0.75)
KNIFE = (6.95, 3.15, 0.75)
FAR_KNIFE = (6.92, 3.19, 0.75)  # y 3.17-3.20: the starts where the team reach cap is active
PHASES = 7
HALF_STEPS = 725


class _Scene(dict):
    env_origins = None

    def update(self, dt=None):
        pass


def _body(pos, n):
    return SimpleNamespace(data=SimpleNamespace(
        root_pos_w=torch.tensor(pos).repeat(n, 1), root_quat_w=torch.tensor([1.0, 0, 0, 0]).repeat(n, 1)))


def make_env(n=2, knife=KNIFE):
    robot = SimpleNamespace(
        is_fixed_base=True,
        find_bodies=lambda name: ([0], [name]),
        write_joint_state_to_sim=lambda **_: None,
        data=SimpleNamespace(
            joint_names=list(JOINTS),
            root_pos_w=torch.tensor(ROBOT_ROOT).repeat(n, 1),
            root_quat_w=torch.tensor([1.0, 0, 0, 0]).repeat(n, 1),
            body_pos_w=torch.tensor([7.0, 2.8, 1.2]).repeat(n, 1, 1),
        ),
    )
    scene = _Scene(robot=robot, plate=_body(PLATE, n), fork=_body(FORK, n), knife=_body(knife, n))
    scene.env_origins = torch.zeros(n, 3)
    return SimpleNamespace(num_envs=n, device="cpu", cfg=SimpleNamespace(seed=1001), scene=scene,
                           sim=SimpleNamespace(step=lambda render=False: None), physics_dt=1 / 120)


def _teleport(self, env, target_pos_w, target_quat_w, gripper_cmd):
    """Put the hand on its target; a hand that is closed near a utensil carries it along."""
    ee = env.scene["robot"].data.body_pos_w[:, 0, :]
    move = torch.clamp(target_pos_w - ee, -0.018, 0.018)
    if (gripper_cmd < 0).all():
        for name in ("fork", "knife"):
            body = env.scene[name].data.root_pos_w
            near = torch.linalg.norm(ee[:, :2] - body[:, :2], dim=1) < 0.04
            near &= (ee[:, 2] - body[:, 2]) < 0.11
            body += move * near[:, None]
    ee += move
    return torch.cat([target_pos_w, target_quat_w, gripper_cmd], dim=-1)


def build(mods, monkeypatch, order=None, **env_kwargs):
    """The original when ``order`` is None, otherwise the variant with that order."""
    original, variant = mods
    monkeypatch.setattr(original.CutleryArrangementStateMachine, "_joint_position_franka_action", _teleport)
    env = make_env(**env_kwargs)
    sm = original.CutleryArrangementStateMachine() if order is None else variant.SequenceVariationStateMachine(order)
    sm.setup(env)
    sm.reset()
    return sm, env


def run_episode(sm, env, steps=5000):
    actions = []
    for _ in range(steps):
        if sm.is_episode_done:
            break
        sm.pre_step(env)
        actions.append(sm.get_action(env))
        sm.advance()
    return torch.stack(actions)


# ---------------------------------------------------------------- order


def test_the_original_handles_the_knife_first_and_the_variant_reverses_it(mods):
    original, variant = mods
    assert original._PICK_ORDER == ("knife", "fork") and original._PLACE_X_SIGNS == (1.0, -1.0)
    assert variant.SequenceVariationStateMachine("original").sequence == (("knife", 1.0), ("fork", -1.0))
    assert variant.SequenceVariationStateMachine().sequence == (("fork", -1.0), ("knife", 1.0))


@pytest.mark.parametrize("knife", [KNIFE, FAR_KNIFE])
def test_original_order_is_the_original_step_for_step(mods, monkeypatch, knife):
    torch.manual_seed(7)
    ref = run_episode(*build(mods, monkeypatch, None, knife=knife))
    ref_next = torch.rand(5)
    torch.manual_seed(7)
    out = run_episode(*build(mods, monkeypatch, "original", knife=knife))
    assert torch.equal(out, ref)
    assert torch.equal(torch.rand(5), ref_next)


def test_both_orders_leave_the_global_generator_in_the_same_state(mods, monkeypatch):
    """So the next reset samples the same start positions: runs with one seed stay paired."""
    states = []
    for order in (None, "reverse_original"):
        torch.manual_seed(3)
        run_episode(*build(mods, monkeypatch, order))
        states.append(torch.get_rng_state())
    assert torch.equal(*states)


@pytest.mark.parametrize("knife", [KNIFE, FAR_KNIFE])
@pytest.mark.parametrize("order", ["original", "reverse_original"])
def test_destinations_never_swap(mods, monkeypatch, order, knife):
    sm, env = build(mods, monkeypatch, order, knife=knife)
    out = run_episode(sm, env)
    place_x = {name: PLATE[0] + sign * mods[0]._PLACE_OFFSET for name, sign in (("fork", -1), ("knife", +1))}
    for half, (name, _) in enumerate(sm.sequence):
        release = out[(half + 1) * HALF_STEPS - 51]  # last step of the lower-to-release phase
        assert release[:, 0].tolist() == pytest.approx([place_x[name]] * 2, abs=1e-5)
        at = env.scene[name].data.root_pos_w
        assert at[:, 0].tolist() == pytest.approx([place_x[name]] * 2, abs=0.03)
    assert sm.success_mask(env).tolist() == [True, True]


def test_each_utensil_keeps_its_own_grasp_and_place_targets(mods, monkeypatch):
    """Phases 1-2 (approach, grasp) and 4-6 (place) aim at the same points in either order; only the half differs."""
    monkeypatch.setattr(mods[0], "_GRIPPER_DOWN_YAW_OFFSET_RANGE", (0.0, 0.0))  # compare without the random jitter
    runs = {order: build(mods, monkeypatch, order) for order in ("original", "reverse_original")}
    outs = {order: run_episode(*run) for order, run in runs.items()}
    phase_of = [p for p, n in enumerate(mods[0]._PHASE_DURATIONS_PER_OBJECT) for _ in range(n)]
    assert len(phase_of) == HALF_STEPS
    fixed = torch.tensor([p in (1, 2, 4, 5, 6) for p in phase_of])
    for name in ("fork", "knife"):
        parts = []
        for order, out in outs.items():
            half = [n for n, _ in runs[order][0].sequence].index(name)
            parts.append(out[half * HALF_STEPS : (half + 1) * HALF_STEPS][fixed])
        assert torch.allclose(*parts, atol=1e-5)


def test_reach_cap_still_holds_for_a_far_knife_in_the_second_half(mods, monkeypatch):
    sm, env = build(mods, monkeypatch, "reverse_original", knife=FAR_KNIFE)
    out = run_episode(sm, env)
    lift = out[HALF_STEPS + 330 : HALF_STEPS + 490]
    cap = ROBOT_ROOT[1] + mods[0]._LIFT_MAX_FORWARD_M
    assert FAR_KNIFE[1] > cap
    assert (lift[..., 1] <= cap + 1e-6).all()


# ---------------------------------------------------------------- log


def test_each_utensil_is_attempted_exactly_once(mods, monkeypatch):
    sm, env = build(mods, monkeypatch, "reverse_original")
    out = run_episode(sm, env)
    closed = out[:, 0, -1] < 0
    assert int((closed[1:] & ~closed[:-1]).sum()) == 2
    info = sm.episode_info()
    json.dumps(info)
    assert info["policy"] == "sequence_variation" and info["order"] == "reverse_original"
    assert info["sequence"] == ["fork", "knife"]
    assert [(h["object"], h["place_side"], h["gripper_closings"]) for h in info["halves"]] == [
        ("fork", "-x", 1), ("knife", "+x", 1)]


def test_log_measures_the_lift_and_the_interference(mods, monkeypatch):
    sm, env = build(mods, monkeypatch, "reverse_original")
    while not sm.is_episode_done:
        sm.get_action(env)
        if sm._event == PHASES and sm._step_count == 10:  # someone bumps the placed fork in env 1
            env.scene["fork"].data.root_pos_w[1, 0] += 0.03
        sm.advance()
    first, second = sm.episode_info()["halves"]
    assert first["start_pos"] == [pytest.approx(FORK, abs=1e-4)] * 2
    assert all(v > 0.1 for v in first["lifted_m"] + second["lifted_m"])
    assert first["others_moved_xy_m"] == {"knife": [0.0, 0.0], "plate": [0.0, 0.0]}
    assert second["others_moved_xy_m"] == {"fork": [0.0, pytest.approx(0.03, abs=1e-4)], "plate": [0.0, 0.0]}


def test_an_empty_grasp_shows_as_not_lifted(mods, monkeypatch):
    sm, env = build(mods, monkeypatch, "reverse_original")
    monkeypatch.setattr(mods[0].CutleryArrangementStateMachine, "_joint_position_franka_action",
                        lambda self, env, pos, quat, grip: torch.cat([pos, quat, grip], dim=-1))
    run_episode(sm, env)
    for half in sm.episode_info()["halves"]:
        assert half["gripper_closings"] == 1 and half["lifted_m"] == [0.0, 0.0]


def test_a_fall_abort_still_logs_the_running_half(mods, monkeypatch):
    sm, env = build(mods, monkeypatch, "reverse_original")
    run_episode(sm, env, steps=HALF_STEPS + 100)
    sm._episode_done = True  # what generate.py does when an object falls
    info = sm.episode_info()
    assert [h["object"] for h in info["halves"]] == ["fork", "knife"]
    assert [h["gripper_closings"] for h in info["halves"]] == [1, 0]
    assert sm.episode_info() == info  # reading twice adds nothing


# ---------------------------------------------------------------- reset and parameters


@pytest.mark.parametrize("stop_after", [40, HALF_STEPS + 350, 5000])
def test_reset_gives_a_clean_episode_in_the_same_order(mods, monkeypatch, stop_after):
    monkeypatch.setattr(mods[0], "_GRIPPER_DOWN_YAW_OFFSET_RANGE", (0.0, 0.0))
    fresh = run_episode(*build(mods, monkeypatch, "reverse_original"))
    sm, env = build(mods, monkeypatch, "reverse_original")
    run_episode(sm, env, steps=stop_after)
    sm.reset()
    assert sm.episode_info()["halves"] == []
    assert not sm.is_episode_done and sm._event == 0 and sm._current_object_idx == 0
    env.scene = make_env().scene  # env.reset()
    assert torch.equal(run_episode(sm, env), fresh)
    assert len(sm.episode_info()["halves"]) == 2


@pytest.mark.parametrize("order", ["fork_first", "", "nearer_first", None, 1, True, ["original"]])
def test_invalid_orders_are_rejected(mods, order):
    with pytest.raises(ValueError, match="is not one of"):
        mods[1].SequenceVariationStateMachine(order=order)


def test_registration_data_fits_the_class_and_the_selector(mods):
    variant = mods[1]
    params = inspect.signature(variant.SequenceVariationStateMachine.__init__).parameters
    assert set(variant.PARAMETERS) == set(params) - {"self"}
    spec = variant.PARAMETERS["order"]
    assert spec["default"] == params["order"].default == "reverse_original"
    assert set(spec["choices"]) <= set(variant.ORDERS)
    entry = sel.PolicyEntry(
        factory=f"{VARIANT_MOD}:SequenceVariationStateMachine",
        tasks=(sel.CUTLERY_TASK,),
        params={"order": sel.ParamSpec(str, default=spec["default"], choices=spec["choices"])},
    )
    assert sel.validate_params("sequence_variation", entry, {}) == {"order": "reverse_original"}
    with pytest.raises(sel.SelectionError, match="not one of"):
        sel.validate_params("sequence_variation", entry, {"order": "original"})
