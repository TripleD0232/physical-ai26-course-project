# Keyboard teleop batches, collectors 01–03 (2026-12-18)

Analysis of the first three keyboard teleop batches, all recorded on one shared desktop: what each batch contains, how much diversity it adds over the scripted training data, and what it would take to train with it. Nothing has been uploaded. The batches exist only on the recording machine; their numbers below refer to the local copies as of 2026-12-18 20:40 (Taipei).

Files here: `teleop_analysis.py` (the analysis; general shell), `teleop_analysis.json` (its per-episode output).

## Answers in short

- **Usable data.** The three batches hold **30 usable episodes**, meaning they pass QA and have no wrist flick (section 3). 30 is the batch sizes minus collector_01's rejected and flicked episodes: collector_01 has 9 usable of 19, collector_02 10 of 10, collector_03 11 of 11.
- **What collector_01 missed, and whether collectors 02 and 03 cover it.**
  - **What it missed:**
    - It falls 1 short of 10 usable episodes.
    - Its 9 usable episodes contain only **3 distinct start scenes**, because resuming the batch repeats the seed (section 4.1).
    - It covers only 2 of 9 fork start cells and 3 of 9 knife cells, with no far-knife starts.
  - **What 02 and 03 add:**
    - 17 further distinct scenes, none shared with collector_01.
    - Every knife cell, including the far-knife row, and 8 of 9 fork cells.
    - So yes, together they cover what collector_01 lacks.
  - **What 01's own batch still needs:** collector_01's 10th usable episode, with fresh starts.
- **Can we train on it now?** Not yet. The format is identical to the scripted training data (same features, 60 fps, LeRobot v3.0, AV1 video), so no conversion is needed. Three steps remain before training (section 6):
  1. Upload each batch privately, with its owner's OK, and pin a revision.
  2. Add a build config that includes the batches and their exclude lists.
  3. Include them in v3, as the coordinator's round-1 decision (#26) already provides, and measure them with a no-teleop ablation from the same build (`TRAINING_AND_EVALUATION_PLAN.md`).
- **Does it add diversity?** Yes, mostly in *behaviour*, not in the start distribution. Compared with the scripted batches, the teleop episodes differ in:
  - **Order:** fork first in every episode (30/30).
  - **Length:** 13.9–30.6 s instead of a constant 24.1 s.
  - **Carry height:** 5–22 cm instead of about 26 cm.
  - **Re-grasps:** 4 episodes contain them; the scripted demos have none.
  - **Start distribution:** this is no wider than the scripted batches, because both sample from the evaluation distribution.
- **Expected effect on the model.** Small on its own, about 9% of a v3-sized training set. It targets the observed failure modes, though: the fork is rarely placed, the policy never re-grasps, and it misses outer knife columns. Treat it as a hypothesis and measure it with a paired ablation on seed 7101 (section 7), not as an expected gain.

## 1. Batches

| Batch (local) | Seed | Episodes now | Usable (QA pass, no flick) | Exclude when building |
|---|---|---|---|---|
| `cutlery_teleop_collector01_20261216` | 61001 | 19 | 9 | 0, 3, 4, 5, 6, 8, 11, 12, 13, 16 |
| `cutlery_teleop_collector02_20261218` | 62001 | 10 | 10 | none |
| `cutlery_teleop_collector03_20261218` | 63001 | 11 | 11 | none |

- **QA command:** `scripts/team/validate_dataset.py` at `d52570c` with `configs/collection/baseline_standard.yaml`. Teleop has no attempt log, so the squares are measured from the plate's fixed start.
- **collector_01 exclusions:**
  - Episodes 0, 3, 5, 6, 8, 11, 12 and 13 fail `final_in_squares`.
  - Episodes 4, 12 and 16 contain a wrist flick (section 3); 12 also fails QA.

**Departure from the raw-batch rule (team/DATASETS.md: raw batches are immutable).** Before upload, and at each collector's request, bad episodes were deleted from the local recordings with LeRobot's `delete_episodes`. Every pre-deletion copy is kept on the recording machine.

| Batch | Deleted | Why |
|---|---|---|
| collector_01 | 3 episodes | 2 accidental saves; 1 with the knife never moved |
| collector_02 | 2 rejected pilots (whole batch restarted); 3 QA rejects; 5 others | The 5 others: 2 flicks, 1 near-flick, 2 least accurate of 15 passes |
| collector_03 | 4 QA rejects | 1 over 40 s, 1 plate bumped, 2 outside the squares |

collector_01 was not trimmed further, so its remaining rejects stay in the batch and are listed as exclusions instead. Whether the trimmed batches count as "raw" when uploaded is the data owner's call. The pre-deletion copies can be uploaded instead if needed.

## 2. Placement accuracy (usable episodes)

| Collector | Length (s) | Fork error, mean / max (cm) | Knife error, mean / max (cm) |
|---|---|---|---|
| 01 | 19.2–30.6 (mean 26.1) | 3.3 / 5.2 | 3.0 / 5.3 |
| 02 | 13.9–18.1 (mean 15.6) | 2.3 / 3.8 | 4.1 / 4.8 |
| 03 | 14.3–25.7 (mean 18.4) | 2.4 / 3.9 | 2.4 / 4.8 |

Error is the distance from each utensil's final position to its square centre (plate start ± 0.12 m in x). Every usable episode is inside the 10 × 10 cm squares; the maxima above 5 cm are diagonal distances.

The most common rejection while recording was **stopping short**: releasing a utensil before it reached the plate's centre line, on the side away from the robot. In collector_01's session, every episode under 22 s failed (0/7) and every one of 25–31 s passed. Collectors 02 and 03 passed at 14–26 s, so speed alone does not predict failure.

## 3. Wrist flick (a teleop-controller artifact)

- **What it looks like:** in 5 of 49 recorded episodes, joints 5 and 7 jump to 2.3–4.6 rad/s for a few frames while a utensil is lowered with the gripper closed. Clean motion never exceeds 0.75 rad/s.
- **When it happens:** every flick occurs with joint 6 at 2.68 rad or more, when the hand is low and close to the robot. It never happened with joint 6 below that.
- **Cause (inferred, not verified in the controller):** the keyboard device's DLS differential IK (`packages/simulator/src/simulator/devices/franka_keyboard.py`) becomes unstable there.
- **Not caught by QA:** `validate_dataset.py` doesn't check for it. The analysis flags episodes with a wrist speed above 1.0 rad/s (`FLICK` in `teleop_analysis.py`) and excludes them, so a policy doesn't learn the twitch.
- **Operator advice that removed it** (collectors 02 and 03 had no flicks afterwards): bring the utensil toward the robot while raised, lower it straight down, release about 1 cm above the table, and leave the tilt keys alone near the table.

## 4. Diversity

### 4.1 Start scenes: resuming a batch repeats them

`scripts/teleop.py` seeds the environment with `--seed` at every launch, and team rule is to `--resume` a batch with the batch's starting seed. Every session therefore replays the same start sequence. Repeated starts share their lighting too (identical scene).

| Collector | Usable episodes | Distinct start scenes | Repeated groups |
|---|---|---|---|
| 01 (5 sessions) | 9 | **3** | [1, 9, 15, 17], [2, 10, 14, 18], [7] |
| 02 | 10 | 7 | [1, 5], [3, 7], [4, 9] |
| 03 | 11 | 10 | [0, 4] |
| All | 30 | **20** | none shared between collectors |

The repeats are still distinct demonstrations of the same scene: different human paths, timing and placement. So they add trajectory variety but no start, lighting or wording variety.

**Recommendation for collectors 04–06 (team decision needed):** give each resumed session its own seed, e.g. batch seed + 100 × session number, and record the per-session seeds in the batch's catalog entry. The alternative is to record everything in one session.

### 4.2 Start-position coverage (distinct scenes; evaluation grid of `my_specs/object_pose.ttl`)

Grid: 3 × 3 cells of 3.3 cm. Fork box x 7.00–7.10, y 3.00–3.10; knife box x 6.90–7.00, y 3.10–3.20. Each table lists rows from far (top) to near the robot (bottom), and columns by increasing x.

Fork:

| | 01 | 02 | 03 | All |
|---|---|---|---|---|
| far | 0 0 0 | 0 2 2 | 1 2 2 | 1 4 4 |
| middle | 1 0 2 | 0 0 0 | 0 2 2 | 1 2 4 |
| near | 0 0 0 | 1 0 2 | 0 0 1 | 1 0 3 |
| cells covered | 2 / 9 | 4 / 9 | 6 / 9 | **8 / 9** (near-middle empty) |

Knife:

| | 01 | 02 | 03 | All |
|---|---|---|---|---|
| far (y > 3.167, the hard row) | 0 0 0 | 1 0 0 | 0 3 2 | 1 3 2 |
| middle | 1 0 1 | 0 0 2 | 0 3 0 | 1 3 3 |
| near | 0 1 0 | 2 1 1 | 0 0 2 | 2 2 3 |
| cells covered | 3 / 9 | 4 / 9 | 4 / 9 | **9 / 9** |

- **Spec status:** together the teleop data covers every knife cell and 8 of 9 fork cells. Only 4 cells per object reach the spec's 3 episodes.
- **Not a coverage set on its own:** it doesn't meet the spec by itself. The scripted v2 already meets it with 7–20 per cell. Teleop adds behaviour in those cells, not coverage.
- **Outer knife columns:** 12 of the 20 distinct knife starts are in the outer columns, where the Diffusion checkpoints missed the knife (team/progress/evaluation.md).

### 4.3 Lighting, colours and wording

| | 01 | 02 | 03 |
|---|---|---|---|
| Distinct lighting values | 3 | 7 | 10 |
| Task wording, name / colour form | 5 / 4 | 5 / 5 | 7 / 4 |
| Fork colour | constant | constant | constant |

Lighting follows the distinct scenes (section 4.1). Both wording forms are present in every batch. Object colour was the same in every teleop episode.

### 4.4 Behaviour: the main new diversity

| | Scripted reference (8 episodes, state machine) | Teleop, usable episodes (30) |
|---|---|---|
| Order | knife first, always | **fork first, always (30/30)** |
| Length | 24.1 s, constant (team/DATASETS.md: all 101 v2 episodes identical timing) | 13.9–30.6 s |
| Carry height above start, fork / knife | 24.9–27.5 / 26.2–26.9 cm | 5–22 / 5–20 cm |
| Grasps per episode | 2, always | 2 in 26 episodes, 3–5 in 4 (**re-grasps**) |
| Motion | constant-speed segments | human pacing: pauses, corrections, approach angle varies |

The scripted reference is `pai_pilot/grasp_knife_025_s7003`: 8 episodes of the grasp-variation pilot, recorded locally and never uploaded. Its timing and order match the catalog's description of v2.

## 5. Relevance to the seed-7101 failures (team/progress/evaluation.md, 2026-12-18)

| Observed failure | What the teleop data offers | Caveat |
|---|---|---|
| Fork (second subtask) placed in only 10 of 150 episodes | 30 demos that place the fork, every one *first* | Overlaps with `cutlery_sequence_variation_20261218` (55 scripted fork-first). Teleop never shows fork *second* after the knife, which is the case the policy fails |
| No re-grasp ever | 4 demos with re-grasps (3–5 grasps) | Too few to teach recovery reliably |
| Diffusion misses knives in the outer x columns | 12 distinct outer-column knife starts | Small next to the scripted xedge batches (61 episodes) |
| All training episodes share one timing | 13.9–30.6 s, varied carry heights | Mixed style may also hurt (section 7) |

## 6. What it takes to train with it

1. **Upload each batch privately** to `pai26NTUteam1`, only with its owner's OK.
   - The uploader logs in with their own account; the recording machine's Linux account is shared.
   - `LeRobotDataset(...).push_to_hub(private=True)` creates the `v3.0` tag.
   - Verify with a fresh download, then record the revision and the exclude lists on Issue #2 and in team/DATASETS.md.
2. **Add the sources to a build config.** `scripts/team/build_dataset.py` reads only pinned Hub revisions, never local folders. For example:

   ```yaml
   # configs/datasets/builds/<name>.yaml (draft; revisions exist only after upload)
     - repo_id: pai26NTUteam1/cutlery_teleop_collector01_20261216
       revision: <after upload>
       episodes: 19
       exclude: [0, 3, 4, 5, 6, 8, 11, 12, 13, 16]
     - repo_id: pai26NTUteam1/cutlery_teleop_collector02_20261218
       revision: <after upload>
       episodes: 10
     - repo_id: pai26NTUteam1/cutlery_teleop_collector03_20261218
       revision: <after upload>
       episodes: 11
   ```
3. **Put them in v3.** The round-1 decision on #26 lists the teleop demos as part of v3 (due 12/19 18:00). *Correction, 2026-12-18 evening: an earlier version of this file recommended a separate build; that conflicted with the #26 decision.* The teleop effect is measured instead by training v3 with and without its teleop episodes, using an episode list on the same build (`TRAINING_AND_EVALUATION_PLAN.md`, section 3.3).
4. **Train elsewhere.** The recording machine can't train on its GPU as installed. `make install-gen` installs torch 2.7.0+cu126, which has no sm_120 kernels for the RTX 50-series. Train where the team already does (GlowsAI), or install a cu128 torch in `.venv` first.

## 7. Expected effect and how to measure it

- **Size:** if v3 takes every round-1 batch as catalogued, it has about 321 episodes. The 30 usable teleop episodes would be **about 9%** of v3 + teleop.
- **Possible gains,** in order of plausibility:
  1. More fork-placement attempts, because every teleop demo places the fork.
  2. Some robustness to timing and carry-height variation in closed loop.
  3. A small amount of recovery behaviour.
- **Possible harms:**
  - ~~Human pauses can teach hesitation.~~ *Measured after this was written:* teleop episodes have fewer idle frames than the scripted ones (median 0–7% per batch against 14%), and the first move comes within 0.8 s. Pauses are not a real risk.
  - Mixing two action styles can blur ACT's single-mode prediction. Diffusion handles multiple modes better.
  - Fork-first teleop alongside knife-first scripted data doubles the task's modes.
- **How to measure:** train v3 and v3 + teleop with identical settings, then evaluate both on development seed 7101 (50 episodes) with `evaluate.py --diagnose`. Compare them with `analyze.py`, which runs a paired McNemar test:
  - **Overall:** success rate.
  - **Fork stage:** how often the fork is placed.
  - **Recovery:** whether a re-grasp appears.
  - **Knife columns:** success in the outer knife columns.

  Use the final held-out seeds only for the chosen checkpoint.
- **If it helps:** targeted teleop for the actual failure modes would add more than further random teleop. That means knife first then fork, deliberate re-grasps after a miss, and outer-column knife starts.

## 8. Reproduce

The analysis runs on the recording machine (the batches are local) in the general shell:

```bash
.venv/bin/python -I results/teleop/collectors_01_03_20261218/teleop_analysis.py <checkout with datasets/ and outputs/qa/> \
    <scripted reference dataset dir> results/teleop/collectors_01_03_20261218/teleop_analysis.json
```

It needs the QA output of each batch, `outputs/qa/<batch>/qa_episodes.jsonl`, written by `validate_dataset.py` as in section 1. Flick threshold: 1.0 rad/s on joints 5 and 7. Duplicate starts: fork and knife within 1 mm.
