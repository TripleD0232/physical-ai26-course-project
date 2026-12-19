"""Where the hand goes relative to each utensil, from `evaluate.py --diagnose` logs (evaluation, Issue #4).

Two questions the stage table cannot answer:
- Knife: does the hand's closest approach track the knife's start position? Least-squares slope of hand x (y) on
  knife x (y) over all episodes: 1 = tracks it, 0 = goes to the same place every time.
- Fork, after the knife is set down: does the hand get over the fork (xy within XY_M) and how low does it go there?
  Grasp height is about 0.01 m in the TCP frame; a failure with the hand over the fork but z > HOVER_M is a missed
  descent, not a missed approach.

    uv run python scripts/team/reach_geometry.py --diagnostics LABEL=path/to/diagnostics_seed7101.jsonl [...] --out DIR
"""
import argparse
import json
import math
import statistics as st
from pathlib import Path

XY_M = 0.03
HOVER_M = 0.03
KNIFE_PHASE = 0.45  # share of the episode searched for the knife approach (the knife is placed by ~12 s of 40)


def slope(xs, ys):
    mx, my = st.mean(xs), st.mean(ys)
    den = sum((x - mx) ** 2 for x in xs)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den if den else float("nan")


def episode_geometry(e):
    p = e["tcp_path_rel_plate"]
    dt = e["end_s"] / (len(p) - 1)
    k, f = e["objects"]["knife"], e["objects"]["fork"]
    kp = k["start_rel_plate"]
    j = min(range(int(len(p) * KNIFE_PHASE)), key=lambda i: math.dist(p[i][:2], kp[:2]))
    out = {"episode": e["episode"], "success": e["status"] == "succeeded",
           "knife_got": k["stage"] in ("lifted", "placed") or e["status"] == "succeeded",
           "knife_xy": kp[:2], "hand_at_knife": p[j][:3]}
    if k.get("placed_s") is not None:
        i0 = int(k["placed_s"] / dt)
        fp = f["start_rel_plate"]
        near = [q[2] for q in p[i0:] if math.dist(q[:2], fp[:2]) < XY_M]
        out["fork"] = {"stage": f["stage"], "over_fork": bool(near), "min_z_over_fork": min(near) if near else None}
    return out


def summarize(rows):
    xs = [r["knife_xy"][0] for r in rows]
    ys = [r["knife_xy"][1] for r in rows]
    s = {"episodes": len(rows),
         "knife_slope_x": round(slope(xs, [r["hand_at_knife"][0] for r in rows]), 2),
         "knife_slope_y": round(slope(ys, [r["hand_at_knife"][1] for r in rows]), 2)}
    miss = [r for r in rows if not r["knife_got"]]
    s["knife_misses"] = len(miss)
    s["knife_misses_hand_over_knife"] = sum(math.dist(r["hand_at_knife"][:2], r["knife_xy"]) < XY_M for r in miss)
    if miss:
        s["knife_miss_median_dx"] = round(st.median(r["hand_at_knife"][0] - r["knife_xy"][0] for r in miss), 3)
    placed = [r for r in rows if "fork" in r]
    failed = [r for r in placed if not r["success"]]
    s["knife_placed"] = len(placed)
    s["fork_fail_after_knife"] = len(failed)
    s["fork_fail_over_fork"] = sum(r["fork"]["over_fork"] for r in failed)
    s["fork_fail_hovering"] = sum(r["fork"]["over_fork"] and r["fork"]["min_z_over_fork"] > HOVER_M for r in failed)
    s["fork_fail_min_z_median"] = (round(st.median(r["fork"]["min_z_over_fork"] for r in failed if r["fork"]["over_fork"]), 3)
                                   if any(r["fork"]["over_fork"] for r in failed) else None)
    zs = [r["fork"]["min_z_over_fork"] for r in placed if r["success"] and r["fork"]["over_fork"]]
    s["fork_success_min_z_median"] = round(st.median(zs), 3) if zs else None
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--diagnostics", action="append", required=True, help="LABEL=diagnostics jsonl")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    res = {}
    for item in a.diagnostics:
        label, path = item.split("=", 1)
        eps = [json.loads(line) for line in open(path)][1:]
        rows = [episode_geometry(e) for e in eps]
        res[label] = {"summary": summarize(rows), "episodes": rows}
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "reach_geometry.json").write_text(json.dumps(res, indent=1))
    keys = list(next(iter(res.values()))["summary"])
    lines = ["| " + " | ".join(["checkpoint"] + keys) + " |", "|" + "---|" * (len(keys) + 1)]
    lines += ["| " + " | ".join([k] + [str(v["summary"][c]) for c in keys]) + " |" for k, v in res.items()]
    (out / "reach_geometry.md").write_text("# Reach geometry\n\n" + __doc__.split("\n\n")[1] + "\n\n" + "\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
