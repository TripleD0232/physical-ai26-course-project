# ACT v3 final (400k) with temporal ensembling, development seed 7101 · 2026-12-20 (evaluation, Issue #4)

The declared ACT v3 checkpoint `cutlery-act-v3noteleop@07f1812` (tag `step-400000`, about 12.6 passes over the 370 scripted v3 episodes) on development seed 7101, with ensembling 0.01. All three runs below share the same 50 episodes; start poses were checked.

| Seed 7101, ensembling 0.01 | Success | Knife lifted → placed → fork reached → success | Re-grasps after a miss |
|---|---|---|---|
| **ACT v3 400k** · `@07f1812` | **47/50** | 50 → 48 → 48 → 47 | 4 episodes |
| ACT v3 120k · `@3491a37` | 47/50 | 50 → 49 → 49 → 47 | 2 |
| ACT v2 120k · `cutlery-act-baseline-v2-120k@a8496b1` | 47/50 | 50 → 49 → 49 → 47 | 0 |

- **Training from 120k to 400k did not change the score on 7101.** Training loss went from 0.027 to 0.017. The two checkpoints differ in one episode each way (p = 1). Seed 7101 is at its ceiling for all three; the held-out seeds decide ([96/100 vs ACT v2 92/100](../act_v3_final_heldout_20261220/README.md)).
- **Failures:** episodes 0, 25 and 29. Two left the knife lifted outside its square; one reached the fork without lifting it.
- **Re-grasping grows with training:** after a grasp that closed on nothing, it lifted the utensil in 4 episodes (2 at 120k).

Run: [`runs/act_v3_final_te001`](runs/act_v3_final_te001/manifest.json), `complete: true`, smoke 3/3, config `configs/experiments/act_v3_final_te001_development.yaml`. GlowsAI L40S, 2026-12-20 06:03–06:37 UTC. Tables: [`failure_modes.md`](failure_modes.md).
