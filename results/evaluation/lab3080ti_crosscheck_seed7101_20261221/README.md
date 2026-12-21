# Lab 3080 Ti cross-check, development seed 7101, ensembling 0.01 · 2026-12-21 (evaluation, Issue #4)

Do results reproduce on a second machine? Two checkpoints that were already evaluated on the L40S were re-run here, and ACT v3's second training seed was run here first, with the same config, code `5fcd1a0` and the same package versions (isaacsim 5.1.0.0, isaaclab 0.54.3, lerobot 0.4.4, torch 2.7.0+cu128). One GPU, 4 envs, 50 episodes each. ACT v3 seed 2 has no L40S run.

| Seed 7101, ensembling 0.01 | Lab 3080 Ti | L40S | Same outcome, episode by episode | Fork first (here / L40S) |
|---|---|---|---|---|
| ACT v2 120k · `cutlery-act-baseline-v2-120k@a8496b1` | **47/50** | 47/50 | 48/50 (episodes 31 and 35 swap) | 1 / 1 |
| ACT v3 400k, training seed 1 · `cutlery-act-v3noteleop@07f1812` | **46/50** | 47/50 | 47/50 (episodes 10, 29, 33 differ) | 28 / 26 |
| ACT v3 400k, training seed 2 · `cutlery-act-v3noteleop-seed2@bbc55d9` | **48/50** | — | — | 35 / — |

- **The success rate reproduces** within one episode. Individual episodes are not bit-identical across GPUs, so the rare failures move.
- **The order ACT v3 picks is not stable across machines:** the same order in only 34 of 50 episodes. Report the fork-first share as "about half", not an exact count.
- **A second ACT v3 training seed scores the same:** 48/50 against seed 1's 46/50, both on this machine (Fisher p ≈ 0.68). The two seeds have the same outcome in 44 of 50 episodes. Seed 2 fails episodes 8 and 37, seed 1 fails 0, 10, 25 and 33, so they share no failures. On this measure ACT v3 is not sensitive to its training seed.
- **Seed 2 goes fork first more often:** 35/50, against 28/50 for seed 1. The two seeds choose the same order in only 27 of 50 episodes, close to chance, so the order is not set by the start state.
- **Re-grasps after a miss** (the diagnostics' grasp-closed-on-nothing flag): seed 1 3 episodes, seed 2 none.

Runs: [`runs/act_v2_120k_te001`](runs/act_v2_120k_te001/manifest.json) (01:59–02:34 UTC), [`runs/act_v3_400k_te001_seed1`](runs/act_v3_400k_te001_seed1/manifest.json) (02:34–03:10 UTC) and [`runs/act_v3_400k_te001_seed2`](runs/act_v3_400k_te001_seed2/manifest.json) (07:21–07:54 UTC), all `complete: true`, errors 0; a 3/3 smoke test ran before the first two. The configs are the committed ACT v2 / ACT v3 te001 development configs with only the name changed, plus the seed 2 checkpoint (`step-400000`) for the third. Machine paths in the manifests are written relative to the repo. Tables: [`failure_modes.md`](failure_modes.md). L40S runs: [`act_v2_120k_te001_seed7101_20261219`](../act_v2_120k_te001_seed7101_20261219/README.md), [`act_v3_final_te001_seed7101_20261220`](../act_v3_final_te001_seed7101_20261220/README.md).
