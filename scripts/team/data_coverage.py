"""How well each training batch covers the capabilities the rollouts lack (evaluation, Issue #4).

    uv run python scripts/team/data_coverage.py --dataset LABEL=REPO@REV [...] --out DIR

Reads only the tabular part of each LeRobot v3 dataset (per-frame fork/knife positions, actions, joint state; no video)
and measures, per episode, the dimensions the seed-7101 failure analysis found missing
(results/evaluation/development_seed7101_20261218, v2_200k_seed7101_20261218):

- order: which utensil is lifted first, and whether the other one is then picked up after the first is set down in its
  square ("second subtask after the first"), with the seconds of data in the state "first placed, second still on the
  table" (where every policy so far stops);
- recovery: gripper closes that lift nothing (a miss) followed later by a lift (a re-grasp);
- knife start x by evaluation column (6.90–6.933 / –6.967 / –7.00) and fork start cell;
- timing: first lift time and episode length;
- carry height: each utensil's height above its start halfway (in the plane) to its square;
- knife knocked: largest plane move of a placed knife after it was first set down and released (> 2 cm = QA's flag).

Writes coverage.md and coverage.json. Geometry (plate, squares) is the evaluation's, as in validate_dataset.py.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np

PLATE_XY = (7.0, 2.9)  # validate_dataset.PLATE_XY
SIDE, HALF = 0.12, 0.05  # target squares: plate ± SIDE in x, half-size HALF
LIFT_M = 0.03  # same as diagnose_rollout.LIFT_M
SET_DOWN_DZ_M = 0.03  # set down: below start + 3 cm (a placed knife rests ~2.4 cm above its start height in the data)
DISTURB_M = 0.02  # QA's OTHER_MOVE_MAX_M
CLOSE = -1.0  # action[7] < 0 closes the gripper
MISS_WINDOW_S = 2.5  # a close with no lift of either utensil within this window counts as a miss
KNIFE_X = (6.90, 7.00)
FORK_X, FORK_Y = (7.00, 7.10), (3.00, 3.10)
OBJECTS = ("fork", "knife")


def column(v: float, lo: float, hi: float) -> str:
    k = min(2, max(0, int((v - lo) / (hi - lo) * 3)))
    return ("low", "mid", "high")[k]


def target(obj: str) -> tuple[float, float]:
    return (PLATE_XY[0] + (SIDE if obj == "knife" else -SIDE), PLATE_XY[1])


def set_down_in_square(p: np.ndarray, z0: float, obj: str) -> np.ndarray:
    c = target(obj)
    return (np.abs(p[:, 0] - c[0]) <= HALF) & (np.abs(p[:, 1] - c[1]) <= HALF) & (p[:, 2] - z0 < SET_DOWN_DZ_M)


def carry_height(p: np.ndarray, obj: str) -> float | None:
    """Height above the start where the utensil is first halfway (in the plane) from its start to its square."""
    c = np.array(target(obj))
    d = np.linalg.norm(p[:, :2] - c, axis=1)
    half = d < d[0] / 2
    return round(float(p[int(np.argmax(half)), 2] - p[0, 2]), 3) if half.any() and d[0] > 2 * HALF else None


def episode_features(pos: dict[str, np.ndarray], grip: np.ndarray, fps: int) -> dict:
    n = len(grip)
    out: dict = {"length_s": round(n / fps, 2)}
    lifted = {o: (pos[o][:, 2] - pos[o][0, 2]) > LIFT_M for o in OBJECTS}
    first_lift = {o: (int(np.argmax(lifted[o])) if lifted[o].any() else None) for o in OBJECTS}
    released = grip > 0  # gripper open: a utensil in its square is set down, not still held (teleop lowers and nudges)
    placed = {o: set_down_in_square(pos[o], pos[o][0, 2], o) & released for o in OBJECTS}
    # a start already inside the square (knife_placed_start) counts as placed from frame 0
    first_placed = {o: (int(np.argmax(placed[o])) if placed[o].any() else None) for o in OBJECTS}
    handled = [o for o in OBJECTS if first_lift[o] is not None]
    order = sorted(handled, key=lambda o: first_lift[o])
    out["order"] = "-".join(order) if order else "none"
    out["first_lift_s"] = None if not order else round(first_lift[order[0]] / fps, 2)
    out["carry_m"] = {o: carry_height(pos[o], o) for o in OBJECTS}
    out["start"] = {o: [round(float(v), 4) for v in pos[o][0, :2]] for o in OBJECTS}
    out["knife_col"] = column(float(pos["knife"][0, 0]), *KNIFE_X)
    out["fork_cell"] = f"{column(float(pos['fork'][0, 0]), *FORK_X)}/{column(float(pos['fork'][0, 1]), *FORK_Y)}"
    out["starts_placed"] = [o for o in OBJECTS if placed[o][0]]
    # second subtask: the other utensil is lifted after the first one was set down in its square
    sec = None
    for a, b in (("knife", "fork"), ("fork", "knife")):
        if first_placed[a] is not None and first_lift[b] is not None and first_placed[a] < first_lift[b]:
            sec = f"{b} after {a}"
            out["phase_s"] = round((first_lift[b] - first_placed[a]) / fps, 2)
    out["second_subtask"] = sec
    # knocked: plane move of a placed utensil after it first rested in its square
    out["moved_after_placed_m"] = {
        o: (None if first_placed[o] is None else
            round(float(np.linalg.norm(pos[o][first_placed[o]:, :2] - pos[o][first_placed[o], :2], axis=1).max()), 4))
        for o in OBJECTS}
    # gripper closes; a miss = a close after which neither utensil is lifted within MISS_WINDOW_S
    closed = grip < 0
    closes = [int(i) + 1 for i in np.flatnonzero(~closed[:-1] & closed[1:])] + ([0] if closed[0] else [])
    any_lift = lifted["fork"] | lifted["knife"]
    w = int(MISS_WINDOW_S * fps)
    misses = [c for c in closes if not any_lift[c:c + w].any()]
    out["closes"] = len(closes)
    out["misses"] = len(misses)
    out["regrasp"] = any(any_lift[m + w:].any() for m in misses)  # a miss followed later by a lift
    return out


def load_dataset(spec: str, cache: Path | None = None) -> tuple[str, str, list[dict]]:
    import pandas as pd
    from huggingface_hub import HfApi, hf_hub_download

    label, ref = spec.split("=", 1) if "=" in spec else (spec.split("/")[-1].split("@")[0], spec)
    repo, rev = ref.split("@") if "@" in ref else (ref, None)
    info = json.loads(Path(hf_hub_download(repo, "meta/info.json", repo_type="dataset", revision=rev)).read_text())
    files = [s.rfilename for s in HfApi().dataset_info(repo, revision=rev).siblings
             if s.rfilename.startswith("data/") and s.rfilename.endswith(".parquet")]
    cols = ["episode_index", "frame_index", "action", "object_position.fork", "object_position.knife"]
    df = pd.concat([pd.read_parquet(hf_hub_download(repo, f, repo_type="dataset", revision=rev), columns=cols)
                    for f in sorted(files)])
    eps = []
    for e, g in df.sort_values(["episode_index", "frame_index"]).groupby("episode_index"):
        pos = {o: np.stack(g[f"object_position.{o}"].to_numpy()) for o in OBJECTS}
        grip = np.stack(g["action"].to_numpy())[:, 7]
        eps.append({"episode": int(e), **episode_features(pos, grip, int(info["fps"]))})
    return label, f"{repo}@{(rev or 'main')[:7]}", eps


def _pct(vals: list) -> list | None:
    v = [100 * x for x in vals if x is not None]
    return [round(float(np.percentile(v, q)), 1) for q in (10, 50, 90)] if v else None


def summarize(label: str, ref: str, eps: list[dict]) -> dict:
    n = len(eps)
    first = [e["first_lift_s"] for e in eps if e["first_lift_s"] is not None]
    length = [e["length_s"] for e in eps]
    knife_moves = [e["moved_after_placed_m"]["knife"] for e in eps if e["moved_after_placed_m"]["knife"] is not None]
    return {
        "label": label, "dataset": ref, "episodes": n, "hours": round(sum(length) / 3600, 2),
        "order": dict(Counter(e["order"] for e in eps)),
        "second_subtask": dict(Counter(e["second_subtask"] or "none" for e in eps)),
        "phase_s_median": (round(float(np.median([e["phase_s"] for e in eps if "phase_s" in e])), 2)
                           if any("phase_s" in e for e in eps) else None),
        "starts_with_knife_placed": sum("knife" in e["starts_placed"] for e in eps),
        "regrasp_episodes": sum(e["regrasp"] for e in eps),
        "miss_closes": sum(e["misses"] for e in eps),
        "knife_col": dict(Counter(e["knife_col"] for e in eps if not e["starts_placed"])),
        "first_lift_s": None if not first else [round(float(np.percentile(first, q)), 1) for q in (10, 50, 90)],
        "length_s": [round(float(np.percentile(length, q)), 1) for q in (10, 50, 90)],
        "distinct_lengths": len(set(length)),
        "knife_carry_cm": _pct([e["carry_m"]["knife"] for e in eps]),
        "fork_carry_cm": _pct([e["carry_m"]["fork"] for e in eps]),
        "knife_knocked_over_2cm": f"{sum(m > DISTURB_M for m in knife_moves)}/{len(knife_moves)}",
    }


def render(rows: list[dict]) -> str:
    L = ["# Training data vs the capabilities the rollouts lack", "",
         "Written by `scripts/team/data_coverage.py` from per-frame object positions and gripper actions (no video).", "",
         "| Batch | Episodes (h) | Order (first lifted) | 2nd utensil picked after 1st placed | Starts with knife placed |"
         " Re-grasp episodes (miss closes) | Knife start column low/mid/high | First lift s (p10/50/90) |"
         " Length s (p10/50/90; distinct) | Carry height halfway, knife / fork cm (p10/50/90) | Knife knocked > 2 cm after placing |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        kc = r["knife_col"]
        L.append(f"| {r['label']} | {r['episodes']} ({r['hours']}) | "
                 + ", ".join(f"{k} {v}" for k, v in sorted(r["order"].items())) + " | "
                 + ", ".join(f"{k} {v}" for k, v in sorted(r["second_subtask"].items()) if k != "none")
                 + f" | {r['starts_with_knife_placed']} | {r['regrasp_episodes']} ({r['miss_closes']}) | "
                 f"{kc.get('low', 0)}/{kc.get('mid', 0)}/{kc.get('high', 0)} | {r['first_lift_s']} | "
                 f"{r['length_s']}; {r['distinct_lengths']} | {r['knife_carry_cm']} / {r['fork_carry_cm']} | {r['knife_knocked_over_2cm']} |")
    L += ["", "Datasets: " + "; ".join(f"{r['label']} = `{r['dataset']}`" for r in rows), ""]
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dataset", action="append", required=True, help="[LABEL=]REPO[@REVISION]; repeatable.")
    ap.add_argument("--exclude", action="append", default=[],
                    help="LABEL=1,2,3: episodes QA rejected or the catalog leaves out of training; repeatable.")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    rows, per_episode = [], {}
    exclude = {lab: {int(v) for v in vals.split(",") if v} for lab, vals in (x.split("=", 1) for x in args.exclude)}
    for spec in args.dataset:
        label, ref, eps = load_dataset(spec)
        eps = [e for e in eps if e["episode"] not in exclude.get(label, set())]
        rows.append(summarize(label, ref, eps))
        per_episode[label] = eps
        print(f"{label}: {len(eps)} episodes", flush=True)
    (args.out / "coverage.json").write_text(json.dumps({"batches": rows, "episodes": per_episode}, indent=1))
    (args.out / "coverage.md").write_text(render(rows))
    print(f"wrote {args.out}/coverage.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
