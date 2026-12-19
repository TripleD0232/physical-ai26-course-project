# The v3 build vs the capabilities the policies lack · 2026-12-19 (evaluation, Issue #4)

`scripts/team/data_coverage.py` on the pinned v3 build, `pai26NTUteam1/cutlery_train_v3@f72d33e`, split into Oscar's two lists (#3, 19 Dec): **scripted** (370 episodes; ACT v3 and T1 train on it) and **teleop** (49 episodes; the teleop-only baseline). The v2 reference is the 101 episodes. Per-batch table: [`coverage.md`](coverage.md); per-episode values: [`coverage.json`](coverage.json). This repeats the [round-1 source analysis](../data_coverage_round1_20261218/README.md) on the real build.

| Capability (what fails in rollouts) | v2 | v3 scripted | v3 teleop |
|---|---|---|---|
| Fork picked after the knife is placed (second subtask) | 101 | 315, 52 of them from the knife-placed start | 4 |
| Knife picked after the fork (order) | 0 | 55 | 41 |
| **Recovery: empty close, then a re-grasp** | 0 | **49** (episodes with a third close: the re-grasp batch minus episode 393) | 7 |
| Knife start column low / mid / high | 49 / 29 / 23 | 134 / 85 / 99 | 12 / 18 / 19 |
| Fork start column low / mid / high (x 7.00–7.10) | 28 / 38 / 35 | 92 / 150 / 128 | 14 / 15 / 20 |
| Knife knocked > 2 cm after placing | 23/101 | 54/370 (15%) | 0/49 |
| Carry height halfway, knife (p10 / 50 / 90 cm) | 18.8 / 20.3 / 21.4 | 18.5 / 20.1 / 21.6 | **2.5 / 6.3 / 10.3** |
| Distinct episode lengths (timing) | 1 | 2 | 47 |

- **The re-grasp column in `coverage.md` says 13, but it undercounts.** A "miss" there is a close with no lift within 2.5 s. The scripted re-grasp reopens and lifts faster than that, as @derickkeat noted on #26. The third-close count (49) is the right number.
- **High-x knives, the Diffusion weak point, are now 27% of scripted v3** (99/370; v2 23%). High-x forks, where ACT v2 stalls (5/20), were already well covered in v2 (35/101) and still are (128/370). So the stall is not a coverage gap.
- **The teleop-only baseline learns a different task style:** fork first in 41/49, carrying 2.5–10 cm above the table, and every episode on its own timing. In 3 episodes (412, 414, 416) neither utensil rises 3 cm at any point: they are slid. Its rollouts should be read with this in mind (e.g. a low carry is expected, not a failure of the data).

```bash
T="$(seq -s, 321 359),393,$(seq -s, 410 419)"; S="$(seq -s, 0 320),$(seq -s, 360 409)"; V3=pai26NTUteam1/cutlery_train_v3@f72d33e409e8972971810cb7b9a640d41e1f6006
uv run python scripts/team/data_coverage.py --out results/evaluation/data_coverage_v3_20261219 \
  --dataset v2_baseline=pai26NTUteam1/cutlery_baseline_train_v2@dd9894794ee991da07b33cc9d3772563d466d18d \
  --dataset v3_scripted=$V3 --exclude v3_scripted=$T --dataset v3_teleop=$V3 --exclude v3_teleop=$S,393
```
