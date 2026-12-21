# Lab 5070 Ti lane, 20–21 Dec: T3 60k, T3 120k, T1 240k, ACT v2 seed 2 and ACT v2 without the pretrained backbone

Evaluation owner's lane on the lab RTX 5070 Ti (#4). It has the same evaluation code (`9fff209`), the same eval file (`eval/cutlery_arrangement_eval.py`, sha256 `2c2ad6fb…`, 40 s, graded, unchanged) and the same Isaac Sim 5.1.0 / Isaac Lab 0.54.3 as the L40S runs. Every run uses `evaluate.py <config> --diagnose`, 50 episodes per seed and 4 envs. Manifests have the host name and absolute paths redacted; everything else is as written by `evaluate.py`.

| Run folder | Config | Checkpoint | Seed | Success |
|---|---|---|---|---|
| `t3_60k_7101` | `v2_diffusion_r2_60k_development` | `cutlery-diffusion-v2-r2@5eb0a18a` (step 60k) | 7101 | 4/50 |
| `t3_60k_9101` | `t3_r2_60k_final_9101` | same | 9101 | 3/50 |
| `t3_60k_9102` | `t3_r2_60k_final_9102` | same | 9102 | 8/50 |
| `t3_120k_7101` | `v2_diffusion_r2_120k_development` | `cutlery-diffusion-v2-r2@a065acb4` (step 120k, final) | 7101 | 19/50 |
| `t3_120k_9101` | `t3_r2_120k_final_9101` | same | 9101 | 23/50 |
| `t3_120k_9102` | `t3_r2_120k_final_9102` | same | 9102 | 22/50 |
| `t1_240k_7101` | `t1_development` | `cutlery-diffusion-v3noteleop-r2@eae0c186` (step 240k, final) | 7101 | 30/50 |
| `t1_240k_9101` | `t1_final_9101` | same | 9101 | 25/50 |
| `t1_240k_9102` | `t1_final_9102` | same | 9102 | 30/50 |
| `act_v2_seed2_te001_7101` | `act_v2_120k_seed2_te001_development` | `cutlery-act-v2-120k-seed2@27511dbb` (step 120k, training seed 43) | 7101 | 47/50 |
| `act_v2_nopretrain_te001_7101` | `act_v2_120k_nopretrain_te001_development` | `cutlery-act-v2-120k-nopretrain@70adb383` (step 120k) | 7101 | 14/50 |

The ACT configs are copies of `v2_act_120k_te001_development.yaml` (ensembling 0.01) with only the name and checkpoint changed; the header comments carried over from that file describe the original ACT v2 run. The T1 configs are Joy's templates, with only the checkpoint filled in and status set to approved.

## T3 60k: the lab lane matches the L40S for Diffusion

T3 60k scores the same on both machines on every seed (L40S: `t3_r2_60k_l40s_20261220`, #53): 4, 3 and 8 of 50. The outcome is the same in 146 of 150 episodes (48, 50 and 48 per seed).

## T1 240k against T3 120k on the same machine (this lane)

| | T1 240k | T3 120k | Paired: only T1 / only T3 | Sign test p |
|---|---|---|---|---|
| 7101 | 30/50 | 19/50 | 22 / 11 | 0.08 |
| 9101 | 25/50 | 23/50 | 13 / 11 | 0.84 |
| 9102 | 30/50 | 22/50 | 17 / 9 | 0.17 |
| **held out** | **55/100** | **45/100** | 30 / 20 | 0.20 |
| all three seeds | 85/150 | 64/150 | 52 / 31 | 0.03 |

By knife start x, held out, same machine:

| Knife x | Episodes | T1 240k | T3 120k | Only T1 / only T3 |
|---|---|---|---|---|
| low | 42 | 23 | 26 | 8 / 11 (p = 0.65) |
| mid | 31 | 16 | 15 | 9 / 8 |
| **high** | 27 | **16** | **4** | **13 / 1 (p = 0.002)** |

- The same-machine runs confirm the cross-machine reading below. T1's gain over T3 120k is concentrated in the high-x starts. Held out, the overall difference is 10 points and not statistically clear (p = 0.20). Over all three seeds it is clear (p = 0.03), though 7101 is a development seed.
- T3 120k agrees with the L40S runs in 43, 49 and 47 of 50 episodes (7101 / 9101 / 9102); the totals are 19 / 23 / 22 here against 22 / 24 / 23 there.
- The primary reading (#3, 14:08) is still the exposure-matched control `cutlery-diffusion-v2-r2-69k` against T1. It trains until ≈ 19:40 on 21 Dec, and its evaluations follow on this lane.
- Details are in `failure_modes_t3_120k_vs_t1_<seed>/`.

## T1 240k against T3 (held-out seeds 9101 + 9102; T3 120k from the L40S)

| | T1 240k (this lane) | T3 60k (this lane) | T3 120k (L40S) |
|---|---|---|---|
| 7101 | 30/50 | 4/50 | 22/50 |
| held out | **55/100** | 11/100 | 47/100 |
| paired, held out: only T1 / only T3 | | 49 / 5, sign test p = 4e-10 | 30 / 22, p = 0.33 (across machine types) |

By knife start x, in thirds of the randomization range (6.90–7.00, the cut `failure_modes.py` uses), held out:

| Knife x | Episodes | T1 240k | T3 120k (L40S) | Only T1 / only T3 |
|---|---|---|---|---|
| low | 42 | 23 | 28 | 7 / 12 (p = 0.36) |
| mid | 31 | 16 | 16 | 9 / 9 |
| high | 27 | 16 | 3 | 14 / 1 (p = 0.001) |

- T1's gain over T3 120k is in the high-x starts, which is the hypothesis recorded for T1.
- The overall gap to T3 120k (55 vs 47) is not statistically clear.
- The primary reading set on #3 (14:08) is the exposure-matched control `cutlery-diffusion-v2-r2-69k` against T1 240k. The control is paused at 22k and runs after the 20:00 freeze.

Funnel (knife lifted → placed → fork reached → success):

| Seed | T1 240k | T3 60k |
|---|---|---|
| 7101 | 38 → 36 → 36 → 30 | 8 → 7 → 7 → 4 |
| 9101 | 31 → 28 → 28 → 25 | 14 → 11 → 6 → 3 |
| 9102 | 39 → 34 → 34 → 30 | 15 → 10 → 8 → 8 |

T3 60k mostly fails at the first object: the fork is never reached in 126 of its 135 failures. T1's failures are mostly at the fork stage. Details are in `failure_modes_t3_60k_vs_t1_<seed>/`.

## ACT v2: second training seed, and no pretrained backbone (7101, ensembling 0.01)

- **Seed 2 (training seed 43): 47/50,** the same as seed 42 (47/50 on the L40S, 48/50 on this lane). Funnel 50 → 48 → 48 → 47; fork first 0/50.
- **No pretrained backbone (`pretrained_backbone_weights: null`), otherwise ACT v2's recipe: 14/50.**
  - The knife is lifted in only 20/50 episodes.
  - At the hand's closest approach to the knife, the reach follows the knife's y (correlation 0.96) but hardly its x (0.28). Pretrained: 1.00 for both.
  - So success depends on the knife's start x relative to the plate: 0/12 at −10 to −6.6 cm, 2/21 at −6.6 to −3.3 cm, and 12/17 at −3.3 to 0 cm.

Details are in `failure_modes_act_v2_seed2_nopretrain_7101/`.

## Notes

- On this lane the diagnostics sometimes label an object `off_table` while it is `in_target` (once in T1 7101). Success comes from the graded eval file, not from the diagnostics.
- Videos and frames are not included.
