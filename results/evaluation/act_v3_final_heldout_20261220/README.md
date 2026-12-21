# ACT v3 final (400k) with temporal ensembling on the held-out seeds 9101 and 9102 · 2026-12-20 (evaluation, Issue #4)

The headline comparison of the #4 order: ACT v2 → ACT v3, the data effect. ACT v3 is ACT v2's recipe trained on the 370 scripted v3 episodes, using the declared final checkpoint `cutlery-act-v3noteleop@07f1812` (tag `step-400000`, handoff on #4, 20 Dec). Inference uses temporal ensembling 0.01, the setting fixed on seed 7101 before any held-out run. One GlowsAI L40S per seed, 50 episodes each, `--diagnose`, final-phase configs (no smoke run). Paired by episode with [ACT v2 + ensembling](../act_v2_te001_heldout_20261219/README.md): same seeds, and the start poses of all 100 episodes were checked to agree within 0.1 mm.

| Held-out, n = 100 | Data | Success (95% Wilson) | 9101 / 9102 | Knife lifted → placed → fork reached → success |
|---|---|---|---|---|
| **ACT v3 400k + ensembling** · `@07f1812` | v3 scripted, 370 ep. | **96/100 [90, 98]** | 48 / 48 | 99 → 99 → 99 → 96 |
| ACT v2 120k + ensembling · `cutlery-act-baseline-v2-120k@a8496b1` | v2, 101 ep. | 92/100 [85, 96] | 48 / 44 | 99 → 95 → 95 → 92 |

**Paired, exact McNemar:**

| Comparison | Only the first / only the second | p |
|---|---|---|
| ACT v3 vs ACT v2 (the data effect) | 6 / 2 | 0.29 |
| ACT v3 vs T3 (Diffusion v2, R2 120k) | 51 / 2 | 3 × 10⁻¹³ |
| ACT v3 vs Diffusion p1 (the first evaluation) | 86 / 0 | 3 × 10⁻²⁶ |

- **ACT v3 is higher by 4 points, but it is not a significant difference.** 6 episodes succeed only with v3 and 2 only with v2. With 92% already, n = 100 cannot separate them (p = 0.29). The report should say "ACT v3 matched or slightly improved on ACT v2", not "v3 data improved success".
- **Where the 4 points come from: seed 9102 (48 vs 44).** v2 lost 3 episodes with the knife lifted but not placed (15, 20, 29) and 2 with the fork reached but not lifted (9, 33). v3 solved all 5. Over both seeds it placed the knife in 99 of 100 episodes (v2: 95).
- **Failures (4):**
  - **9101 ep. 24 and 30:** the knife is placed, but the fork is carried and set down outside its square. Ep. 24 also failed for ACT v2.
  - **9102 ep. 7:** the fork ends off the table. This episode also failed for ACT v2.
  - **9102 ep. 43:** the fork is placed, but 9 grasps on the knife close on nothing. ACT v2 solved this one.
- **Re-grasping is new in v3 and carries over to unseen poses.** After a grasp that closed on nothing, v3 reopened and lifted the utensil in 7 of 100 episodes, 5 of them successful. ACT v2 never did (0/100). The 5 rescued episodes were also solved by v2 without a miss, so re-grasping is not where the 6 v3-only wins came from.
- **Plate:** pushed > 2 cm in 1 episode (v2: 2).
- **v3 changed the order, and ensembling keeps both orders working.** ACT v3 moves the fork first in about half of the episodes: 46 of 100 held out (ACT v2: 3), and 26/50 on 7101 (v2: 1). Read it as a share, not an exact count: on 7101 the same model picks the same order as on the lab 3080 Ti in only 34/50 episodes, and a second training seed agrees with it in 27/50 ([`lab3080ti_crosscheck_seed7101_20261221`](../lab3080ti_crosscheck_seed7101_20261221/README.md)). It succeeds in 43/46 fork-first episodes and 53/54 knife-first ones; 3 of its 4 failures are fork-first. Fork-first comes from v3 data, not from ensembling: without ensembling it shows the same order switch (21/50 on the lab 5070 Ti, [PR #52](https://github.com/TripleD0232/physical-ai26-course-project/pull/52)) but stalls on the second object. The funnel counts each step regardless of order.

Configs: `configs/experiments/act_v3_final_{9101,9102}.yaml` (`temporal_ensemble_coeff: 0.01`). Runs: [`runs/act_v3_9101`](runs/act_v3_9101/manifest.json), [`runs/act_v3_9102`](runs/act_v3_9102/manifest.json), both `complete: true`, `phase: final`. GlowsAI L40S, 2026-12-20 06:00–06:33 UTC. Tables: [`failure_modes.md`](failure_modes.md) (with ACT v2 for comparison).
