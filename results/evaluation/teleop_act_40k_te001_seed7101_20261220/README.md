# Teleop-only ACT 40k with temporal ensembling, development seed 7101 · 2026-12-20 (evaluation, Issue #4)

ACT trained only on v3's 49 teleop episodes (321–359, 410–419; 53,846 frames), with ACT v2's recipe: batch 16, seed 42, 40k updates ≈ 12 passes, ImageNet ResNet-18. Checkpoint `cutlery-act-v3-teleop@70caab5` (`step-040000`), trained on Chan's server 1007 (#3). Evaluated with temporal ensembling 0.01 (#4 rule) on seed 7101, 50 episodes, paired with every other 7101 run.

| Seed 7101 | Data | Success (95% Wilson) | Knife lifted → placed → fork reached → success |
|---|---|---|---|
| **Teleop-only ACT 40k + ensembling** | 49 teleop | **34/50 = 68% [54, 79]** | 42 → 41 → 38 → 34 |
| Teleop-only Diffusion 40k (default) | same 49 teleop | 0/50 | 0 → 0 → 0 → 0 |
| ACT v2 120k + ensembling | 101 scripted (v2) | 47/50 | 50 → 49 → 49 → 47 |
| ACT v3 120k + ensembling | 370 scripted (v3) | 47/50 | 50 → 49 → 49 → 47 |

- **On the same 49 human demonstrations, ACT works and Diffusion does not** (34 vs 0). The model family matters most on small, varied data.
- **Against ACT v2 (paired):** 1 episode solved only by teleop-only ACT, 14 only by ACT v2 (p = 0.001). 49 teleop episodes are below 101 scripted ones, but far from useless.
- **It copies the teleop style:** the fork moves first in 32/50 episodes (teleop data: fork first in 41/49), against knife-first for every scripted-data model.
- **Recovery and retries:** it re-grasps after a miss in 12 episodes. It also closes on nothing 101 times in 36 episodes, compared with 1–5 for the scripted-data ACTs. It retries a lot, as the human demonstrations do.
- **Failures (16):** spread over both utensils. Fork: not reached 4, reached 7, lifted 2, placed 3. Knife: not reached 2, reached 6, lifted 1, placed 7. One episode swapped the utensils, and the plate was pushed > 2 cm in 3.

Run: [`runs/teleop_act_40k`](runs/teleop_act_40k/manifest.json), `complete: true`, smoke 2/3, config `configs/experiments/act_v3_teleop_40k_te001_development.yaml`. GlowsAI L40S, 2026-12-19 19:52–20:36 UTC. Tables: [`failure_modes.md`](failure_modes.md).
