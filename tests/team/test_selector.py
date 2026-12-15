"""Scripted-policy selector: default/explicit-original equivalence, example selection, rejection of bad
names and parameters, and that generate.py validates before Isaac Sim starts.

These run in the general environment without Isaac Sim: the selector is pure Python, the state machine
modules are checked by reading their source (they import isaaclab), and generate.py is checked by its AST.
The simulator-side counterpart is tests/sim/check_selector.py.
"""

from __future__ import annotations

import ast
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SIM_SRC = ROOT / "packages" / "simulator" / "src"
if str(SIM_SRC) not in sys.path:
    sys.path.insert(0, str(SIM_SRC))

from simulator.datagen import selection as sel  # noqa: E402
from simulator.datagen.attempt_log import AttemptLog, read_attempt_log  # noqa: E402
from simulator.datagen.state_machine.variants.episode_rng import EpisodeRng, episode_seed  # noqa: E402

CUTLERY = sel.CUTLERY_TASK
CUP = "HCIS-CupStacking-SingleArm-v0"
GENERATE = ROOT / "scripts" / "datagen" / "generate.py"
STATE_MACHINES = SIM_SRC / "simulator" / "datagen" / "state_machine"


class OriginalSM:  # stands in for TASK_REGISTRY[task][0]
    pass


# ---------------------------------------------------------------- default vs explicit original


@pytest.mark.parametrize("task", [CUTLERY, CUP])
def test_omitted_policy_and_original_scripted_resolve_identically(task):
    implicit = sel.validate_selection(task, None, None, environ={})
    explicit = sel.validate_selection(task, "original_scripted", "{}", environ={})
    assert implicit == explicit
    assert implicit.name == "original_scripted" and implicit.factory is None and implicit.params == {}
    assert implicit.registered and implicit.counts_as_method
    # generate.py then constructs SMClass() exactly as the course code does
    assert sel.load_factory(implicit, OriginalSM) is OriginalSM
    assert sel.load_factory(explicit, OriginalSM) is OriginalSM


def test_original_takes_no_parameters():
    with pytest.raises(sel.SelectionError, match="does not accept"):
        sel.validate_selection(CUTLERY, "original_scripted", '{"lift_offset_m": 0.01}', environ={})


# ---------------------------------------------------------------- the example


def test_selector_example_is_selected_and_never_a_method():
    s = sel.validate_selection(CUTLERY, "selector_example", None, environ={})
    assert s.registered and not s.counts_as_method
    module_name, attr = s.factory.split(":")
    assert module_name == "simulator.datagen.state_machine.variants.selector_example"

    fake_cls = type(attr, (), {})
    imported = []

    def fake_import(name):
        imported.append(name)
        return types.SimpleNamespace(**{attr: fake_cls})

    assert sel.load_factory(s, OriginalSM, import_module=fake_import) is fake_cls
    assert imported == [module_name]


def test_selector_example_only_delegates_to_the_original():
    tree = ast.parse((STATE_MACHINES / "variants" / "selector_example.py").read_text())
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "SelectorExampleStateMachine")
    assert [ast.unparse(b) for b in cls.bases] == ["CutleryArrangementStateMachine"]
    imports = [ast.unparse(n) for n in tree.body if isinstance(n, ast.ImportFrom)]
    assert "from simulator.datagen.state_machine.cutlery_arrangement import CutleryArrangementStateMachine" in imports

    original = ast.parse((STATE_MACHINES / "cutlery_arrangement.py").read_text())
    orig_cls = next(n for n in original.body if isinstance(n, ast.ClassDef) and n.name == "CutleryArrangementStateMachine")
    orig_methods = {n.name for n in orig_cls.body if isinstance(n, ast.FunctionDef)}

    overridden = [n for n in cls.body if isinstance(n, ast.FunctionDef)]
    assert {m.name for m in overridden} >= {"setup", "reset", "pre_step", "get_action", "advance", "success_mask"}
    for fn in overridden:
        if fn.name == "episode_info":  # logging only, never changes behaviour
            continue
        assert fn.name in orig_methods, f"{fn.name} is not a hook of the original"
        body = [s for s in fn.body if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))]
        assert len(body) == 1, f"{fn.name} must be a single delegating statement"
        call = body[0].value
        assert isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute), fn.name
        assert ast.unparse(call.func) == f"super().{fn.name}", f"{fn.name} must call super().{fn.name}"
        passed = [ast.unparse(a) for a in call.args]
        expected = [a.arg for a in fn.args.args[1:]]
        assert passed == expected, f"{fn.name} must pass its arguments through unchanged"


# ---------------------------------------------------------------- rejection


@pytest.mark.parametrize(
    "name, params, message",
    [
        ("bogus_policy", None, "unknown scripted policy 'bogus_policy'"),
        ("Bad-Name", None, "invalid scripted policy name"),
        ("trajectory_variation", None, "unknown scripted policy"),  # pending until registered
        ("selector_example", '{"x": 1}', "does not accept"),
        ("selector_example", "not json", "not valid JSON"),
        ("selector_example", "[1, 2]", "must be a JSON object"),
    ],
)
def test_bad_choices_are_rejected(name, params, message):
    with pytest.raises(sel.SelectionError, match=message):
        sel.validate_selection(CUTLERY, name, params, environ={})


def test_unknown_name_lists_registered_choices():
    with pytest.raises(sel.SelectionError) as info:
        sel.validate_selection(CUTLERY, "nope", environ={})
    assert "original_scripted" in str(info.value) and "selector_example" in str(info.value)


def test_policy_registered_for_another_task_is_rejected():
    with pytest.raises(sel.SelectionError, match="not registered for task"):
        sel.validate_selection(CUP, "selector_example", environ={})


def test_parameters_are_typed_bounded_and_defaulted():
    registry = {
        "demo": sel.PolicyEntry(
            factory="simulator.datagen.state_machine.variants.demo:Demo",
            tasks=(CUTLERY,),
            params={
                "lift_offset_m": sel.ParamSpec(float, default=0.0, low=0.0, high=0.08, unit=" m"),
                "repeats": sel.ParamSpec(int, default=1, low=1, high=3),
                "order": sel.ParamSpec(str, default="original", choices=("original", "reverse_original")),
                "utensil": sel.ParamSpec(str, required=True, choices=("fork", "knife")),
            },
        )
    }

    def check(params):
        return sel.validate_selection(CUTLERY, "demo", params, environ={}, registry=registry).params

    assert check({"utensil": "fork"}) == {"lift_offset_m": 0.0, "repeats": 1, "order": "original", "utensil": "fork"}
    assert check({"utensil": "knife", "lift_offset_m": 0.05})["lift_offset_m"] == 0.05
    assert check({"utensil": "knife", "lift_offset_m": 0})["lift_offset_m"] == 0.0  # int accepted as float
    for bad, msg in [
        ({}, "needs parameter 'utensil'"),
        ({"utensil": "spoon"}, "not one of"),
        ({"utensil": "fork", "lift_offset_m": 0.2}, "above its upper bound"),
        ({"utensil": "fork", "lift_offset_m": -0.01}, "below its lower bound"),
        ({"utensil": "fork", "lift_offset_m": "0.02"}, "must be a number"),
        ({"utensil": "fork", "repeats": True}, "must be an integer"),
        ({"utensil": "fork", "repeats": 1.5}, "must be an integer"),
        ({"utensil": "fork", "speed": 2}, "does not accept"),
    ]:
        with pytest.raises(sel.SelectionError, match=msg):
            check(bad)


def test_development_policies_need_opt_in_and_stay_in_the_variants_package():
    name = "dev:simulator.datagen.state_machine.variants.trajectory_variation:TrajectoryVariationStateMachine"
    with pytest.raises(sel.SelectionError, match="PAI_ALLOW_DEV_POLICY"):
        sel.validate_selection(CUTLERY, name, environ={})
    with pytest.raises(sel.SelectionError, match="must be 'dev:"):
        sel.validate_selection(CUTLERY, "dev:os:system", environ={"PAI_ALLOW_DEV_POLICY": "1"})
    s = sel.validate_selection(CUTLERY, name, '{"lift_offset_m": 0.02}', environ={"PAI_ALLOW_DEV_POLICY": "1"})
    assert not s.registered and not s.counts_as_method and s.params == {"lift_offset_m": 0.02}


def test_every_registration_points_at_an_existing_class():
    for name, entry in sel.SCRIPTED_POLICIES.items():
        assert sel._NAME_RE.match(name)
        if entry.factory is None:
            continue
        module_name, attr = entry.factory.split(":")
        assert module_name.startswith(sel.VARIANTS_PACKAGE + ".")
        path = SIM_SRC / Path(*module_name.split(".")).with_suffix(".py")
        assert path.is_file(), path
        classes = {n.name for n in ast.parse(path.read_text()).body if isinstance(n, ast.ClassDef)}
        assert attr in classes, f"{attr} not defined in {path}"


# ---------------------------------------------------------------- generate.py wiring


def _calls(tree, name):
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            fname = func.id if isinstance(func, ast.Name) else getattr(func, "attr", None)
            if fname == name:
                out.append(node)
    return out


def test_generate_validates_the_policy_before_isaac_sim_starts():
    tree = ast.parse(GENERATE.read_text())
    validate = _calls(tree, "validate_selection")
    launch = _calls(tree, "AppLauncher")
    assert len(validate) == 1 and len(launch) == 1
    assert validate[0].lineno < launch[0].lineno
    # the validation runs at module level, not inside main()
    top_level_lines = {n.lineno for n in tree.body}
    try_block = next(n for n in tree.body if isinstance(n, ast.Try) and _calls(n, "validate_selection"))
    assert try_block.lineno in top_level_lines


def test_generate_constructs_the_selected_factory_and_keeps_the_task_registry():
    src = GENERATE.read_text()
    tree = ast.parse(src)
    assert "SMClass, device = TASK_REGISTRY[task_name]" in src
    assert "sm_factory = load_factory(selection, SMClass)" in src
    assert "sm = sm_factory()" in src
    assert not _calls(tree, "SMClass"), "the state machine must be built through the selector"
    # course defaults of the new flags keep course behaviour
    assert "default=\"state_machine\"" in src


# ---------------------------------------------------------------- attempt log and private RNG


def test_attempt_log_round_trip_and_refuses_to_overwrite(tmp_path):
    path = tmp_path / "logs" / "pilot.jsonl"
    log = AttemptLog(path, {"task": CUTLERY, "seed": 7})
    log.attempt(attempt=1, env_id=0, sm_success=True, task_success=False, accepted=True)
    log.attempt(attempt=2, env_id=0, sm_success=False, task_success=False, accepted=False)
    log.close(stop_reason="completed")
    records = read_attempt_log(path)
    assert [r["type"] for r in records] == ["header", "attempt", "attempt", "summary"]
    assert records[0]["seed"] == 7 and records[-1]["attempts"] == 2 and records[-1]["accepted"] == 1
    with pytest.raises(FileExistsError):
        AttemptLog(path, {})


def test_episode_rng_is_reproducible_private_and_per_episode():
    torch = pytest.importorskip("torch")
    torch.manual_seed(123)
    before = torch.get_rng_state().clone()

    def draws(seed, stream, episodes):
        rng = EpisodeRng(seed, stream)
        out = []
        for _ in range(episodes):
            rng.next_episode()
            out.append(rng.uniform(0.0, 1.0, (3,)).tolist())
        return out

    a, b = draws(5, "trajectory_variation", 3), draws(5, "trajectory_variation", 3)
    assert a == b
    assert a[0] != a[1] != a[2]
    assert draws(5, "grasp_variation", 1)[0] != a[0]
    assert draws(6, "trajectory_variation", 1)[0] != a[0]
    assert torch.equal(torch.get_rng_state(), before), "EpisodeRng must not touch the global generator"
    assert episode_seed(None, "x", 0) == episode_seed(0, "x", 0)
    with pytest.raises(RuntimeError):
        EpisodeRng(1, "x").uniform(0, 1, (1,))
