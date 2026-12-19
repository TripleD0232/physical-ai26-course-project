# ACT v3 at 120k updates with temporal ensembling, development seed 7101 · 2026-12-20 (evaluation, Issue #4)

Item 6 of the #4 order: the intermediate `step-120000` of the headline ACT v3. This is ACT v2's recipe on the 370 scripted v3 episodes; the declared checkpoint is the final 400k. It is matched in updates to ACT v2 120k. Both use temporal ensembling 0.01, seed 7101 and the same 50 episodes (start poses checked).

| Seed 7101, ensembling 0.01 | Data | Success | Knife lifted → placed → fork reached → success | Empty closes / re-grasps |
|---|---|---|---|---|
| **ACT v3 120k** · `cutlery-act-v3noteleop@3491a37` | v3 scripted, 370 ep. (≈ 3.8 passes) | **47/50** | 50 → 49 → 49 → 47 | 5 in 4 episodes / **2** |
| ACT v2 120k · `cutlery-act-baseline-v2-120k@a8496b1` | v2, 101 ep. (≈ 13 passes) | 47/50 | 50 → 49 → 49 → 47 | 1 / 0 |

- **Paired:** 2 episodes solved only by v3 and 2 only by v2 (p = 1). Seed 7101 is at its ceiling for both, so the data effect has to show on the held-out seeds (the headline) and in the failure kinds, not here.
- **One new behavior: ACT v3 re-grasps.** In 2 episodes it closes on nothing, reopens and lifts the utensil. ACT v2 never does this, and no checkpoint trained on v2 data did. It matches the 49 recovery episodes v3 adds ([v3 coverage](../data_coverage_v3_20261219/README.md)).
- **Failures:** v3 fails episodes 0, 25 and 31; v2 fails 11, 25 and 35. Only episode 25 fails for both.
- Intermediate checkpoint, reported as the matched-updates reference only. The ACT v3 result is the final 400k.

Run: [`runs/act_v3_120k_te001`](runs/act_v3_120k_te001/manifest.json), `complete: true`, smoke 3/3, config `configs/experiments/act_v3_120k_te001_development.yaml`. GlowsAI L40S, 2026-12-19 ~17:57–18:27 UTC. Tables: [`failure_modes.md`](failure_modes.md).
