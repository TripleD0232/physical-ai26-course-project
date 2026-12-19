# ACT v2 120k with temporal ensembling on the held-out seeds 9101 and 9102 · 2026-12-20 (evaluation, Issue #4)

Held-out step 1 of the #4 order. This is the checkpoint and inference setting fixed on development seed 7101 before these seeds were touched: ACT v2 120k `cutlery-act-baseline-v2-120k@a8496b1` with temporal ensembling 0.01 ([7101: 47/50](../act_v2_120k_te001_seed7101_20261219/README.md)). It is the "before" of the headline ACT v2 → ACT v3, and these seeds had never been used for any choice. One L40S per seed, 50 episodes each, `--diagnose`, final-phase configs (no smoke run).

| Seed | Success | Knife lifted → placed → fork reached → success |
|---|---|---|
| 9101 | 48/50 | 49 → 48 → 48 → 48 |
| 9102 | 44/50 | 50 → 47 → 47 → 44 |
| **Both (n = 100)** | **92/100 = 92% [85, 96]** | 99 → 95 → 95 → 92 |

- It holds up on unseen start poses and lighting: 92% held out against 94% on the development seed.
- Failures (8):
  - **knife:** 4 episodes where it is lifted but not placed, or set down outside its square, and 1 where it is reached but not lifted;
  - **fork:** 4 episodes where it is reached but not lifted, and 4 where it is lifted but not placed.
  - The plate was pushed > 2 cm in 2 episodes.
  - None is the default-setting stall over the fork. Table: [`failure_modes.md`](failure_modes.md).
- The held-out comparisons (ACT v3, Diffusion p1, T3, T1) pair with these episodes: same seeds, same per-episode start factors.

Configs: `configs/experiments/act_v2_120k_final_{9101,9102}.yaml` (`temporal_ensemble_coeff: 0.01`). Runs: [`runs/act_v2_9101`](runs/act_v2_9101/manifest.json), [`runs/act_v2_9102`](runs/act_v2_9102/manifest.json), both `complete: true`, `phase: final`. GlowsAI L40S, 2026-12-19 16:16–16:49 UTC.
