"""Figures for failure_modes.py inputs: how far each episode got, where the gripper went, and progress by start cell.

    uv run python scripts/team/failure_figures.py --manifest v2_diffusion=<manifest.json> [--manifest ...] --out <dir>

- ``progress.png``: per checkpoint, the share of episodes by furthest progress (no contact, touched, lifted one,
  placed one, placed one and lifted the other, success), as a horizontal stacked bar.
- ``tcp_paths.png``: top-down gripper TCP paths relative to the plate, first 8 episodes per checkpoint, with each
  object's start and target square (needs diagnostics with ``tcp_path_rel_plate``).
- ``knife_progress_by_cell.png``: per checkpoint, the share of episodes whose knife (the object every demonstration
  picks first) was lifted, by knife start cell (3x3 over my_specs/object_pose.ttl's knife area).

Palette: the reference ordinal blue ramp (validated light and dark, scripts in the dataviz skill), reserved status
green for success with a text label; text stays in ink colours. Figures are rendered on the light chart surface.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

from scripts.team.failure_modes import RANGES, load_run, stage  # noqa: E402

SURFACE, INK, INK2, MUTED, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9"
LEVELS = ["No contact", "Touched", "Lifted one", "Placed one", "Placed one, lifted other", "Success"]
COLORS = ["#86b6ef", "#5598e7", "#2a78d6", "#1c5cab", "#104281", "#0ca30c"]
ACCENT = "#2a78d6"
plt.rcParams.update({"font.family": "sans-serif", "font.size": 10, "text.color": INK, "axes.labelcolor": INK2,
                     "xtick.color": MUTED, "ytick.color": INK2, "axes.edgecolor": GRID, "figure.facecolor": SURFACE,
                     "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE})


def level(ep: dict) -> int:
    if ep["status"] == "succeeded":
        return 5
    st = [stage(ep, o) for o in ("fork", "knife")]
    if "placed" in st:
        other = st[1 - st.index("placed")]
        return 4 if other in ("lifted", "placed", "off_table") else 3
    if any(s in ("lifted", "off_table") for s in st):
        return 2
    if "reached" in st:
        return 1
    return 0


def progress_figure(runs: dict[str, list[dict]], out: Path) -> None:
    labels = list(runs)
    fig, ax = plt.subplots(figsize=(8.5, 0.62 * len(labels) + 1.6))
    for row, lab in enumerate(labels):
        eps = runs[lab]
        counts = [sum(level(e) == k for e in eps) for k in range(len(LEVELS))]
        left = 0.0
        for k, c in enumerate(counts):
            if not c:
                continue
            w = c / len(eps) * 100
            ax.barh(row, w, left=left, height=0.5, color=COLORS[k], edgecolor=SURFACE, linewidth=2)
            if w >= 7:
                ax.text(left + w / 2, row, str(c), ha="center", va="center", fontsize=9,
                        color="#ffffff" if k >= 2 else INK)
            left += w
        ax.text(101, row, f"{counts[5]}/{len(eps)} success", va="center", fontsize=9, color=INK2)
    ax.set_yticks(range(len(labels)), labels)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("Share of episodes (%) by furthest progress; numbers are episode counts")
    ax.xaxis.grid(True, color=GRID, linewidth=1)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(left=False)
    handles = [Rectangle((0, 0), 1, 1, color=c) for c in COLORS]
    ax.legend(handles, LEVELS, ncol=3, frameon=False, loc="upper left", bbox_to_anchor=(0, -0.28 - 0.04 * len(labels)),
              fontsize=9)
    ax.set_title("How far each episode got (seed 7101, 40 s limit)", loc="left", fontsize=11, color=INK)
    fig.tight_layout()
    fig.savefig(out / "progress.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def tcp_figure(runs: dict[str, list[dict]], out: Path, n: int = 8) -> bool:
    have = {lab: [e for e in eps if e["diag"].get("tcp_path_rel_plate")][:n] for lab, eps in runs.items()}
    have = {k: v for k, v in have.items() if v}
    if not have:
        return False
    fig, axes = plt.subplots(1, len(have), figsize=(4.2 * len(have), 4.4), squeeze=False, sharex=True, sharey=True)
    for ax, (lab, eps) in zip(axes[0], have.items()):
        g = eps[0]["geometry"]
        side, half = g.get("side_offset_m", 0.12), g.get("half_size_m", 0.05)
        for x0, name in ((-side, "fork target"), (side, "knife target")):
            ax.add_patch(Rectangle((x0 - half, -half), 2 * half, 2 * half, fill=False, edgecolor=MUTED, linewidth=1))
            ax.text(x0, -half - 0.012, name, ha="center", va="top", fontsize=8, color=INK2)
        ax.add_patch(plt.Circle((0, 0), 0.09, fill=False, edgecolor=GRID, linewidth=1))
        ax.text(0, 0, "plate", ha="center", va="center", fontsize=8, color=MUTED)
        for e in eps:
            p = e["diag"]["tcp_path_rel_plate"]
            ax.plot([q[0] for q in p], [q[1] for q in p], color=ACCENT, linewidth=1.2, alpha=0.55,
                    solid_capstyle="round")
            for o, mk in (("fork", "o"), ("knife", "s")):
                s = e["diag"]["objects"][o].get("start_rel_plate")
                if s:
                    ax.plot(s[0], s[1], mk, markersize=6, color=INK2, markeredgecolor=SURFACE, markeredgewidth=1.5)
        ax.set_aspect("equal")
        ax.set_title(f"{lab}: gripper path, first {len(eps)} episodes", loc="left", fontsize=10)
        ax.set_xlabel("x from plate centre (m)")
        ax.set_ylabel("y from plate centre (m)")
        ax.grid(True, color=GRID, linewidth=1)
        ax.set_axisbelow(True)
    axes[0][0].plot([], [], "o", color=INK2, label="fork start")
    axes[0][0].plot([], [], "s", color=INK2, label="knife start")
    axes[0][0].plot([], [], color=ACCENT, label="gripper TCP path (0.5 s steps)")
    axes[0][0].legend(frameon=False, fontsize=8, loc="lower left")
    fig.tight_layout()
    fig.savefig(out / "tcp_paths.png", dpi=160, bbox_inches="tight")
    plt.close(fig)
    return True


def knife_cell_figure(runs: dict[str, list[dict]], out: Path) -> None:
    (x0, x1), (y0, y1) = RANGES["knife_x"], RANGES["knife_y"]
    fig, axes = plt.subplots(1, len(runs), figsize=(3.3 * len(runs), 3.4), squeeze=False)
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list("blue", ["#cde2fb", "#3987e5", "#0d366b"])
    for ax, (lab, eps) in zip(axes[0], runs.items()):
        hit = [[0] * 3 for _ in range(3)]
        tot = [[0] * 3 for _ in range(3)]
        for e in eps:
            kx, ky = e["factors"]["object_position"]["knife"][:2]
            i = min(2, max(0, int((kx - x0) / (x1 - x0) * 3)))
            j = min(2, max(0, int((ky - y0) / (y1 - y0) * 3)))
            tot[j][i] += 1
            hit[j][i] += stage(e, "knife") in ("lifted", "placed", "off_table")
        rate = [[hit[j][i] / tot[j][i] if tot[j][i] else float("nan") for i in range(3)] for j in range(3)]
        ax.imshow(rate, origin="lower", cmap=cmap, vmin=0, vmax=1, extent=(0, 3, 0, 3))
        for j in range(3):
            for i in range(3):
                txt = f"{hit[j][i]}/{tot[j][i]}" if tot[j][i] else "none"
                r = rate[j][i]
                ax.text(i + 0.5, j + 0.5, txt, ha="center", va="center", fontsize=9,
                        color="#ffffff" if r == r and r >= 0.5 else INK)
        ax.set_xticks([0.5, 1.5, 2.5], ["low x", "mid x", "high x"])
        ax.set_yticks([0.5, 1.5, 2.5], ["low y", "mid y", "high y"])
        for i in range(4):
            ax.axhline(i, color=SURFACE, linewidth=2)
            ax.axvline(i, color=SURFACE, linewidth=2)
        ax.set_title(f"{lab}: knife lifted", loc="left", fontsize=10)
        for s in ax.spines.values():
            s.set_visible(False)
    fig.suptitle("Knife lifted / episodes, by knife start cell (darker = more often)", x=0.01, ha="left", fontsize=11)
    fig.tight_layout()
    fig.savefig(out / "knife_progress_by_cell.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--manifest", action="append", required=True, metavar="LABEL=PATH")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    runs = {}
    for item in args.manifest:
        label, _, path = item.partition("=")
        runs[label] = load_run(Path(path))
    args.out.mkdir(parents=True, exist_ok=True)
    progress_figure(runs, args.out)
    knife_cell_figure(runs, args.out)
    made = tcp_figure(runs, args.out)
    print(f"figures in {args.out}: progress.png, knife_progress_by_cell.png" + (", tcp_paths.png" if made else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
