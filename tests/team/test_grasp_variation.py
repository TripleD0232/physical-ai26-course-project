"""Unit tests for the grasp variation state machine (runs in general env without Isaac Sim)."""

from __future__ import annotations

import math
import sys
import types
from pathlib import Path

import pytest
import torch

ROOT = Path(__file__).resolve().parents[2]
SIM_SRC = ROOT / "packages" / "simulator" / "src"
if str(SIM_SRC) not in sys.path:
    sys.path.insert(0, str(SIM_SRC))

from simulator.datagen import selection as sel  # noqa: E402


def _make_stub_modules() -> dict[str, types.ModuleType]:
    """Minimal pure-PyTorch stubs for isaaclab/leisaac when running outside the simulator env."""

    def quat_apply(quat: torch.Tensor, vec: torch.Tensor) -> torch.Tensor:
        shape = vec.shape
        quat = quat.reshape(-1, 4)
        vec = vec.reshape(-1, 3)
        xyz = quat[:, 1:]
        t = xyz.cross(vec, dim=-1) * 2
        return (vec + quat[:, 0:1] * t + xyz.cross(t, dim=-1)).view(shape)

    def quat_mul(q1: torch.Tensor, q2: torch.Tensor) -> torch.Tensor:
        w1, x1, y1, z1 = q1.unbind(-1)
        w2, x2, y2, z2 = q2.unbind(-1)
        return torch.stack(
            [
                w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
                w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
                w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
                w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
            ],
            dim=-1,
        )

    def quat_inv(q: torch.Tensor) -> torch.Tensor:
        return q * torch.tensor([1.0, -1.0, -1.0, -1.0], device=q.device, dtype=q.dtype)

    def quat_from_euler_xyz(roll: torch.Tensor, pitch: torch.Tensor, yaw: torch.Tensor) -> torch.Tensor:
        cy, sy = torch.cos(yaw * 0.5), torch.sin(yaw * 0.5)
        cp, sp = torch.cos(pitch * 0.5), torch.sin(pitch * 0.5)
        cr, sr = torch.cos(roll * 0.5), torch.sin(roll * 0.5)
        return torch.stack(
            [
                cr * cp * cy + sr * sp * sy,
                sr * cp * cy - cr * sp * sy,
                cr * sp * cy + sr * cp * sy,
                cr * cp * sy - sr * sp * cy,
            ],
            dim=-1,
        )

    def axis_angle_from_quat(q: torch.Tensor) -> torch.Tensor:
        mag = torch.linalg.norm(q[:, 1:], dim=-1, keepdim=True)
        half_angle = torch.atan2(mag, q[:, 0:1])
        scale = torch.where(mag > 1e-6, 2.0 * half_angle / mag.clamp_min(1e-6), torch.full_like(mag, 2.0))
        return q[:, 1:] * scale

    def matrix_from_quat(q: torch.Tensor) -> torch.Tensor:
        w, x, y, z = q.unbind(-1)
        return torch.stack(
            [
                1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w),
                2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w),
                2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y),
            ],
            dim=-1,
        ).reshape(-1, 3, 3)

    math_mod = types.ModuleType("isaaclab.utils.math")
    math_mod.quat_apply = quat_apply
    math_mod.quat_mul = quat_mul
    math_mod.quat_inv = quat_inv
    math_mod.quat_from_euler_xyz = quat_from_euler_xyz
    math_mod.axis_angle_from_quat = axis_angle_from_quat
    math_mod.matrix_from_quat = matrix_from_quat

    base_mod = types.ModuleType("leisaac.datagen.state_machine.base")
    base_mod.StateMachineBase = object

    return {
        "isaaclab": types.ModuleType("isaaclab"),
        "isaaclab.utils": types.ModuleType("isaaclab.utils"),
        "isaaclab.utils.math": math_mod,
        "leisaac": types.ModuleType("leisaac"),
        "leisaac.datagen": types.ModuleType("leisaac.datagen"),
        "leisaac.datagen.state_machine": types.ModuleType("leisaac.datagen.state_machine"),
        "leisaac.datagen.state_machine.base": base_mod,
    }


@pytest.fixture(scope="module")
def grasp_modules():
    """Import cutlery_arrangement and grasp_variation, isolating any stubbed modules."""
    ca_name = "simulator.datagen.state_machine.cutlery_arrangement"
    gv_name = "simulator.datagen.state_machine.variants.grasp_variation"
    saved: dict[str, object] = {}
    injected_stubs = False

    try:
        import isaaclab.utils.math  # noqa: F401
        import leisaac.datagen.state_machine.base  # noqa: F401
    except ImportError:
        injected_stubs = True
        stubs = _make_stub_modules()
        for name in (*stubs.keys(), ca_name, gv_name):
            if name in sys.modules:
                saved[name] = sys.modules[name]
        sys.modules.update(stubs)
        # Drop cached target modules if they had been imported previously so they bind to stubs cleanly.
        sys.modules.pop(ca_name, None)
        sys.modules.pop(gv_name, None)

    import simulator.datagen.state_machine.cutlery_arrangement as ca_mod
    import simulator.datagen.state_machine.variants.grasp_variation as gv_mod

    try:
        yield types.SimpleNamespace(ca=ca_mod, gv=gv_mod)
    finally:
        if injected_stubs:
            for name in (gv_name, ca_name, *_make_stub_modules().keys()):
                if name in saved:
                    sys.modules[name] = saved[name]
                else:
                    sys.modules.pop(name, None)


def _make_env(
    num_envs: int = 1,
    knife_y: float = 3.19,
    fork_y: float = 3.05,
    knife_quat: torch.Tensor | None = None,
    fork_quat: torch.Tensor | None = None,
):
    if knife_quat is None:
        knife_quat = torch.tensor([[0.0, 0.0, 0.0, 1.0]] * num_envs, dtype=torch.float32)
    if fork_quat is None:
        fork_quat = torch.tensor([[1.0, 0.0, 0.0, 0.0]] * num_envs, dtype=torch.float32)

    robot = types.SimpleNamespace(
        is_fixed_base=True,
        data=types.SimpleNamespace(
            root_pos_w=torch.tensor([[7.0, 2.4, 0.6]] * num_envs, dtype=torch.float32),
            root_quat_w=torch.tensor([[0.7071068, 0.0, 0.0, 0.7071068]] * num_envs, dtype=torch.float32),
            body_pos_w=torch.tensor([[[7.0, 2.8, 1.0]]] * num_envs, dtype=torch.float32),
            body_quat_w=torch.tensor([[[0.0, 1.0, 0.0, 0.0]]] * num_envs, dtype=torch.float32),
            joint_names=[f"panda_joint{i}" for i in range(1, 8)] + ["panda_finger_joint1", "panda_finger_joint2"],
            joint_pos=torch.zeros((num_envs, 9), dtype=torch.float32),
            soft_joint_pos_limits=torch.tensor([[[-2.8, 2.8]] * 9] * num_envs, dtype=torch.float32),
        ),
        root_physx_view=types.SimpleNamespace(
            get_jacobians=lambda: torch.eye(6, 7).unsqueeze(0).unsqueeze(0).expand(num_envs, 9, 6, 7).clone()
        ),
    )
    body = lambda pos, quat: types.SimpleNamespace(
        data=types.SimpleNamespace(root_pos_w=pos, root_quat_w=quat)
    )
    scene = {
        "robot": robot,
        "plate": body(
            torch.tensor([[7.0, 2.9, 0.744]] * num_envs, dtype=torch.float32),
            torch.tensor([[1.0, 0.0, 0.0, 0.0]] * num_envs, dtype=torch.float32),
        ),
        "knife": body(torch.tensor([[6.95, knife_y, 0.75]] * num_envs, dtype=torch.float32), knife_quat),
        "fork": body(torch.tensor([[7.05, fork_y, 0.75]] * num_envs, dtype=torch.float32), fork_quat),
    }
    return types.SimpleNamespace(num_envs=num_envs, device=torch.device("cpu"), scene=scene)


def _init_sm(sm):
    sm._ee_body_idx = 0
    sm._jacobi_body_idx = 0
    sm._arm_joint_ids = list(range(7))
    sm._jacobi_joint_ids = list(range(7))
    return sm


def _run_phase_snapshots(ca_mod, sm_cls, env, **kwargs):
    """Run start and end steps of every phase and return ``(sm, snapshots, actions)``."""
    snapshots = []

    class Spy(sm_cls):
        def _joint_position_franka_action(self, env_, target_pos_w, target_quat_w, gripper_cmd):
            snapshots.append(
                (
                    self._event,
                    ca_mod._PICK_ORDER[self._current_object_idx],
                    self._step_count,
                    target_pos_w.clone(),
                )
            )
            return super()._joint_position_franka_action(env_, target_pos_w, target_quat_w, gripper_cmd)

    sm = _init_sm(Spy(**kwargs))
    actions = []
    for dur in ca_mod._PHASE_DURATIONS_PER_OBJECT * len(ca_mod._PICK_ORDER):
        actions.append(sm.get_action(env))
        for _ in range(dur - 1):
            sm.advance()
        actions.append(sm.get_action(env))
        sm.advance()
    return sm, snapshots, actions


def test_valid_params_and_bounds(grasp_modules):
    gv = grasp_modules.gv
    for utensil in ("fork", "knife", "both"):
        assert gv.validate_grasp_params(utensil, 0) == (utensil, 0.0)
        assert gv.validate_grasp_params(utensil, -0.025) == (utensil, -0.025)
        assert gv.validate_grasp_params(utensil, 0.025) == (utensil, 0.025)
        assert gv.validate_grasp_params(utensil, 0.050) == (utensil, 0.050)

    for bad_utensil in ("plate", "", 123, None):
        with pytest.raises(ValueError, match="utensil"):
            gv.validate_grasp_params(bad_utensil, 0.0)

    for bad_offset in (True, False, "0.02", float("nan"), float("inf"), float("-inf"), -0.0251, 0.0501):
        with pytest.raises(ValueError, match="local_handle_offset_m"):
            gv.validate_grasp_params("knife", bad_offset)


def test_handle_axis_world_direction_for_fork_and_knife(grasp_modules):
    gv = grasp_modules.gv
    # Fork spawns at 0 deg yaw (handle along -y); knife spawns at 180 deg yaw (local +y points world -y).
    fork_0 = torch.tensor([[1.0, 0.0, 0.0, 0.0]])
    knife_180 = torch.tensor([[0.0, 0.0, 0.0, 1.0]])
    assert torch.allclose(gv.compute_world_grasp_offset("fork", fork_0, "fork", 0.025), torch.tensor([[0.0, -0.025, 0.0]]))
    assert torch.allclose(
        gv.compute_world_grasp_offset("knife", knife_180, "knife", 0.025), torch.tensor([[0.0, -0.025, 0.0]])
    )

    # +90 deg yaw about z proves local-frame rotation (not hard-coded world axis).
    s = math.sin(math.pi / 4.0)
    c = math.cos(math.pi / 4.0)
    yaw_90 = torch.tensor([[c, 0.0, 0.0, s]])
    assert torch.allclose(
        gv.compute_world_grasp_offset("fork", yaw_90, "both", 0.025),
        torch.tensor([[0.025, 0.0, 0.0]]),
        atol=1e-6,
    )
    assert torch.allclose(
        gv.compute_world_grasp_offset("knife", yaw_90, "both", 0.025),
        torch.tensor([[-0.025, 0.0, 0.0]]),
        atol=1e-6,
    )

    # Negative offset reverses sign; non-targeted or zero offset produces zeros.
    assert torch.allclose(
        gv.compute_world_grasp_offset("knife", knife_180, "knife", -0.020),
        torch.tensor([[0.0, 0.020, 0.0]]),
    )
    assert torch.equal(gv.compute_world_grasp_offset("fork", fork_0, "knife", 0.025), torch.zeros((1, 3)))
    assert torch.equal(gv.compute_world_grasp_offset("knife", knife_180, "both", 0.0), torch.zeros((1, 3)))


def test_zero_offset_matches_original_exactly(grasp_modules):
    ca, gv = grasp_modules.ca, grasp_modules.gv
    env = _make_env(knife_y=3.19)

    torch.manual_seed(42)
    _, base_snaps, base_acts = _run_phase_snapshots(ca, ca.CutleryArrangementStateMachine, env)

    for utensil in ("knife", "both"):
        torch.manual_seed(42)
        sm, var_snaps, var_acts = _run_phase_snapshots(
            ca, gv.GraspVariationStateMachine, env, utensil=utensil, local_handle_offset_m=0.0
        )
        max_pos_diff = max(float((a[3] - b[3]).abs().max()) for a, b in zip(base_snaps, var_snaps))
        max_act_diff = max(float((a - b).abs().max()) for a, b in zip(base_acts, var_acts))
        assert max_pos_diff == 0.0
        assert max_act_diff == 0.0
        assert sm.episode_info()["applied_offsets_w"] == {}


def test_knife_offset_shifts_grasp_and_compensates_release_with_far_knife_cap(grasp_modules):
    ca, gv = grasp_modules.ca, grasp_modules.gv
    env = _make_env(knife_y=3.19)

    torch.manual_seed(42)
    _, base_snaps, _ = _run_phase_snapshots(ca, ca.CutleryArrangementStateMachine, env)

    torch.manual_seed(42)
    sm, var_snaps, _ = _run_phase_snapshots(
        ca, gv.GraspVariationStateMachine, env, utensil="knife", local_handle_offset_m=0.025
    )

    for (ev, obj, step_count, var_pos), (_, _, _, base_pos) in zip(var_snaps, base_snaps):
        phase_in_obj = ev % ca._PHASES_PER_OBJECT
        diff = (var_pos - base_pos)[0]
        if obj == "knife":
            if ev == 0 and step_count == 0:
                # Hover starts at _initial_ee_pos_w with no step-0 jump.
                assert torch.equal(diff, torch.zeros(3))
            elif phase_in_obj == 3:
                # Far-knife lift stays capped at robot_y (2.4) + 0.66 = 3.06.
                assert float(var_pos[0, 1]) == pytest.approx(3.06, abs=1e-6)
            else:
                assert torch.allclose(diff, torch.tensor([0.0, -0.025, 0.0]), atol=1e-6)
        else:
            assert torch.equal(diff, torch.zeros(3))

    assert sm.episode_info()["applied_offsets_w"] == {"knife": [[0.0, -0.025, 0.0]]}

    # Negative offset must also remain capped at 3.06 during far-knife lift.
    torch.manual_seed(42)
    _, neg_snaps, _ = _run_phase_snapshots(
        ca, gv.GraspVariationStateMachine, env, utensil="knife", local_handle_offset_m=-0.020
    )
    lift_snaps = [pos for ev, obj, _, pos in neg_snaps if obj == "knife" and ev % ca._PHASES_PER_OBJECT == 3]
    assert all(float(pos[0, 1]) == pytest.approx(3.06, abs=1e-6) for pos in lift_snaps)


def test_both_utensils_batched_z_projection_and_latching(grasp_modules):
    ca, gv = grasp_modules.ca, grasp_modules.gv
    # Env 0 tilted around x/y so raw quat_apply has nonzero z; env 1 flat 180 deg yaw.
    tilted_knife = ca.quat_from_euler_xyz(torch.tensor([0.2]), torch.tensor([0.1]), torch.tensor([math.pi]))[0]
    flat_knife = torch.tensor([0.0, 0.0, 0.0, 1.0])
    knife_quat = torch.stack([tilted_knife, flat_knife])
    env = _make_env(num_envs=2, knife_quat=knife_quat)

    sm = _init_sm(gv.GraspVariationStateMachine(utensil="both", local_handle_offset_m=0.025))
    sm.get_action(env)
    latched_knife = sm._active_grasp_offset_w.clone()
    assert latched_knife.shape == (2, 3)
    assert torch.equal(latched_knife[:, 2], torch.zeros(2))
    assert float(latched_knife[1, 1]) == pytest.approx(-0.025, abs=1e-6)

    # Mutate quaternion mid-object (simulating in-hand tilt); latched offset must stay fixed.
    env.scene["knife"].data.root_quat_w = torch.tensor([[1.0, 0.0, 0.0, 0.0], [0.7071, 0.0, 0.7071, 0.0]])
    sm.get_action(env)
    assert torch.equal(sm._active_grasp_offset_w, latched_knife)

    # Advance through all 7 knife phases until switching to fork.
    for _ in range(sum(ca._PHASE_DURATIONS_PER_OBJECT)):
        sm.advance()
    assert sm._current_object_idx == 1
    assert sm._active_grasp_offset_w is None

    sm.get_action(env)
    assert torch.allclose(
        sm._active_grasp_offset_w,
        torch.tensor([[0.0, -0.025, 0.0], [0.0, -0.025, 0.0]]),
        atol=1e-6,
    )
    assert set(sm.episode_info()["applied_offsets_w"]) == {"knife", "fork"}


def test_reset_isolation_and_repeatability(grasp_modules):
    ca, gv = grasp_modules.ca, grasp_modules.gv
    env = _make_env(knife_y=3.19)

    torch.manual_seed(123)
    sm, _, first_acts = _run_phase_snapshots(
        ca, gv.GraspVariationStateMachine, env, utensil="both", local_handle_offset_m=0.025
    )
    first_info = sm.episode_info()
    assert set(first_info["applied_offsets_w"]) == {"knife", "fork"}

    sm.reset()
    assert sm._active_grasp_offset_w is None
    assert sm.episode_info()["applied_offsets_w"] == {}

    torch.manual_seed(123)
    sm2, _, second_acts = _run_phase_snapshots(
        ca, gv.GraspVariationStateMachine, env, utensil="both", local_handle_offset_m=0.025
    )
    assert all(torch.equal(a, b) for a, b in zip(first_acts, second_acts))
    assert sm2.episode_info() == first_info


def test_does_not_add_global_rng_draws(grasp_modules):
    ca, gv = grasp_modules.ca, grasp_modules.gv
    env = _make_env(knife_y=3.19)

    torch.manual_seed(99)
    _run_phase_snapshots(ca, ca.CutleryArrangementStateMachine, env)
    state_base = torch.get_rng_state().clone()

    torch.manual_seed(99)
    _run_phase_snapshots(ca, gv.GraspVariationStateMachine, env, utensil="both", local_handle_offset_m=0.025)
    state_var = torch.get_rng_state().clone()

    assert torch.equal(state_base, state_var)


def test_dev_policy_selector_wiring():
    name = "dev:simulator.datagen.state_machine.variants.grasp_variation:GraspVariationStateMachine"
    params = '{"utensil": "knife", "local_handle_offset_m": 0.025}'
    with pytest.raises(sel.SelectionError, match=sel.DEV_ENV_VAR):
        sel.validate_selection(sel.CUTLERY_TASK, name, params, environ={})

    selected = sel.validate_selection(sel.CUTLERY_TASK, name, params, environ={sel.DEV_ENV_VAR: "1"})
    assert not selected.registered
    assert not selected.counts_as_method
    assert selected.params == {"utensil": "knife", "local_handle_offset_m": 0.025}


@pytest.fixture
def retry_env(grasp_modules, monkeypatch):
    """Capture Cartesian targets and gripper commands before IK, without Isaac Sim."""
    env = _make_env(num_envs=4, knife_y=3.19)
    env.cfg = types.SimpleNamespace(seed=123)
    base = grasp_modules.ca.CutleryArrangementStateMachine
    monkeypatch.setattr(base, "setup", lambda self, env: _init_sm(self))

    def capture(self, env, pos, quat, grip):
        return torch.cat((pos, quat, grip), dim=-1)

    monkeypatch.setattr(base, "_joint_position_franka_action", capture)
    return env


def test_regrasp_episode_sampling(grasp_modules, retry_env):
    def sample(seed, global_seed):
        retry_env.cfg.seed = seed
        torch.manual_seed(global_seed)
        sm = grasp_modules.gv.KnifeRegraspStateMachine()
        sm.setup(retry_env)
        sm.reset()
        episodes = []
        for _ in range(3):
            sm.get_action(retry_env)
            info = sm.episode_info()
            assert info["policy"] == "knife_regrasp"
            assert info["utensil"] == "knife"
            assert info["local_handle_offset_m"] == 0.025
            offsets = info["miss_x_m"]
            assert len(offsets) == retry_env.num_envs
            assert len(set(offsets)) > 1
            assert all(0.02 <= abs(x) <= 0.04 for x in offsets)
            episodes.append(tuple(offsets))
            sm.advance()
            sm.get_action(retry_env)
            assert tuple(sm.episode_info()["miss_x_m"]) == episodes[-1]
            sm.reset()
            assert sm.episode_info()["applied_offsets_w"] == {}
            assert sm.episode_info()["miss_x_m"] == []
        return episodes

    draws = sample(123, 17)
    assert len(set(draws)) == len(draws)
    assert {math.copysign(1, x) for row in draws for x in row} == {-1, 1}
    assert draws == sample(123, 18)
    assert draws != sample(124, 17)


def test_regrasp_miss_retry_then_normal_knife_and_fork(grasp_modules, retry_env):
    ca, gv = grasp_modules.ca, grasp_modules.gv

    def trace(sm):
        torch.manual_seed(42)
        sm.setup(retry_env)
        sm.reset()
        phases = []
        for event, duration in enumerate(ca._PHASE_DURATIONS_PER_OBJECT * len(ca._PICK_ORDER)):
            targets = []
            for step in range(duration):
                assert not sm.is_episode_done
                assert (sm._event, sm.step_count) == (event, step)
                targets.append(sm.get_action(retry_env))
                sm.advance()
            phases.append(torch.stack(targets))
        assert sm.is_episode_done
        assert sum(map(len, phases)) == 1450
        return phases, torch.get_rng_state()

    reference, rng = trace(gv.GraspVariationStateMachine(utensil="knife", local_handle_offset_m=0.025))
    sm = gv.KnifeRegraspStateMachine()
    phases, retry_rng = trace(sm)
    assert torch.equal(rng, retry_rng)
    assert all(torch.equal(a, b) for a, b in zip(phases[2:], reference[2:]))
    assert sm.episode_info()["applied_offsets_w"] == {"knife": [[0.0, -0.025, 0.0]] * retry_env.num_envs}

    hover, approach = phases[:2]
    miss = torch.tensor(sm.episode_info()["miss_x_m"])
    assert torch.equal(hover[0], reference[0][0])
    torch.testing.assert_close(hover[-1, :, 0] - reference[0][-1, :, 0], miss)
    assert torch.equal(hover[-1, :, 1:], reference[0][-1, :, 1:])

    contact = reference[1][-1]
    commands = approach[:, :, -1]
    assert torch.equal(commands, commands[:, :1].expand_as(commands))
    assert torch.unique_consecutive(commands[:, 0]).tolist() == [
        ca._GRIPPER_OPEN, ca._GRIPPER_CLOSE, ca._GRIPPER_OPEN
    ]
    closed = (commands[:, 0] == ca._GRIPPER_CLOSE).nonzero().flatten()
    low = approach[closed[0]]
    torch.testing.assert_close(low[:, 0] - contact[:, 0], miss)
    assert torch.all((contact[:, 2] < low[:, 2]) & (low[:, 2] < hover[-1, :, 2]))
    reopened = approach[closed[-1] + 1:]
    raised = reopened[:, :, 2] > low[:, 2]
    centered = torch.isclose(reopened[:, :, 0], contact[:, 0])
    assert (raised[0] & ~centered[0]).all()
    assert (raised & centered).any(dim=0).all()
    torch.testing.assert_close(approach[-1], contact)
    assert (phases[2][0, :, -1] == ca._GRIPPER_CLOSE).all()
