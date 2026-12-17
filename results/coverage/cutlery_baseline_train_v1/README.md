# Coverage of `cutlery_baseline_train_v1` (evaluation, 2026-12-17)

Dataset `pai26NTUteam1/cutlery_baseline_train_v1` @ `7b6c877169cb939b3ad3e6c14918792bbbd5f81a`, 104 episodes (team/DATASETS.md). Specs `my_specs/*.ttl` from PR #21. Only `meta/` and `data/` were downloaded (no videos).

```bash
uv run python scripts/store.py ingest --dataset datasets/pai26NTUteam1/cutlery_baseline_train_v1 --task HCIS-CutleryArrangement-SingleArm-v0
uv run python scripts/store.py verify --store stores/cutlery_baseline_train_v1 \
    --spec my_specs/object_pose.ttl my_specs/image_augmentation.ttl my_specs/object_property.ttl
uv run python scripts/store.py query --store stores/cutlery_baseline_train_v1 --query-file queries/cell_counts.rq
uv run --with scipy python results/coverage/cutlery_baseline_train_v1/baseline_stats.py
```

## Result: every spec met

| Axis | Requirement | Result |
|---|---|---|
| Object Poses, fork | 3 × 3 cells over x 7.00–7.10, y 3.00–3.10, at least 3 each | 9/9 cells met, 7–19 episodes per cell |
| Object Poses, knife | 3 × 3 cells over x 6.90–7.00, y 3.10–3.20, at least 3 each | 9/9 cells met, 7–20 episodes per cell |
| Image Augmentations | intensity 2500–8000 × temperature 3000–6500 K, 3 × 3, at least 3 | 9/9 cells met |
| Object Properties | at least 20 episodes per wording | name 44, color 60, for both objects |

Full report: `verify_report.txt`. Cell counts: `cell_counts.txt`. Figures: `object_pose__fork.png`, `object_pose__knife.png`, `image_augmentation__rect_light.png` (+y up).

Episodes per cell (rows from far y at the top to near y at the bottom; columns from small x to large x):

| | fork | knife |
|---|---|---|
| top row | 9 · 12 · 8 | 17 · 12 · 10 |
| middle row | 7 · 16 · 19 | 12 · 9 · 7 |
| bottom row | 15 · 10 · 8 | 20 · 8 · 9 |

The far-knife row (y 3.167–3.20, where the course policy dropped the knife before the reach fix) holds 39 episodes.

## Does the data follow the evaluation's distribution?

Expected cell shares come from simulating the task's sampler: uniform start boxes, with fork/knife pairs closer than 8 cm redrawn.

| Check | Result |
|---|---|
| Fork cells vs sampler | χ² p = 0.22; all starts inside the box (x 7.003–7.099, y 3.001–3.100) |
| Knife cells vs sampler | χ² p = 0.23; all inside (x 6.900–6.999, y 3.101–3.200) |
| Closest fork–knife start | 8.5 cm (the sampler's floor is 8 cm) |
| Lighting | intensity 2537–7978, temperature 3010–6401 K; KS against uniform p = 0.30 and 0.42 |
| Wording | 44 name / 60 color; binomial against 50/50 p = 0.14 |
| Episode length | every episode is 1445 frames (24.1 s at 60 fps) |

No check shows a departure from the evaluation distribution. Only attempts that succeeded were saved (116 attempts → 104 episodes; team/DATASETS.md; the 12 failures were forks just outside their square, PR #12), and that selection left no visible hole.

## What this means for evaluation

- Coverage does not limit the baseline on these three axes. If the baseline policy fails somewhere in the evaluation's own range, a missing-data explanation is unlikely; look first at failure stage, training budget and model.
- The demonstrations all take the same 24.1 s with one fixed motion timing. Teleop and the scripted variants differ in timing and path, which is a separate (behavioral) axis these specs do not measure.
- The private test uses different positions from the public evaluation file (docs/rollout.md §1, docs/object_pose.md §3.2); this dataset covers only the public evaluation boxes.
