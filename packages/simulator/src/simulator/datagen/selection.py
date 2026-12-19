"""Choose which scripted policy (state machine) ``scripts/datagen/generate.py`` runs, separately from the task.

The course generator picks the state machine from the task ID alone (``TASK_REGISTRY`` in
``generate.py``). This module adds an optional, reviewed choice of policy for that task:

* No ``--scripted_policy`` and ``--scripted_policy original_scripted`` resolve to the same thing: the
  task's own state machine from ``TASK_REGISTRY``, constructed exactly as before (``SMClass()``).
* Other names come only from ``SCRIPTED_POLICIES`` below, a reviewed allowlist mapping a name to a
  factory (``"module:Class"``) and the parameters it accepts. Only the data owner edits it; variant owners
  request an entry with their module, factory, parameter bounds and tests.
* Unknown names, tasks a policy is not registered for, unknown parameters and out-of-range values are
  rejected by ``validate_selection`` *before* Isaac Sim starts.

Before registration, a variant owner can run their own module with
``--scripted_policy dev:simulator.datagen.state_machine.variants.<module>:<Class>`` when the environment
variable ``PAI_ALLOW_DEV_POLICY=1`` is set. Such runs are marked ``registered: false`` in the attempt log
and never count toward a collection quota.

Pure Python on purpose (standard library only): ``generate.py`` imports it before the simulator, and the
unit tests run in the general environment. The policy class itself is imported by ``load_factory`` after
the app has started.
"""

from __future__ import annotations

import importlib
import json
import os
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

DEFAULT_POLICY = "original_scripted"
CUTLERY_TASK = "HCIS-CutleryArrangement-SingleArm-v0"
ANY_TASK = "*"

DEV_PREFIX = "dev:"
DEV_ENV_VAR = "PAI_ALLOW_DEV_POLICY"
VARIANTS_PACKAGE = "simulator.datagen.state_machine.variants"

_NAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")
_FACTORY_RE = re.compile(r"^[A-Za-z_][\w.]*:[A-Za-z_]\w*$")


class SelectionError(ValueError):
    """A scripted-policy choice that must be rejected before the simulator starts."""


@dataclass(frozen=True)
class ParamSpec:
    """One accepted parameter of a registered policy.

    ``kind`` is ``float``, ``int``, ``str`` or ``bool``. Numbers may carry inclusive ``low``/``high``
    bounds, any kind may list its ``choices``. A parameter without ``required`` takes ``default`` when
    omitted.
    """

    kind: type
    default: Any = None
    required: bool = False
    low: float | None = None
    high: float | None = None
    choices: tuple[Any, ...] | None = None
    unit: str = ""
    help: str = ""


@dataclass(frozen=True)
class PolicyEntry:
    """A reviewed registration. ``factory=None`` means the task's original state machine."""

    factory: str | None
    tasks: tuple[str, ...]
    params: Mapping[str, ParamSpec] = field(default_factory=dict)
    counts_as_method: bool = True
    description: str = ""


# Reviewed allowlist. Only the data owner edits this mapping (team/OWNERSHIP.md).
SCRIPTED_POLICIES: dict[str, PolicyEntry] = {
    DEFAULT_POLICY: PolicyEntry(
        factory=None,
        tasks=(ANY_TASK,),
        description="The task's course state machine, unchanged (generate.py TASK_REGISTRY).",
    ),
    "selector_example": PolicyEntry(
        factory=f"{VARIANTS_PACKAGE}.selector_example:SelectorExampleStateMachine",
        tasks=(CUTLERY_TASK,),
        counts_as_method=False,
        description=(
            "Delegates every call to the original cutlery state machine. It only exercises the selector "
            "and is never counted as a data collection method."
        ),
    ),
    # Registered 2026-12-17 after review of PR #15 (Issue #6). "original" order is accepted by the class for
    # paired dev checks but left out here, so baseline episodes cannot be saved under this name.
    "sequence_variation": PolicyEntry(
        factory=f"{VARIANTS_PACKAGE}.sequence_variation:SequenceVariationStateMachine",
        tasks=(CUTLERY_TASK,),
        params={
            "order": ParamSpec(
                str,
                default="reverse_original",
                choices=("reverse_original",),
                help="Utensil order: reverse_original = fork first, then knife (the original does knife first).",
            ),
        },
        description="Sequence variant: the team baseline with the two utensils handled in the other order.",
    ),
    "trajectory_variation": PolicyEntry(
        factory=f"{VARIANTS_PACKAGE}.trajectory_variation:TrajectoryVariationStateMachine",
        tasks=(CUTLERY_TASK,),
        params={
            "lift_offset_low_m": ParamSpec(
                float,
                default=0.0,
                low=-0.05,
                high=0.03,
                unit=" m",
                help="Lower bound of the per-episode carry-height offset added to the lift and transport targets.",
            ),
            "lift_offset_high_m": ParamSpec(
                float,
                default=0.0,
                low=-0.05,
                high=0.03,
                unit=" m",
                help="Upper bound of the offset; equal to the lower bound for one fixed offset.",
            ),
        },
        description="Trajectory variant: the team baseline with a per-episode carry-height offset after the grasp.",
    ),
    # Registered 2026-12-18 after review of PR #16 (Issue #7): only the piloted setting (knife, +25 mm along the
    # handle; 15/16 paired successes vs 15/16 original, 15/15 QA). Fork / both / other offsets need their own pilot.
    "grasp_variation": PolicyEntry(
        factory=f"{VARIANTS_PACKAGE}.grasp_variation:GraspVariationStateMachine",
        tasks=(CUTLERY_TASK,),
        params={
            "utensil": ParamSpec(str, default="knife", choices=("knife",), help="Utensil whose grasp point moves."),
            "local_handle_offset_m": ParamSpec(
                float, default=0.025, low=0.025, high=0.025, unit=" m",
                help="Grasp shift along the handle, toward the handle end (piloted value only).",
            ),
        },
        description="Grasp variant: the team baseline grasping the knife 25 mm further along its handle.",
    ),
    # Registered 2026-12-18 by the data owner for feedback round 1 (Issue #26 request 2, decision on #26).
    "knife_placed_start": PolicyEntry(
        factory=f"{VARIANTS_PACKAGE}.knife_placed_start:KnifePlacedStartStateMachine",
        tasks=(CUTLERY_TASK,),
        description=(
            "Feedback data: the knife starts where the baseline leaves it beside the plate; the robot moves above "
            "the knife's target, then does the baseline's fork half."
        ),
    ),
    # Registered 2026-12-19 by the data owner for feedback round 1 (Issue #26 request 1, PR #37 review).
    "knife_regrasp": PolicyEntry(
        factory=f"{VARIANTS_PACKAGE}.grasp_variation:KnifeRegraspStateMachine",
        tasks=(CUTLERY_TASK,),
        description=(
            "Feedback data: the grasp variant (knife +25 mm) with one scripted empty close 20-40 mm beside the knife, "
            "then reopen, re-centre and the normal knife grasp; fork unchanged."
        ),
    ),
}


@dataclass(frozen=True)
class Selection:
    """The validated choice: what ``generate.py`` constructs and what the attempt log records."""

    task: str
    name: str
    factory: str | None
    params: dict[str, Any]
    registered: bool
    counts_as_method: bool

    def describe(self) -> dict[str, Any]:
        return {
            "task": self.task,
            "name": self.name,
            "factory": self.factory or "TASK_REGISTRY[task] (original state machine)",
            "params": dict(self.params),
            "registered": self.registered,
            "counts_as_method": self.counts_as_method,
        }


def _parse_params(params_json: str | Mapping[str, Any] | None) -> dict[str, Any]:
    if params_json is None or params_json == "":
        return {}
    if isinstance(params_json, Mapping):
        return dict(params_json)
    try:
        value = json.loads(params_json)
    except json.JSONDecodeError as exc:
        raise SelectionError(f"--scripted_policy_params is not valid JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise SelectionError("--scripted_policy_params must be a JSON object, for example '{\"lift_offset_m\": 0.02}'")
    return value


def _check_value(policy: str, key: str, spec: ParamSpec, value: Any) -> Any:
    where = f"parameter '{key}' of '{policy}'"
    if spec.kind is float:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise SelectionError(f"{where} must be a number, got {value!r}")
        value = float(value)
    elif spec.kind is int:
        if isinstance(value, bool) or not isinstance(value, int):
            raise SelectionError(f"{where} must be an integer, got {value!r}")
    elif spec.kind is bool:
        if not isinstance(value, bool):
            raise SelectionError(f"{where} must be true or false, got {value!r}")
    elif spec.kind is str:
        if not isinstance(value, str):
            raise SelectionError(f"{where} must be a string, got {value!r}")
    else:  # pragma: no cover - registration error
        raise SelectionError(f"{where} has an unsupported kind {spec.kind!r}")
    if spec.low is not None and value < spec.low:
        raise SelectionError(f"{where} = {value} is below its lower bound {spec.low}{spec.unit}")
    if spec.high is not None and value > spec.high:
        raise SelectionError(f"{where} = {value} is above its upper bound {spec.high}{spec.unit}")
    if spec.choices is not None and value not in spec.choices:
        raise SelectionError(f"{where} = {value!r} is not one of {list(spec.choices)}")
    return value


def validate_params(policy: str, entry: PolicyEntry, raw: Mapping[str, Any]) -> dict[str, Any]:
    """Return the complete parameter set (defaults filled in), or raise ``SelectionError``."""
    unknown = sorted(set(raw) - set(entry.params))
    if unknown:
        accepted = sorted(entry.params) or "none"
        raise SelectionError(f"'{policy}' does not accept parameter(s) {unknown}; accepted: {accepted}")
    resolved: dict[str, Any] = {}
    for key, spec in entry.params.items():
        if key in raw:
            resolved[key] = _check_value(policy, key, spec, raw[key])
        elif spec.required:
            raise SelectionError(f"'{policy}' needs parameter '{key}'")
        else:
            resolved[key] = spec.default
    return resolved


def registered_names(task: str, registry: Mapping[str, PolicyEntry] = SCRIPTED_POLICIES) -> list[str]:
    return sorted(n for n, e in registry.items() if ANY_TASK in e.tasks or task in e.tasks)


def validate_selection(
    task: str,
    name: str | None = None,
    params_json: str | Mapping[str, Any] | None = None,
    *,
    environ: Mapping[str, str] = os.environ,
    registry: Mapping[str, PolicyEntry] = SCRIPTED_POLICIES,
) -> Selection:
    """Check a policy choice without importing the simulator; raise ``SelectionError`` if it is not allowed."""
    raw_params = _parse_params(params_json)

    if name is not None and name.startswith(DEV_PREFIX):
        factory = name[len(DEV_PREFIX) :]
        if environ.get(DEV_ENV_VAR) != "1":
            raise SelectionError(
                f"'{name}' is an unregistered development policy; set {DEV_ENV_VAR}=1 to run it for a local test. "
                "Its episodes never count toward a collection quota."
            )
        if not _FACTORY_RE.match(factory) or not factory.startswith(VARIANTS_PACKAGE + "."):
            raise SelectionError(
                f"a development policy must be '{DEV_PREFIX}{VARIANTS_PACKAGE}.<module>:<Class>', got '{name}'"
            )
        return Selection(task, name, factory, raw_params, registered=False, counts_as_method=False)

    policy = DEFAULT_POLICY if name is None else name
    if not _NAME_RE.match(policy):
        raise SelectionError(f"invalid scripted policy name '{policy}' (use lower_snake_case)")
    entry = registry.get(policy)
    if entry is None:
        raise SelectionError(
            f"unknown scripted policy '{policy}' for task '{task}'. Registered: {registered_names(task, registry)}. "
            "New policies are added by the data owner after review (team/OWNERSHIP.md)."
        )
    if ANY_TASK not in entry.tasks and task not in entry.tasks:
        raise SelectionError(
            f"scripted policy '{policy}' is not registered for task '{task}' (only {list(entry.tasks)})"
        )
    params = validate_params(policy, entry, raw_params)
    return Selection(task, policy, entry.factory, params, registered=True, counts_as_method=entry.counts_as_method)


def load_factory(
    selection: Selection,
    original_cls: Callable[[], Any],
    *,
    import_module: Callable[[str], Any] = importlib.import_module,
) -> Callable[[], Any]:
    """Return a zero-argument constructor for the selected state machine.

    The default (``original_scripted``) returns ``original_cls`` itself, so ``generate.py`` still runs
    ``SMClass()`` exactly as the course code does. Call this only after the simulator app has started.
    """
    if selection.factory is None:
        if selection.params:
            raise SelectionError(f"'{selection.name}' takes no parameters")
        return original_cls
    module_name, attr = selection.factory.split(":")
    cls = getattr(import_module(module_name), attr)
    if not selection.params:
        return cls
    params = dict(selection.params)

    def factory():
        return cls(**params)

    factory.__name__ = f"{attr}_with_params"
    factory.policy_cls = cls  # generate.py reads class-level hooks (configure_env_cfg) from here
    return factory
