"""Trajectory variation: the team's cutlery state machine with a bounded change of the carry height.

Owner: trajectory variant (team/handoffs/scripted_trajectory_variation.md, Issue #5).

Question: can more diverse transport paths improve the demonstrations while the grasp and the pick order stay
the same?

What changes (one thing): after the grasp, the targets of the lift phase (3) and the move-above-place phase (4)
are raised by ``offset`` metres. One offset is drawn per env per episode, uniformly from
``[lift_offset_low_m, lift_offset_high_m]``, from this policy's own ``EpisodeRng`` stream, and it applies to
both utensils of that episode. With ``low == high`` every episode uses that single fixed offset (the
simplification the handoff asks for if sampling proves unstable). With ``low == high == 0`` the policy behaves
exactly like the original: no target changes, and the global torch generator sees the same draws.

What stays fixed: approach, grasp, pick order, release, retreat, place goals, phase durations, speed limits and
the team reach cap in ``_phase_lift`` (applied to y before the offset touches z, so the cap is unchanged).

Note on the lift phase: the original lift target is recomputed every step from the object's current position
(object z + 0.2 m), so while the object is held the target keeps rising and the per-step motion is limited by
``_MAX_CARTESIAN_DELTA``. The offset therefore mostly changes the height the arm carries the utensil at
during phase 4 (target = plate + 0.2 m + offset); in phase 3 it mainly tilts the direction of travel when the
reach cap is active. The measured peak height and path length are logged so the pilot shows the real effect.

Logged per attempt through ``episode_info()``: the bounds, the RNG episode and seed, each env's sampled offset,
and per utensil the peak end-effector height (env frame), the end-effector height at the end of the transport
phase (the carry height over the plate, which the offset sets directly) and the path length over phases 3-4.
Measurements only read simulator state.

Bounds: the offset is limited to ``LIFT_OFFSET_LIMITS_M`` (-0.05 to +0.03 m), set from the Dec 16-17 dev pilot
(team/progress/scripted_trajectory_variation.md). Far-knife starts (knife y 3.17-3.20), seeds 5401 and 5403, 8
attempts per arm with paired starts: offset 0 gave 15/16 official successes, -0.05 gave 8/8 and a sampled range
up to +0.032 gave 8/8, but a fixed +0.05 gave 8/16 (one aborted round where the plate fell off the table, and four
attempts the state machine counted as done that failed the task check). Lower carries approach the release height
(plate + 0.09 m); higher carries make the long descent to the release point less reliable.

Development run (before registration)::

    PAI_ALLOW_DEV_POLICY=1 python scripts/datagen/generate.py --task HCIS-CutleryArrangement-SingleArm-v0 \\
      --scripted_policy dev:simulator.datagen.state_machine.variants.trajectory_variation:TrajectoryVariationStateMachine \\
      --scripted_policy_params '{"lift_offset_low_m": -0.05, "lift_offset_high_m": 0.03}' \\
      --attempt_log <new file> --num_demos 4 --seed <seed> --headless --enable_cameras
"""

from __future__ import annotations

import math

import torch
from simulator.datagen.state_machine.cutlery_arrangement import (
    _PHASES_PER_OBJECT,
    _PICK_ORDER,
    CutleryArrangementStateMachine,
)
from simulator.datagen.state_machine.variants.episode_rng import EpisodeRng

POLICY_NAME = "trajectory_variation"

# Hard limits for either bound, in metres. Registration should use the same values (see PARAMETERS).
LIFT_OFFSET_LIMITS_M = (-0.05, 0.03)

# Phases whose target height is offset: 3 = lift, 4 = move above the place target.
LIFT_PHASE = 3
TRANSPORT_PHASE = 4
OFFSET_PHASES = (LIFT_PHASE, TRANSPORT_PHASE)

# What the data owner needs for the SCRIPTED_POLICIES entry (selection.ParamSpec fields), kept as plain data
# so this module does not import the shared selector.
PARAMETERS = {
    "lift_offset_low_m": {
        "kind": "float",
        "default": 0.0,
        "low": LIFT_OFFSET_LIMITS_M[0],
        "high": LIFT_OFFSET_LIMITS_M[1],
        "unit": " m",
        "help": "Lower bound of the per-episode carry-height offset added to the lift and transport targets.",
    },
    "lift_offset_high_m": {
        "kind": "float",
        "default": 0.0,
        "low": LIFT_OFFSET_LIMITS_M[0],
        "high": LIFT_OFFSET_LIMITS_M[1],
        "unit": " m",
        "help": "Upper bound of the offset; equal to the lower bound for one fixed offset.",
    },
}


def _check_bound(name: str, value) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number in metres, got {value!r}")
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite, got {value!r}")
    low, high = LIFT_OFFSET_LIMITS_M
    if not low <= value <= high:
        raise ValueError(f"{name} = {value} m is outside the allowed range [{low}, {high}] m")
    return value


def _round_list(values, ndigits: int = 4) -> list[float]:
    return [round(float(v), ndigits) for v in values]


class TrajectoryVariationStateMachine(CutleryArrangementStateMachine):
    POLICY_NAME = POLICY_NAME

    def __init__(self, lift_offset_low_m: float = 0.0, lift_offset_high_m: float = 0.0) -> None:
        super().__init__()
        self.lift_offset_low_m = _check_bound("lift_offset_low_m", lift_offset_low_m)
        self.lift_offset_high_m = _check_bound("lift_offset_high_m", lift_offset_high_m)
        if self.lift_offset_low_m > self.lift_offset_high_m:
            raise ValueError(
                f"lift_offset_low_m ({self.lift_offset_low_m}) must not exceed lift_offset_high_m "
                f"({self.lift_offset_high_m})"
            )
        self._rng: EpisodeRng | None = None
        self._offset: torch.Tensor | None = None  # (num_envs,) metres, drawn lazily once per episode
        self._clear_metrics()

    @property
    def is_identity(self) -> bool:
        """True when the policy cannot differ from the original (both bounds zero)."""
        return self.lift_offset_low_m == 0.0 and self.lift_offset_high_m == 0.0

    # ------------------------------------------------------------------ generator hooks

    def setup(self, env) -> None:
        super().setup(env)
        self._rng = EpisodeRng(getattr(env.cfg, "seed", None), POLICY_NAME)

    def reset(self) -> None:
        super().reset()
        if self._rng is not None:
            self._rng.next_episode()
        self._offset = None
        self._clear_metrics()

    def pre_step(self, env) -> None:
        super().pre_step(env)

    def get_action(self, env) -> torch.Tensor:
        if self._offset is None or self._offset.shape[0] != env.num_envs:
            self._offset = self._sample_offsets(env.num_envs, env.device)
        action = super().get_action(env)
        self._measure(env)
        return action

    def advance(self) -> None:
        super().advance()

    def success_mask(self, env) -> torch.Tensor:
        return super().success_mask(env)

    def episode_info(self) -> dict:
        info = {
            "policy": POLICY_NAME,
            "lift_offset_low_m": self.lift_offset_low_m,
            "lift_offset_high_m": self.lift_offset_high_m,
            "offset_phases": [LIFT_PHASE, TRANSPORT_PHASE],
            "rng_episode": None if self._rng is None else self._rng.episode,
            "rng_seed": None if self._rng is None or self._rng.episode < 0 else self._rng.seed,
            "lift_offset_m": None if self._offset is None else _round_list(self._offset),
            "peak_ee_z_m": {},
            "transport_end_ee_z_m": {},
            "carry_path_m": {},
        }
        for obj, peak in self._peak_z.items():
            info["peak_ee_z_m"][obj] = _round_list(peak)
        for obj, z in self._transport_end_z.items():
            info["transport_end_ee_z_m"][obj] = _round_list(z)
        for obj, path in self._path_len.items():
            info["carry_path_m"][obj] = _round_list(path)
        return info

    # ------------------------------------------------------------------ the one change

    def _phase_lift(self, obj_pos_w, num_envs, device):
        target, gripper = super()._phase_lift(obj_pos_w, num_envs, device)
        return self._raise(target), gripper

    def _phase_move_above_place(self, place_pos_w, num_envs, device):
        target, gripper = super()._phase_move_above_place(place_pos_w, num_envs, device)
        return self._raise(target), gripper

    def _raise(self, target: torch.Tensor) -> torch.Tensor:
        if self.is_identity or self._offset is None:
            return target
        target = target.clone()
        target[:, 2] += self._offset.to(device=target.device, dtype=target.dtype)
        return target

    def _sample_offsets(self, num_envs: int, device) -> torch.Tensor:
        if self.lift_offset_low_m == self.lift_offset_high_m:
            return torch.full((num_envs,), self.lift_offset_low_m, device=device)
        if self._rng is None:
            raise RuntimeError("setup() must run before the first action")
        if self._rng.episode < 0:
            self._rng.next_episode()  # get_action before any reset(): treat it as episode 0
        # Draw on the CPU so the offsets for a seed do not depend on the device.
        draws = self._rng.uniform(self.lift_offset_low_m, self.lift_offset_high_m, (num_envs,), "cpu")
        return draws.to(device=device, dtype=torch.float32)

    # ------------------------------------------------------------------ measurements (read only)

    def _clear_metrics(self) -> None:
        self._peak_z: dict[str, torch.Tensor] = {}
        self._path_len: dict[str, torch.Tensor] = {}
        self._last_ee: dict[str, torch.Tensor] = {}
        self._transport_end_z: dict[str, torch.Tensor] = {}

    def _measure(self, env) -> None:
        if self._episode_done:
            return
        phase = self._event % _PHASES_PER_OBJECT
        if phase not in OFFSET_PHASES:
            return
        obj = _PICK_ORDER[self._current_object_idx]
        robot = env.scene["robot"]
        ee = (self._ee_pos_w(robot) - env.scene.env_origins).detach().clone()
        z = ee[:, 2]
        if obj in self._peak_z:
            self._peak_z[obj] = torch.maximum(self._peak_z[obj], z)
            self._path_len[obj] = self._path_len[obj] + torch.linalg.norm(ee - self._last_ee[obj], dim=-1)
        else:
            self._peak_z[obj] = z.clone()
            self._path_len[obj] = torch.zeros_like(z)
        self._last_ee[obj] = ee
        if phase == TRANSPORT_PHASE:
            self._transport_end_z[obj] = z.clone()  # overwritten every step: the last one is the end height
