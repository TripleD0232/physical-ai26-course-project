"""Grasp variation state machine for the cutlery-arrangement task.

GraspVariationStateMachine applies a small bounded translation along a
validated local handle axis of the selected utensil(s), while preserving object pick order,
transport strategy, and the ``_phase_lift`` reach cap.
KnifeRegraspStateMachine adds one deliberate empty close before the knife pickup.

Validated USD geometry (``packages/simulator/assets/scenes/dining_room/objects/``):
- ``Fork/fork.usd``: ``rot = (1, 0, 0, 0)`` (0 deg yaw), local ``y in [-0.1458, +0.0511] m``;
  handle extends along local ``-y`` (toward robot ``-y`` in world frame).
- ``Knife/knife.usd``: ``rot = (0, 0, 0, 1)`` (180 deg yaw), local ``y in [-0.0416, +0.1256] m``;
  because of the 180 deg spawn yaw, handle extends along local ``+y`` (also toward robot ``-y``).

Positive ``local_handle_offset_m`` moves the grasp target further along the handle (away from
the tines/blade and closer to the robot base in world ``-y``). Zero offset matches
``CutleryArrangementStateMachine`` identically.
"""

from __future__ import annotations

import math

import torch
from isaaclab.utils.math import quat_apply

from simulator.datagen.state_machine.cutlery_arrangement import (
    _GRIPPER_CLOSE,
    _PICK_ORDER,
    CutleryArrangementStateMachine,
)
from simulator.datagen.state_machine.variants.episode_rng import EpisodeRng

# Local handle unit axes derived from Fork/fork.usd and Knife/knife.usd so positive offsets
# consistently shift away from the tines/blade toward the handle end.
HANDLE_AXIS_LOCAL: dict[str, tuple[float, float, float]] = {
    "fork": (0.0, -1.0, 0.0),
    "knife": (0.0, 1.0, 0.0),
}
VALID_UTENSILS: tuple[str, ...] = ("fork", "knife", "both")
MIN_OFFSET_M: float = -0.025
MAX_OFFSET_M: float = 0.050


def validate_grasp_params(utensil: str, local_handle_offset_m: float) -> tuple[str, float]:
    """Validate and normalize grasp-variation parameters."""
    if not isinstance(utensil, str) or utensil not in VALID_UTENSILS:
        raise ValueError(f"utensil must be one of {VALID_UTENSILS}, got {utensil!r}")
    if isinstance(local_handle_offset_m, bool) or not isinstance(local_handle_offset_m, (int, float)):
        raise ValueError(f"local_handle_offset_m must be a finite number, got {local_handle_offset_m!r}")
    offset = float(local_handle_offset_m)
    if not math.isfinite(offset):
        raise ValueError(f"local_handle_offset_m must be finite, got {local_handle_offset_m!r}")
    if offset < MIN_OFFSET_M or offset > MAX_OFFSET_M:
        raise ValueError(
            f"local_handle_offset_m={offset} out of bounds [{MIN_OFFSET_M}, {MAX_OFFSET_M}] m"
        )
    return utensil, offset


def target_applies(obj_name: str, utensil: str) -> bool:
    """Return whether the configured utensil target applies to ``obj_name``."""
    return utensil == "both" or obj_name == utensil


def compute_world_grasp_offset(
    obj_name: str,
    obj_quat_w: torch.Tensor,
    utensil: str,
    local_handle_offset_m: float,
) -> torch.Tensor:
    """Compute world-frame grasp offset ``(num_envs, 3)`` from the object's local handle axis."""
    num_envs = obj_quat_w.shape[0]
    if (
        local_handle_offset_m == 0.0
        or not target_applies(obj_name, utensil)
        or obj_name not in HANDLE_AXIS_LOCAL
    ):
        return torch.zeros((num_envs, 3), device=obj_quat_w.device, dtype=obj_quat_w.dtype)

    axis = torch.tensor(HANDLE_AXIS_LOCAL[obj_name], device=obj_quat_w.device, dtype=obj_quat_w.dtype)
    local_vec = (axis * local_handle_offset_m).unsqueeze(0).expand(num_envs, 3)
    return quat_apply(obj_quat_w, local_vec)


class GraspVariationStateMachine(CutleryArrangementStateMachine):
    """Scripted cutlery policy with a bounded fixed offset along a utensil's local handle axis."""

    POLICY_NAME = "grasp_variation"

    def __init__(self, utensil: str = "knife", local_handle_offset_m: float = 0.0) -> None:
        super().__init__()
        self._utensil, self._local_handle_offset_m = validate_grasp_params(utensil, local_handle_offset_m)
        self._active_grasp_offset_w: torch.Tensor | None = None
        self._applied_offsets_w: dict[str, list[list[float]]] = {}

    def reset(self) -> None:
        super().reset()
        self._active_grasp_offset_w = None
        self._applied_offsets_w = {}

    def advance(self) -> None:
        prev_obj_idx = self._current_object_idx
        super().advance()
        if self._current_object_idx != prev_obj_idx:
            # Clear per-object latch so the second utensil computes its own handle axis.
            self._active_grasp_offset_w = None

    def _latch_grasp_offset(self, env) -> None:
        if self._local_handle_offset_m == 0.0:
            self._active_grasp_offset_w = None
            return

        obj_name = _PICK_ORDER[self._current_object_idx]
        if not target_applies(obj_name, self._utensil):
            self._active_grasp_offset_w = None
            return

        # Latch once while the utensil still rests flat on the table so in-hand tilt during
        # lift and transport never perturbs the world-frame target or release compensation.
        if self._active_grasp_offset_w is not None and self._active_grasp_offset_w.shape[0] == env.num_envs:
            return

        obj_quat_w = env.scene[obj_name].data.root_quat_w
        offset_w = compute_world_grasp_offset(
            obj_name, obj_quat_w, self._utensil, self._local_handle_offset_m
        ).clone()
        offset_w[:, 2] = 0.0  # preserve baseline grasp height
        self._active_grasp_offset_w = offset_w
        self._applied_offsets_w[obj_name] = [
            [round(float(c), 4) for c in row] for row in offset_w.detach().cpu().tolist()
        ]

    def _apply_offset(self, pos_w: torch.Tensor) -> torch.Tensor:
        if self._active_grasp_offset_w is None:
            return pos_w
        return pos_w + self._active_grasp_offset_w

    def get_action(self, env) -> torch.Tensor:
        self._latch_grasp_offset(env)
        return super().get_action(env)

    # ------------------------------------------------------------------
    # Phase overrides (shift pick target and compensate xy release target)
    # ------------------------------------------------------------------

    def _phase_move_above_object(self, obj_pos_w, num_envs, device):
        return super()._phase_move_above_object(self._apply_offset(obj_pos_w), num_envs, device)

    def _phase_approach_object(self, obj_pos_w, num_envs, device):
        return super()._phase_approach_object(self._apply_offset(obj_pos_w), num_envs, device)

    def _phase_grasp(self, obj_pos_w, num_envs, device):
        return super()._phase_grasp(self._apply_offset(obj_pos_w), num_envs, device)

    def _phase_lift(self, obj_pos_w, num_envs, device):
        return super()._phase_lift(self._apply_offset(obj_pos_w), num_envs, device)

    def _phase_move_above_place(self, place_pos_w, num_envs, device):
        return super()._phase_move_above_place(self._apply_offset(place_pos_w), num_envs, device)

    def _phase_lower_to_release(self, place_pos_w, num_envs, device):
        return super()._phase_lower_to_release(self._apply_offset(place_pos_w), num_envs, device)

    def _phase_retreat(self, place_pos_w, num_envs, device):
        return super()._phase_retreat(self._apply_offset(place_pos_w), num_envs, device)

    def episode_info(self) -> dict:
        return {
            "policy": self.POLICY_NAME,
            "utensil": self._utensil,
            "local_handle_offset_m": self._local_handle_offset_m,
            "applied_offsets_w": dict(self._applied_offsets_w),
        }


class KnifeRegraspStateMachine(GraspVariationStateMachine):
    """Script one knife miss and retry within the existing 130-step approach.

    The knife spawns along world y. Move across it in x, keeping the fingertips
    clear of the handle as they close. The real grasp, lift and placement retain
    the piloted +25 mm handle offset. Fork timing and behavior are unchanged.
    """

    POLICY_NAME = "knife_regrasp"
    # Approach steps at 60 Hz. Leave the last 40 steps for the centered descent.
    _CLOSE_AT = 35
    _REOPEN_AT = 55
    _CENTER_AT = 70
    _DESCEND_AT = 90

    def __init__(self) -> None:
        super().__init__(utensil="knife", local_handle_offset_m=0.025)
        self._rng: EpisodeRng | None = None
        self._miss_x: torch.Tensor | None = None

    def setup(self, env) -> None:
        super().setup(env)
        self._rng = EpisodeRng(env.cfg.seed, self.POLICY_NAME)

    def reset(self) -> None:
        super().reset()
        self._miss_x = None
        if self._rng is not None:
            self._rng.next_episode()

    def get_action(self, env) -> torch.Tensor:
        if self._miss_x is None:
            if self._rng is None:
                raise RuntimeError("setup() must run before the first action")
            size = (env.num_envs,)
            distance = self._rng.uniform(0.02, 0.04, size)
            left = self._rng.uniform(0.0, 1.0, size) < 0.5
            distance[left] *= -1
            self._miss_x = distance.to(env.device)
        return super().get_action(env)

    def _phase_move_above_object(self, obj_pos_w, num_envs, device):
        if _PICK_ORDER[self._current_object_idx] == "knife":
            obj_pos_w = obj_pos_w.clone()
            obj_pos_w[:, 0] += self._miss_x
        return super()._phase_move_above_object(obj_pos_w, num_envs, device)

    def _phase_approach_object(self, obj_pos_w, num_envs, device):
        target, gripper = super()._phase_approach_object(obj_pos_w, num_envs, device)
        step = self._step_count
        if _PICK_ORDER[self._current_object_idx] == "knife" and step < self._DESCEND_AT:
            if step < self._CENTER_AT:
                target[:, 0] += self._miss_x
            # Raise on reopening, then center above the live knife position.
            target[:, 2] += 0.030 if step < self._REOPEN_AT else 0.055
            if self._CLOSE_AT <= step < self._REOPEN_AT:
                gripper.fill_(_GRIPPER_CLOSE)
        return target, gripper

    def episode_info(self) -> dict:
        info = super().episode_info()
        info["miss_x_m"] = self._miss_x.tolist() if self._miss_x is not None else []
        return info
