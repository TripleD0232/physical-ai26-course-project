# Teleop-only Diffusion 40k, development seed 7101 · 2026-12-20 (evaluation, Issue #4)

Item 3 of the #4 order: Diffusion trained only on v3's 49 teleop episodes. Checkpoint `cutlery-diffusion-v3-teleop-r2@cdd14d8` (`step-040000`): R2 (batch 16, seed 42, windows 2/16/8), 40k updates ≈ 12 passes over 53,846 frames. Seed 7101, 50 episodes, paired with every other 7101 run.

| Checkpoint | Success | Knife lifted → placed → fork reached → success |
|---|---|---|
| **Teleop-only Diffusion 40k** | **0/50** | 0 → 0 → 0 → 0 |
| T3 Diffusion v2 R2 120k (101 scripted v2 episodes) | 22/50 | 32 → 32 → 24 → 22 |

- **The hand never comes near the utensils.** The median closest approach is 53 cm to the knife and 46 cm to the fork. The TCP sits a median of 45 cm above the plate. One episode moves the knife by more than 1 cm, none lifts anything, and there are 6 empty closes in 50 episodes.
- **It is not an interface or data mismatch.** The teleop episodes start from the same arm pose as the scripted ones (joint means within 0.01 rad), and their action range is the same.
- **It fits its training data offline.** On teleop episodes 321 and 410 (400 frames each), the normalized joint-action error is 1.4–7.9% (mean 3.5% on episode 410); scripted Diffusion scores 1.5–2.2% on the same check. Episode 321's gripper error is undefined, because its gripper does not change in those frames, so the normalizing range is ~0.
- **Reading:** 49 human demonstrations, each with its own timing and path (47 distinct lengths), fork-first in 41 and carried 2.5–10 cm high ([v3 coverage](../data_coverage_v3_20261219/README.md)), are too few and too varied for this recipe to recover once closed-loop states drift. Scripted data at 101 episodes does (T3 22/50). This says nothing about teleop *added to* scripted data. T2 (that ablation) was not run.

Run: [`runs/teleop_diffusion_40k`](runs/teleop_diffusion_40k/manifest.json), `complete: true`, smoke 0/3. GlowsAI L40S, 2026-12-19 ~15:45–17:04 UTC. Config `configs/experiments/v3_teleop_diffusion_40k_development.yaml`. Tables: [`failure_modes.md`](failure_modes.md).
