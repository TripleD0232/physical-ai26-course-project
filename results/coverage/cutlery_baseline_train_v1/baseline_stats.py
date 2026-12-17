"""Distribution checks of the baseline training set against the evaluation sampler (results/coverage README).

    uv run --with scipy python results/coverage/cutlery_baseline_train_v1/baseline_stats.py

Needs datasets/pai26NTUteam1/cutlery_baseline_train_v1 at 7b6c877 (meta/ and data/ only)."""
import numpy as np, pandas as pd
from scipy import stats
D = "datasets/pai26NTUteam1/cutlery_baseline_train_v1"
df = pd.read_parquet(f"{D}/data/chunk-000/file-000.parquet")
first = df.sort_values(["episode_index", "frame_index"]).groupby("episode_index").first()
f = np.stack(first["object_position.fork"].to_numpy()); k = np.stack(first["object_position.knife"].to_numpy())
light = np.stack(first["lighting.rect_light"].to_numpy())
frames = df.groupby("episode_index").size().to_numpy()
rng = np.random.default_rng(0)
F = ((7.00, 7.10), (3.00, 3.10)); K = ((6.90, 7.00), (3.10, 3.20))
n = 400000
fs = np.column_stack([rng.uniform(*F[0], n), rng.uniform(*F[1], n)]); ks = np.column_stack([rng.uniform(*K[0], n), rng.uniform(*K[1], n)])
keep = np.hypot(*(fs - ks).T) >= 0.08; fs, ks = fs[keep], ks[keep]
def cell(p, box):
    i = np.clip(((p[:, 0]-box[0][0])/(0.1/3)).astype(int), 0, 2); j = np.clip(((p[:, 1]-box[1][0])/(0.1/3)).astype(int), 0, 2)
    return np.bincount(j*3+i, minlength=9)
for name, obs, sim, box in (("fork", f, fs, F), ("knife", k, ks, K)):
    o = cell(obs, box); e = cell(sim, box) / len(sim) * len(obs)
    print(f"{name}: observed {o.tolist()} expected {np.round(e,1).tolist()}  chi2 p={stats.chisquare(o, e).pvalue:.3f}")
    print(f"  x {obs[:,0].min():.4f}..{obs[:,0].max():.4f}  y {obs[:,1].min():.4f}..{obs[:,1].max():.4f}")
print("min fork-knife start distance (m):", round(float(np.hypot(*(f[:, :2]-k[:, :2]).T).min()), 4))
print("lighting intensity", light[:,0].min().round(), light[:,0].max().round(), "temp", light[:,1].min().round(), light[:,1].max().round(),
      "KS uniform p:", round(stats.kstest((light[:,0]-2500)/5500, "uniform").pvalue, 3), round(stats.kstest((light[:,1]-3000)/3500, "uniform").pvalue, 3))
print("wording: 44 name / 60 color, binomial two-sided p =", round(stats.binomtest(44, 104, 0.5).pvalue, 3))
print("frames per episode: min %d median %d max %d; seconds at 60 fps: %.1f / %.1f / %.1f" % (frames.min(), np.median(frames), frames.max(), frames.min()/60, np.median(frames)/60, frames.max()/60))
