# Evaluation summary for the report · as of 2026-12-22 00:15 Taipei (evaluation, Issue #4)

Every number is from the official `eval/cutlery_arrangement_eval.py` (40 s graded), 50 episodes per seed, run with `scripts/team/evaluate.py --diagnose`. Most runs are on a GlowsAI L40S; T1, its exposure-matched control, T3 60k and 120k (second runs), the second ACT v2 seed and the no-pretrain ACT ran on the lab 5070 Ti, and the second ACT v3 seed on the lab 3080 Ti. Both lab machines reproduce the L40S (see the caveats). Each row links to its own folder with manifests, logs and failure tables. Seed 7101 is the development seed: it was used to read failures and to choose the model and inference setting. The held-out seeds 9101 and 9102 were untouched until the choices were fixed.

![Held-out funnel](heldout_funnel.png)

## Held-out seeds 9101 + 9102 (n = 100 per model, paired by episode)

| Model | Success (95% Wilson) | Funnel (knife lifted → placed → fork reached → success) | Folder |
|---|---|---|---|
| Diffusion p1 (the first evaluation, the "before") | 10/100 [6, 17] | 36 → 25 → 23 → 10 | [`heldout_p1_t3_20261220`](../heldout_p1_t3_20261220/README.md) |
| T3: Diffusion, v2 data, R2 recipe, 120k | 47/100 [38, 57] | 74 → 73 → 53 → 47 | same |
| T3 at 60k (matched exposure for T1 240k; L40S) | 11/100 [6, 19] | 29 → 24 → 16 → 11 | [`t3_r2_60k_l40s_20261220`](../t3_r2_60k_l40s_20261220/README.md) |
| **Control: T3's recipe on v2 for 69k, exposure-matched to T1 (lab 5070 Ti)** | **38/100 [29, 48]** | 49 → 49 → 41 → 38 | [`lab5070ti_t3_t1_act_20261221`](../lab5070ti_t3_t1_act_20261221/README.md) |
| T3 120k, rerun on the lab 5070 Ti (same machine as T1) | 45/100 [36, 55] | 76 → 74 → 54 → 45 | [`lab5070ti_t3_t1_act_20261221`](../lab5070ti_t3_t1_act_20261221/README.md) |
| **T1: Diffusion, v3 data, R2 recipe, 240k (lab 5070 Ti)** | **55/100 [45, 64]** | 70 → 62 → 62 → 55 | [`lab5070ti_t3_t1_act_20261221`](../lab5070ti_t3_t1_act_20261221/README.md) |
| **ACT v2 120k + temporal ensembling 0.01** | **92/100 [85, 96]** | 99 → 95 → 95 → 92 | [`act_v2_te001_heldout_20261219`](../act_v2_te001_heldout_20261219/README.md) |
| **ACT v3 final (400k) + ensembling: the headline "after"** | **96/100 [90, 98]** | 99 → 99 → 99 → 96 | [`act_v3_final_heldout_20261220`](../act_v3_final_heldout_20261220/README.md) |

Paired, exact McNemar: ACT v2 + ensembling vs p1 82 / 0 (p = 4 × 10⁻²⁵); T3 vs p1 40 / 3 (p = 3 × 10⁻⁹); ACT v2 + ensembling vs T3 47 / 2 (p = 4 × 10⁻¹²); **ACT v3 vs ACT v2 6 / 2 (p = 0.29, not significant)**; ACT v3 vs p1 86 / 0 (p = 3 × 10⁻²⁶); **T1 vs its exposure-matched control 35 / 18 (p = 0.027, the primary T3 → T1 reading)**; T1 vs T3 60k 49 / 5 (p = 4 × 10⁻¹⁰); T1 vs T3 120k 30 / 20 (p = 0.20); control vs T3 120k 12 / 19 (p = 0.28). All four on the same machine.

## The chain on development seed 7101 (50 episodes each, paired)

| Step | Model | Success | What changed |
|---|---|---|---|
| First evaluation | Diffusion p1 | 8/50 | 53 episodes, batch 2 |
| | Diffusion v2 100k / 200k | 0/50, 4/50 | v2 data (101 episodes), batch 2 |
| Loop 1: recipe | T3: Diffusion v2, R2 120k | 22/50 | batch 16 instead of 2 (same data) |
| Loop 1: model | ACT v2 120k | 25/50 | ACT with an ImageNet-pretrained backbone (same data) |
| Inference setting | ACT v2 120k + ensembling 0.01 | 47/50 | temporal ensembling, no retraining |
| Loop 2: data | ACT v3 120k / 400k (final) + ensembling | 47/50, 47/50 | v3 scripted data (370 episodes) |
| Loop 2: data, Diffusion | T1: Diffusion v3, R2 240k | 30/50 | v3 data under T3's recipe (same machine: exposure-matched control 10/50, T3 60k 4/50, T3 120k 19/50) |
| Second training seed | ACT v2 seed 2 + ensembling / ACT v3 seed 2 + ensembling | 47/50, 48/50 | training seed 43 (seed 1 on the same machines: 48/50, 46/50) |
| Ablation | ACT v2 120k without the pretrained backbone + ensembling | 14/50 | backbone trained from scratch (pretrained, same machine: 48/50) |
| Other models | π0.5 p1 8k / v2 20k | 0/50, 1/50 | p1 did not fit its data; v2 fits but rarely grasps |
| | Teleop-only Diffusion 40k / ACT 40k + ensembling | 0/50, 34/50 | 49 teleop episodes only |

## What each step fixed (from the diagnostics)

- **Recipe (batch 2 → 16).** Diffusion went from knife misses everywhere to placing the knife in 32/50 episodes. Its reach still does not follow the knife's x position (slope ≈ 0; `reach_geometry.py`), and it hovers over the fork without descending.
- **ACT.** The knife is solved: lifted in 48–50 of 50 episodes, with the reach following the knife's position (slope 1.1). The default inference stalled 2–4.5 cm above the fork without closing in all 25 failures.
- **The pretrained backbone is what locates the knife.** Without it, ACT v2 lifts the knife in only 20/50 episodes. Its reach follows the knife's y (correlation 0.96) but hardly its x (0.28; pretrained: 1.00 for both), so it succeeds only when the knife starts close to the plate in x: 0/12, 2/21 and 12/17 from far to near.
- **Temporal ensembling.** Removed that stall (25 → 47 on 7101, 92/100 held out).
- **v3 data, ACT.** On 7101 it is at the same ceiling (47/50 at 120k and 400k). Held out, ACT v3 scores 96/100 against ACT v2's 92/100; the 6 / 2 paired split is not significant (p = 0.29), so the honest claim is "matched or slightly better". v3 placed the knife in 99 of 100 held-out episodes (v2: 95). One new behavior: ACT v3 re-grasps after a miss (7 held-out episodes, ACT v2: 0), learned from v3's 49 recovery episodes. v3 also changed the order: it moves the fork first in about half of the episodes (46/100 held out; ACT v2: 3/100). Which episodes go fork first is not stable: the same model on two machines picks the same order in 34/50, and two training seeds in 27/50. Without ensembling the order switch stalls on the second object (lab 5070 Ti, 7101: ACT v2 19/50 → ACT v3 13/50, p = 0.31), so v3's held-out result depends on ensembling.
- **v3 data, Diffusion (T1).** With model, recipe, exposure (7.55 passes over v3 vs 7.56 over v2) and a finished learning-rate schedule all matched, only the data differs: **T1 scores 55/100 held out against the control's 38/100, paired 35 / 18 (p = 0.027)**; over all three seeds 85 vs 48 of 150 (58 / 21, p = 4 × 10⁻⁵). The gain is entirely where v3 added data: with the knife in the high-x third of its range, the v2-trained control solves 0/27 and T1 16/27 (16 / 0, p = 3 × 10⁻⁵). At low x the control is slightly ahead (28 vs 23 of 42, 8 / 13, p = 0.38); mid x 10 vs 16 of 31. The control fails at the first object (the fork is never reached in 98 of its 102 failures); T1's failures are mostly at the fork. Longer training on v2 (T3 120k, 13 passes) reaches 45/100, still below T1 and with the same high-x gap (4/27).

## Caveats for the report

- **T1's primary comparison was evaluated after the 21 Dec 20:00 freeze**, as Oscar decided on #3: the control (`cutlery-diffusion-v2-r2-69k@9ea7c237`) was paused for a lab mate and finished at 19:41. One training seed each for T1 and the control; the held-out p = 0.027 rests on one run of each.
- Two training seeds for ACT v2 and ACT v3, both on 7101 only (47 vs 48/50 and 48 vs 46/50, on the same machine). One training seed for every other model.
- Seed 7101 chose ACT and the ensembling setting, so only the held-out rows are unbiased.
- The teleop-only and π0.5 results say nothing about teleop or π0.5 at higher exposure. T2 (v3 without teleop vs with) was not run.
- **Machines.** Single episodes can change between GPUs, so paired comparisons stay on one machine type except where marked.
  - The lab 5070 Ti agreed with the L40S on 146/150 Diffusion episodes for T3 60k (same score on every seed) and 139/150 for T3 120k (64 vs 69 successes), and on 49/50 for ACT v2 + ensembling.
  - The lab 3080 Ti scored ACT v2 47/50 and ACT v3 46/50 against the L40S's 47 and 47, the same outcome in 48 and 47 of 50 episodes ([`lab3080ti_crosscheck_seed7101_20261221`](../lab3080ti_crosscheck_seed7101_20261221/README.md)).
  - ACT without ensembling agrees across machines in only 36/50 episodes.

Figure: `python scripts/team/summary_funnel_figure.py` (repo root).
