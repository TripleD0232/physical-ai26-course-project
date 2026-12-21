# Coverage of `cutlery_baseline_train_v2` (2026-12-20)

Dataset `pai26NTUteam1/cutlery_baseline_train_v2` @ `dd9894794ee991da07b33cc9d3772563d466d18d`, 101 episodes (team/DATASETS.md). Same specs (`my_specs/*.ttl`, PR #21) and commands as `../cutlery_baseline_train_v1/README.md`, with the store name changed; tool and specs at main `f49557d`. Only `meta/` and `data/` were downloaded.

## Result: every spec met

| Axis | Requirement | Result |
|---|---|---|
| Object Poses, fork | 3 × 3 cells over x 7.00–7.10, y 3.00–3.10, at least 3 each | 9/9 cells met, 6–19 episodes per cell |
| Object Poses, knife | 3 × 3 cells over x 6.90–7.00, y 3.10–3.20, at least 3 each | 9/9 cells met, 7–20 episodes per cell |
| Image Augmentations | intensity 2500–8000 × temperature 3000–6500 K, 3 × 3, at least 3 | 9/9 cells met |
| Object Properties | at least 20 episodes per wording | name 42, color 59, for both objects |

v2 is v1 without episodes 71, 81 and 96, so the cell counts are v1's minus those three. Full report: `verify_report.txt`; cell counts: `cell_counts.txt`; figures: `object_pose__fork.png`, `object_pose__knife.png`, `image_augmentation__rect_light.png`.
