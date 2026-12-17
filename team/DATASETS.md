# Datasets: what each one is and how to use it

All team datasets are private LeRobot v3.0 datasets in the Hugging Face organization `pai26NTUteam1` (ask the coordinator for access). Always load them at the pinned revision below, never at `main`:

```python
from lerobot.datasets.lerobot_dataset import LeRobotDataset
ds = LeRobotDataset("pai26NTUteam1/cutlery_baseline_train_v1", revision="7b6c877169cb939b3ad3e6c14918792bbbd5f81a")
```

## Which one do I use?

| I want to… | Use |
|---|---|
| Train the baseline policy | `cutlery_baseline_train_v1` (104 episodes) |
| Run a quick training smoke test | `cutlery_baseline_std_20261216_p1` (53 episodes), or v1 with few steps |
| Check offline loss on episodes the policy never trained on | `pilot_fixcheck_original_s4001` (12 episodes) |
| Measure success (the graded number) | none: run the policy in simulation with `eval/cutlery_arrangement_eval.py` |

Do not combine `cutlery_baseline_train_v1` with `_p1` or `_p2`: v1 already contains both, so the episodes would be counted twice.

## Catalog

| Dataset | Kind | Episodes | Revision (tag `v3.0`) | Use |
|---|---|---|---|---|
| `cutlery_baseline_train_v1` | curated training set | 104 | `7b6c877169cb939b3ad3e6c14918792bbbd5f81a` | **Train on this.** |
| `cutlery_baseline_std_20261216_p1` | raw batch, part 1 | 53 | `1032924b207ee9b7f4e3f0a11b97eed2838eb5d0` | Source of v1; fine for smoke tests. |
| `cutlery_baseline_std_20261216_p2` | raw batch, part 2 | 51 | `7b96fcd1609ac8b3ce07640dc9920ec6cce0dedb` | Source of v1. |
| `pilot_fixcheck_original_s4001` | pilot (reach-fix check) | 12 | `72b76dd7869717035baf1e8316e2e41b07b22a6a` | Held-out check only; never train on it. |
| `cutlery_teleop_collector01_20261216` | teleop, collector_01 | in progress | not uploaded | Not ready. Listed here once QA passes. |

### `cutlery_baseline_train_v1`: the baseline training set

- **What it is:** every episode of baseline batch 1, part 1 then part 2, merged unchanged. Built by `scripts/team/build_dataset.py configs/datasets/builds/baseline_train_v1.yaml`, which downloads both parts at the revisions above, merges them, and checks every episode's length, task, actions and states against its source. The build manifest maps each episode to its source: episodes 0–52 are p1 episodes 0–52; episodes 53–103 are p2 episodes 0–50.
- **How the episodes were made:** the team baseline policy, i.e. the course scripted state machine plus the reach fix (team/PROJECT.md). Start positions, lighting and task wording are drawn from the evaluation's own distribution. Only attempts that passed both the state machine's check and the official success check were saved (116 attempts → 104 episodes), and all 104 passed QA (`scripts/team/validate_dataset.py`).
- **Format:** 60 fps, about 1,445 frames (24 s) per episode, 150,280 frames in all. Cameras `observation.images.front` and `observation.images.wrist` (480×640). `action` has 8 values: 7 absolute joint targets and 1 gripper command (docs/data_collection.md). `observation.state` has 9: the 7 joint positions and the 2 finger positions.
- **Known quirk:** in 4 episodes the robot pushed the plate 1.1–5.6 cm (v1 episodes 69, 71, 89, 96 = p2 episodes 16, 18, 36, 43). They still succeed by the official rule, which measures from where the plate ends up. Keep them by default; drop them with `episodes=[...]` if you want only clean demonstrations.
- **Splits:** none inside v1. Success is measured by simulation rollouts, not on held-out frames. For an offline validation loss use `pilot_fixcheck_original_s4001`.

### `cutlery_baseline_std_20261216_p1` and `_p2`: raw batch 1

The two halves of baseline batch 1, collected in parallel on 2026-12-16 (seeds 16001 and 26001, approved configs in `configs/collection/batches/`). Raw batches are never changed. "p1" and "p2" mean **part 1** and **part 2**, not "pilot".

### `pilot_fixcheck_original_s4001`: the reach-fix check

12 episodes recorded on 2026-12-15 to check the reach fix on fresh starts (seed 4001). Same policy and distribution as the baseline, but different starts and no overlap with v1, which is what makes it usable as a small held-out set. Too small to train on.

## Naming

| Pattern | Meaning |
|---|---|
| `cutlery_<policy>_<distribution>_<yyyymmdd>_p<N>` | a raw collection batch, part N (e.g. `baseline_std` = baseline policy, standard = evaluation distribution) |
| `cutlery_<purpose>_v<N>` | a curated set built from pinned raw batches; a new selection gets a new `v<N>`, never an overwrite |
| `cutlery_teleop_<collector>_<yyyymmdd>` | one member's keyboard teleop demonstrations |
| `pilot_*` | pilot and check runs; not for training |

## Rules

- Raw batches are immutable. Changes produce a new curated version with its own build config in `configs/datasets/builds/` and a row in this table.
- Pin the revision in every training config and report, so results can be reproduced.
- Datasets are never committed to git and never copied to personal machines without the coordinator's OK.
- Adding a dataset: the data owner adds its row here (kind, episodes, revision, use) in the same PR that adds its config.
