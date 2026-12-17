"""Sequence variation: the team's cutlery state machine with the two utensils handled in the other order.

Owner: sequence variant (team/handoffs/scripted_sequence_variation.md, Issue #6).

Question: how does the order of the utensils affect the trajectories and the completion of the task?

What changes (one thing): which utensil is handled in the first and which in the second half of the episode.
The original handles the **knife first**, then the fork (``_PICK_ORDER = (knife, fork)``; the "fork first"
comments in ``cutlery_arrangement.py`` are wrong). ``order="reverse_original"`` handles the fork first, then
the knife. ``order="original"`` is the original, action for action; it is for paired development checks only.

What stays fixed: each utensil keeps its own grasp routine and its own destination (fork at smaller x, knife at
larger x of the plate), and the phases, durations, speed limits and the team reach cap in ``_phase_lift`` are
the original's.

How: the original reads the object name and the place sign only in ``get_action``, through
``_current_object_idx``. This class points that index at the chosen pair for the duration of that call and then
restores it, so the original's clock (``advance``) still counts first half, second half. One index selects both
the object and its place sign, so reordering cannot swap the destinations.

Randomness: the order is fixed, so this policy draws nothing of its own. Both orders draw the original's
grasp-yaw jitter from torch's global generator at the same moments (once per half), so with the same seed and
no fall-aborts the start positions match the original's. Still compare the logged ``start_pos`` before pairing.

Logged per attempt through ``episode_info()``, one entry per half of the episode and only read from simulator
state: object, place side, number of gripper closings (1 = attempted exactly once), and per env the object's
start and end position, how far it was lifted, and how far the other utensil and the plate moved meanwhile
(interference).

Why no "nearer first" rule: with the standard start boxes the fork is the nearer utensil in more than 99% of
starts, so that rule would be the reversed order under another name.

Development run (before registration)::

    PAI_ALLOW_DEV_POLICY=1 python scripts/datagen/generate.py --task HCIS-CutleryArrangement-SingleArm-v0 \\
      --scripted_policy dev:simulator.datagen.state_machine.variants.sequence_variation:SequenceVariationStateMachine \\
      --scripted_policy_params '{"order": "reverse_original"}' \\
      --attempt_log <new file> --num_demos 4 --seed <seed> --headless --enable_cameras
"""

from __future__ import annotations

import torch
from simulator.datagen.state_machine.cutlery_arrangement import (
    _PHASES_PER_OBJECT,
    _PICK_ORDER,
    _PLACE_X_SIGNS,
    _PLATE_NAME,
    CutleryArrangementStateMachine,
)

POLICY_NAME = "sequence_variation"

# (object, place sign along x) in the original order, as the original pairs them. Used for the order and the log.
PAIRS: tuple[tuple[str, float], ...] = tuple(zip(_PICK_ORDER, _PLACE_X_SIGNS, strict=True))

# Order name -> indices into PAIRS, one per half of the episode.
ORDERS: dict[str, tuple[int, ...]] = {
    "original": tuple(range(len(PAIRS))),
    "reverse_original": tuple(reversed(range(len(PAIRS)))),
}

# What the data owner needs for the SCRIPTED_POLICIES entry (selection.ParamSpec fields), kept as plain data so
# this module does not import the shared selector. "original" is left out on purpose: those episodes would be
# baseline data under this method's name.
PARAMETERS = {
    "order": {
        "kind": "str",
        "default": "reverse_original",
        "choices": ("reverse_original",),
        "help": "Utensil order: reverse_original = fork first, then knife.",
    },
}


def _rows(tensor: torch.Tensor) -> list[list[float]]:
    return [[round(float(v), 4) for v in row] for row in tensor.tolist()]


def _values(tensor: torch.Tensor) -> list[float]:
    return [round(float(v), 4) for v in tensor.tolist()]


class SequenceVariationStateMachine(CutleryArrangementStateMachine):
    POLICY_NAME = POLICY_NAME

    def __init__(self, order: str = "reverse_original") -> None:
        super().__init__()
        if not isinstance(order, str) or order not in ORDERS:
            raise ValueError(f"order = {order!r} is not one of {sorted(ORDERS)}")
        self.order = order
        self._pair_indices = ORDERS[order]
        self._env = None  # only for reading positions when a half ends
        self._clear_log()

    @property
    def sequence(self) -> tuple[tuple[str, float], ...]:
        """(object, place sign) for the first and second half of the episode."""
        return tuple(PAIRS[i] for i in self._pair_indices)

    # ------------------------------------------------------------------ generator hooks

    def setup(self, env) -> None:
        super().setup(env)

    def reset(self) -> None:
        super().reset()
        self._clear_log()

    def pre_step(self, env) -> None:
        super().pre_step(env)

    def get_action(self, env) -> torch.Tensor:
        half = self._current_object_idx
        self._begin_step(env, half)
        self._current_object_idx = self._pair_indices[half]  # the one change
        try:
            action = super().get_action(env)
        finally:
            self._current_object_idx = half
        self._count_closing(action)
        return action

    def advance(self) -> None:
        done_before, half = self._episode_done, self._event // _PHASES_PER_OBJECT
        super().advance()
        if not done_before and (self._episode_done or self._event // _PHASES_PER_OBJECT != half):
            self._end_half()

    def success_mask(self, env) -> torch.Tensor:
        return super().success_mask(env)

    def episode_info(self) -> dict:
        self._end_half()  # an episode aborted by a fall ends in the middle of a half
        return {
            "policy": POLICY_NAME,
            "order": self.order,
            "sequence": [name for name, _ in self.sequence],
            "halves": [dict(entry) for entry in self._halves],
        }

    # ------------------------------------------------------------------ log (reads simulator state only)

    def _clear_log(self) -> None:
        self._halves: list[dict] = []
        self._start: dict[str, torch.Tensor] | None = None  # positions at the start of the running half
        self._peak_z: torch.Tensor | None = None
        self._closings = 0
        self._was_closed = False

    def _positions(self) -> dict[str, torch.Tensor]:
        scene = self._env.scene
        names = [name for name, _ in PAIRS] + [_PLATE_NAME]
        return {n: (scene[n].data.root_pos_w - scene.env_origins).detach().clone() for n in names}

    def _begin_step(self, env, half: int) -> None:
        self._env = env
        if self._start is None:
            self._start = self._positions()
            self._closings, self._peak_z = 0, None
        z = (env.scene[self.sequence[half][0]].data.root_pos_w - env.scene.env_origins)[:, 2].detach().clone()
        self._peak_z = z if self._peak_z is None else torch.maximum(self._peak_z, z)

    def _count_closing(self, action: torch.Tensor) -> None:
        closed = bool((action[:, -1] < 0).all())  # the envs run in lockstep, so one gripper command for all
        self._closings += int(closed and not self._was_closed)
        self._was_closed = closed

    def _end_half(self) -> None:
        if self._start is None:
            return
        name, sign = self.sequence[len(self._halves)]
        end = self._positions()
        moved = {n: torch.linalg.norm(end[n][:, :2] - self._start[n][:, :2], dim=1) for n in end if n != name}
        self._halves.append({
            "object": name,
            "place_side": "+x" if sign > 0 else "-x",
            "gripper_closings": self._closings,
            "start_pos": _rows(self._start[name]),
            "end_pos": _rows(end[name]),
            "lifted_m": _values(self._peak_z - self._start[name][:, 2]),
            "others_moved_xy_m": {n: _values(d) for n, d in moved.items()},
        })
        self._start = None
