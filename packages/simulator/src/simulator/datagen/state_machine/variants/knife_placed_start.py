"""Knife-placed start: the episode starts with the knife already beside the plate; the robot does the fork.

Owner: data (feedback round 1, Issue #26 request 2).

Evidence: on development seed 7101 every checkpoint fails the second subtask. ACT places the knife and then stops
above the knife's target; Diffusion moves on to the fork target empty-handed. The training data contain the
"knife placed, now the fork" moment exactly once per episode, always at the same time and from the same arm
pose. These episodes start in that situation from many fork starts.

What changes, against the team baseline (course policy + reach fix):

* **Start state.** A reset event, added after the standard randomization, moves the knife to where the
  baseline script leaves it: plate + (0.095..0.115, 0.010..0.025) m in xy, with a yaw jitter of
  +-0.15 rad (the script's grasp-yaw jitter). Measured on the 104 baseline p1 + p2 episodes at frame 719:
  plate + (0.1055 +- 0.0077, 0.0177 +- 0.0067) m. The fork, the lighting and the wording keep the standard
  (= evaluation) distribution.
* **Timeline.** Two short phases first, gripper open: move to the retreat pose above the knife's target
  (where the baseline arm is after it lets go of the knife) and hold there; then the baseline's fork half,
  phase for phase. 220 + 725 = 945 steps, 940 recorded frames.

What stays: grasp, lift, reach cap, place offset, speeds and the success check are the baseline's.

The QA (scripts/team/validate_dataset.py) checks the knife's start against KNIFE_PLACED_BOX (start_ranges.py)
and that it moves at most 2 cm during the episode.
"""

from __future__ import annotations

import torch
from isaaclab.managers import EventTermCfg as EventTerm
from isaaclab.utils import math as math_utils
from simulator.datagen.start_ranges import CUTLERY_TASK, KNIFE_PLACED_BOX, KNIFE_PLACED_YAW_RAD
from simulator.datagen.state_machine.cutlery_arrangement import (
    _GRASP_YAW_OFFSET,
    _GRIPPER_OPEN,
    _KNIFE_NAME,
    _LIFT_Z_OFFSET,
    _PHASES_PER_OBJECT,
    _PICK_ORDER,
    _PLACE_OFFSET,
    _PLACE_X_SIGNS,
    _PLATE_NAME,
    CutleryArrangementStateMachine,
    _constant_gripper,
)

POLICY_NAME = "knife_placed_start"
EVENT_NAME = "team_knife_placed_start"
# Pre-phases (steps): move above the knife's target, then hold (= the baseline's move-above-place and retreat).
PRE_PHASE_DURATIONS = (170, 50)


def place_knife_beside_plate(env, env_ids, x_offset_m, y_offset_m, yaw_rad):
    """Reset event: put the knife at plate + offset (uniform in the given ranges), resting, with a yaw jitter."""
    knife, plate = env.scene[_KNIFE_NAME], env.scene[_PLATE_NAME]
    n, device = len(env_ids), env.device
    default = knife.data.default_root_state[env_ids].clone()
    pos = default[:, 0:3] + env.scene.env_origins[env_ids]
    plate_xy = plate.data.root_pos_w[env_ids, :2]
    pos[:, 0] = plate_xy[:, 0] + math_utils.sample_uniform(*x_offset_m, (n,), device)
    pos[:, 1] = plate_xy[:, 1] + math_utils.sample_uniform(*y_offset_m, (n,), device)
    yaw = math_utils.sample_uniform(*yaw_rad, (n,), device)
    zero = torch.zeros_like(yaw)
    quat = math_utils.quat_mul(default[:, 3:7], math_utils.quat_from_euler_xyz(zero, zero, yaw))
    knife.write_root_pose_to_sim(torch.cat([pos, quat], dim=-1), env_ids=env_ids)
    knife.write_root_velocity_to_sim(torch.zeros((n, 6), device=device), env_ids=env_ids)


class KnifePlacedStartStateMachine(CutleryArrangementStateMachine):
    POLICY_NAME = POLICY_NAME

    @staticmethod
    def configure_env_cfg(env_cfg) -> dict:
        """Called by generate.py before the env is built: add the knife-placing reset event (runs last)."""
        if getattr(env_cfg.events, EVENT_NAME, None) is not None:
            raise RuntimeError(f"{EVENT_NAME} is already in the env cfg")
        box = KNIFE_PLACED_BOX[CUTLERY_TASK]
        params = {"x_offset_m": box["x_offset"], "y_offset_m": box["y_offset"], "yaw_rad": KNIFE_PLACED_YAW_RAD}
        setattr(env_cfg.events, EVENT_NAME, EventTerm(func=place_knife_beside_plate, mode="reset", params=params))
        return {EVENT_NAME: {k: list(v) for k, v in params.items()}}

    def __init__(self) -> None:
        super().__init__()
        self._fork_idx = _PICK_ORDER.index("fork")
        self._knife_idx = _PICK_ORDER.index(_KNIFE_NAME)

    def reset(self) -> None:
        super().reset()
        self._pre_phase, self._pre_step = 0, 0
        self._jump_to_fork_half()

    def _jump_to_fork_half(self) -> None:
        self._event = self._fork_idx * _PHASES_PER_OBJECT
        self._current_object_idx = self._fork_idx
        self._step_count = 0

    @property
    def in_pre_phase(self) -> bool:
        return self._pre_phase < len(PRE_PHASE_DURATIONS)

    def get_action(self, env) -> torch.Tensor:
        if not self.in_pre_phase:
            return super().get_action(env)
        robot = env.scene["robot"]
        knife_quat_w = env.scene[_KNIFE_NAME].data.root_quat_w.clone()
        target = env.scene[_PLATE_NAME].data.root_pos_w.clone()
        target[:, 0] += _PLACE_X_SIGNS[self._knife_idx] * _PLACE_OFFSET
        target[:, 2] += _LIFT_Z_OFFSET
        self._robot_root_pos_w = robot.data.root_pos_w.clone()
        quat = self._gripper_down_quat_w(knife_quat_w, _KNIFE_NAME, env.num_envs, env.device, knife_quat_w.dtype,
                                         yaw_offset=_GRASP_YAW_OFFSET)
        return self._joint_position_franka_action(
            env, target, quat, _constant_gripper(env.num_envs, env.device, _GRIPPER_OPEN))

    def advance(self) -> None:
        if not self.in_pre_phase:
            return super().advance()
        self._pre_step += 1
        if self._pre_step < PRE_PHASE_DURATIONS[self._pre_phase]:
            return
        self._pre_phase, self._pre_step = self._pre_phase + 1, 0
        if not self.in_pre_phase:  # the fork half starts fresh, as after the baseline's knife half
            self._jump_to_fork_half()
            self._initial_ee_pos_w = None
            self._gripper_down_yaw_w = None
            self._gripper_down_yaw_offset_w = None

    def episode_info(self) -> dict:
        return {"policy": POLICY_NAME, "pre_phase_steps": list(PRE_PHASE_DURATIONS)}

