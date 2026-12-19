# Datasets: what each one is and how to use it

All team datasets are private LeRobot v3.0 datasets in the Hugging Face organization `pai26NTUteam1` (ask the coordinator for access). Always load them at the pinned revision below, never at `main`:

```python
from lerobot.datasets.lerobot_dataset import LeRobotDataset
ds = LeRobotDataset("pai26NTUteam1/cutlery_baseline_train_v2", revision="dd9894794ee991da07b33cc9d3772563d466d18d")
```

## Which one do I use?

| I want to… | Use |
|---|---|
| Train the baseline policy | `cutlery_baseline_train_v2` (101 episodes). A run already going on v1 with episodes 71, 81, 96 excluded has the same demonstrations; no need to restart it. |
| Run a quick training smoke test | `cutlery_baseline_std_20261216_p1` (53 episodes), or v1 with few steps |
| Check offline loss on episodes the policy never trained on | `pilot_fixcheck_original_s4001` (12 episodes) |
| Measure success (the graded number) | none: run the policy in simulation with `eval/cutlery_arrangement_eval.py` |

Do not combine v1 or v2 with each other or with `_p1` / `_p2`: they already contain those episodes, so they would be counted twice.

## Catalog

| Dataset | Kind | Episodes | Revision (tag `v3.0`) | Use |
|---|---|---|---|---|
| `cutlery_train_v3` | curated training set: v2 sources + feedback round 1 + teleop | 420 | `f72d33e409e8972971810cb7b9a640d41e1f6006` | **Train on this**, with an episode list: T1 uses the 370 scripted episodes, the teleop-only run the 49 teleop episodes (section below). |
| `cutlery_baseline_train_v2` | curated training set | 101 | `dd9894794ee991da07b33cc9d3772563d466d18d` | Earlier runs (T3 and before). |
| `cutlery_baseline_train_v1` | curated training set (superseded) | 104 | `7b6c877169cb939b3ad3e6c14918792bbbd5f81a` | Earlier runs only; exclude 71, 81, 96. |
| `cutlery_baseline_std_20261216_p1` | raw batch, part 1 | 53 | `1032924b207ee9b7f4e3f0a11b97eed2838eb5d0` | Source of v1; fine for smoke tests. |
| `cutlery_baseline_std_20261216_p2` | raw batch, part 2 | 51 | `7b96fcd1609ac8b3ce07640dc9920ec6cce0dedb` | Source of v1. |
| `cutlery_knife_placed_20261218` | raw batch, feedback round 1: fork only, knife already placed (`knife_placed_start`) | 52 | `1180d414df904f627c9dcf8a310d771b5d9e4111` | Source of v3. QA 52/52. 940 frames each. |
| `cutlery_knife_xedge_20261218_p1` | raw batch, feedback round 1: knife at x 6.90–6.93 | 30 | `f9d748ffef36612c7bf29b0601e5a08d0c7077bb` | Source of v3. QA 30/30; flagged 14, 25. |
| `cutlery_knife_xedge_20261218_p2` | raw batch, feedback round 1: knife at x 6.97–7.00 | 32 | `8880f7db9c250498efa8bacbe22288ea92a07451` | Source of v3, **exclude 18** (fork nudged 2.03 cm). QA 31/32; flagged 2, 3, 5, 7, 13, 17, 20. |
| `cutlery_sequence_variation_20261218` | raw batch, feedback round 1: fork first (`sequence_variation`), lannight93816 | 55 | `c551177d3d0af1f6d45500e10e66ee4f90dbeda1` | Source of v3. QA 55/55. |
| `cutlery_trajectory_variation_20261218` | raw batch, feedback round 1: carry height (`trajectory_variation`, −0.05…+0.03 m), yrzheng0419 | 54 | `73aa219eace51af4b71447674d88b8f226453bbd` | Source of v3, **exclude 18, 47** (`one_at_a_time`). QA 52/54; flagged 14, 16, 31. |
| `cutlery_teleop_collector01_20261216` | teleop, collector_01 (keyboard) | 19 | `b717d61200e2ff22d44c98e82f9bfb3d7fc158ab` | Source of v3, **exclude 0, 3, 4, 5, 6, 8, 11, 12, 13, 16** (QA fails or wrist flick). 9 usable, 3 distinct start scenes. Trimmed before upload (below). |
| `cutlery_teleop_collector02_20261218` | teleop, collector_02 (keyboard) | 10 | `f3a4f04740e85e16653dd8786a903b21f24aba52` | Source of v3. 10 usable. Trimmed before upload (below). |
| `cutlery_teleop_collector03_20261218` | teleop, collector_03 (keyboard) | 11 | `271025d90983beabcb39c6ddec8fd9ba028fb8dd` | Source of v3. 11 usable. Trimmed before upload (below). |
| `cutlery_teleop_collector04_20261217` | teleop, collector_04 (keyboard, yrzheng0419) | 10 | `0462ce85a79d4306a7a2c75d4866b47273d42d69` | Source of v3, **exclude 3** (wrist flick, 3.2 rad/s; QA passes 10/10). Uploaded whole. Episode 1 is knife first; episode 4 re-grasps. |
| `cutlery_knife_regrasp_20261219` | raw batch, feedback round 1: deliberate knife miss then re-grasp (`knife_regrasp`), derickkeat | 51 | `4c1482bb610ca6bc164dd5e739e0152a48bee1cb` | Source of v3 (in T1), **exclude 30**. 50 usable, 72,250 frames. |
| `cutlery_teleop_collector06_20261219` | teleop, collector_06 (keyboard, derickkeat) | 23 | `90c6396c0b70d1e09c04c2b665220b18678c8ed4` | Source of v3 (teleop-only run, not T1), **exclude 0, 1, 2, 6, 8, 9, 10, 11, 13, 15, 16, 18, 20** (QA fails, wrist flick or plate movement). 10 usable, 10,147 frames; arrived after the 12/19 noon cutoff and included by the coordinator. Uploaded whole. |
| `pilot_fixcheck_original_s4001` | pilot (reach-fix check) | 12 | `72b76dd7869717035baf1e8316e2e41b07b22a6a` | Held-out check only; never train on it. |

### `cutlery_train_v3`: the round-1 training set

- **What it is:** built 2026-12-19 by `configs/datasets/builds/train_v3.yaml` from 13 pinned sources: both baseline parts (v2's exclusions), the five scripted round-1 batches, the re-grasp batch, and teleop from collectors 01–04 and 06, each with its exclude list. Every episode's length, task, actions and states match its source. A fresh download at the revision above matches the build: actions and states identical, both cameras decode.
- **QA (per source batch, teleop against the standard config):** 418 of 420 accepted. Both rejections fail `final_in_squares` measured from the plate's fixed start. v3 episode 252 (sequence source 38) is a borderline measurement and is kept. v3 episode 393 (re-grasp source 34) has the plate pushed about 22 cm: it is in the dataset but left out of every training list. Flagged (knife moved after placing, kept): 49 episodes, listed in the build's QA summary.
- **Episode lists (zero-based):** scripted, 370 episodes: 0–320, 360–392, 394–409 (T1 and the second lab run). Teleop, 49 episodes: 321–359, 410–419 (teleop-only baseline). The exact JSON lists are on Issue #3.

### `cutlery_baseline_train_v2`: the baseline training set

- **What it is:** v1 without the three episodes the `one_at_a_time` QA check rejects (team decision 2026-12-17: drop behaviour we don't want the policy to learn). Built from the two raw parts by `configs/datasets/builds/baseline_train_v2.yaml`, which excludes p2 episodes 18, 28 and 43 (= v1 episodes 71, 81, 96). Every episode's length, task, actions and states were checked against its source; QA accepted 101/101, and a fresh download at the revision above matches (actions identical, first and last frames decode).
- **Episode mapping:** v2 episodes 0–52 = p1 episodes 0–52 = v1 0–52; v2 53–101 are the remaining p2 episodes in order. The build manifest has the exact map. Same format as v1 (60 fps, 145,945 frames). The p2 videos were re-encoded by LeRobot's `delete_episodes`, so image bytes differ slightly from v1; actions and states are identical.
- **Plate-push quirk:** the two remaining plate-push episodes are v2 69 and 87 (= p2 16 and 36).
- **Flagged, kept: knife levered by the fork (22 episodes).** In v2 episodes 4, 17, 24, 28, 36, 38, 39, 41, 42, 43, 45, 47, 49, 50, 53, 62, 68, 73, 79, 80, 85 and 98 (= p1 4, 17, 24, 28, 36, 38, 39, 41, 42, 43, 45, 47, 49, 50 and p2 0, 9, 15, 21, 27, 29, 34, 48), the script drops the knife on the fork's handle. When the fork is lifted, the knife is levered up 6–10 cm and moves 3–8 cm; it still ends in its square, so the episode counts as a success. They stay in training (decision 2026-12-18). QA lists such episodes as `flagged_moved_after_placed` in `qa_summary.json`. A cleaner set is the same build config with these source indices added to `exclude`.
- **Coverage:** evaluation's specs are all met without those three episodes (Issue #4: smallest position cell 6, lighting cell 6, wording 42 name / 59 color).

### `cutlery_baseline_train_v1`: the earlier baseline training set

- **What it is:** every episode of baseline batch 1, part 1 then part 2, merged unchanged. Built by `scripts/team/build_dataset.py configs/datasets/builds/baseline_train_v1.yaml`, which downloads both parts at the revisions above, merges them, and checks every episode's length, task, actions and states against its source. The build manifest maps each episode to its source: episodes 0–52 are p1 episodes 0–52; episodes 53–103 are p2 episodes 0–50.
- **How the episodes were made:** the team baseline policy, i.e. the course scripted state machine plus the reach fix (team/PROJECT.md). Start positions, lighting and task wording are drawn from the evaluation's own distribution. Only attempts that passed both the state machine's check and the official success check were saved (116 attempts → 104 episodes), and all 104 passed QA (`scripts/team/validate_dataset.py`).
- **Format:** 60 fps, about 1,445 frames (24 s) per episode, 150,280 frames in all. Cameras `observation.images.front` and `observation.images.wrist` (480×640). `action` has 8 values: 7 absolute joint targets and 1 gripper command (docs/data_collection.md). `observation.state` has 9: the 7 joint positions and the 2 finger positions.
- **Rejected by the newer `one_at_a_time` check (2026-12-17):** episodes 71, 81 and 96, where the fork moved 3–10 cm while the knife was handled. Exclude them when training (`episodes=[i for i in range(104) if i not in (71, 81, 96)]`), or use v2, which leaves them out.
- **Known quirk:** in 4 episodes the robot pushed the plate 1.1–5.6 cm (v1 episodes 69, 71, 89, 96 = p2 episodes 16, 18, 36, 43). They still succeed by the official rule, which measures from where the plate ends up. Keep them by default; drop them with `episodes=[...]` if you want only clean demonstrations.
- **Splits:** none inside v1. Success is measured by simulation rollouts, not on held-out frames. For an offline validation loss use `pilot_fixcheck_original_s4001`.

### `cutlery_baseline_std_20261216_p1` and `_p2`: raw batch 1

The two halves of baseline batch 1, collected in parallel on 2026-12-16 (seeds 16001 and 26001, approved configs in `configs/collection/batches/`). Raw batches are never changed. "p1" and "p2" mean **part 1** and **part 2**, not "pilot".

### `pilot_fixcheck_original_s4001`: the reach-fix check

12 episodes recorded on 2026-12-15 to check the reach fix on fresh starts (seed 4001). Same policy and distribution as the baseline, but different starts and no overlap with v1, which is what makes it usable as a small held-out set. Too small to train on.

### Teleop batches, collectors 01–03

Recorded 2026-12-16 to 12-18; analysis in `results/teleop/collectors_01_03_20261218/` (PR #35). The new diversity is behaviour: fork first in all usable episodes, 13.9–30.6 s, carry height 5–22 cm, re-grasps in 4. QA cannot catch the **wrist flick** (joints 5 and 7 jump when joint 6 reaches ≥ 2.68 rad while lowering); flicked episodes are excluded by hand.

**Exception to the raw-batch rule (decision 2026-12-18):** these three batches were trimmed before upload: bad episodes deleted locally at each collector's request (details in the analysis README, section 1). The coordinator accepted them as uploaded; the pre-trim copies are kept on the recording machine. Later teleop batches upload whole and list exclusions instead.

**In v3 (decision 2026-12-18), not in T1 (decision 2026-12-19):** v3 includes all usable teleop episodes (collectors 01–04 and 06: 49 episodes, 53,846 frames). T1 trains on v3's scripted episodes only, and a teleop-only baseline trains on the teleop episodes; both use episode lists from the same v3 revision, posted on Issue #3. T2 is not run.

### Feedback round 1 batches (decision on Issue #26)

Collected 2026-12-18 to target the seed-7101 failures (PR #25): the fork is almost never placed, and Diffusion picks up the knife only near the middle of its x range. Each batch was QA'd with its own config (`configs/collection/batches/`), uploaded privately, and checked by a fresh download (actions identical). "Flagged" episodes are kept: the placed knife moved more than 2 cm later, usually levered by the fork lift (decision 2026-12-18, `team/PROJECT.md`). They're listed so a cleaner build can drop them.

## Planned and in progress

Not ready for training until they have a row in the catalog above. The data owner posts on Issue #3 (policy) whenever a dataset gets a catalog row, so the policy owner only needs to follow #3 and this file.

| Destination (`pai26NTUteam1/…`) | What | Owner | Seed | Status |
|---|---|---|---|---|
| `pilot_sequence_variation_20261217` | sequence-variant pilot clips for review | lannight93816 | 6001, 6002 | assigned |

Teleop rules: `<date>` is the recording day (yyyymmdd); one batch per member, `--resume` on the same batch for later sessions. **Seeds (decision 2026-12-18):** session k of a batch (k = 0 for the first) uses the batch seed + 100 × k, because `teleop.py` reseeds at every launch and a resumed batch with the same seed replays the same start scenes; record each session's seed in the batch's row. For collectors 04–06 (round 1): knife first in about half the episodes, and about a third with a deliberate miss then re-grasp (#26).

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
