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

Per-stage table: [`failure_modes.md`](failure_modes.md). Runs: [`runs/r2_120k`](runs/r2_120k/manifest.json), [`runs/r2_60k`](runs/r2_60k/manifest.json). Their manifests are `complete: false`, with the cap recorded.

Configs: `configs/experiments/v2_diffusion_r2_{60k,120k}_development.yaml`. Code `c43c670`. GlowsAI L40S, 2026-12-19 05:45–07:26 UTC.

**Limitations.** 28 episodes, one training seed. The McNemar p-values are on the 28 paired episodes only.
