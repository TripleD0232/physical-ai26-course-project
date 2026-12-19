# Evaluation and generalization · progress

- **2026-12-17 · evaluation (@Joycelyn-Chen) · specs and seed sets** (branch `feat/evaluation-specs`)
  - **Status:** specs, seed sets and the baseline coverage check are done. Rollouts are blocked (below).
  - **Completed:**
    - `my_specs/object_pose.ttl`: evaluation start boxes, 3 × 3 cells, at least 3 episodes per cell. Also `my_specs/image_augmentation.ttl` (3 × 3 bins, at least 3) and `my_specs/object_property.ttl` (at least 20 per wording).
    - Monte Carlo of the task's start sampler: 104 random episodes meet 3 × 3 / 3 for both objects 98% of the time, 4 × 4 / 3 only 21%, so 4 × 4 was dropped.
    - Seed sets: development 7101 (50 trials), held out 9101 and 9102 (50 each), unused anywhere in the fork. Evaluation copies `configs/experiments/baseline_standard_{development,final}.yaml`.
    - Finding: `compare` shows whether runs are covered, not where they fail. Failure clusters come from `queries/run_outcomes_by_cell.rq`.
    - **Baseline coverage** (`cutlery_baseline_train_v1` @ `7b6c877`): every spec met; 7–20 episodes per position cell, 39 in the far-knife row. Starts, lighting and wording are consistent with the evaluation distribution (χ² p 0.22/0.23, KS 0.30/0.42, wording p 0.14). Every episode is 1445 frames (24.1 s). [results/coverage/cutlery_baseline_train_v1](../../results/coverage/cutlery_baseline_train_v1/README.md).
  - **Evidence:** [evidence/evaluation_specs_2026-12-17.md](../evidence/evaluation_specs_2026-12-17.md).
  - **Tests:** `make test-team` 167 passed. Specs: no ERROR with `store.py verify` on a synthetic dataset and on the real baseline; `compare` and `run_outcomes_by_cell.rq` ran on a synthetic rollout log.
  - **Teleop:** 0 of 10 accepted. Seed 63001 and `cutlery_teleop_collector03_<date>` (PR #18). This machine's simulator crashes (driver 615.71); recording moves to a lab machine.
  - **Credits used:** 0.
  - **Blockers:**
    - A baseline checkpoint on the Hub (policy, #3).
    - A simulator machine with a 580.x driver for rollouts (me).
  - **Next:**
    - Development rollout of the first baseline checkpoint, seed 7101, 50 trials; `compare`, per-cell outcomes, failure stages.
    - Dec 18: targeted request (assignments/TEMPLATE.md) from real failures.

- **2026-12-17 · evaluation (@Joycelyn-Chen) · evaluate and analyze tools** (branch `feat/evaluation-tools`)
  - **Status:** tools and tests done; nothing evaluated yet (no checkpoint, no working simulator here).
  - **Completed:**
    - `scripts/team/evaluate.py <config> [--dry-run] [--smoke N]` (simulator shell): validates the evaluation copy (approved, pinned checkpoint, `lerobot-<type>`, official eval file, graded 40 s, development seeds disjoint from final ones), downloads a Hub checkpoint at its commit into git-ignored `checkpoints/`, runs `scripts/rollout.py` once per seed with explicit flags, forwards Ctrl+C as SIGINT and waits, and writes `outputs/evaluation/<name>/<run id>/manifest.json` with copied rollout logs. Config path is the first argument, like the implemented team scripts.
    - `scripts/team/analyze.py <config> --log|--manifest …` (general shell): Wilson intervals per seed, per fork/knife cell (grid read from the .ttl, knife far row separate), per light bin and per wording; aborted reported, not counted; paired check and exact McNemar between checkpoints; optional `store.py compare` + `run_outcomes_by_cell.rq`; recount of position cells without episodes 71, 81, 96. Refuses final seeds in a development summary and smoke manifests by default. [results/evaluation/README.md](../../results/evaluation/README.md).
    - Finding: the rollout log has only status and start factors, so failure stages cannot be derived from it; `analyze.py` writes a review CSV of failed episodes instead.
    - Finding: `store.py compare --json` fails with the lighting or wording spec (Decimal not JSON serializable); for the data owner.
  - **Tests:** `make test-team` 258 passed (50 new). Dry run of `evaluate.py` on an uncommitted approved copy with a fake checkpoint. `analyze.py` end to end on two synthetic 50-episode logs against a copy of `stores/cutlery_baseline_train_v1`: per-cell counts match `run_outcomes_by_cell.rq`, no cell falls below 3 after excluding 71, 81, 96.
  - **Credits used:** 0.
  - **Next:** phase 0 smoke (`--smoke 3`) and the development rollout as soon as a checkpoint and a 580.x simulator machine exist.

- **2026-12-17 · evaluation (@Joycelyn-Chen) · GlowsAI dry run** (branch `feat/evaluation-tools`)
  - **Status:** the pipeline works on the real simulator; waiting for a checkpoint.
  - **Setup:** GlowsAI `Isaac Sim 5.1.0 VNC` image (`img-87p9y3l2`, instance category `vm`), L40S PCIe 46 GB, driver 580.126.09, region TW-04. No RTX 4090 was available; a first RTX 6000 Ada request was cancelled while queued (no charge). `make install-sim` on the instance took about 17 min.
  - **Run:** a throwaway ACT policy (300 steps on v1, trained locally, never published) through `evaluate.py --smoke 3` (seed 7101, 1 env) and `--smoke 4` (4 envs), then `analyze.py --allow-smoke --store <v2 store>` here. Manifests complete with no errors, logs consistent with their headers and with rollout's printed totals, `store.py compare` covered 3/3 runs on all three axes, failure review CSV written. 0/3 and 0/4 succeeded, as expected for the dummy (not a result).
  - **Throughput:** about 104 s per failed (40 s) episode with 1 env, about 46 s with 4 envs; startup 45 s once shaders are cached (2.7 min the first time). Both evaluation configs now use `num_envs: 4`: a 50-episode seed takes about 40 min.
  - **Pairing:** episodes 0–2 had identical start factors with 1 and 4 envs (positions within 0.001 mm, same light and wording), so runs with different `num_envs` stay paired.
  - **Note:** a verification store cannot be renamed or copied under another folder name (`compare` then reports "Rollout must have exactly one training dataset"). Copy it under the same name.
  - **Credits used:** about 0.44 (L40S, 0.83 credits/h, 16:22–16:54 Taipei); instance cancelled.

- **2026-12-18 · evaluation (@Joycelyn-Chen) · first development results, seed 7101** (branch `eval/diffusion-v2-development`)
  - **Status:** three of four handed-over checkpoints evaluated (50 episodes each); π0.5 blocked; failure modes analysed; data request drafted for the coordinator.
  - **Results:** Diffusion v2 0/50 [0, 7]%, Diffusion p1 8/50 [8, 29]%, ACT p1 2/50 [1, 13]%. Paired p1 vs v2 Diffusion: 8 vs 0 discordant, McNemar p = 0.008. [results/evaluation/development_seed7101_20261218](../../results/evaluation/development_seed7101_20261218/README.md).
  - **Failure modes:** second subtask (fork) placed only in the 10 successes of 150 episodes; no re-grasp ever. Diffusion misses the knife away from the middle of its x range (p1: 14/21 middle column vs 2/29 outer) and then runs the rest of the motion empty-handed (36/42). ACT places the knife (22/50) and then stalls above the knife target.
  - **Data finding:** all 101 train_v2 episodes are the same script (knife first, lift 6.0 s, fork 18.0 s, 4 gripper toggles, 24.08 s); no recovery, order, timing variation. Offline replay error 2.2% (Diffusion v2) / 4.0% (ACT): failures are closed-loop.
  - **Checks:** 1-env control = 4-env outcomes on the same 7 episodes; camera world→pixel mapping identical in training and evaluation; start frames after reset show render ghosting (limitation).
  - **Tools added:** `scripts/team/diagnose_rollout.py` (rollout.py unchanged + per-episode stages, TCP path, joints, start/end frames), `evaluate.py --diagnose`, `scripts/team/failure_modes.py`, `scripts/team/failure_figures.py`; configs for the p1 checkpoints and the 1-env control. `make test-team` 276 passed.
  - **Blocked:** π0.5 needs the gated `google/paligemma-3b-pt-224` tokenizer (403); accept the licence on the evaluating account, install Transformers `dcddb97`, rerun `p1_pi05_development`.
  - **Credits used:** ≈3.9 (L40S 0.83/h, 2026-12-17 16:48–21:31 UTC); instance cancelled, SSH credentials removed.
  - **Next:** coordinator decides the targeted request (draft Issue); re-evaluate retrained checkpoints on seed 7101 with `--diagnose` (paired); π0.5 when unblocked; final held-out seeds only for the chosen final checkpoint.

- **2026-12-18 · evaluation (@Joycelyn-Chen) · ready for the 200k and v3 checkpoints** (branch `eval/v2-200k-prep`)
  - **Status:** waiting on `pai26NTUteam1/cutlery-diffusion-baseline-v2-200k` (ETA 17:00–17:20 Taipei, #3) and the v3 checkpoint (train 19–20 Dec, #26).
  - **Config:** `configs/experiments/v2_diffusion_200k_development.yaml` (template; fill `checkpoint.revision` from the handoff and set `status: approved`). Same seed and episodes as the 100k v2 (0/50) and p1 (8/50) runs, so the comparison is paired.
  - **Diagnostics:** the coordinator flagged 22 v2 episodes in which the fork lift levers the knife (#26). Each object now records when it was first set down in its target square (`placed_s`) and how far it moved in the plane afterwards (`moved_after_placed_m`, QA's 2 cm threshold). `failure_modes.py` reports how often that happened and how many of those episodes failed. Older logs are unaffected. `make test-team` 297 passed.
  - **Next:** evaluate 200k on seed 7101 with `--diagnose` once posted; v3 on 20–21 Dec, also checking knife disturbance; π0.5 still blocked on the PaliGemma licence.

- **2026-12-18 · evaluation (@Joycelyn-Chen) · E0: Diffusion v2 200k, seed 7101** (branch `eval/v2-200k-prep`)
  - **Result:** `cutlery-diffusion-baseline-v2-200k@e181899` 4/50 = 8% [3, 19]. Paired vs v2 100k (0/50): 4 vs 0 discordant, McNemar p = 0.125. Vs p1 (8/50): 3 vs 7, p = 0.34. [results/evaluation/v2_200k_seed7101_20261218](../../results/evaluation/v2_200k_seed7101_20261218/README.md).
  - **Findings:** knife lifted 16/50 (100k: 7/50; p1: 16/50 at the same exposure, 2.6–2.7 passes). Fork never reached in 44/46 failures. New failure: knife carried to the fork's side in 5/50. The knife was knocked > 2 cm after placing in 3 of 9 placements, failing ep. 44 by 3 mm.
  - **Reading:** exposure matters (supports R2's larger batch for v3), but v2 still trails p1 at matched exposure; the fork and recovery gaps remain.
  - **Credits used:** ≈ 1.6 (L40S 0.83/h, 12:23–14:19 UTC); instance cancelled, SSH credentials removed.
  - **Next:** E1 = T3 (v2 under R2) when it lands; then the 19 Dec order on #4 (T1 to 360k, T1-s2; T2 not run); held-out seeds last.

- **2026-12-18 · evaluation (@Joycelyn-Chen) · round-1 data vs the failures** (branch `eval/v2-200k-prep`)
  - **Tool:** `scripts/team/data_coverage.py` measures, from per-frame object positions and gripper actions (no video):
    - order and second subtask;
    - re-grasps after a miss;
    - knife start column;
    - timing;
    - carry height;
    - knife knocked after release.
  - **Result:** [results/evaluation/data_coverage_round1_20261218](../../results/evaluation/data_coverage_round1_20261218/README.md). All v3 sources so far, 361 episodes:
    - fork after the knife 101 → 267 (52 from ACT's stall state);
    - high-x knife starts 23 → 98;
    - human timing 0 → 40;
    - re-grasps 0 → 5, the main remaining gap;
    - knocked knife 23% → 11%.
  - **Found:** the collector 04 teleop batch is not in the catalog yet. The carry-height batch spreads carry height by only about ±1 cm more than v2.
  - **Diagnostics:** gripper closes, misses (no lift within 2.5 s) and re-grasps per episode. "Set down" now requires the gripper command to be open (the same rule in the data tool). `failure_modes.py` reports re-grasps. `make test-team` 303 passed.

- **2026-12-19 · evaluation (@Joycelyn-Chen) · π0.5 p1, E1 partial, reach geometry** (branch `eval/e1-t3-r2`)
  - **π0.5 p1** (`cutlery-pi05-p1-development@d752df5`): 0/50. It does not fit its own training data offline (52% normalized action error; Diffusion 2.2%). Loading is verified correct. The newer π0.5 v2 20k fits (2.6%). [results](../../results/evaluation/pi05_p1_seed7101_20261219/README.md)
  - **E1 partial** (T3 under R2, seed 7101 episodes 0–27; both runs shared one GPU and hit the 100-min cap): 120k 8/28, 60k 4/28, v2 200k 2/28 on the same episodes (paired p = 0.07). [results](../../results/evaluation/t3_r2_partial_seed7101_20261219/README.md)
  - **Reach geometry** (`scripts/team/reach_geometry.py`): the Diffusion knife reach ignores the knife's x (slope ≈ 0; y tracks 0.66–0.92). High-x knives are lifted in 2/10 (T3 120k). Fork failures after a placed knife are missed descents: 8 of 9 hover 4–26 cm above the fork.
  - **Funnel** (lead metric on #4) is now in `failure_modes.py`: knife lifted → placed → fork reached → success. T3 120k: 17 → 17 → 10 → 8 of 28.
  - **Credits used:** ≈ 9.9 for ins-4rmo4l9y (17:27–05:20 UTC) (π0.5 run, then ~10.5 h idle while waiting on a question, GPU lost) and ≈ 1.7 for ins-xr1vpmlr (E1). Runs now go through a local queue that always cancels the instance.
  - **Next:** queued on ins-9ypn5kdr: ACT v2 120k, π0.5 v2 20k (extras), then the full T3 120k rerun; then T1 120k on 20 Dec per #4.
