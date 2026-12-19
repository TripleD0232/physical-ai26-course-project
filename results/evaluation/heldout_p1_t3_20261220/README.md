# Held-out seeds 9101 + 9102: Diffusion p1 and T3 120k, beside ACT v2 · 2026-12-20 (evaluation, Issue #4)

Held-out steps 2 and 3 of the #4 order. Every checkpoint was chosen on development seed 7101 before these seeds were touched. One GlowsAI L40S per run, 50 episodes per seed, `--diagnose`, final-phase configs (no smoke run). All runs are paired by episode with [ACT v2 + ensembling](../act_v2_te001_heldout_20261219/README.md) (same seeds, start poses checked).

| Held-out, n = 100 | Success (95% Wilson) | 9101 / 9102 | Knife lifted → placed → fork reached → success |
|---|---|---|---|
| **ACT v2 120k + ensembling 0.01** · `@a8496b1` | **92/100 [85, 96]** | 48 / 44 | 99 → 95 → 95 → 92 |
| T3: Diffusion v2, R2, 120k · `cutlery-diffusion-v2-r2@a065acb` | 47/100 [38, 57] | 24 / 23 | 74 → 73 → 53 → 47 |
| Diffusion p1 (the "before") · `cutlery-diffusion-p1-development@6ebf144` | 10/100 [6, 17] | 4 / 6 | 36 → 25 → 23 → 10 |

Paired (exact McNemar):

| Comparison | Only the first / only the second | p |
|---|---|---|
| ACT v2 + ensembling vs Diffusion p1 | 82 / 0 | 4 × 10⁻²⁵ |
| T3 vs Diffusion p1 (the recipe: v2 data, batch 16) | 40 / 3 | 3 × 10⁻⁹ |
| ACT v2 + ensembling vs T3 (the model and inference setting, same v2 data) | 47 / 2 | 4 × 10⁻¹² |

- **The seed-7101 ranking holds on held-out seeds.** Development 7101 gave p1 16%, T3 44% and ACT v2 + ensembling 94%; held out, they score 10%, 47% and 92%.
- **Where each one fails.**
  - **p1:** at the knife. It lifts the knife in only 36/100 episodes, and of the 23 that reach the fork, only 10 succeed.
  - **T3:** it lifts the knife in 74/100, but after a placed knife it reaches the fork in only 53 of 73. This is the fork-descent problem seen on 7101.
  - **ACT v2 + ensembling:** it loses 8 episodes, split between the knife and the fork.
- **These are the "before" rows.** ACT v3 (final 400k) and T1 will pair with these 200 episodes. The headline comparison (data effect, ACT v2 → ACT v3) is n = 100 against the first row.

Configs: `configs/experiments/{p1_diffusion,t3_r2_120k}_final_{9101,9102}.yaml`. Runs: [`runs/`](runs/), all four `complete: true`, `phase: final`. GlowsAI L40S, 2026-12-19 17:33–19:04 UTC. Tables: [`failure_modes.md`](failure_modes.md) (includes ACT v2 for comparison).
