# T3 (Diffusion v2, R2) at 60k updates on 7101, 9101 and 9102, GlowsAI L40S · 2026-12-20 (evaluation, Issue #4)

T3's halfway checkpoint `cutlery-diffusion-v2-r2@5eb0a18` (tag `step-060000`, about 6.6 passes over train_v2) is the matched-exposure partner of T1 240k (about 7.6 passes) in T3 → T1, the main data comparison (Oscar, #3 and PR #51). One GlowsAI L40S per seed, 50 episodes each, `--diagnose`.

**Venue.** The declared T3 → T1 pairs now run on the lab 5070 Ti lane, both arms on the same machine type, because the GlowsAI credit is nearly exhausted (#4, 20 Dec). These L40S runs are **not** an arm of a declared pair. They pair with T3 120k on the L40S (same seeds, start poses checked) and serve as a cross-machine check on the lab-lane T3 60k runs.

| T3 at | 7101 | Held out 9101 + 9102 (95% Wilson) | Knife lifted → placed → fork reached → success (held out) |
|---|---|---|---|
| **60k** · `@5eb0a18` | **4/50** | **11/100 [6, 19]** (3 / 8) | 29 → 24 → 16 → 11 |
| 120k · `@a065acb` | 22/50 | 47/100 [38, 57] (24 / 23) | 74 → 73 → 53 → 47 |
| Diffusion p1 (first evaluation) | 8/50 | 10/100 | 36 → 25 → 23 → 10 |

Paired, exact McNemar: held out, T3 60k vs 120k: **2 / 38, p = 1.5 × 10⁻⁹**; on 7101: 3 / 21, p = 3 × 10⁻⁴. Held out, T3 60k vs p1: 8 / 7, p = 1.

- **At 60k, T3 is no better than p1.** The R2 recipe (batch 16) gains its 47/100 between 60k and 120k. The matched-exposure pair (T3 60k → T1 240k) therefore starts from a T3 that has barely learned the knife grasp. The report should say this beside T3 120k → T1 240k.
- **Where 60k fails: the grasp.**
  - Held out, the knife is lifted in only 29/100 episodes (120k: 74).
  - Of the 89 held-out failures, 40 reach the knife without lifting it and 31 never reach it. Grasps close on nothing 130–146 times per seed (in 40–47 episodes), about twice the 120k rate.
  - The fork is never reached in about 90% of failures.
- **It is slower to start:** median first object move 6.2–7.0 s (120k: 5.3 s).
- **Repeatability on the L40S:** the 28-episode 60k run of 19 Dec (episodes 0–27, capped) agrees with this run on 27 of 28 episodes.

Configs: `configs/experiments/v2_diffusion_r2_60k_development.yaml` (7101, smoke 0/3, then the full run) and `t3_r2_60k_final_{9101,9102}.yaml`. Runs: [`runs/t3_60k_7101`](runs/t3_60k_7101/manifest.json), [`runs/t3_60k_9101`](runs/t3_60k_9101/manifest.json), [`runs/t3_60k_9102`](runs/t3_60k_9102/manifest.json), all `complete: true`. GlowsAI L40S, 2026-12-20 12:21–13:53 UTC, ≈ 4.8 GPU-hours ≈ 4.0 credits. Tables: [`failure_modes.md`](failure_modes.md), with T3 120k beside each seed.
