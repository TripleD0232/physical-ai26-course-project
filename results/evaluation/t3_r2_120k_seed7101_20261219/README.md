# T3: Diffusion v2 under R2 at 120k updates, development seed 7101, full 50 episodes · 2026-12-19 (evaluation, Issue #4)

Run **E1** of the v3 plan, rerun in full after the [first run](../t3_r2_partial_seed7101_20261219/README.md) stopped at 28 episodes. Same train_v2 data as v2 200k; only the recipe changes (R2: batch 16 instead of 2). Paired with every other seed-7101 run (start poses checked). Development phase only.

| Seed 7101, all 50 episodes | Success (95% Wilson) | Knife lifted → placed → fork reached → success | vs T3 (only T3 / only it, exact McNemar p) |
|---|---|---|---|
| **T3 R2 120k** · `cutlery-diffusion-v2-r2@a065acb` | **22/50 = 44% [31, 58]** | 32 → 32 → 24 → 22 | |
| v2 200k (batch 2) · `@e181899` | 4/50 | 15 → 8 → 4 → 4 | 19 / 1, p < 0.0001 |
| Diffusion p1 · `@6ebf144` | 8/50 | 16 → 12 → 12 → 8 | 18 / 4, p = 0.004 |
| ACT v2 120k · `@a8496b1` | 25/50 | 48 → 47 → 47 → 25 | 8 / 11, p = 0.65 |

- **Reading (rule on #4): ≥ 16/50, so exposure is a confirmed lever.** With the same data and model, R2 at 120k gives 22/50 against 4/50 for the batch-2 recipe at 200k.
- **Run to run:** on the 28 episodes both T3 runs share, the rerun scores 10/28 against the first run's 8/28 (3 vs 1 discordant, p = 0.63), and 7 episodes succeed in both. The difference to the partial 8/28 is the 22 later episodes (12/22), not noise in the first 28.
- **T3 and ACT v2 are not separable on 7101** (22 vs 25, p = 0.65). They fail differently:
  - T3 misses the knife in 18/50 episodes, and its reach does not follow the knife's x (slope 0.0, y 0.87). ACT lifts it in 48/50.
  - After a placed knife, T3 succeeds in 22 of 32. In 9 of its 10 fork failures it hovers over the fork (median lowest point 6.8 cm) and closes on air.
  - ACT reaches the fork every time and fails by stalling 2–4.5 cm above it without closing.

Tables: [`failure_modes.md`](failure_modes.md), [`geometry/reach_geometry.md`](geometry/reach_geometry.md). Run: [`runs/r2_120k`](runs/r2_120k/manifest.json) (`complete: true`), config `configs/experiments/v2_diffusion_r2_120k_development.yaml`, `--diagnose`, smoke 1/3. GlowsAI L40S, 2026-12-19 09:38–11:04 UTC, alone on the GPU.

**Limitations.** One seed of 50 episodes, one training seed. Seed 7101 was also used to choose ACT, so this is not a held-out result.
