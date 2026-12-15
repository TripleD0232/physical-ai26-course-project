"""Check collection configs (configs/collection/*.yaml) before anyone runs them.

    python scripts/team/collection_config.py configs/collection/*.yaml
    python scripts/team/collection_config.py --start-ranges-arg <approved targeted config>   # value for generate.py

A config with ``status: template`` may leave limits, seeds and destinations empty; it can never be run.
An ``approved`` copy must name its assignment Issue, collector, seeds, caps and a fresh Hugging Face
destination, and its policy must be registered in ``simulator/datagen/selection.py`` with valid parameters.
Unknown fields are errors: config keys are never passed through as raw flags.

Runs in either environment (needs PyYAML). Exit code 0 when every file is valid.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
_SIM_SRC = ROOT / "packages" / "simulator" / "src"
if str(_SIM_SRC) not in sys.path:
    sys.path.insert(0, str(_SIM_SRC))

from simulator.datagen.selection import (  # noqa: E402
    CUTLERY_TASK,
    SCRIPTED_POLICIES,
    SelectionError,
    validate_params,
)
from simulator.datagen.start_ranges import StartRangeError, parse_start_ranges  # noqa: E402

REQUIRED_KEYS = (
    "name", "status", "assignment", "task", "collector", "policy", "parameters",
    "sampling", "seeds", "success_target", "attempt_cap", "minutes_cap", "destination",
)
OPTIONAL_KEYS = ("accept_on",)
STATUSES = ("template", "approved")
# Variants whose owners have not yet requested registration; allowed in templates only.
PENDING_POLICIES = ("trajectory_variation", "sequence_variation", "grasp_variation")
TARGET_OBJECTS = ("fork", "knife")
ACCEPT_ON = ("state_machine", "task", "both")

_NAME = re.compile(r"^[a-z][a-z0-9_]*$")
_COLLECTOR = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
_REPO = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*$")
_ISSUE = re.compile(r"^(#\d+|https://github\.com/[^/]+/[^/]+/issues/\d+)$")


def _is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _check_bounds(label: str, value: Any, approved: bool, errors: list[str]) -> None:
    if value is None:
        if approved:
            errors.append(f"{label} must be [low, high] in metres")
        return
    if not (isinstance(value, list) and len(value) == 2 and all(_is_num(x) for x in value) and value[0] < value[1]):
        errors.append(f"{label} must be [low, high] with low < high, got {value!r}")


def validate(cfg: Any) -> list[str]:
    """All problems with one collection config (empty list when valid)."""
    if not isinstance(cfg, dict):
        return ["config must be a mapping"]
    errors: list[str] = []
    unknown = sorted(set(cfg) - set(REQUIRED_KEYS) - set(OPTIONAL_KEYS))
    if unknown:
        errors.append(f"unknown field(s) {unknown}")
    missing = [k for k in REQUIRED_KEYS if k not in cfg]
    if missing:
        errors.append(f"missing field(s) {missing}")
        return errors

    status = cfg["status"]
    if status not in STATUSES:
        errors.append(f"status must be one of {list(STATUSES)}, got {status!r}")
        return errors
    approved = status == "approved"

    if not (isinstance(cfg["name"], str) and _NAME.match(cfg["name"])):
        errors.append(f"name must be lower_snake_case, got {cfg['name']!r}")
    if cfg["task"] != CUTLERY_TASK:
        errors.append(f"task must be {CUTLERY_TASK}")

    # policy and parameters
    policy, params = cfg["policy"], cfg["parameters"]
    if not isinstance(params, dict):
        errors.append("parameters must be a mapping ({} when the policy takes none)")
        params = {}
    entry = SCRIPTED_POLICIES.get(policy) if isinstance(policy, str) else None
    if entry is None:
        if policy in PENDING_POLICIES and not approved:
            pass  # registered later by the data owner after review
        elif policy in PENDING_POLICIES:
            errors.append(f"policy '{policy}' is not registered yet; it cannot be approved")
        else:
            errors.append(f"unknown policy {policy!r}; registered: {sorted(SCRIPTED_POLICIES)}")
    elif "*" not in entry.tasks and CUTLERY_TASK not in entry.tasks:
        errors.append(f"policy '{policy}' is not registered for {CUTLERY_TASK}")
    else:
        given = params if approved else {k: v for k, v in params.items() if v is not None}
        try:
            validate_params(policy, entry, given)
        except SelectionError as exc:
            errors.append(str(exc))

    # sampling
    sampling = cfg["sampling"]
    if not isinstance(sampling, dict) or set(sampling) != {"distribution", "targets"}:
        errors.append("sampling must have exactly 'distribution' and 'targets'")
    else:
        dist, targets = sampling["distribution"], sampling["targets"]
        if dist == "standard":
            if targets:
                errors.append("standard sampling must have no targets")
        elif dist == "targeted":
            if not isinstance(targets, list) or not targets:
                errors.append("targeted sampling needs at least one target")
            else:
                n_before = len(errors)
                for i, t in enumerate(targets):
                    if not isinstance(t, dict) or set(t) != {"object", "x_bounds_m", "y_bounds_m", "evidence"}:
                        errors.append(f"targets[{i}] must have object, x_bounds_m, y_bounds_m, evidence")
                        continue
                    if t["object"] not in TARGET_OBJECTS and (approved or t["object"] is not None):
                        errors.append(f"targets[{i}].object must be one of {list(TARGET_OBJECTS)}")
                    _check_bounds(f"targets[{i}].x_bounds_m", t["x_bounds_m"], approved, errors)
                    _check_bounds(f"targets[{i}].y_bounds_m", t["y_bounds_m"], approved, errors)
                    if approved and not (isinstance(t["evidence"], str) and t["evidence"].strip()):
                        errors.append(f"targets[{i}].evidence must link the approved evaluation evidence")
                if len(errors) == n_before and all(t["object"] and t["x_bounds_m"] and t["y_bounds_m"] for t in targets):
                    objects = [t["object"] for t in targets]
                    if len(set(objects)) != len(objects):
                        errors.append("each object may appear in only one target")
                    else:
                        try:  # the same check generate.py --start_ranges runs before Isaac Sim starts
                            parse_start_ranges(cfg["task"], start_ranges_request(cfg))
                        except StartRangeError as err:
                            errors.append(f"targets: {err}")
        else:
            errors.append(f"sampling.distribution must be 'standard' or 'targeted', got {dist!r}")

    # seeds, counts, caps
    seeds = cfg["seeds"]
    if not isinstance(seeds, list) or not all(_is_int(s) and s >= 0 for s in seeds):
        errors.append("seeds must be a list of non-negative integers")
    elif len(set(seeds)) != len(seeds):
        errors.append("seeds must be unique")
    elif approved and not seeds:
        errors.append("an approved config needs at least one seed")
    if not (_is_int(cfg["success_target"]) and cfg["success_target"] > 0):
        errors.append("success_target must be a positive integer")
    for key, check in (("attempt_cap", _is_int), ("minutes_cap", _is_num)):
        value = cfg[key]
        if value is None:
            if approved:
                errors.append(f"{key} is required in an approved config")
        elif not (check(value) and value > 0):
            errors.append(f"{key} must be a positive number")
    if _is_int(cfg["attempt_cap"]) and _is_int(cfg["success_target"]) and cfg["attempt_cap"] < cfg["success_target"]:
        errors.append("attempt_cap must be at least success_target")

    # people and destinations
    for key, pattern, what in (
        ("assignment", _ISSUE, "an Issue reference like #12"),
        ("collector", _COLLECTOR, "a neutral collector ID like collector_03"),
        ("destination", _REPO, "a Hugging Face dataset repo ID like <org>/<unique_batch>"),
    ):
        value = cfg[key]
        if value is None:
            if approved:
                errors.append(f"{key} is required in an approved config ({what})")
        elif not (isinstance(value, str) and pattern.match(value)):
            errors.append(f"{key} must be {what}, got {value!r}")

    if "accept_on" in cfg and cfg["accept_on"] not in ACCEPT_ON:
        errors.append(f"accept_on must be one of {list(ACCEPT_ON)}")
    return errors


def start_ranges_request(cfg: dict) -> dict | None:
    """The generate.py --start_ranges request of a targeted config (None for standard sampling)."""
    sampling = cfg.get("sampling") or {}
    if sampling.get("distribution") != "targeted":
        return None
    return {t["object"]: {"x": list(t["x_bounds_m"]), "y": list(t["y_bounds_m"])} for t in sampling["targets"]}


def load(path: str | Path) -> dict:
    import yaml

    with Path(path).open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    if argv[0] == "--start-ranges-arg":  # print the generate.py value for one valid config
        import json

        cfg = load(argv[1])
        errors = validate(cfg)
        if errors:
            print("\n".join(errors), file=sys.stderr)
            return 1
        request = start_ranges_request(cfg)
        print(json.dumps(request) if request else "")
        return 0
    bad = 0
    for path in argv:
        errors = validate(load(path))
        if errors:
            bad += 1
            print(f"INVALID {path}")
            for e in errors:
                print(f"  - {e}")
        else:
            print(f"ok      {path}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
