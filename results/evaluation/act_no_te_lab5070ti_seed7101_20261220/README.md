# ACT v2 → ACT v3 without temporal ensembling, development seed 7101, lab RTX 5070 Ti · 2026-12-20 (evaluation, Issue #4)

Declared comparison (Oscar, #4 and PR #51, recorded before any T1 result): the ACT counterpart of T3 → T1. Both checkpoints run with ACT's **default inference** (no temporal ensembling, 8 executed actions per query) on seed 7101, where neither is at the ceiling. **Both arms ran on the same machine (lab RTX 5070 Ti)** and must be compared with each other only (see "Machine type" below).

| Seed 7101, no ensembling, lab 5070 Ti | Data | Success | Knife lifted → placed → fork reached → success | Empty closes / re-grasps |
|---|---|---|---|---|
| ACT v2 120k · `cutlery-act-baseline-v2-120k@a8496b1` | v2, 101 scripted ep. (≈ 13 passes) | **19/50** | 48 → 47 → 47 → 19 | 10 in 4 episodes / 2 |
| ACT v3 400k · `cutlery-act-v3noteleop@07f1812` (`step-400000`) | v3, 370 scripted ep. (≈ 12.6 passes) | **13/50** | 27 → 26 → 25 → 13 | 16 in 5 episodes / 2 |

- **Paired (start factors identical in 50/50 episodes):** both succeed 4, ACT v2 only 15, ACT v3 only 9, both fail 22. Exact McNemar **p = 0.31**, so the difference is not significant. The direction favours ACT v2.
- **The strategy changed:** ACT v3 moves the fork first in 21/50 episodes; ACT v2 never does (0/50). The funnel is knife-first, so ACT v3's "knife lifted" is 27. In 7 of its failures the fork was placed but the knife was never lifted.
- **ACT v2 has one failure mode:** the knife is placed, then the fork is reached but not lifted (26 of 31 failures). ACT v3 succeeds in 8 of those episodes, which are 8 of its 9 v3-only wins. It loses 15 others, mostly by stalling on the object it went to second.
- **With ensembling 0.01,** the same checkpoints are at the ceiling on seed 7101: 47/50 each on the L40S, and ACT v2 48/50 on this lane. ACT v3 reaches 96/100 held out. With ensembling, ACT v3 still moves the fork first in about half the episodes (26/50 on seed 7101 and 46/100 held out, 21 + 25, in the L40S diagnostics; 42/50 for ACT v3 120k on 7101), and it completes either order. What ensembling removes is the stall on the second object. (ACT v2 with ensembling: fork first in 1/50 on 7101 and 3/100 held out.)
- **Suggested wording:** without ensembling, the v3 data did not improve ACT on 7101 (19 → 13, n.s.). It changed the strategy (fork first in 42% of episodes), and consistent success depends on inference-time ensembling.

## Machine type

The lane was validated against the L40S with ACT v2 120k plus ensembling 0.01 on seed 7101 (#4, 20 Dec): 48/50 against 47/50, with the same outcome in 49/50 episodes. **Without ensembling, results are much more machine-sensitive.** The same `v2_act_120k_development.yaml` scored 25/50 on the L40S (`../act_v2_120k_seed7101_20261219/`) and 19/50 here. The outcomes agree in only 36/50 episodes (10 L40S-only, 4 lab-only, p = 0.18). Physics is not bit-identical across GPUs, and chunked execution amplifies small differences. Do not pair arms across machine types.

**Diagnostics note:** on this lane the diagnostics sometimes label a knife that ended in its square `off_table` (`in_target: true`). The success grading is unaffected, but stage-based counts can undercount "knife placed" by a few.

## Runs

- [`runs/act_v2_120k_no_te`](runs/act_v2_120k_no_te/manifest.json): config `configs/experiments/v2_act_120k_development.yaml` (unchanged), 2026-12-20 06:53–07:31 UTC.
- [`runs/act_v3_400k_no_te`](runs/act_v3_400k_no_te/manifest.json): config `configs/experiments/act_v3_400k_development.yaml` (added here: `act_v3_120k_te001_development.yaml` with the 400k checkpoint and no `temporal_ensemble_coeff`), 2026-12-20 07:31–08:10 UTC.

Both runs: `complete`, 50 episodes, 4 envs, `--diagnose`. Eval code `9fff209` (not dirty), eval file sha256 `2c2ad6fb…`. Isaac Sim 5.1.0, Isaac Lab 0.54.3, LeRobot 0.4.4, torch 2.7.0+cu128. Lab RTX 5070 Ti (16 GB), about 38 min per run, no credits used. In the manifests, the host name and absolute paths are redacted (lab server); everything else is as `evaluate.py` wrote it. Tables: [`failure_modes.md`](failure_modes.md), from `scripts/team/failure_modes.py` as on `eval/pending-configs`.
