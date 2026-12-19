# v3 training and evaluation plan, with the teleop ablation (proposal, 2026-12-18)

> **Superseded (19 Dec):** this 18 Dec proposal is replaced by the team's 19 Dec plans. ACT is the headline model: ACT v2 → ACT v3 (scripted v3 data) on held-out seeds 9101 and 9102, with Diffusion T1 secondary and T2 not run. See [#3](https://github.com/TripleD0232/physical-ai26-course-project/issues/3#issuecomment-7865230928), [#4](https://github.com/TripleD0232/physical-ai26-course-project/issues/4#issuecomment-7865234068) and the decisions in [`team/PROJECT.md`](../../../team/PROJECT.md). Kept as the 18 Dec record.

**Status: proposal.** Written by collector_03 (evaluation owner, #4) with an AI assistant, for review by the policy owner (#3) and the coordinator (#26). The policy owner chooses the recipe (team/handoffs/policy_learning.md); nothing here is approved until it is confirmed on #3. The evidence is from `results/evaluation/development_seed7101_20261218/`, Issues #3, #4 and #26, and the teleop analysis in this folder (`README.md`).

## 0. One-screen summary

| Who | Now (18 Dec night) | 19 Dec | 20 Dec | 21 Dec (freeze) |
|---|---|---|---|---|
| **Policy** (collector_02) | Benchmark batch sizes on one L40S (≤ 30 min). Launch **T3**: v2 with the new recipe. Neither needs v3 | 18:00: launch **T1** (v3) and **T2** (v3 without teleop) in parallel, same recipe, same seed. Push T3 when done | Push the T1 and T2 halfway checkpoints, then the finals | Hand off the chosen checkpoint's final files |
| **Evaluation** (collector_03) | Finish the 200k v2 run on seed 7101 (**E0**, already owed to #3). Add a gripper-close counter to the diagnostics | Evaluate **T3** as soon as it lands (**E1**) | Evaluate the T1 halfway checkpoint, then T1 and T2 finals (**E2, E3**), paired | Held-out seeds 9101 and 9102 (**E4**); qualitative review; report |
| **Coordinator / data** (collector_01) | Review PR #35. Decide per-session teleop seeds | Catalog the teleop batches. Build **v3** at 18:00 *including* the three teleop batches with their exclude lists. Post the **teleop episode indices in v3** on #3 | Review results | Freeze |
| **Collectors 04–06** | Record teleop by 19 Dec 12:00, aimed at the gaps in section 2 | | | |

**Model to train: Diffusion Policy**, with the current settings unchanged *except the batch size* (section 3).

**The single most important change is the batch size.** Every Diffusion run so far used batch 2, so v3 at 200k updates would see each frame **0.85 times**.

## 1. What the evidence says

| Fact | Source |
|---|---|
| Diffusion p1 (53 episodes) 8/50 beat Diffusion v2 (101 episodes) 0/50 on the same episodes (McNemar p = 0.008). Configs identical | #4, 2026-12-17 |
| Both used batch 2 × 100k updates: p1 saw each frame ≈ 2.6 times, v2 ≈ 1.4 times. The extra data "hurt" exactly as much as it diluted training | #3 run records; frames from DATASETS.md |
| Offline, the policies reproduce recorded actions well (2.2% error). The failures are closed-loop | #26 |
| Fork placed in only 10 of 150 rollouts; never a re-grasp; Diffusion grasps the knife only near the middle x column | `failure_modes.md` |
| All 101 v2 demos are one timed script | #26 |
| A 200k v2 run (`e181899`, still batch 2) exists, not yet evaluated | #3, 2026-12-18 |

**Sample budget.** Epochs = updates × batch ÷ frames.

| Dataset | Frames | Epochs at 200k × batch 2 | At 100k × batch 32 |
|---|---|---|---|
| v2 | 145,945 | 2.7 | 22 |
| v3 without teleop (≈) | ≈ 438,000 | 0.91 | 7.3 |
| v3 with teleop (≈) | ≈ 473,000 | **0.85** | 6.8 |

The v3 figures are estimates from the catalog: per-episode length × count, since v3 isn't built yet. Diffusion Policy is normally trained for many epochs at batch 64. Training v3 with the current recipe would very likely fail for the same reason v2 did, and would make the new data look useless.

## 2. Data: what v3 holds, what the teleop data adds, what is still missing

v3 = v2 (101) + knife placed (52) + knife x-edge (30 + 31) + fork first (55) + carry height (52) + **teleop (9 + 10 + 11 = 30 usable)**. That is ≈ 351 episodes, assuming the 19 Dec deliveries add none. The coordinator's #26 decision puts the teleop batches in round 1, so they go into v3 rather than a separate build.

**What only the teleop data provides** (measured, `README.md` section 4):

- Human approach paths and corrections, 13.9–30.6 s per episode, never on the 24.1 s script timing.
- Re-grasps in 4 episodes. Nothing else in v3 has any.
- Carry heights 5–22 cm, below and overlapping the trajectory variant's range.
- 12 of 20 distinct knife starts in the outer x columns.

**What it does not add:**

- Start-distribution coverage beyond what the scripted data already has.
- Knife-first human demos. All 30 are fork first, so the "fork second, after the knife" phase that fails in every rollout has no human example.
- Enough recovery to learn from: 4 episodes.

**Data checks done for this plan** (local copies, usable episodes):

- **Gripper encoding:** identical to the scripted data (±1).
- **Idle frames** (no joint-target change): teleop median 0–7% per batch, scripted 14%. Human pauses are therefore *not* a hesitation risk, which corrects the concern in `README.md` section 7.
- **Teleop share of v3 frames:** 7.5% (35,566 frames).

**Still missing in v3 after round 1, ranked:**

1. Real recovery data: miss → re-open → re-align → grasp. The scripted re-grasp batch (#7) is due 19 Dec 12:00 and may not arrive.
2. Human demos of the fork *after* the knife.
3. Speed and pause variation (deferred in #26).
4. The near-middle fork cell, empty in teleop but covered by the scripted data.

**Cheapest way to raise the teleop data's value: ask collectors 04–06** (whose 30 demos are due 19 Dec 12:00 and still unrecorded) to:

- record **knife first** at least half the time;
- in about a third of episodes, **miss the first grasp on purpose** (close 2–3 cm off), then re-open, re-align and grasp. This is the only source of recovery data if #7 slips;
- use a **fresh seed per session** (`README.md` section 4.1).

QA still applies, so a recovery episode must end inside the squares within 40 s.

## 3. Training plan (policy owner, #3)

### 3.1 Model choice

**Diffusion Policy only, for the matched runs:**

- It is the best checkpoint so far (8/50).
- v3 mixes two utensil orders (scripted knife first, sequence variant and teleop fork first) and fork-only starts. Diffusion models multimodal actions natively, whereas ACT's p1 run stalled at the order transition (#26).
- **ACT:** stretch only.
- **π0.5:** out, because evaluation is blocked by the gated tokenizer (#4).

### 3.2 Recipe R2: change one thing

Keep everything from the published v2 checkpoints:

- resnet18 from scratch, no crop;
- `n_obs_steps` 2, `horizon` 16, `n_action_steps` 8;
- DDPM with 100 train timesteps;
- lr 1e-4, cosine schedule with 500 warmup steps, weight decay 1e-6;
- `drop_n_last_frames` 7;
- both cameras and joint state, seed 42.

**Change only:**

| Setting | R1 (all runs so far) | R2 |
|---|---|---|
| `batch_size` | 2 | **B from the benchmark: largest of 64 / 32 / 16 that fits and runs ≥ 4 updates/s** |
| `steps` | 100k or 200k | **S, the same for every R2 run, chosen so v3 + teleop gets ≥ 6 epochs**: S ≥ 6 × 473,000 ÷ B. For example 90k at B = 32 or 45k at B = 64 |
| `save_freq` | 10k or 50k | S ÷ 4, and **push the S ÷ 2 checkpoint** for early evaluation |
| `num_workers` | default | raise until GPU-bound: AV1 decoding of 2 cameras × 2 frames is the likely bottleneck at a large batch |

- **Why only the batch size:** the evidence points at under-training (section 1). Adding an augmentation, a pretrained backbone or a resize at the same time would leave nothing attributable, and there is no time to ablate them before the freeze.
- **Fallback if B ≥ 16 doesn't fit at 480 × 640:**
  - Set `policy.resize_shape` to [240, 320]. It is applied inside the policy, so the rollout adapter is unaffected.
  - Record it as a deviation, and apply it to *all* R2 runs.
- **Learning rate:** unchanged at 1e-4, the Diffusion Policy reference value for batch 64.

**Benchmark first** (≤ 30 min on one L40S, on v2, which is available now). Run 300 updates at each B and record:

- updates/s;
- peak memory;
- data-loader wait;

and post them on #3. The total cost is S ÷ (updates/s), on top of the 0.83 credits/h L40S rate measured on #4 (3.9 credits for 4.7 h).

**Budget guard:**

- If one run would exceed about 6 h (≈ 5 credits), lower S. Keep it at ≥ 4 epochs and the same for all runs.
- Post the remaining credit balance before launching. The team has 50 credits in total, and evaluation needs ≈ 8 (section 4.5).

### 3.3 Runs, in priority order

| Run | Data (`--dataset.*`) | Purpose | Can start | Priority |
|---|---|---|---|---|
| **T1** | v3, all episodes | The team's main v3 model | 19 Dec 18:00 (v3) | 1 |
| **T2** | v3, `--dataset.episodes` = every index *except* the teleop episodes | Teleop ablation: T1 − T2 is the effect of the 30 teleop demos | 19 Dec 18:00 | 2 |
| **T3** | v2 `dd98947`, all 101 | Baseline under R2, so v3 − v2 isn't confounded with the recipe change. Doubles as the recipe check | **now** | 2 (start first, because it isn't blocked) |
| T4 (stretch) | v3 with teleop episodes sampled 3× (weighted sampler in `train.py`) | Tests whether teleop is under-weighted at 7.5% | after T1 and T2 | 4 |
| T5 (stretch) | T1 and T2 with seed 43 | Training-seed variation | spare credits only | 5 |

- **T2 uses the same v3 revision as T1, with an episode list**, so no second build is needed. The teleop indices come from v3's build manifest, which the coordinator posts on #3.
- **Matching:** T1, T2 and T3 share recipe, B, S, seed and checkpoint rule. Report the epochs each run actually saw.
- **Checkpoint rule (fixed in advance):** evaluate the final checkpoint. The halfway checkpoint is for early signal only, unless the coordinator approves choosing by development success *before* any held-out run.

### 3.4 Handoff format (policy → evaluation)

**One private model repo per run, on `pai26NTUteam1`:**

| Run | Repo |
|---|---|
| T1 | `cutlery-diffusion-v3-r2` |
| T2 | `cutlery-diffusion-v3noteleop-r2` |
| T3 | `cutlery-diffusion-v2-r2` |

Each checkpoint is a commit, and the halfway one also carries the tag `step-<NNNNNN>`.

**Repo root:**

```
config.json
model.safetensors
policy_preprocessor.json
policy_preprocessor_step_3_normalizer_processor.safetensors
policy_postprocessor.json
policy_postprocessor_step_0_unnormalizer_processor.safetensors
train_config.json            # new: the resolved lerobot-train config (batch, steps, dataset revision, episodes)
README.md                    # model card with the fields below
```

The earlier checkpoints had no `train_config.json`, so their batch size had to be reconstructed from Issue comments.

**Handoff comment on #4**, one row per checkpoint:

| Field | Example |
|---|---|
| Run | T1 |
| Model repo @ revision | `pai26NTUteam1/cutlery-diffusion-v3-r2@<40-char sha>` |
| `policy_type` / rollout type | `diffusion` / `lerobot-diffusion` |
| Step / of S | 45000 / 90000 |
| Batch B, epochs seen | 32, 3.1 |
| Inference | `n_obs_steps` 2, `horizon` 16, `n_action_steps` 8 |
| Dataset @ revision, episodes | `cutlery_train_v3@<sha>`, all 351 (T2: list in `train_config.json`) |
| W&B run | link |
| Hardware, wall time, credits | L40S, 3.2 h, 2.7 |
| Reload check | fresh-process reload + finite 8-value action: passed |

**Training manifest** (team/INTERFACES.md): `manifests/training/<run>.json`, with name, code SHA, LeRobot version, resolved config, dataset repo + revision + episode list, B, S, seed, checkpoint SHAs per step, W&B run ID, hardware, times, credits, errors. Commit it on the policy branch.

## 4. Evaluation plan (evaluation owner, #4)

### 4.1 Runs

All use the official `eval/cutlery_arrangement_eval.py`, 40 s, `num_envs` 4 and the checkpoint's default action horizon, via `evaluate.py --diagnose`.

| Eval | Checkpoint | Seeds × rounds | Compared with (paired) | Answers |
|---|---|---|---|---|
| E0 (owed now) | v2 200k R1 `e181899` | 7101 × 50 | v2 100k (0/50), p1 (8/50) | Does more training alone help? |
| E1 | T3 | 7101 × 50 | E0, v2 100k | Does R2 fix v2's under-training? |
| E2 | T1 halfway | 7101 × 50 | T3 | Early v3 signal before the freeze |
| E3 | T1 and T2 finals | 7101 × 50 each | T1 vs T2; T1 vs T3 | Teleop effect; v3 effect |
| E4 (final) | T1, T2, T3 finals | 9101 + 9102, 50 each = 100 per policy | as E3 | Held-out claims for the report |

Development seed 7101 may guide checkpoint choice and diagnosis. Seeds 9101 and 9102 are used once, after everything is frozen (EXPERIMENT_PROTOCOL.md).

### 4.2 Metrics, defined before seeing results

**Primary:** success / trials with a 95% Wilson interval. For paired contrasts, the exact McNemar test via `analyze.py`.

**Mechanism metrics** (from `diagnostics_seed7101.jsonl`; these are more sensitive than success and are where the teleop effect should show):

| Metric | Definition | Teleop hypothesis |
|---|---|---|
| Fork reached / lifted / placed | per-object `stage` | knife-placed data drives this more than teleop |
| Knife success by x column | `start_rel_plate` binned into the 3 grid columns | x-edge data drives this |
| **Re-grasp attempts** | gripper close commands per object > 1. **Needs a small addition to `diagnose_rollout.py`:** count sign changes of action[7]. 0 of 150 so far | **T1 > T2 is the clearest teleop signature** |
| Order chosen | compare `first_move_s` fork vs knife | T1 and T2 both mixed (the sequence variant is fork first too), so not teleop-specific |
| Time to first object move; episode end time | `first_move_s`; `end_s` | teleop's faster demos could shorten T1's episodes |
| Plate pushed > 2 cm, objects disturbed after placing | `plate_drift_m`, `moved_m` | regression check |

**Power, stated in advance:** with 50 paired trials, McNemar reliably detects only differences of roughly ≥ 20 points. Teleop is 7.5% of v3's frames, so **an inconclusive T1 − T2 success difference is the expected outcome**. Report it as inconclusive, not as "no effect". The re-grasp count and the qualitative review carry the teleop question.

### 4.3 Qualitative review protocol

For each of T1, T2 and T3 on seed 7101:

- Review every success and the first 10 failures by episode index (a fixed selection rule, not cherry-picked), using the saved frames and TCP paths.
- Label each episode in `qualitative_review.csv`:

| Column | Values |
|---|---|
| episode, run | |
| first_target | fork / knife / none |
| knife_outcome, fork_outcome | not_reached / missed / dropped / misplaced / placed |
| regrasp_attempt | yes / no; if yes, succeeded yes / no |
| mode_switch | heads to one utensil, then switches to the other (a multimodality symptom) |
| hesitation | arm still > 3 s mid-task |
| collision | plate pushed / utensil knocked |
| notes | free text |

Then write `qualitative_review.md`:

- the 3–5 most frequent behaviours per run, each with an example frame;
- what differs between T1 and T2 in recovery, path shape and order;
- observations kept separate from hypotheses.

For any T1 re-grasp, check whether a similar start exists in the teleop data. That tells imitation apart from chance.

### 4.4 Output structure (same layout as `development_seed7101_20261218/`)

```
results/evaluation/development_seed7101_<date>_v3/
  README.md                    # tables of 4.1/4.2, observations vs hypotheses, links to checkpoints and manifests
  runs/<run>/{manifest.json, rollout_seed7101.jsonl, diagnostics_seed7101.jsonl, console_tail.log}
  analyze/<contrast>/          # analyze.py output: t1_vs_t2_teleop, t1_vs_t3_v3, t3_vs_e0_recipe
  failure_modes.{md,json}
  qualitative_review.{csv,md}
  frames/, figures/
results/evaluation/final_seeds9101_9102_<date>/  # E4 only, same layout
```

### 4.5 Evaluation cost

- **Per run:** 50 episodes at ≈ 46 s per episode with 4 envs on an L40S (dry run, 2026-12-17) ≈ 40 min ≈ 0.55 credits.
- **E0–E3:** 5 runs, ≈ 2.8 credits.
- **E4:** 3 × 100 episodes ≈ 3.2 credits.
- **Reserve:** ≈ 8 credits for evaluation in total.

## 5. Expected outcomes and what would change the plan

| Contrast | Prediction | If it doesn't hold |
|---|---|---|
| E0: v2 200k vs 100k (R1) | Some gain, still below p1 | If 200k ≥ p1, under-training is confirmed even at batch 2; R2 is still right |
| E1: T3 vs v2 R1 | **Clear gain**: v2 at ≥ 20 epochs should at least match p1's 8/50 | If T3 ≤ 8/50, more epochs aren't the fix. Look at closed-loop issues (action horizon, the render ghosting at reset) before reading anything into v3 |
| T1 vs T3 (v3 vs v2) | Fork placement up (knife-placed starts), outer-column knife grasps up (x-edge) | If the fork stage doesn't improve, the knife-placed starts don't transfer to the knife → fork transition. Report it |
| **T1 vs T2 (teleop)** | **Success within noise; re-grasp attempts in T1 > 0 and above T2; similar order mix** | If T1 is clearly worse, mixed human and scripted styles hurt. Keep T2 as the main model and report teleop as negative evidence. If T1 is clearly better on success, report it as development evidence and confirm on E4 |

None of these is a result yet. The report states which held.

## 6. Dependencies and what each person should watch for

| Dependency | Blocks | How the plan avoids the block | Watch for |
|---|---|---|---|
| v3 build (coordinator, 19 Dec 18:00) | T1, T2 | T3 and the benchmark run tonight on v2 | **The coordinator must post v3's teleop episode indices** with the revision; T2 can't start without them. Check that teleop sources are in the build config with collector_01's exclude list `[0, 3, 4, 5, 6, 8, 11, 12, 13, 16]` |
| Teleop catalog rows (coordinator) | v3 including teleop | Rows and revisions are ready (uploads checked 2026-12-18) | `README.md` section 1: local trims before upload |
| E0 result (evaluation) | nothing hard | R2 is justified by the epoch arithmetic alone | E0 is already overdue on #3. Post it tonight even if it's 0/50 |
| Policy checkpoints | E1–E4 | Halfway checkpoints give evaluation work before finals | Every handoff needs `train_config.json` and the #4 row. Without the dataset revision and episode list the run can't be paired |
| Gripper-close counter (evaluation) | re-grasp metric | Can be added while T3 trains | Rerun it on the old seed-7101 rollouts so the "0 re-grasps" baseline uses the same code |
| Credits (all) | everything paid | Section 3.2 guard, about 8 reserved for evaluation | Post GPU hours per run on #3 or #4. Stop instances at the end of every session |
| Collectors 04–06 | more teleop in v3 | Not required for T1 or T2 | Only batches uploaded *and* QA'd by 19 Dec 12:00 make v3. Use fresh seeds per session |

## 7. Ready-to-post messages

**#3, to the policy owner:**

> Proposal for the v3 runs (details: `results/teleop/collectors_01_03_20261218/TRAINING_AND_EVALUATION_PLAN.md`, PR #35).
>
> Every Diffusion run used batch 2, so v3 at 200k updates sees each frame 0.85 times (p1 ≈ 2.6, v2 ≈ 1.4; p1 beat v2). Can we keep the v2 Diffusion settings and change only the batch size?
> - **Tonight:** benchmark B = 64/32/16 for 300 updates each on one L40S, and post updates/s, memory and loader wait. Then launch **T3** = v2 with the new batch B and steps S (≥ 6 epochs of v3).
> - **19 Dec 18:00:** launch **T1** = v3 and **T2** = v3 minus its teleop episodes, with the same B, S and seed 42. Push the S/2 checkpoints.
> - **Handoff:** model repos `cutlery-diffusion-{v2,v3,v3noteleop}-r2`, plus `train_config.json` at the repo root and the usual #4 row.
>
> I recommend this over a 200k batch-2 v3 run. Could you confirm, or say what you'd change, by 22:00 tonight?

**#26 / #8, to the coordinator:**

> For v3: please include the three teleop batches (revisions in PR #35, collector_01 excludes `[0, 3, 4, 5, 6, 8, 11, 12, 13, 16]`), and post v3's teleop episode indices with the revision, so policy can train the no-teleop ablation from the same build.
>
> Also, for collectors 04–06 before tomorrow 12:00: can they record knife first half the time, and about a third with a deliberate miss → re-grasp, using a fresh seed per session? I recommend yes; it's the only recovery data if #7 slips.

**To collectors 04–06:** see section 2, "Cheapest way to raise the teleop data's value".
