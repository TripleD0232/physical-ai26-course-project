# Lab 3080 Ti cross-check, development seed 7101, ensembling 0.01 · 2026-12-21 (evaluation, Issue #4)

Do results reproduce on a second machine? Two checkpoints that were already evaluated on the L40S were re-run here with the same config, code `5fcd1a0` and the same package versions (isaacsim 5.1.0.0, isaaclab 0.54.3, lerobot 0.4.4, torch 2.7.0+cu128). One GPU, 4 envs, 50 episodes each.

| Seed 7101, ensembling 0.01 | Lab 3080 Ti | L40S | Same outcome, episode by episode | Fork first (here / L40S) |
|---|---|---|---|---|
| ACT v2 120k · `cutlery-act-baseline-v2-120k@a8496b1` | **47/50** | 47/50 | 48/50 (episodes 31 and 35 swap) | 1 / 1 |
| ACT v3 400k, training seed 1 · `cutlery-act-v3noteleop@07f1812` | **46/50** | 47/50 | 47/50 (episodes 10, 29, 33 differ) | 28 / 26 |

- **The success rate reproduces** within one episode. Individual episodes are not bit-identical across GPUs, so the rare failures move.
- **The order ACT v3 picks is not stable across machines:** the same order in only 34 of 50 episodes. Report the fork-first share as "about half", not an exact count.
- ACT v3 training seed 2 will be added here as `runs/act_v3_400k_te001_seed2` once its 400k checkpoint is uploaded.

Runs: [`runs/act_v2_120k_te001`](runs/act_v2_120k_te001/manifest.json) (01:59–02:34 UTC) and [`runs/act_v3_400k_te001_seed1`](runs/act_v3_400k_te001_seed1/manifest.json) (02:34–03:10 UTC), both `complete: true`, errors 0, after a 3/3 smoke test. The configs are the committed ACT v2 / ACT v3 te001 development configs with only the name changed. Machine paths in the manifests are written relative to the repo. Tables: [`failure_modes.md`](failure_modes.md). L40S runs: [`act_v2_120k_te001_seed7101_20261219`](../act_v2_120k_te001_seed7101_20261219/README.md), [`act_v3_final_te001_seed7101_20261220`](../act_v3_final_te001_seed7101_20261220/README.md).
