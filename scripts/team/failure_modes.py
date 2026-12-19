"""Where rollouts failed: per-object stages from scripts/team/diagnose_rollout.py, across checkpoints run on the same seed.

    # general shell, after evaluate.py --diagnose runs
    uv run python scripts/team/failure_modes.py --manifest v2_diffusion=outputs/evaluation/<name>/<run id>/manifest.json \
        --manifest p1_act=... --out results/evaluation/<summary name>

Reads each manifest's copied rollout log (start factors, instruction, outcome) and diagnostics (stages per object),
joined on the global episode index. Writes ``failure_modes.md`` and ``failure_modes.json``:

- per checkpoint: success rate, the fork and knife stage counts, the failure pattern (fork stage, knife stage) of
  every failed episode, swapped placements, plate drift and the time the first object moved;
- per start factor (fork/knife position thirds, light intensity/temperature thirds, wording form): failures by stage;
- across checkpoints: episodes every checkpoint failed and the stage each stopped at (common failure modes).

Stages: not_reached, reached (touched, never lifted), lifted (carried but ended outside its square), placed,
off_table. The analysis is descriptive; success rates and intervals come from scripts/team/analyze.py.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

STAGES = ("not_reached", "reached", "lifted", "placed", "off_table")
OBJECTS = ("fork", "knife")
DISTURB_M = 0.02  # same threshold as QA's OTHER_MOVE_MAX_M (validate_dataset.py)
# Start-factor ranges of the eval randomization (my_specs/*.ttl): used only to cut thirds for the tables.
RANGES = {"fork_x": (7.00, 7.10), "fork_y": (3.00, 3.10), "knife_x": (6.90, 7.00), "knife_y": (3.10, 3.20),
          "intensity": (2500.0, 8000.0), "temperature": (3000.0, 6500.0)}


def third(value: float, lo: float, hi: float) -> str:
    k = min(2, max(0, int((value - lo) / (hi - lo) * 3)))
    return ("low", "mid", "high")[k]


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def load_run(manifest_path: Path) -> list[dict]:
    """Episodes of every seed in one manifest: outcome, factors and instruction joined with diagnostics."""
    m = json.loads(manifest_path.read_text())
    out = []
    for run in m["runs"]:
        if not run.get("diagnostics_copy"):
            raise SystemExit(f"{manifest_path}: seed {run['seed']} has no diagnostics (run evaluate.py --diagnose)")
        log = load_jsonl(manifest_path.parent / run["rollout_log_copy"])
        diag = load_jsonl(manifest_path.parent / run["diagnostics_copy"])
        header = next(r for r in diag if r["type"] == "header")
        by_ep = {r["episode"]: r for r in diag if r["type"] == "episode"}
        for rec in log:
            if rec["type"] != "episode" or rec["status"] == "aborted":
                continue
            d = by_ep.get(rec["episode"])
            if d is None:
                raise SystemExit(f"{manifest_path}: episode {rec['episode']} has no diagnostics record")
            out.append({"seed": run["seed"], "episode": rec["episode"], "status": rec["status"],
                        "factors": rec["factors"], "instruction": rec.get("instruction"), "diag": d,
                        "geometry": header})
    return out


def factor_keys(ep: dict) -> dict[str, str]:
    pos = ep["factors"]["object_position"]
    keys = {"fork_x": pos["fork"][0], "fork_y": pos["fork"][1], "knife_x": pos["knife"][0], "knife_y": pos["knife"][1]}
    out = {k: third(v, *RANGES[k]) for k, v in keys.items()}
    light = (ep["factors"].get("lighting") or {}).get("rect_light")
    if light:
        out["intensity"] = third(light[0], *RANGES["intensity"])
        out["temperature"] = third(light[1], *RANGES["temperature"])
    text = (ep.get("instruction") or "").lower()
    forms = ["color" if f"{c} object" in text else "name" for c in ("pink", "orange")]
    out["wording"] = forms[0] if forms[0] == forms[1] else "mixed"
    return out


def swapped(ep: dict) -> bool:
    """Fork ended in the knife's square or the knife in the fork's."""
    g, o = ep["geometry"], ep["diag"]["objects"]
    side, half = g.get("side_offset_m", 0.12), g.get("half_size_m", 0.05)
    fx, fy = o["fork"]["target_offset_m"]
    kx, ky = o["knife"]["target_offset_m"]
    return (abs(fx - 2 * side) <= half and abs(fy) <= half) or (abs(kx + 2 * side) <= half and abs(ky) <= half)


def stage(ep: dict, obj: str) -> str:
    """The object's stage. Logs without ``hand_point: tcp`` measured the hand from panda_hand's origin, ~10 cm above
    the fingertips, so their not_reached/reached split is re-derived from whether the object moved."""
    o = ep["diag"]["objects"][obj]
    if o["stage"] in ("not_reached", "reached") and ep["geometry"].get("hand_point") != "tcp":
        return "reached" if o["moved_m"] >= ep["geometry"].get("move_m", 0.01) else "not_reached"
    return o["stage"]


def pattern(ep: dict) -> str:
    return f"fork {stage(ep, 'fork')} / knife {stage(ep, 'knife')}"


def disturbed_after_placed(eps: list[dict]) -> dict | None:
    """Per object: episodes in which it was set down in its square, and those in which it then moved more than
    DISTURB_M (QA's flagged_moved_after_placed counterpart). None for logs recorded before the field existed."""
    if not eps or "moved_after_placed_m" not in eps[0]["diag"]["objects"]["knife"]:
        return None
    out = {}
    for obj in OBJECTS:
        placed = [e for e in eps if e["diag"]["objects"][obj]["placed_s"] is not None]
        moved = [e for e in placed if e["diag"]["objects"][obj]["moved_after_placed_m"] > DISTURB_M]
        out[obj] = {"placed": len(placed), "moved": len(moved), "moved_episodes": [e["episode"] for e in moved],
                    "moved_and_failed": sum(e["status"] == "failed" for e in moved)}
    return out


def funnel(eps: list[dict]) -> dict:
    """The lead metric fixed on #4 (19 Dec): episodes that got at least this far, each step inside the previous one.
    Knife lifted: carried 3 cm (lifted or placed at the end); knife placed: ends in its square; fork reached: the hand
    came within 5 cm of the fork (or moved it) in an episode whose knife is placed."""
    lifted = [e for e in eps if e["status"] == "succeeded" or stage(e, "knife") in ("lifted", "placed")
              or e["diag"]["objects"]["knife"].get("in_target")]
    # in_target as well as the stage: a utensil resting in its square can read off_table on other GPUs (lab 5070 Ti, #4)
    placed = [e for e in lifted if e["status"] == "succeeded" or stage(e, "knife") == "placed"
              or e["diag"]["objects"]["knife"].get("in_target")]
    reached = [e for e in placed if e["status"] == "succeeded" or stage(e, "fork") != "not_reached"]
    return {"episodes": len(eps), "knife_lifted": len(lifted), "knife_placed": len(placed), "fork_reached": len(reached),
            "succeeded": sum(e["status"] == "succeeded" for e in eps)}


def summarize(label: str, eps: list[dict]) -> dict:
    n = len(eps)
    ok = sum(e["status"] == "succeeded" for e in eps)
    failed = [e for e in eps if e["status"] == "failed"]
    stages = {obj: Counter(stage(e, obj) for e in failed) for obj in OBJECTS}
    moves = [min(t for t in (e["diag"]["objects"][o]["first_move_s"] for o in OBJECTS) if t is not None)
             for e in eps if any(e["diag"]["objects"][o]["first_move_s"] is not None for o in OBJECTS)]
    by_factor: dict[str, dict[str, Counter]] = defaultdict(lambda: defaultdict(Counter))
    for e in eps:
        for k, v in factor_keys(e).items():
            by_factor[k][v]["n"] += 1
            if e["status"] == "failed":
                by_factor[k][v]["failed"] += 1
                for obj in OBJECTS:
                    by_factor[k][v][f"{obj}_{stage(e, obj)}"] += 1
    return {
        "label": label, "episodes": n, "succeeded": ok, "failed": len(failed), "funnel": funnel(eps),
        "stage_counts_failed": {obj: {s: stages[obj].get(s, 0) for s in STAGES} for obj in OBJECTS},
        "patterns_failed": Counter(pattern(e) for e in failed).most_common(),
        "swapped": sum(swapped(e) for e in eps),
        "disturbed_after_placed": disturbed_after_placed(eps),
        "gripper": (None if "gripper" not in eps[0]["diag"] else
                    {"misses": sum(e["diag"]["gripper"]["misses"] for e in eps),
                     "episodes_with_miss": sum(e["diag"]["gripper"]["misses"] > 0 for e in eps),
                     "regrasp_episodes": sum(e["diag"]["gripper"]["regrasp"] for e in eps)}),
        "plate_drift_over_2cm": sum(e["diag"]["plate_drift_m"] > 0.02 for e in eps),
        "first_move_s": {"median": sorted(moves)[len(moves) // 2] if moves else None, "never": n - len(moves)},
        "success_end_s_median": (lambda t: t[len(t) // 2] if t else None)(
            sorted(e["diag"]["end_s"] for e in eps if e["status"] == "succeeded")),
        "near_misses": [{"episode": e["episode"], **{o: e["diag"]["objects"][o]["target_offset_m"] for o in OBJECTS}}
                        for e in failed if any(stage(e, o) == "lifted"
                                               and max(map(abs, e["diag"]["objects"][o]["target_offset_m"])) < 0.10
                                               for o in OBJECTS)],
        "by_factor": {k: {v: dict(c) for v, c in vals.items()} for k, vals in by_factor.items()},
    }


def common_failures(runs: dict[str, list[dict]]) -> dict:
    labels = list(runs)
    keyed = {lab: {(e["seed"], e["episode"]): e for e in eps} for lab, eps in runs.items()}
    shared = set.intersection(*(set(k) for k in keyed.values())) if keyed else set()
    all_failed = sorted(k for k in shared if all(keyed[lab][k]["status"] == "failed" for lab in labels))
    any_success = sorted(k for k in shared if any(keyed[lab][k]["status"] == "succeeded" for lab in labels))
    rows = []
    for k in all_failed:
        ref = keyed[labels[0]][k]
        rows.append({"seed": k[0], "episode": k[1], "factors": factor_keys(ref),
                     "patterns": {lab: pattern(keyed[lab][k]) for lab in labels}})
    first_stop = Counter()
    for r in rows:
        for lab in labels:
            first_stop[r["patterns"][lab]] += 1
    return {"labels": labels, "shared_episodes": len(shared), "failed_by_all": len(all_failed),
            "solved_by_any": len(any_success), "rows": rows, "pattern_counts": first_stop.most_common()}


def render(report: dict) -> str:
    L = ["# Failure modes", "", "Stages come from scripts/team/diagnose_rollout.py (not_reached: hand never within 5 cm; "
         "reached: never lifted 3 cm; lifted: carried but ended outside its 10 cm square; placed; off_table).", ""]
    L += ["| Checkpoint | Success | Failed | Fork stage in failures | Knife stage in failures | Swapped | Plate pushed >2 cm |"
          " First move (median s) |", "|---|---|---|---|---|---|---|---|"]
    for s in report["checkpoints"]:
        st = {o: ", ".join(f"{k} {v}" for k, v in s["stage_counts_failed"][o].items() if v) or "-" for o in OBJECTS}
        L.append(f"| {s['label']} | {s['succeeded']}/{s['episodes']} | {s['failed']} | {st['fork']} | {st['knife']} | "
                 f"{s['swapped']} | {s['plate_drift_over_2cm']} | {s['first_move_s']['median']} |")
    L += ["", "Funnel (lead metric, #4): episodes reaching each step; each step is inside the previous one.", "",
          "| Checkpoint | Knife lifted | Knife placed | Fork reached | Success |", "|---|---|---|---|---|"]
    for s in report["checkpoints"]:
        f = s["funnel"]
        L.append(f"| {s['label']} | {f['knife_lifted']}/{f['episodes']} | {f['knife_placed']} | {f['fork_reached']} | "
                 f"{f['succeeded']} |")
    for s in report["checkpoints"]:
        L += ["", f"## {s['label']}", "", "Failure patterns:", ""]
        L += [f"- {p}: {c}" for p, c in s["patterns_failed"]] or ["- none"]
        g = s.get("gripper")
        if g:
            L += ["", f"Gripper: {g['misses']} closes lifted nothing (in {g['episodes_with_miss']} episodes); "
                  f"re-grasp after a miss in {g['regrasp_episodes']} episodes."]
        d = s.get("disturbed_after_placed")
        if d:
            L += ["", f"Moved more than {DISTURB_M * 100:.0f} cm after being set down in its square (of episodes where it "
                  "was set down): " + "; ".join(f"{o} {d[o]['moved']}/{d[o]['placed']} ({d[o]['moved_and_failed']} "
                                                 f"of them failed)" for o in OBJECTS)]
        L += ["", "Failures by start factor (failed / episodes):", ""]
        for k, vals in s["by_factor"].items():
            L.append(f"- {k}: " + ", ".join(f"{v} {c.get('failed', 0)}/{c['n']}" for v, c in sorted(vals.items())))
    c = report["common"]
    L += ["", "## Across checkpoints", "",
          f"{c['shared_episodes']} shared episodes; failed by every checkpoint: {c['failed_by_all']}; "
          f"solved by at least one: {c['solved_by_any']}.", ""]
    L += [f"- {p}: {n}" for p, n in c["pattern_counts"]]
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--manifest", action="append", required=True, metavar="LABEL=PATH")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    runs = {}
    for item in args.manifest:
        label, _, path = item.partition("=")
        runs[label] = load_run(Path(path))
    report = {"checkpoints": [summarize(lab, eps) for lab, eps in runs.items()], "common": common_failures(runs)}
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "failure_modes.json").write_text(json.dumps(report, indent=1) + "\n")
    (args.out / "failure_modes.md").write_text(render(report))
    print(render(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
