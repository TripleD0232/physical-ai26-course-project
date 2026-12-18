"""Targeted start ranges for scripted collection (team addition, owned by data).

A targeted batch narrows where an object may start, e.g. ``{"knife": {"x": [6.90, 6.94]}}``. Bounds are
in metres in the env frame: the frame of ``init_state.pos`` and of the recorded ``object_position.<name>``
columns, so the numbers in an evaluation finding can be copied as they are. An axis that is left out keeps
its standard range. Every bound must lie inside the standard start box, which equals the evaluation
file's box (tests/team/test_collection_matches_eval.py). So a targeted batch can only concentrate data
inside the evaluated distribution, never move it outside.

``parse_start_ranges`` is pure Python and runs before Isaac Sim starts. ``apply_start_ranges`` rewrites
the reset event of a parsed env cfg; it checks that the cfg still has the standard boxes this module
assumes. ``tests/team/test_start_ranges.py`` also checks that statically.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass

CUTLERY_TASK = "HCIS-CutleryArrangement-SingleArm-v0"
AXES = ("x", "y")
TOLERANCE_M = 1e-6

# Standard (= evaluation) start boxes per task: init_state xy and the absolute bounds it is sampled in.
STANDARD_START_BOXES: dict[str, dict[str, dict[str, tuple[float, float]]]] = {
    CUTLERY_TASK: {
        "knife": {"init": (6.95, 3.15), "x": (6.90, 7.00), "y": (3.10, 3.20)},
        "fork": {"init": (7.05, 3.05), "x": (7.00, 7.10), "y": (3.00, 3.10)},
    },
}
# Knife-placed start (policy knife_placed_start, Issue #26): where the baseline script leaves the knife, as an
# offset from the plate centre, and the absolute box that gives with the fixed plate. Measured on the 104 baseline
# p1 + p2 episodes at frame 719: plate + (0.1055 +- 0.0077, 0.0177 +- 0.0067) m.
PLATE_XY: dict[str, tuple[float, float]] = {CUTLERY_TASK: (7.0, 2.9)}
KNIFE_PLACED_BOX: dict[str, dict[str, tuple[float, float]]] = {
    CUTLERY_TASK: {"x_offset": (0.095, 0.115), "y_offset": (0.010, 0.025)},
}
KNIFE_PLACED_YAW_RAD: tuple[float, float] = (-0.15, 0.15)


def knife_placed_box(task: str = CUTLERY_TASK) -> dict[str, tuple[float, float]]:
    """Absolute xy box (env frame) of the knife's start in a knife_placed_start episode."""
    px, py = PLATE_XY[task]
    off = KNIFE_PLACED_BOX[task]
    return {"x": (round(px + off["x_offset"][0], 6), round(px + off["x_offset"][1], 6)),
            "y": (round(py + off["y_offset"][0], 6), round(py + off["y_offset"][1], 6))}


# reset_objects_apart's min_distance in the task cfg: two objects' roots are resampled when closer.
MIN_DISTANCE_M: dict[str, float] = {CUTLERY_TASK: 0.08}


class StartRangeError(ValueError):
    """A targeted start range that must not reach the simulator."""


@dataclass(frozen=True)
class StartRanges:
    task: str
    boxes: dict[str, dict[str, tuple[float, float]]]  # object -> axis -> absolute (lo, hi); all axes filled
    targeted: dict[str, tuple[str, ...]]  # object -> axes narrowed by the request

    def offsets(self) -> dict[str, dict[str, tuple[float, float]]]:
        """Bounds as offsets from init_state, the form reset_objects_apart's pose_ranges uses."""
        std = STANDARD_START_BOXES[self.task]
        out = {}
        for name, box in self.boxes.items():
            init = dict(zip(AXES, std[name]["init"]))
            out[name] = {a: (round(box[a][0] - init[a], 9), round(box[a][1] - init[a], 9)) for a in AXES}
        return out

    def describe(self) -> dict:
        return {
            "frame": "env (same as init_state and object_position.<name>)",
            "targeted": {n: list(a) for n, a in self.targeted.items()},
            "bounds_m": {n: {a: list(b[a]) for a in AXES} for n, b in self.boxes.items()},
            "standard_m": {n: {a: list(STANDARD_START_BOXES[self.task][n][a]) for a in AXES} for n in self.boxes},
        }

    def to_arg(self) -> str:
        """The --start_ranges value that reproduces this request."""
        return json.dumps({n: {a: list(self.boxes[n][a]) for a in axes} for n, axes in self.targeted.items()})


def _bounds(name: str, axis: str, value) -> tuple[float, float]:
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise StartRangeError(f"{name}.{axis} must be [low, high] in metres, got {value!r}")
    out = []
    for v in value:
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise StartRangeError(f"{name}.{axis} bounds must be finite numbers, got {value!r}")
        out.append(float(v))
    lo, hi = out
    if not lo < hi:
        raise StartRangeError(f"{name}.{axis} needs low < high, got {value!r}")
    return lo, hi


def _max_xy_distance(a: dict[str, tuple[float, float]], b: dict[str, tuple[float, float]]) -> float:
    dx = max(abs(a["x"][1] - b["x"][0]), abs(b["x"][1] - a["x"][0]))
    dy = max(abs(a["y"][1] - b["y"][0]), abs(b["y"][1] - a["y"][0]))
    return math.hypot(dx, dy)


def parse_start_ranges(task: str, text: str | dict | None) -> StartRanges | None:
    """Validate a targeted start-range request; None (or empty text) means the standard boxes."""
    if text is None or (isinstance(text, str) and not text.strip()):
        return None
    if task not in STANDARD_START_BOXES:
        raise StartRangeError(f"targeted start ranges are not set up for task {task!r} (only {sorted(STANDARD_START_BOXES)})")
    std = STANDARD_START_BOXES[task]
    if isinstance(text, str):
        try:
            request = json.loads(text)
        except json.JSONDecodeError as err:
            raise StartRangeError(f"start ranges are not valid JSON: {err}") from None
    else:
        request = text
    if not isinstance(request, dict) or not request:
        raise StartRangeError('start ranges must be a non-empty JSON object, e.g. {"knife": {"x": [6.90, 6.94]}}')
    boxes = {name: {a: std[name][a] for a in AXES} for name in std}
    targeted: dict[str, tuple[str, ...]] = {}
    for name, axes in request.items():
        if name not in std:
            raise StartRangeError(f"unknown object {name!r} for {task}; objects: {sorted(std)}")
        if not isinstance(axes, dict) or not axes:
            raise StartRangeError(f"{name} needs at least one of {list(AXES)}, e.g. {{\"x\": [lo, hi]}}")
        unknown = sorted(set(axes) - set(AXES))
        if unknown:
            raise StartRangeError(f"{name}: unknown axis {unknown}; only {list(AXES)} can be targeted")
        for axis, value in axes.items():
            lo, hi = _bounds(name, axis, value)
            slo, shi = std[name][axis]
            if lo < slo - TOLERANCE_M or hi > shi + TOLERANCE_M:
                raise StartRangeError(
                    f"{name}.{axis} [{lo}, {hi}] leaves the standard (= evaluation) range [{slo}, {shi}]; "
                    "targeted batches only narrow it"
                )
            boxes[name][axis] = (lo, hi)
        targeted[name] = tuple(a for a in AXES if a in axes)
    names = sorted(boxes)
    min_d = MIN_DISTANCE_M[task]
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            if _max_xy_distance(boxes[a], boxes[b]) < min_d:
                raise StartRangeError(
                    f"{a} and {b} boxes never allow the {min_d} m separation the reset enforces; widen one of them"
                )
    return StartRanges(task=task, boxes=boxes, targeted=targeted)


def _pose_range_terms(events) -> list:
    terms = []
    for value in vars(events).values():
        params = getattr(value, "params", None)
        if isinstance(params, dict) and "pose_ranges" in params:
            terms.append(value)
    return terms


def apply_start_ranges(env_cfg, ranges: StartRanges) -> dict:
    """Write ``ranges`` into the cfg's object reset event; returns {object: {axis: [old, new]}} offsets."""
    terms = _pose_range_terms(env_cfg.events)
    if len(terms) != 1:
        raise RuntimeError(f"expected one reset event with pose_ranges in the {ranges.task} cfg, found {len(terms)}")
    pose_ranges = terms[0].params["pose_ranges"]
    std = STANDARD_START_BOXES[ranges.task]
    changes = {}
    for name, offsets in ranges.offsets().items():
        init = tuple(getattr(env_cfg.scene, name).init_state.pos[:2])
        if any(abs(i - s) > TOLERANCE_M for i, s in zip(init, std[name]["init"])):
            raise RuntimeError(f"{name} init_state {init} differs from start_ranges.py {std[name]['init']}; update both")
        for axis in AXES:
            current = tuple(pose_ranges[name][axis])
            standard = tuple(round(v - std[name]["init"][AXES.index(axis)], 9) for v in std[name][axis])
            if any(abs(c - s) > TOLERANCE_M for c, s in zip(current, standard)):
                raise RuntimeError(f"{name}.{axis} pose range {current} differs from start_ranges.py {standard}; update both")
            if axis in ranges.targeted.get(name, ()):
                pose_ranges[name][axis] = offsets[axis]
                changes.setdefault(name, {})[axis] = [list(current), list(offsets[axis])]
    return changes
