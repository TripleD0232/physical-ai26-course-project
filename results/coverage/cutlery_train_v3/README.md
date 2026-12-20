# Coverage of `cutlery_train_v3` (2026-12-20)

Dataset `pai26NTUteam1/cutlery_train_v3` @ `f72d33e409e8972971810cb7b9a640d41e1f6006`, all 420 episodes (scripted and teleop; team/DATASETS.md). Same specs (`my_specs/*.ttl`, PR #21) and commands as `../cutlery_baseline_train_v1/README.md`, with the store name changed; tool and specs at main `f49557d`. Only `meta/` and `data/` were downloaded.

## Result: every spec met

| Axis | Requirement | Result |
|---|---|---|
| Object Poses, fork | 3 × 3 cells over x 7.00–7.10, y 3.00–3.10, at least 3 each | 9/9 cells met, 25–60 episodes per cell |
| Object Poses, knife | 3 × 3 cells over x 6.90–7.00, y 3.10–3.20, at least 3 each | 9/9 cells met, 28–52 episodes per cell |
| Image Augmentations | intensity 2500–8000 × temperature 3000–6500 K, 3 × 3, at least 3 | 9/9 cells met |
| Object Properties | at least 20 episodes per wording | name 201, color 219, for both objects |

**52 warnings, expected:** episodes 101–152 are the `knife_placed_20261218` batch, which starts with the knife already placed (x ≈ 7.10, y ≈ 2.91), outside the knife's start box. The tool leaves them out of knife coverage; they still count for the fork.

Episodes per cell (rows from near y at the bottom to far y at the top; columns from small x to large x):

| | fork | knife |
|---|---|---|
| top row | 25 · 58 · 49 | 47 · 35 · 44 |
| middle row | 38 · 50 · 60 | 52 · 34 · 46 |
| bottom row | 43 · 59 · 38 | 47 · 35 · 28 |

The knife x-edge batches show in the knife's columns: the outer ones hold 146 (small x) and 118 (large x) episodes, the middle one 104. The v1 distribution tests (`baseline_stats.py`) don't apply here, because the round-1 batches deliberately depart from the evaluation sampler.

Full report: `verify_report.txt`; cell counts: `cell_counts.txt`; figures as for v2.
