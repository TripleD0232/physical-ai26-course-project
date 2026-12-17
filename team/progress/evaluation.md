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
