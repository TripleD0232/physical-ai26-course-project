# ACT on train_v2 at 120k updates, development seed 7101 · 2026-12-19 (evaluation, Issue #4)

An extra outside the #4 order: ACT trained by the policy owner on the same v2 data as the Diffusion runs. Same seed and 50 episodes as every other seed-7101 run, so all comparisons are paired (start poses checked to 0.1 mm). Development phase only.

## Result

| Checkpoint | Training | Success (95% Wilson) | Knife lifted → placed → fork reached → success |
|---|---|---|---|
| **ACT v2 120k** · [`cutlery-act-baseline-v2-120k@a8496b1`](https://huggingface.co/pai26NTUteam1/cutlery-act-baseline-v2-120k/tree/a8496b148b2f617cb3cf533f3a8fca4090e1ee67) | 120k × batch 16, seed 42, train_v2 (101 ep.); chunk 100, 8 executed; ImageNet ResNet-18 | **25/50 = 50% [37, 63]** | 48 → 47 → 47 → 25 |
| Diffusion p1 · `@6ebf144` | 100k × 2, p1 (53 ep.) | 8/50 = 16% [8, 29] | 16 → 12 → 12 → 8 |
| ACT p1 · `@70356fb` | 40k, p1 (53 ep.) | 2/50 = 4% [1, 14] | 25 → 22 → 3 → 2 |
| Diffusion v2 200k · `@e181899` | 200k × 2, train_v2 | 4/50 = 8% [3, 19] | 15 → 8 → 4 → 4 |
| T3: Diffusion v2 R2 120k · `@a065acb` | 120k × 16, train_v2 | 8/28 (episodes 0–27 only) | 17 → 17 → 10 → 8 of 28 |

Paired (exact McNemar; "only ACT v2 / only the other"):

| Comparison | Only ACT v2 / only the other | p |
|---|---|---:|
| vs Diffusion p1 | 22 / 5 | 0.0015 |
| vs ACT p1 | 24 / 1 | < 0.0001 |
| vs Diffusion v2 200k | 24 / 3 | < 0.0001 |
| vs T3 120k (28 episodes; ACT 13/28) | 7 / 2 | 0.18 |

## Where it fails: only at the fork grasp

- **The knife is solved.** It is lifted in 48/50 episodes and set down in its square in 47. Its reach follows the knife's position: the slope of hand x on knife x is 1.1, and of y on y 1.06. Every Diffusion checkpoint has an x slope of ≈ 0 (`geometry/reach_geometry.md`).
- **In all 25 failures the hand goes to the fork and then stops over it.** It lines up within 0.5 cm of the fork in xy. It then stays mostly 2–4.5 cm above it (median of the lowest point 2.0 cm; successes go to 0.9 cm) and never closes: the failures have a median of 1 gripper close (the knife's), and the fork never moves. It is a stall, not a miss. Diffusion T3 instead hovers higher (median 8.4 cm) and closes on air.
- **The stall depends on where the fork is.** Success by fork x column: low 9/13, middle 11/17, **high 5/20**. By fork y: low 4/13, middle 13/20, high 8/17. These are not data gaps: train_v2 has 35/101 high-x fork starts, and v3 adds 87.
- The knife was pushed > 2 cm after placing in 6 episodes, and 1 of them failed.

## What it suggests (for #3 / #4)

1. **ACT is the strongest policy on this task so far.** It is the only one that both localizes the knife and reaches the fork reliably. An ACT trained on v3 would test the data effect on the policy that is not limited by its knife reach.
2. **The fork stall is the kind of hesitation that ACT's temporal ensembling targets.** That setting is `temporal_ensemble_coeff` (e.g. 0.01) with `n_action_steps=1`. It is an inference-only setting, so it is a candidate for #4's optional "one changed inference setting" run. It has not been tested here.

## Runs and reproduction

- Run: `v2_act_120k` · config `configs/experiments/v2_act_120k_development.yaml` · manifest [`runs/v2_act_120k`](runs/v2_act_120k/manifest.json) · `--diagnose`; smoke 3/3 succeeded.
- Hardware and time: GlowsAI L40S, 2026-12-19 07:53–08:22 UTC (50 episodes in 29 min).

```bash
python scripts/team/evaluate.py configs/experiments/v2_act_120k_development.yaml --diagnose   # simulator shell
D=results/evaluation/development_seed7101_20261218/runs; O=results/evaluation/act_v2_120k_seed7101_20261219
uv run python scripts/team/failure_modes.py --manifest act_v2_120k=$O/runs/v2_act_120k/manifest.json \
  --manifest p1_act=$D/p1_act/manifest.json --manifest p1_diffusion=$D/p1_diffusion/manifest.json \
  --manifest v2_200k=results/evaluation/v2_200k_seed7101_20261218/runs/v2_diffusion_200k/manifest.json \
  --manifest t3_120k_partial=results/evaluation/t3_r2_partial_seed7101_20261219/runs/r2_120k/manifest.json --out $O
uv run python scripts/team/reach_geometry.py --diagnostics act_v2_120k=$O/runs/v2_act_120k/diagnostics_seed7101.jsonl \
  --diagnostics p1_act=$D/p1_act/diagnostics_seed7101.jsonl \
  --diagnostics t3_120k=results/evaluation/t3_r2_partial_seed7101_20261219/runs/r2_120k/diagnostics_seed7101.jsonl --out $O/geometry
```

## Limitations

- One seed, one training seed. Development seed 7101 was also used to read the failures, so it is not a held-out result.
- The stall reading comes from TCP samples every 0.5 s and the gripper command. "Never closes" means no close command after the knife's.
