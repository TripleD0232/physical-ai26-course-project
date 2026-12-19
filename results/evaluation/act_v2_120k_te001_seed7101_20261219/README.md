# ACT v2 120k with temporal ensembling, development seed 7101 · 2026-12-19 (evaluation, Issue #4)

Run 2 of the ACT-headline order on #4: the same checkpoint as [ACT v2 120k](../act_v2_120k_seed7101_20261219/README.md) with one changed inference setting. It uses LeRobot's ACT temporal ensembling with coefficient 0.01: a new 100-step chunk every step, with overlapping predictions averaged with weights exp(−0.01·i), oldest first. Everything else is unchanged: same checkpoint, seed and 50 episodes, so the comparison is paired (start poses checked).

| ACT v2 120k `@a8496b1`, seed 7101 | Success (95% Wilson) | Knife lifted → placed → fork reached → success |
|---|---|---|
| **temporal ensembling 0.01** | **47/50 = 94% [84, 98]** | 50 → 49 → 49 → 47 |
| default (8 actions per chunk) | 25/50 = 50% [37, 63] | 48 → 47 → 47 → 25 |

- **Paired:** 23 episodes solved only with ensembling, 1 only with the default, exact McNemar p = 3 × 10⁻⁶. Against Diffusion p1 (8/50): 40 vs 1.
- **The fork stall is gone.** With the default, all 25 failures stopped 2–4.5 cm above the fork without closing. With ensembling, 3 episodes fail (11, 25, 35): the fork is reached but not lifted in 2, and lifted but not placed in 1.
- **Rule on #4:** ensembling beats 25/50, so ACT v2 and ACT v3 use it in every later run, including the held-out seeds.

How it is applied: `evaluation.temporal_ensemble_coeff: 0.01` in `configs/experiments/v2_act_120k_te001_development.yaml`. `scripts/team/diagnose_rollout.py` switches the loaded policy and logs `ACT temporal ensembling on: coeff 0.01, chunk 100`. `scripts/rollout.py` and the official eval file are unchanged, and the manifest records the coefficient. Run: [`runs/v2_act_120k_te001`](runs/v2_act_120k_te001/manifest.json), `complete: true`, smoke 3/3. GlowsAI L40S, 2026-12-19 15:07–15:37 UTC. Tables: [`failure_modes.md`](failure_modes.md).

**Limitations.** Seed 7101 was used to choose this setting, so the held-out seeds 9101/9102 are the test. One checkpoint, one coefficient (0.01, the ACT paper's default); no other value was tried.
