"""Held-out funnel figure for results/evaluation/summary_20261220 (numbers from the folders it links). Run from the repo root."""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
INK, MUTED, GRID, SURF = "#1f1f1f", "#5f5f5f", "#e4e4e1", "#fcfcfb"
steps = ["Knife lifted", "Knife placed", "Fork reached", "Success"]
rows = [("Diffusion p1 (before)", [36, 25, 23, 10], "#2a78d6"),
        ("T3: Diffusion v2, R2 120k", [74, 73, 53, 47], "#eb6834"),
        ("ACT v2 120k + ensembling", [99, 95, 95, 92], "#1baf7a"),
        ("ACT v3 400k + ensembling", [99, 99, 99, 96], "#7a5bd6"),
        ("T1: Diffusion v3, R2 240k", [70, 62, 62, 55], "#eda100")]
fig, ax = plt.subplots(figsize=(11, 5), facecolor=SURF); ax.set_facecolor(SURF)
w = 0.16
for k, (lab, vals, c) in enumerate(rows):
    xs = [i + (k - 2) * w for i in range(len(steps))]
    ax.bar(xs, vals, width=w, color=c, label=lab, edgecolor=SURF, linewidth=2)
    for x, v in zip(xs, vals):
        ax.text(x, v + 1.5, str(v), ha="center", fontsize=9, color=INK)
ax.set_xticks(range(len(steps)), steps, fontsize=10, color=INK)
ax.set_ylim(0, 108); ax.set_ylabel("Episodes of 100 (held-out seeds 9101 + 9102)", color=MUTED)
ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
ax.spines["bottom"].set_color(GRID); ax.tick_params(colors=MUTED, length=0)
ax.legend(frameon=False, fontsize=9, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=3, labelcolor=INK)
ax.set_title("Held-out funnel: how far each policy gets", loc="left", color=INK, fontsize=12, pad=44)
fig.tight_layout(); fig.savefig("results/evaluation/summary_20261220/heldout_funnel.png", dpi=130, facecolor=SURF)
