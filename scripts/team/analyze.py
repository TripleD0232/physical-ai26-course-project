"""Summarize rollout logs of one evaluation phase: success rates with Wilson intervals, per cell, light bin and wording,
and paired comparisons between checkpoints.

    # general shell
    uv run python scripts/team/analyze.py configs/experiments/<copy>.yaml --manifest outputs/evaluation/<name>/<run id>/manifest.json
    uv run python scripts/team/analyze.py configs/experiments/<copy>.yaml \
        --log baseline=outputs/rollout/<a>.jsonl --log targeted=outputs/rollout/<b>.jsonl \
        --store stores/cutlery_baseline_train_v1 --exclude-episodes 71,81,96 --name <summary name>

The config fixes the phase, the seeds and the specs. Every log's header seed must be one of the config's seeds, and a
development summary refuses any seed that a final-phase config in configs/experiments/ holds out. ``--manifest``
(from scripts/team/evaluate.py) reads the copied rollout logs and the counts rollout printed; smoke manifests are
refused unless ``--allow-smoke``. Several logs with the same label (one per seed) are one checkpoint.

Aborted episodes (manual reset, closed app) are reported but left out of every denominator. A failed episode is
always a 40 s time-out: the task has no other termination. Cells, light bins and wording forms come from the spec
files (grid edges as in data_verification: a value on a cell's upper edge belongs to the next cell, the area's upper
edge to the last cell). Empty bins are "unavailable"; bins with fewer than ``--sparse`` finished runs are flagged.

Comparisons take the first label as the reference. Trials are called paired only when every shared (seed, episode)
has the same start positions, lighting and instruction in both logs; then the discordant counts and an exact
two-sided McNemar p-value are reported, otherwise the comparison is labelled unpaired.

The rollout log holds only each episode's start factors and outcome, so failure stages (missed grasp, drop,
misplacement) cannot be derived from it. Instead ``failure_review_<label>.csv`` lists every failed episode with its
start factors for a person to fill from video or the GUI.

``--store`` also runs ``scripts/store.py compare`` with the config's specs and every log (the store's findings are
replaced for that spec and log), and ``queries/run_outcomes_by_cell.rq``. ``compare`` counts every episode in the
store; ``--exclude-episodes`` recounts the dataset episodes per position cell without the listed episodes (the ones
training left out) and marks runs whose cell falls below the minimum after the exclusion.

Outputs: ``results/evaluation/<name>/`` with ``summary.md``, ``summary.json``, PNG figures and the review CSVs.
Exit code 0 on success, 2 when the inputs are refused.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import re
import subprocess
import sys
from dataclasses import dataclass, field
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "team"))
for _p in (ROOT / "packages" / "data_verification" / "src", ROOT / "packages" / "simulator" / "src"):
    if str(_p) not in sys.path:
        sys.path.append(str(_p))

import evaluate  # noqa: E402  (config validation and the held-out seed list)
from data_verification.grid import cell_edge, lattice_index  # noqa: E402
from data_verification.rollout_log import RolloutLog, RolloutRun, read_rollout_log  # noqa: E402

Z95 = 1.959963984540054
POSITION_TOL_M = 1e-4  # same seed and episode must start within 0.1 mm to count as the same condition
LIGHT_TOL = 1e-2  # intensity and kelvin
STAGES = ("missed_grasp", "dropped", "misplaced", "other")


class AnalyzeError(ValueError):
    pass


# ---- statistics (no scipy in the general environment) ---------------------------------------------


def wilson(k: int, n: int, z: float = Z95) -> tuple[float, float] | None:
    """95% Wilson score interval of k successes in n trials; None when n is 0."""
    if n <= 0:
        return None
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def newcombe_diff(k1: int, n1: int, k2: int, n2: int) -> tuple[float, float] | None:
    """95% interval of p2 - p1 for independent samples (Newcombe's hybrid score method 10)."""
    a, b = wilson(k1, n1), wilson(k2, n2)
    if a is None or b is None:
        return None
    p1, p2 = k1 / n1, k2 / n2
    d = p2 - p1
    return d - math.sqrt((p2 - b[0]) ** 2 + (a[1] - p1) ** 2), d + math.sqrt((b[1] - p2) ** 2 + (p1 - a[0]) ** 2)


def mcnemar_exact(b: int, c: int) -> float:
    """Exact two-sided McNemar p-value: binomial test of b discordant pairs out of b + c at p = 0.5."""
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(Fraction(math.comb(n, i), 2 ** n) for i in range(min(b, c) + 1))
    return float(min(Fraction(1), 2 * tail))


def rate(k: int, n: int) -> dict:
    ci = wilson(k, n)
    return {"successes": k, "trials": n, "rate": None if n == 0 else k / n,
            "wilson95": None if ci is None else [ci[0], ci[1]]}


def fmt_rate(r: dict, sparse: int | None = None) -> str:
    if r["trials"] == 0:
        return "unavailable"
    lo, hi = r["wilson95"]
    flag = " *" if sparse is not None and r["trials"] < sparse else ""
    return f"{r['successes']}/{r['trials']} = {100 * r['rate']:.0f}% [{100 * lo:.0f}, {100 * hi:.0f}]{flag}"


# ---- specs ---------------------------------------------------------------------------------------------


@dataclass
class Grid:
    """One 2-D grid from a spec: an object's start area (x, y) or a light's (intensity, temperature) range."""

    axis: str  # object_pose | lighting
    name: str  # object or light name
    x: tuple[Decimal, Decimal, int]
    y: tuple[Decimal, Decimal, int]
    min_per_cell: int
    xlabel: str
    ylabel: str

    def value(self, run: RolloutRun) -> tuple[float, float] | None:
        src = run.object_positions if self.axis == "object_pose" else run.lighting
        v = src.get(self.name)
        return None if v is None else (v[0], v[1])

    def cell(self, v: tuple[float, float]) -> tuple[int, int]:
        return (lattice_index(Decimal(str(v[0])), *self.x), lattice_index(Decimal(str(v[1])), *self.y))

    def inside(self, cell: tuple[int, int]) -> bool:
        return 0 <= cell[0] < self.x[2] and 0 <= cell[1] < self.y[2]

    def edges(self, axis: str, i: int) -> tuple[float, float]:
        lo, hi, n = self.x if axis == "x" else self.y
        return float(cell_edge(lo, hi, n, i)), float(cell_edge(lo, hi, n, i + 1))


@dataclass
class Reference:
    obj: str
    form: str  # name | color
    phrase: str


@dataclass
class Specs:
    grids: list[Grid] = field(default_factory=list)
    references: list[Reference] = field(default_factory=list)
    files: list[str] = field(default_factory=list)


def _dec(v) -> Decimal:
    return Decimal(str(v.toPython()))


def load_specs(paths: list[str | Path]) -> Specs:
    from rdflib import RDF, Graph

    from data_verification.graph import CP

    specs = Specs()
    for path in paths:
        g = Graph().parse(str(ROOT / path if not Path(path).is_absolute() else path), format="turtle")
        specs.files.append(str(path))
        for req in sorted(g.subjects(RDF.type, CP.ObjectPositionRequirement)):
            name = str(g.value(g.value(req, CP.hasTaskObject), CP.name))
            area = g.value(req, CP.hasAreaConfiguration)
            grid = g.value(area, CP.hasCoverageGrid)
            specs.grids.append(Grid(
                "object_pose", name,
                (_dec(g.value(area, CP.areaXMin)), _dec(g.value(area, CP.areaXMax)), int(g.value(grid, CP.numCellW))),
                (_dec(g.value(area, CP.areaYMin)), _dec(g.value(area, CP.areaYMax)), int(g.value(grid, CP.numCellH))),
                int(g.value(req, CP.minEpisodesPerCell)), "x (m)", "y (m)"))
        for req in sorted(g.subjects(RDF.type, CP.LightingRequirement)):
            specs.grids.append(Grid(
                "lighting", str(g.value(req, CP.lightName)),
                (_dec(g.value(req, CP.intensityMin)), _dec(g.value(req, CP.intensityMax)), int(g.value(req, CP.numBinsIntensity))),
                (_dec(g.value(req, CP.colorTemperatureMin)), _dec(g.value(req, CP.colorTemperatureMax)),
                 int(g.value(req, CP.numBinsColorTemperature))),
                int(g.value(req, CP.minEpisodesPerCell)), "intensity", "color temperature (K)"))
        for req in sorted(g.subjects(RDF.type, CP.ColorReferenceRequirement)):
            obj = str(g.value(g.value(req, CP.hasTaskObject), CP.name))
            for ref in sorted(g.objects(req, CP.hasReference)):
                form = "name" if (ref, RDF.type, CP.NameReference) in g else "color"
                specs.references.append(Reference(obj, form, str(g.value(ref, CP.phrase))))
    return specs


def wording(instruction: str | None, refs: list[Reference]) -> dict[str, str]:
    """object -> 'name' | 'color' | 'unknown' from the phrases in the episode's task text (whole words, any case)."""
    out: dict[str, str] = {}
    for obj in sorted({r.obj for r in refs}):
        forms = {r.form for r in refs if r.obj == obj and instruction
                 and re.search(rf"(?<!\w){re.escape(r.phrase)}(?!\w)", instruction, re.IGNORECASE)}
        out[obj] = forms.pop() if len(forms) == 1 else "unknown"
    return out


def episode_form(forms: dict[str, str]) -> str:
    values = set(forms.values())
    return values.pop() if len(values) == 1 else "mixed"


# ---- inputs --------------------------------------------------------------------------------------------


@dataclass
class Source:
    label: str
    path: Path
    log: RolloutLog
    expected_rounds: int | None = None
    printed_final: dict | None = None
    manifest: str | None = None


def _split_label(arg: str) -> tuple[str | None, str]:
    if "=" in arg and not Path(arg).exists():
        label, path = arg.split("=", 1)
        return label, path
    return None, arg


def sources_from_manifest(arg: str, phase: str, allow_smoke: bool) -> list[Source]:
    label, path = _split_label(arg)
    mpath = Path(path)
    m = json.loads(mpath.read_text())
    if m.get("stage") != "evaluation":
        raise AnalyzeError(f"{mpath} is not an evaluation manifest")
    if m.get("smoke") and not allow_smoke:
        raise AnalyzeError(f"{mpath} is a smoke run (pipeline check); pass --allow-smoke to summarize it")
    if m.get("phase") != phase:
        raise AnalyzeError(f"{mpath} is a {m.get('phase')} run; the config is {phase}")
    label = label or m["name"]
    out = []
    for run in m.get("runs", []):
        copy = run.get("rollout_log_copy")
        p = mpath.parent / copy if copy else (ROOT / run["rollout_log"] if run.get("rollout_log") else None)
        if p is None:
            continue
        out.append(Source(label, p, read_rollout_log(p), run.get("eval_rounds"), run.get("printed_final"), str(mpath)))
    if not out:
        raise AnalyzeError(f"{mpath} lists no rollout log")
    return out


def check_seeds(sources: list[Source], cfg: dict, reserved: dict[int, str]) -> None:
    """Refuse logs from seeds outside the config, and held-out final seeds in a development summary."""
    ev = cfg["evaluation"]
    for s in sources:
        seed = s.log.header.get("seed")
        if ev["phase"] == "development" and seed in reserved:
            raise AnalyzeError(f"{s.path}: seed {seed} is held out for the final phase ({reserved[seed]}); "
                               "it never enters a development summary")
        if seed not in ev["seeds"]:
            raise AnalyzeError(f"{s.path}: seed {seed!r} is not one of {cfg['name']}'s {ev['phase']} seeds {ev['seeds']}")
    seen: dict[tuple[str, int], Path] = {}
    for s in sources:
        key = (s.label, s.log.header.get("seed"))
        if key in seen:
            raise AnalyzeError(f"label {s.label!r} has two logs for seed {key[1]}: {seen[key]} and {s.path}")
        seen[key] = s.path


def reconcile(s: Source, cfg: dict, task_sha: str | None) -> list[str]:
    """Differences between a log, its header, the config and what rollout printed."""
    h, notes = s.log.header, []
    idx = sorted(r.index for r in s.log.runs)
    if idx != list(range(len(idx))):
        notes.append(f"episode indices are not 0..{len(idx) - 1}")
    if s.expected_rounds is not None and len(idx) != s.expected_rounds:
        notes.append(f"{len(idx)} episodes logged, {s.expected_rounds} requested")
    if h.get("episode_length_s") != evaluate.EPISODE_LENGTH_S:
        notes.append(f"header episode_length_s {h.get('episode_length_s')!r}, graded is {evaluate.EPISODE_LENGTH_S}")
    if task_sha and h.get("eval_sha256") != task_sha:
        notes.append("header eval_sha256 differs from the current eval file")
    if not str(h.get("eval_file", "")).endswith(cfg["evaluation"]["task_file"]):
        notes.append(f"header eval_file {h.get('eval_file')!r}")
    if h.get("num_envs") != cfg["evaluation"]["num_envs"]:
        notes.append(f"header num_envs {h.get('num_envs')!r}, config {cfg['evaluation']['num_envs']}")
    pf = s.printed_final
    if pf:
        # rollout's printed rate divides by eval_rounds, so aborted episodes count as failures there.
        if pf["successes"] != s.log.successes:
            notes.append(f"rollout printed {pf['successes']} successes, the log has {s.log.successes}")
        if pf["episodes"] != len(s.log.runs):
            notes.append(f"rollout printed {pf['episodes']} episodes, the log has {len(s.log.runs)}")
    return notes


# ---- summaries -----------------------------------------------------------------------------------------


def runs_of(sources: list[Source], label: str) -> list[tuple[int, RolloutRun]]:
    return [(s.log.header["seed"], r) for s in sources if s.label == label for r in s.log.runs]


def grid_table(grid: Grid, runs: list[RolloutRun], sparse: int) -> dict:
    """Success per cell of one grid, every cell of the area listed (empty ones unavailable), plus outside cells."""
    cells: dict[tuple[int, int], list[int]] = {}
    missing = 0
    for r in runs:
        v = grid.value(r)
        if v is None:
            missing += 1
            continue
        t = cells.setdefault(grid.cell(v), [0, 0, 0])
        if r.finished:
            t[0] += r.succeeded
            t[1] += 1
        else:
            t[2] += 1
    nx, ny = grid.x[2], grid.y[2]
    keys = [(i, j) for j in range(ny) for i in range(nx)] + sorted(k for k in cells if not grid.inside(k))
    out = []
    for i, j in keys:
        k, n, ab = cells.get((i, j), [0, 0, 0])
        out.append({"i": i, "j": j, "inside": grid.inside((i, j)), "x": grid.edges("x", i), "y": grid.edges("y", j),
                    **rate(k, n), "aborted": ab, "available": n > 0, "sparse": 0 < n < sparse})
    rows = []
    for j in range(ny):
        k = sum(c["successes"] for c in out if c["j"] == j and c["inside"])
        n = sum(c["trials"] for c in out if c["j"] == j and c["inside"])
        rows.append({"j": j, "y": grid.edges("y", j), **rate(k, n), "sparse": 0 < n < sparse})
    return {"axis": grid.axis, "name": grid.name, "nx": nx, "ny": ny, "xlabel": grid.xlabel, "ylabel": grid.ylabel,
            "x_range": [float(grid.x[0]), float(grid.x[1])], "y_range": [float(grid.y[0]), float(grid.y[1])],
            "cells": out, "rows": rows, "runs_without_value": missing}


def label_summary(sources: list[Source], label: str, specs: Specs, sparse: int) -> dict:
    seeded = runs_of(sources, label)
    runs = [r for _, r in seeded]
    fin = [r for r in runs if r.finished]
    per_seed = {}
    for seed in sorted({s for s, _ in seeded}):
        sr = [r for s, r in seeded if s == seed]
        f = [r for r in sr if r.finished]
        per_seed[str(seed)] = {**rate(sum(r.succeeded for r in f), len(f)), "aborted": len(sr) - len(f)}
    forms: dict[str, list[int]] = {}
    per_object: dict[str, dict[str, list[int]]] = {}
    for r in fin:
        w = wording(r.instruction, specs.references)
        t = forms.setdefault(episode_form(w), [0, 0])
        t[0] += r.succeeded
        t[1] += 1
        for obj, form in w.items():
            t = per_object.setdefault(obj, {}).setdefault(form, [0, 0])
            t[0] += r.succeeded
            t[1] += 1
    for form in ("name", "color"):
        forms.setdefault(form, [0, 0])
    return {
        "label": label, "logs": [str(s.path) for s in sources if s.label == label],
        "overall": {**rate(sum(r.succeeded for r in fin), len(fin)), "aborted": len(runs) - len(fin), "episodes": len(runs)},
        "per_seed": per_seed,
        "grids": [grid_table(g, runs, sparse) for g in specs.grids],
        "wording": {f: {**rate(*v), "sparse": 0 < v[1] < sparse} for f, v in sorted(forms.items())},
        "wording_per_object": {o: {f: rate(*v) for f, v in sorted(d.items())} for o, d in sorted(per_object.items())},
    }


def same_conditions(a: RolloutRun, b: RolloutRun) -> bool:
    pa, pb = a.object_positions, b.object_positions
    la, lb = a.lighting, b.lighting
    if set(pa) != set(pb) or set(la) != set(lb) or a.instruction != b.instruction:
        return False
    if any(abs(x - y) > POSITION_TOL_M for k in pa for x, y in zip(pa[k], pb[k])):
        return False
    return not any(abs(x - y) > LIGHT_TOL for k in la for x, y in zip(la[k], lb[k]))


def compare_labels(sources: list[Source], ref: str, other: str) -> dict:
    a = {(s, r.index): r for s, r in runs_of(sources, ref)}
    b = {(s, r.index): r for s, r in runs_of(sources, other)}
    shared = sorted(set(a) & set(b))
    mismatched = [k for k in shared if not same_conditions(a[k], b[k])]
    paired = bool(shared) and not mismatched
    fa = [r for r in a.values() if r.finished]
    fb = [r for r in b.values() if r.finished]
    ka, kb = sum(r.succeeded for r in fa), sum(r.succeeded for r in fb)
    ra, rb = rate(ka, len(fa)), rate(kb, len(fb))
    out = {
        "reference": ref, "other": other, "reference_rate": ra, "other_rate": rb,
        "difference_pp": None if ra["rate"] is None or rb["rate"] is None else 100 * (rb["rate"] - ra["rate"]),
        "shared_episodes": len(shared), "only_reference": len(set(a) - set(b)), "only_other": len(set(b) - set(a)),
        "mismatched_conditions": [list(k) for k in mismatched[:20]], "mismatched_count": len(mismatched),
        "paired": paired,
    }
    ci = newcombe_diff(ka, len(fa), kb, len(fb))
    out["difference_ci95_pp_unpaired"] = None if ci is None else [100 * ci[0], 100 * ci[1]]
    if paired:
        both = [k for k in shared if a[k].finished and b[k].finished]
        n11 = sum(a[k].succeeded and b[k].succeeded for k in both)
        bb = sum(a[k].succeeded and not b[k].succeeded for k in both)
        cc = sum(not a[k].succeeded and b[k].succeeded for k in both)
        out.update(pairs=len(both), pairs_dropped_aborted=len(shared) - len(both), both_succeeded=n11,
                   reference_only_succeeded=bb, other_only_succeeded=cc, both_failed=len(both) - n11 - bb - cc,
                   paired_difference_pp=None if not both else 100 * (cc - bb) / len(both),
                   mcnemar_exact_p=mcnemar_exact(bb, cc))
    return out


# ---- store comparison and dataset cell counts ----------------------------------------------------------


def _store_cmd(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(ROOT / "scripts" / "store.py"), *args], cwd=ROOT,
                          capture_output=True, text=True)


def dataset_positions(store: Path) -> dict[int, dict[str, tuple[float, float]]]:
    out = _store_cmd("query", "--store", str(store), "--query-file", str(ROOT / "queries" / "episodes.rq"), "--format", "csv")
    if out.returncode != 0:
        raise AnalyzeError(f"episodes.rq failed: {out.stderr.strip()}")
    eps: dict[int, dict[str, tuple[float, float]]] = {}
    for row in csv.DictReader(io.StringIO(out.stdout)):
        eps.setdefault(int(row["episode"]), {})[row["object"]] = (float(row["x"]), float(row["y"]))
    return eps


def dataset_cells(specs: Specs, eps: dict[int, dict[str, tuple[float, float]]], exclude: set[int]) -> list[dict]:
    """Dataset episodes per position cell, with and without the excluded episodes."""
    rows = []
    for g in (g for g in specs.grids if g.axis == "object_pose"):
        allc: dict[tuple[int, int], int] = {}
        kept: dict[tuple[int, int], int] = {}
        for e, pos in eps.items():
            if g.name not in pos:
                continue
            c = g.cell(pos[g.name])
            allc[c] = allc.get(c, 0) + 1
            if e not in exclude:
                kept[c] = kept.get(c, 0) + 1
        for j in range(g.y[2]):
            for i in range(g.x[2]):
                n_all, n_kept = allc.get((i, j), 0), kept.get((i, j), 0)
                rows.append({"object": g.name, "i": i, "j": j, "episodes_in_store": n_all, "episodes_used": n_kept,
                             "minimum": g.min_per_cell, "covered_in_store": n_all >= g.min_per_cell,
                             "covered_used": n_kept >= g.min_per_cell})
    return rows


def run_store_compare(store: Path, specs: list[str], logs: list[Path], out: Path) -> dict:
    # No --json: store.py compare --json raises "Decimal is not JSON serializable" with the lighting or wording
    # spec (seen 2026-12-17); the text report and the stored findings carry the same result.
    res = _store_cmd("compare", "--store", str(store), "--spec", *specs, "--rollout-log", *map(str, logs),
                     "--format", "text")
    (out / "store_compare.txt").write_text(res.stdout + (("\n[stderr]\n" + res.stderr) if res.stderr else ""))
    q = _store_cmd("query", "--store", str(store), "--query-file", str(ROOT / "queries" / "run_outcomes_by_cell.rq"),
                   "--format", "csv")
    (out / "run_outcomes_by_cell.csv").write_text(q.stdout)
    return {"store": str(store), "compare_exit_code": res.returncode, "compare_report": "store_compare.txt",
            "run_outcomes_by_cell": "run_outcomes_by_cell.csv",
            "query_exit_code": q.returncode}


# ---- failure review -----------------------------------------------------------------------------------


def write_failure_review(path: Path, label: str, sources: list[Source], specs: Specs) -> int:
    """CSV of failed episodes and their start factors; the stage columns are left for a human reviewer."""
    pose = [g for g in specs.grids if g.axis == "object_pose"]
    light = [g for g in specs.grids if g.axis == "lighting"]
    cols = ["label", "seed", "episode", "status"]
    for g in pose:
        cols += [f"{g.name}_x", f"{g.name}_y", f"{g.name}_cell"]
    for g in light:
        cols += [f"{g.name}_intensity", f"{g.name}_temperature", f"{g.name}_bin"]
    cols += ["wording", "instruction", "stage", "first_object_attempted", "notes"]
    n = 0
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for seed, r in runs_of(sources, label):
            if r.status != "failed":
                continue
            row = {"label": label, "seed": seed, "episode": r.index, "status": r.status, "instruction": r.instruction,
                   "wording": episode_form(wording(r.instruction, specs.references)), "stage": "",
                   "first_object_attempted": "", "notes": ""}
            for g in pose + light:
                v = g.value(r)
                a, b = (f"{g.name}_x", f"{g.name}_y") if g.axis == "object_pose" else (f"{g.name}_intensity", f"{g.name}_temperature")
                if v is not None:
                    row[a], row[b] = round(v[0], 4), round(v[1], 4)
                    row[f"{g.name}_cell" if g.axis == "object_pose" else f"{g.name}_bin"] = "({}, {})".format(*g.cell(v))
            w.writerow(row)
            n += 1
    return n


# ---- report -------------------------------------------------------------------------------------------


def _grid_markdown(t: dict, sparse: int) -> list[str]:
    nx, ny = t["nx"], t["ny"]
    xs = [c for c in t["cells"] if c["j"] == 0 and c["inside"]]
    head = "| row (y) | " + " | ".join(f"i={c['i']} [{c['x'][0]:g}, {c['x'][1]:g}]" for c in xs) + " | row total |"
    lines = [head, "|" + "---|" * (nx + 2)]
    for j in reversed(range(ny)):
        cells = [c for c in t["cells"] if c["j"] == j and c["inside"]]
        row = t["rows"][j]
        top = " (top: largest y)" if j == ny - 1 else ""
        lines.append(f"| j={j} [{row['y'][0]:g}, {row['y'][1]:g}]{top} | "
                     + " | ".join(fmt_rate(c, sparse) for c in cells) + f" | {fmt_rate(row, sparse)} |")
    outside = [c for c in t["cells"] if not c["inside"]]
    if outside:
        lines.append("")
        lines.append("Outside the spec area: " + "; ".join(f"cell ({c['i']}, {c['j']}) {fmt_rate(c)}" for c in outside))
    if t["runs_without_value"]:
        lines.append(f"\n{t['runs_without_value']} run(s) have no {t['name']} value in the log.")
    return lines


def render_markdown(report: dict) -> str:
    sp = report["sparse_threshold"]
    L = [f"# Evaluation summary: {report['name']}", "",
         f"Config `{report['config']}` (phase **{report['phase']}**, status {report['config_status']}), "
         f"seeds {report['config_seeds']}. Specs: {', '.join('`' + s + '`' for s in report['specs'])}. "
         f"Generated {report['generated_utc']} by `scripts/team/analyze.py` at code `{report['code'].get('commit')}`.", ""]
    if report["smoke"]:
        L += ["**Smoke run: pipeline check only, not an evaluation result.**", ""]
    L += ["Rates are successes / finished trials with 95% Wilson intervals in brackets. Aborted episodes are counted "
          "separately and excluded from every denominator. Failed = timed out at 40 s (the task has no other "
          f"termination). `unavailable` = no finished run in that bin; `*` = fewer than {sp} finished runs.", "",
          "## Logs", "", "| label | seed | log | sha256 | episodes | succeeded | failed | aborted | notes |",
          "|---|---|---|---|---|---|---|---|---|"]
    for lg in report["logs"]:
        L.append(f"| {lg['label']} | {lg['seed']} | `{lg['path']}` | `{lg['sha256'][:12]}` | {lg['episodes']} | "
                 f"{lg['succeeded']} | {lg['failed']} | {lg['aborted']} | {'; '.join(lg['notes']) or 'consistent'} |")
    L += ["", "## Success rate", "", "| label | overall | aborted | " + " | ".join(
        f"seed {s}" for s in report["config_seeds"]) + " |", "|---|---|---|" + "---|" * len(report["config_seeds"])]
    for s in report["labels"]:
        L.append(f"| {s['label']} | {fmt_rate(s['overall'])} | {s['overall']['aborted']} | " + " | ".join(
            fmt_rate(s["per_seed"][str(x)]) if str(x) in s["per_seed"] else "not run" for x in report["config_seeds"]) + " |")
    for s in report["labels"]:
        L += ["", f"## {s['label']}: by start condition", ""]
        for t in s["grids"]:
            what = f"object `{t['name']}` start cell" if t["axis"] == "object_pose" else f"light `{t['name']}` bin ({t['xlabel']} across, {t['ylabel']} down)"
            L += [f"### {what}", ""] + _grid_markdown(t, sp) + [""]
        L += ["### Wording (Object Properties)", "", "| episode wording | success |", "|---|---|"]
        for f, r in s["wording"].items():
            L.append(f"| {f} | {fmt_rate(r, sp)} |")
        forms = sorted({f for d in s["wording_per_object"].values() for f in d})
        if forms:
            L += ["", "| object | " + " | ".join(f"by {f}" for f in forms) + " |", "|---|" + "---|" * len(forms)]
            for obj, d in s["wording_per_object"].items():
                L.append(f"| {obj} | " + " | ".join(fmt_rate(d[f], sp) if f in d else "unavailable" for f in forms) + " |")
        L.append("")
    if report["comparisons"]:
        L += ["## Comparisons", "", "Differences are other minus reference, in percentage points.", ""]
        for c in report["comparisons"]:
            L.append(f"### {c['other']} vs {c['reference']}")
            L.append("")
            L.append(f"- {c['reference']}: {fmt_rate(c['reference_rate'])}; {c['other']}: {fmt_rate(c['other_rate'])}.")
            if c["difference_pp"] is not None:
                ci = c["difference_ci95_pp_unpaired"]
                L.append(f"- Difference {c['difference_pp']:+.1f} pp (Newcombe 95% interval for independent samples "
                         f"[{ci[0]:+.1f}, {ci[1]:+.1f}]).")
            if c["paired"]:
                L.append(f"- **Paired**: all {c['shared_episodes']} shared (seed, episode) start with the same positions, "
                         f"lighting and instruction. {c['pairs']} pairs with both finished ({c['pairs_dropped_aborted']} "
                         f"dropped for an abort): both succeeded {c['both_succeeded']}, only {c['reference']} "
                         f"{c['reference_only_succeeded']}, only {c['other']} {c['other_only_succeeded']}, both failed "
                         f"{c['both_failed']}. Paired difference {c['paired_difference_pp']:+.1f} pp; exact McNemar "
                         f"p = {c['mcnemar_exact_p']:.4g}.")
            else:
                why = (f"{c['mismatched_count']} shared episode(s) start differently" if c["mismatched_count"]
                       else "no shared (seed, episode)")
                L.append(f"- **Unpaired** ({why}); no McNemar test.")
            if c["only_reference"] or c["only_other"]:
                L.append(f"- Episodes in only one log: {c['reference']} {c['only_reference']}, {c['other']} {c['only_other']}.")
            L.append("")
    st = report.get("store")
    if st:
        L += ["## Training-data coverage (`store.py compare`)", "",
              f"Store `{st['store']}`; report [`{st['compare_report']}`]({st['compare_report']}), per-cell outcomes "
              f"[`{st['run_outcomes_by_cell']}`]({st['run_outcomes_by_cell']}) (compare exit {st['compare_exit_code']}).", ""]
        if st.get("excluded_episodes"):
            L.append(f"`compare` counts all {st['store_episodes']} store episodes. Training left out episodes "
                     f"{st['excluded_episodes']}; recounted without them in [`dataset_cells.csv`](dataset_cells.csv).")
            if st["cells_lost_coverage"]:
                L.append("Cells that drop below the minimum after the exclusion (compare's 'covered' is overstated there): "
                         + ", ".join(st["cells_lost_coverage"]) + ".")
            else:
                L.append("No position cell drops below its minimum after the exclusion, so compare's position coverage "
                         "verdicts stand. Lighting and wording counts were not recounted.")
            L.append("")
    fr = report["failure_review"]
    L += ["## Failure stage", "",
          "**Failure stage not derivable from the log.** `outputs/rollout/<timestamp>.jsonl` records, per episode, only "
          "the status and the start factors (object start positions, lighting, instruction). It has no final object "
          "poses, no per-step states, no gripper events and no termination time, and a failure is always the 40 s "
          "time-out. Telling missed grasp, drop and misplacement apart needs, per failed episode, at least one of: "
          "a video or GUI review; the final fork and knife positions relative to the plate (which square check failed); "
          "or per-step object heights and gripper commands (lifted, released, where).",
          "", "Review templates (fill `stage` with one of " + ", ".join(f"`{s}`" for s in STAGES) + "):", ""]
    for label, info in fr.items():
        L.append(f"- {label}: [`{info['file']}`]({info['file']}), {info['failed']} failed episode(s)")
    if report["figures"]:
        L += ["", "## Figures", ""] + [f"- [`{f}`]({f})" for f in report["figures"]]
    return "\n".join(L) + "\n"


def make_figures(report: dict, out: Path) -> list[str]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap

    ink, muted, empty = "#0b0b0b", "#52514e", "#e4e3df"
    cmap = LinearSegmentedColormap.from_list("seq", ["#eaf2fc", "#2a78d6", "#0b3b75"])
    files = []
    for s in report["labels"]:
        grids = s["grids"]
        if not grids:
            continue
        fig, axes = plt.subplots(1, len(grids), figsize=(3.6 * len(grids), 3.4), squeeze=False)
        for ax, t in zip(axes[0], grids):
            nx, ny = t["nx"], t["ny"]
            for c in (c for c in t["cells"] if c["inside"]):
                col = empty if not c["available"] else cmap(c["rate"])
                ax.add_patch(plt.Rectangle((c["i"], c["j"]), 1, 1, facecolor=col, edgecolor="white", linewidth=2))
                txt = "n/a" if not c["available"] else f"{c['successes']}/{c['trials']}" + ("*" if c["sparse"] else "")
                light_text = c["available"] and c["rate"] > 0.35
                ax.text(c["i"] + 0.5, c["j"] + 0.5, txt, ha="center", va="center", fontsize=9,
                        color="white" if light_text else ink)
            ax.set_xlim(0, nx)
            ax.set_ylim(0, ny)
            ax.set_xticks([i + 0.5 for i in range(nx)], [f"{(a + b) / 2:.4g}" for a, b in (c["x"] for c in t["cells"] if c["j"] == 0 and c["inside"])], fontsize=7, color=muted)
            ax.set_yticks([j + 0.5 for j in range(ny)], [f"{(r['y'][0] + r['y'][1]) / 2:.4g}" for r in t["rows"]], fontsize=7, color=muted)
            ax.set_xlabel(t["xlabel"], fontsize=8, color=muted)
            ax.set_ylabel(t["ylabel"], fontsize=8, color=muted)
            ax.set_title(f"{t['name']}", fontsize=10, color=ink)
            for sp in ax.spines.values():
                sp.set_visible(False)
            ax.tick_params(length=0)
        fig.suptitle(f"{s['label']}: successes / finished runs per cell (+y up; darker = higher rate; "
                     f"* fewer than {report['sparse_threshold']} runs; n/a = no runs)", fontsize=9, color=ink)
        fig.tight_layout()
        name = f"cells_{_slug(s['label'])}.png"
        fig.savefig(out / name, dpi=130)
        plt.close(fig)
        files.append(name)
    if len(report["labels"]) > 1:
        fig, ax = plt.subplots(figsize=(5.5, 0.6 + 0.5 * len(report["labels"])))
        for y, s in enumerate(report["labels"]):
            o = s["overall"]
            if o["trials"]:
                lo, hi = o["wilson95"]
                ax.plot([100 * lo, 100 * hi], [y, y], color="#2a78d6", linewidth=2)
                ax.plot([100 * o["rate"]], [y], "o", color="#2a78d6", markersize=8, markeredgecolor="white", markeredgewidth=2)
                ax.text(100 * hi + 2, y, f"{o['successes']}/{o['trials']}", va="center", fontsize=8, color=muted)
        ax.set_yticks(range(len(report["labels"])), [s["label"] for s in report["labels"]], fontsize=9, color=ink)
        ax.set_xlim(0, 110)
        ax.tick_params(axis="x", labelsize=8, labelcolor=muted)
        ax.set_xlabel("success rate (%) with 95% Wilson interval", fontsize=8, color=muted)
        ax.grid(axis="x", color=empty, linewidth=0.8)
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.tick_params(length=0)
        fig.tight_layout()
        fig.savefig(out / "success_by_label.png", dpi=130)
        plt.close(fig)
        files.append("success_by_label.png")
    return files


def _slug(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", s)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ---- main ---------------------------------------------------------------------------------------------


def analyze(cfg: dict, config_path: Path, sources: list[Source], specs: Specs, out: Path, name: str,
            sparse: int = 5, store: Path | None = None, exclude: set[int] | None = None, figures: bool = True,
            smoke: bool = False) -> dict:
    from datetime import datetime, timezone

    from simulator.datagen.attempt_log import code_revision

    labels = list(dict.fromkeys(s.label for s in sources))
    task_file = ROOT / cfg["evaluation"]["task_file"]
    task_sha = _sha256(task_file) if task_file.is_file() else None
    out.mkdir(parents=True, exist_ok=True)
    report: dict[str, Any] = {
        "schema": 1, "name": name, "config": str(config_path), "config_status": cfg["status"],
        "phase": cfg["evaluation"]["phase"], "config_seeds": cfg["evaluation"]["seeds"], "specs": specs.files,
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "code": code_revision(ROOT),
        "sparse_threshold": sparse, "smoke": smoke, "logs": [], "labels": [], "comparisons": [],
    }
    for s in sources:
        report["logs"].append({"label": s.label, "seed": s.log.header.get("seed"), "path": str(s.path),
                               "sha256": _sha256(s.path), "manifest": s.manifest, "checkpoint": s.log.header.get("checkpoint"),
                               "episodes": len(s.log.runs), "succeeded": s.log.successes,
                               "failed": s.log.finished - s.log.successes, "aborted": s.log.aborted,
                               "notes": reconcile(s, cfg, task_sha)})
    report["labels"] = [label_summary(sources, lb, specs, sparse) for lb in labels]
    report["comparisons"] = [compare_labels(sources, labels[0], lb) for lb in labels[1:]]
    report["failure_review"] = {}
    for lb in labels:
        f = f"failure_review_{_slug(lb)}.csv"
        report["failure_review"][lb] = {"file": f, "failed": write_failure_review(out / f, lb, sources, specs)}
    if store is not None:
        st = run_store_compare(store, specs.files, [s.path for s in sources], out)
        eps = dataset_positions(store)
        rows = dataset_cells(specs, eps, exclude or set())
        with (out / "dataset_cells.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["object"])
            w.writeheader()
            w.writerows(rows)
        missing = sorted((exclude or set()) - set(eps))
        st.update(store_episodes=len(eps), excluded_episodes=sorted(exclude or []), excluded_not_in_store=missing,
                  dataset_cells="dataset_cells.csv",
                  cells_lost_coverage=[f"{r['object']} ({r['i']}, {r['j']}): {r['episodes_used']} < {r['minimum']}"
                                       for r in rows if r["covered_in_store"] and not r["covered_used"]])
        report["store"] = st
    report["figures"] = make_figures(report, out) if figures else []
    (out / "summary.json").write_text(json.dumps(report, indent=1) + "\n")
    (out / "summary.md").write_text(render_markdown(report))
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("config", type=Path, help="Evaluation config (configs/experiments/*_{development,final}.yaml).")
    parser.add_argument("--log", action="append", default=[], metavar="[LABEL=]PATH", help="Rollout log; repeatable.")
    parser.add_argument("--manifest", action="append", default=[], metavar="[LABEL=]PATH",
                        help="evaluate.py manifest; its copied rollout logs are read. Repeatable.")
    parser.add_argument("--spec", action="extend", nargs="+", type=str, help="Spec files (default: the config's specs).")
    parser.add_argument("--name", help="Output folder name under results/evaluation/ (default: the config name).")
    parser.add_argument("--out", type=Path, default=ROOT / "results" / "evaluation")
    parser.add_argument("--store", type=Path, help="Training dataset's store: also run store.py compare and run_outcomes_by_cell.rq.")
    parser.add_argument("--exclude-episodes", default="", help="Comma-separated store episodes that training left out, e.g. 71,81,96.")
    parser.add_argument("--sparse", type=int, default=5, help="Flag bins with fewer finished runs than this (default 5).")
    parser.add_argument("--allow-smoke", action="store_true", help="Accept smoke manifests (pipeline check output).")
    parser.add_argument("--no-figures", action="store_true")
    args = parser.parse_args(argv)

    try:
        cfg = evaluate.load(args.config)
        reserved = evaluate.reserved_final_seeds(skip=args.config)
        errors = evaluate.validate(cfg, reserved)
        if errors:
            raise AnalyzeError("invalid config: " + "; ".join(errors))
        phase = cfg["evaluation"]["phase"]
        sources: list[Source] = []
        smoke = False
        for m in args.manifest:
            got = sources_from_manifest(m, phase, args.allow_smoke)
            smoke |= bool(json.loads(Path(_split_label(m)[1]).read_text()).get("smoke"))
            sources += got
        for a in args.log:
            label, path = _split_label(a)
            sources.append(Source(label or cfg["name"], Path(path), read_rollout_log(path),
                                  expected_rounds=cfg["evaluation"]["rounds_per_seed"]))
        if not sources:
            parser.error("give at least one --log or --manifest")
        check_seeds(sources, cfg, reserved)
        if args.exclude_episodes and args.store is None:
            parser.error("--exclude-episodes needs --store")
        exclude = {int(x) for x in args.exclude_episodes.split(",") if x.strip()}
        specs = load_specs(args.spec or cfg["specs"])
    except (AnalyzeError, ValueError, OSError) as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 2
    name = args.name or cfg["name"] + ("_smoke" if smoke else "")
    out = args.out / name
    report = analyze(cfg, args.config, sources, specs, out, name, sparse=args.sparse, store=args.store,
                     exclude=exclude, figures=not args.no_figures, smoke=smoke)
    for s in report["labels"]:
        print(f"{s['label']}: {fmt_rate(s['overall'])}, aborted {s['overall']['aborted']}")
    for c in report["comparisons"]:
        extra = f", McNemar p = {c['mcnemar_exact_p']:.4g}" if c["paired"] else " (unpaired)"
        print(f"{c['other']} - {c['reference']}: {c['difference_pp']:+.1f} pp{extra}")
    print(f"summary {out / 'summary.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
