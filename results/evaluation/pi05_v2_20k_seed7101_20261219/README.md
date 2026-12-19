# π0.5 (pretrained, train_v2) at 20k updates, development seed 7101 · 2026-12-19 (evaluation, Issue #4)

An extra outside the #4 order. Paired with every other seed-7101 run. Development phase only.

| Checkpoint | Success (95% Wilson) | Knife lifted → placed → fork reached → success | Open-loop action error |
|---|---|---|---:|
| **π0.5 v2 20k** · [`cutlery-pi05-baseline-v2-pretrained-20k@aa1633b`](https://huggingface.co/pai26NTUteam1/cutlery-pi05-baseline-v2-pretrained-20k/tree/aa1633b001e00dbb6ed7ffe32d9d9d02e0b35375) (20k × batch 8, expert-only fine-tune from `lerobot/pi05_base@22c30e5`, chunk 50 / 8 executed) | **1/50 = 2% [0, 11]** | 3 → 2 → 2 → 1 | 2.6% |
| π0.5 p1 · `@d752df5` | 0/50 | 0 → 0 → 0 → 0 | 52% |
| ACT v2 120k · `@a8496b1` | 25/50 | 48 → 47 → 47 → 25 | |

- **The interface is fixed and the motion is smooth.** The hand moves 1.5 cm per diagnostic sample (π0.5 p1: 6 cm). It makes 68 empty closes in 50 episodes (π0.5 p1: 11,879).
- **It reaches but does not grasp.** The hand comes within 5 cm of the knife in 27/50 episodes, by 4.1 s (median; ACT: 50/50, 5.1 s). It is directly over the knife (xy < 3 cm) in 28 of its 47 knife misses, but it closes a median of once per episode and lifts the knife in only 3. Its reach follows the knife's position only partly (slope of hand x on knife x 0.37, of y on y 0.55; ACT 1.1 and 1.06).
- It fits its training data offline (2.6%) but not closed-loop. 20k × batch 8 is 160k samples, against ACT's 1.9M (120k × 16). Under-training is the first candidate; that is for the policy owner.

Runs: `v2_pi05_20k` · config `configs/experiments/v2_pi05_20k_development.yaml` · manifest [`runs/v2_pi05_20k`](runs/v2_pi05_20k/manifest.json) · `--diagnose`; smoke 0/3. GlowsAI L40S, 2026-12-19 08:32–09:31 UTC. Patched Transformers `dcddb97`. Tables: [`failure_modes.md`](failure_modes.md), [`geometry/reach_geometry.md`](geometry/reach_geometry.md).
