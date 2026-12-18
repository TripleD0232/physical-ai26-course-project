"""Teleop batch analysis: QA, wrist flicks, start-cell coverage, duplicates, conditions, behaviour."""
import json, glob, sys, numpy as np, pandas as pd
REPO = sys.argv[1]; SCRIPTED = sys.argv[2]; OUT = sys.argv[3]
BATCHES = {"collector_01": "cutlery_teleop_collector01_20261216",
           "collector_02": "cutlery_teleop_collector02_20261218",
           "collector_03": "cutlery_teleop_collector03_20261218"}
BOX = {"fork": (7.00, 7.10, 3.00, 3.10), "knife": (6.90, 7.00, 3.10, 3.20)}
FLICK = 1.0  # rad/s on joints 5 or 7; clean motion stays below 0.75

def cell(o, x, y):
    x0, x1, y0, y1 = BOX[o]
    cx = min(int((x - x0) / ((x1 - x0) / 3)), 2); cy = min(int((y - y0) / ((y1 - y0) / 3)), 2)
    return (cx, cy) if 0 <= cx <= 2 and 0 <= cy <= 2 and x0 <= x <= x1 + 1e-9 and y0 <= y <= y1 + 1e-9 else None

def load(root):
    df = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"{root}/data/*/*.parquet"))])
    tasks = pd.read_parquet(f"{root}/meta/tasks.parquet")
    tmap = {int(r): t for t, r in zip(tasks.index, tasks["task_index"])} if "task_index" in tasks.columns else {}
    return df, tmap

def behaviour(g):
    s = np.stack(g["observation.state"].values); a = np.stack(g["action"].values)
    f = np.stack(g["object_position.fork"].values); k = np.stack(g["object_position.knife"].values)
    n = len(g); t = n / 60
    closed = a[:, 7] < 0; toggles = int(np.sum(closed[1:] != closed[:-1]))
    def first_move(p): m = np.linalg.norm(p - p[0], axis=1) > 0.01; return int(np.argmax(m)) if m.any() else None
    fm, km = first_move(f), first_move(k)
    order = "fork first" if (fm is not None and (km is None or fm < km)) else "knife first" if km is not None else "none"
    lift = {o: float((p[:, 2] - p[0, 2]).max()) for o, p in (("fork", f), ("knife", k))}
    wrist = float((np.abs(np.diff(s[:, [4, 6]], axis=0)) * 60).max())
    grasps = int(np.sum(closed[1:] & ~closed[:-1]))
    light = g["lighting.rect_light"].iloc[0]; fc = g["object_color.fork"].iloc[0]; kc = g["object_color.knife"].iloc[0]
    return dict(seconds=round(t, 2), order=order, gripper_toggles=toggles, grasps=grasps, fork_lift_cm=round(lift["fork"] * 100, 1),
                knife_lift_cm=round(lift["knife"] * 100, 1), wrist_peak=round(wrist, 2), flick=wrist > FLICK,
                first_grasp_s=round(float(np.argmax(closed)) / 60, 1) if closed.any() else None,
                light=np.round(np.asarray(light, dtype=float).ravel(), 3).tolist(),
                fork_color=np.round(np.asarray(fc, dtype=float).ravel(), 3).tolist(), knife_color=np.round(np.asarray(kc, dtype=float).ravel(), 3).tolist(),
                start_fork=np.round(f[0, :2], 4).tolist(), start_knife=np.round(k[0, :2], 4).tolist())

out = {"batches": {}}
for cid, b in BATCHES.items():
    root = f"{REPO}/datasets/pai26NTUteam1/{b}"
    df, tmap = load(root)
    qa = {json.loads(l)["episode_index"]: json.loads(l) for l in open(f"{REPO}/outputs/qa/{b}/qa_episodes.jsonl")}
    eps = []
    for ep, g in df.groupby("episode_index"):
        r = behaviour(g); r["episode"] = int(ep); r["accepted"] = bool(qa[ep]["accepted"])
        r["task"] = tmap.get(int(g["task_index"].iloc[0]), str(int(g["task_index"].iloc[0])))
        r["fork_cell"] = cell("fork", *r["start_fork"]); r["knife_cell"] = cell("knife", *r["start_knife"])
        eps.append(r)
    out["batches"][cid] = dict(dataset=b, episodes=eps)

# scripted reference (grasp pilot recording, 8 episodes, original state machine with +25 mm knife grasp)
sdf, _ = load(SCRIPTED)
out["scripted_reference"] = [dict(episode=int(ep), **behaviour(g)) for ep, g in sdf.groupby("episode_index")]
json.dump(out, open(OUT, "w"), indent=1, default=str)

# ---- printed summary ----
def summ(eps, label):
    use = [e for e in eps if e["accepted"] and not e["flick"]]
    print(f"\n== {label}: {len(eps)} episodes, accepted {sum(e['accepted'] for e in eps)}, flicks {[e['episode'] for e in eps if e['flick']]}, usable (accepted & no flick) {len(use)}")
    if not eps: return use
    sec = [e["seconds"] for e in use] or [0]
    print(f"   usable: seconds {min(sec):.1f}-{max(sec):.1f} (mean {np.mean(sec):.1f}); order {pd.Series([e['order'] for e in use]).value_counts().to_dict()}; grasps {pd.Series([e['grasps'] for e in use]).value_counts().to_dict()}; "
          f"fork lift {min(e['fork_lift_cm'] for e in use):.1f}-{max(e['fork_lift_cm'] for e in use):.1f} cm; knife lift {min(e['knife_lift_cm'] for e in use):.1f}-{max(e['knife_lift_cm'] for e in use):.1f} cm")
    return use
allu = {}
for cid, b in out["batches"].items():
    allu[cid] = summ(b["episodes"], cid)
summ([dict(e, accepted=True) for e in out["scripted_reference"]], "scripted reference")
for o in ("fork", "knife"):
    print(f"\n-- {o} start cells (x col 0-2 left->right in env x, y row 0-2 near->far); usable episodes")
    grid = {cid: np.zeros((3, 3), int) for cid in allu}
    for cid, use in allu.items():
        for e in use:
            c = e[f"{o}_cell"]
            if c: grid[cid][c[1], c[0]] += 1
    tot = sum(grid.values())
    for cid in grid: print(f"   {cid} rows(y far->near): {grid[cid][::-1].tolist()}  empty cells: {int((grid[cid]==0).sum())}")
    print(f"   union rows(y far->near): {tot[::-1].tolist()}  empty {int((tot==0).sum())}  cells<3 {int((tot<3).sum())}")
    print(f"   cells empty for collector_01 but filled by 02/03: {[(c, r) for r in range(3) for c in range(3) if grid['collector_01'][r,c]==0 and tot[r,c]>0]}")
# duplicates
print("\n-- duplicate start positions (fork+knife within 1 mm)")
keys = [(cid, e["episode"], tuple(e["start_fork"]), tuple(e["start_knife"])) for cid, b in out["batches"].items() for e in b["episodes"]]
for i in range(len(keys)):
    for j in range(i + 1, len(keys)):
        if np.allclose(keys[i][2], keys[j][2], atol=1e-3) and np.allclose(keys[i][3], keys[j][3], atol=1e-3):
            print("   ", keys[i][:2], "==", keys[j][:2])
# conditions
print("\n-- conditions (usable episodes)")
for cid, use in allu.items():
    lights = {tuple(e["light"]) for e in use}; tasks = pd.Series([e["task"] for e in use]).value_counts().to_dict()
    fcs = {tuple(e["fork_color"]) for e in use}
    print(f"   {cid}: distinct lights {len(lights)}, distinct fork colors {len(fcs)}, task wordings {len(tasks)} -> {tasks}")
print("   example light value:", allu['collector_03'][0]["light"], " fork color:", allu['collector_03'][0]["fork_color"])
