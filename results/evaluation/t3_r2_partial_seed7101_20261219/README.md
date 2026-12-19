# T3 (Diffusion v2 under R2), episodes 0–27 of seed 7101 · 2026-12-19 (evaluation, Issue #4)

Run **E1** of the v3 plan (PR #35): the v2 data and recipe with batch 16 instead of 2 (R2). Both T3 checkpoints ran side by side on one L40S. Each ran at half speed and was stopped by the config's 100-minute cap after **28 of 50 episodes**. The 28 episodes are valid: the start poses match episodes 0–27 of the earlier runs (0.1 mm), so the comparison below is paired. A full 50-episode rerun of 120k is queued; this folder is superseded once it is in.

| Seed 7101, episodes 0–27 | Success | 120k vs it (only 120k / only it, exact McNemar p) | Knife set in its square |
|---|---|---|---:|
| **T3 R2 120k** · `cutlery-diffusion-v2-r2@a065acb` (`step-120000`) | **8/28 (29%)** | | 17/28 |
| T3 R2 60k · `@5eb0a18` (`step-060000`) | 4/28 | 8 / 4, p = 0.39 | |
| p1 Diffusion · `@6ebf144` | 5/28 | 6 / 3, p = 0.51 | |
| v2 200k (batch 2) · `@e181899` | 2/28 | 7 / 1, p = 0.07 | |
| v2 100k (batch 2) · `@8aa7ad3` | 0/28 | 8 / 0, p = 0.008 | |

- **R2 helps with the same data.** 120k × batch 16 beats 200k × batch 2 by 8 to 2 on the same episodes. It is the first v2 checkpoint ahead of p1.
- **The knife is mostly solved, the fork is not.** 120k set the knife down in its square in 17/28 episodes. In 18 of its 20 failures the hand never reached the fork. No episode carried the knife to the fork's side (v2 200k: 5/50).
- 60k and 120k succeed on disjoint episodes (60k: 2, 14, 19, 26; 120k: 0, 4, 7, 9, 16, 17, 21, 25).

## Why it fails: reach geometry ([`geometry/`](geometry/reach_geometry.md), `scripts/team/reach_geometry.py`)

| | T3 120k | T3 60k | v2 200k | π0.5 p1 |
|---|---:|---:|---:|---:|
| Hand x follows knife x (slope; 1 = tracks it) | 0.09 | −0.02 | −0.61 | 0.31 |
| Hand y follows knife y (slope) | 0.92 | 0.77 | 0.66 | 0.20 |
| Knife misses: median x error of the hand | −4.9 cm | −2.9 cm | −5.7 cm | |
| Fork failures after the knife was placed | 9 | 0 | 5 | |
| … hand over the fork (xy < 3 cm) but stayed > 3 cm above grasp height | **8** | | 2 | |

1. **The knife reach ignores the knife's x.** Every Diffusion checkpoint sends the hand to about the same x (≈ 7 cm to the low-x side of the plate centre, where the v2 demonstrations' knives cluster: low/mid/high 49/29/23). Its y does follow the knife. Knife lifted by x column for T3 120k: low 5/7, middle 10/11, **high 2/10** (v2 200k: 7/12, 7/21, 1/17). x is roughly the depth axis of the front camera. The Diffusion vision encoder is a ResNet-18 trained from scratch on 101 episodes (`pretrained_backbone_weights: null`, no crop augmentation), while ACT starts from ImageNet weights.
2. **The fork failure is a missed descent, not a missed approach.** After placing the knife, T3 120k goes to the fork in every failure: the hand passes within 0.5–3 cm of it in xy. In 8 of 9 failures, though, it stays 4–26 cm above it and closes the gripper on nothing (2–5 empty closes per episode). In every success it goes down to grasp height (0.9 cm).

Per-stage table: [`failure_modes.md`](failure_modes.md). Runs: [`runs/r2_120k`](runs/r2_120k/manifest.json), [`runs/r2_60k`](runs/r2_60k/manifest.json). Their manifests are `complete: false`, with the cap recorded.

Configs: `configs/experiments/v2_diffusion_r2_{60k,120k}_development.yaml`. Code `c43c670`. GlowsAI L40S, 2026-12-19 05:45–07:26 UTC.

**Limitations.** 28 episodes, one training seed. The McNemar p-values are on the 28 paired episodes only.
