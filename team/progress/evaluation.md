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
