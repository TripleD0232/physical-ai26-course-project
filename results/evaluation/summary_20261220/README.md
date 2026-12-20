# Evaluation summary for the report · as of 2026-12-20 15:00 Taipei (evaluation, Issue #4)

Every number is from the official `eval/cutlery_arrangement_eval.py` (40 s graded), 50 episodes per seed, run with `scripts/team/evaluate.py --diagnose` on a GlowsAI L40S. Each row links to its own folder with manifests, logs and failure tables. Seed 7101 is the development seed: it was used to read failures and to choose the model and inference setting. The held-out seeds 9101 and 9102 were untouched until the choices were fixed.

![Held-out funnel](heldout_funnel.png)

## Held-out seeds 9101 + 9102 (n = 100 per model, paired by episode)

| Model | Success (95% Wilson) | Funnel (knife lifted → placed → fork reached → success) | Folder |
|---|---|---|---|
| Diffusion p1 (the first evaluation, the "before") | 10/100 [6, 17] | 36 → 25 → 23 → 10 | [`heldout_p1_t3_20261220`](../heldout_p1_t3_20261220/README.md) |
| T3: Diffusion, v2 data, R2 recipe, 120k | 47/100 [38, 57] | 74 → 73 → 53 → 47 | same |
| T3 at 60k (matched exposure for T1 240k; L40S) | 11/100 [6, 19] | 29 → 24 → 16 → 11 | [`t3_r2_60k_l40s_20261220`](../t3_r2_60k_l40s_20261220/README.md) |
| **ACT v2 120k + temporal ensembling 0.01** | **92/100 [85, 96]** | 99 → 95 → 95 → 92 | [`act_v2_te001_heldout_20261219`](../act_v2_te001_heldout_20261219/README.md) |
| **ACT v3 final (400k) + ensembling: the headline "after"** | **96/100 [90, 98]** | 99 → 99 → 99 → 96 | [`act_v3_final_heldout_20261220`](../act_v3_final_heldout_20261220/README.md) |
| T1: Diffusion on v3, declared checkpoint | *pending* | | |

Paired, exact McNemar: ACT v2 + ensembling vs p1 82 / 0 (p = 4 × 10⁻²⁵); T3 vs p1 40 / 3 (p = 3 × 10⁻⁹); ACT v2 + ensembling vs T3 47 / 2 (p = 4 × 10⁻¹²); **ACT v3 vs ACT v2 6 / 2 (p = 0.29, not significant)**; ACT v3 vs p1 86 / 0 (p = 3 × 10⁻²⁶).

## The chain on development seed 7101 (50 episodes each, paired)

| Step | Model | Success | What changed |
|---|---|---|---|
| First evaluation | Diffusion p1 | 8/50 | 53 episodes, batch 2 |
| | Diffusion v2 100k / 200k | 0/50, 4/50 | v2 data (101 episodes), batch 2 |
| Loop 1: recipe | T3: Diffusion v2, R2 120k | 22/50 | batch 16 instead of 2 (same data) |
| Loop 1: model | ACT v2 120k | 25/50 | ACT with an ImageNet-pretrained backbone (same data) |
| Inference setting | ACT v2 120k + ensembling 0.01 | 47/50 | temporal ensembling, no retraining |
| Loop 2: data | ACT v3 120k / 400k (final) + ensembling | 47/50, 47/50 | v3 scripted data (370 episodes) |
| Other models | π0.5 p1 8k / v2 20k | 0/50, 1/50 | p1 did not fit its data; v2 fits but rarely grasps |
| | Teleop-only Diffusion 40k | 0/50 | 49 teleop episodes only |

## What each step fixed (from the diagnostics)

- **Recipe (batch 2 → 16).** Diffusion went from knife misses everywhere to placing the knife in 32/50 episodes. Its reach still does not follow the knife's x position (slope ≈ 0; `reach_geometry.py`), and it hovers over the fork without descending.
- **ACT.** The knife is solved: lifted in 48–50 of 50 episodes, with the reach following the knife's position (slope 1.1). The default inference stalled 2–4.5 cm above the fork without closing in all 25 failures.
- **Temporal ensembling.** Removed that stall (25 → 47 on 7101, 92/100 held out).
- **v3 data.** On 7101 it is at the same ceiling (47/50 at 120k and 400k). Held out, ACT v3 scores 96/100 against ACT v2's 92/100; the 6 / 2 paired split is not significant (p = 0.29), so the honest claim is "matched or slightly better". v3 placed the knife in 99 of 100 held-out episodes (v2: 95). One new behavior: ACT v3 re-grasps after a miss (7 held-out episodes, ACT v2: 0), learned from v3's 49 recovery episodes. v3 also changed the order: it moves the fork first in 46/100 held-out episodes (ACT v2: 3) and succeeds in 43 of them. Without ensembling the same order switch stalls on the second object (lab 5070 Ti, 7101: ACT v2 19/50 → ACT v3 13/50, p = 0.31), so v3's held-out result depends on ensembling.

## Caveats for the report

- One training seed per model so far. Second seeds of ACT v2 and v3 are training (#3).
- Seed 7101 chose ACT and the ensembling setting, so only the held-out rows are unbiased.
- The teleop-only and π0.5 results say nothing about teleop or π0.5 at higher exposure. T2 (v3 without teleop vs with) was not run.
- Different GPUs can change single episodes. The lab 5070 Ti agreed with the L40S on 49/50 episodes of ACT v2 + ensembling. Paired comparisons stay on one machine type.

Figure: `python scripts/team/summary_funnel_figure.py` (repo root).
