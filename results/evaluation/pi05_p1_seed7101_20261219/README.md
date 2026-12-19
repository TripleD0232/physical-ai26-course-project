# π0.5 p1, development seed 7101 · 2026-12-19 (evaluation, Issue #4)

The fourth p1 checkpoint from the [first report](../development_seed7101_20261218/README.md), blocked there by the gated PaliGemma tokenizer. Unblocked once the licence was accepted on 19 Dec. Same seed and 50 episodes as the other p1 runs, so the comparison is paired. Development phase only.

## Result

| Checkpoint | Training | Success (95% Wilson) | Knife lifted | Open-loop action error |
|---|---|---|---|---:|
| **π0.5 p1** · [`cutlery-pi05-p1-development@d752df5`](https://huggingface.co/pai26NTUteam1/cutlery-pi05-p1-development/tree/d752df5cc5ef3bea5c842482a0694ecdc6c83433) | 8k updates, p1 (53 ep.), chunk 50 / 50 executed | **0/50 = 0% [0, 7]** | 0/50 | **52%** |
| Diffusion p1 · `@6ebf144` | 100k, p1 | 8/50 = 16% [8, 29] | 16/50 | |
| ACT p1 · `@70356fb` | p1 | 2/50 = 4% [1, 14] | | 4.0% |
| *π0.5 v2 20k* · `cutlery-pi05-baseline-v2-pretrained-20k@aa1633b` | 20k × batch 8, train_v2, chunk 50 / 8 executed | *not run (no handoff yet)* | | **2.6%** |

Open-loop action error is the mean absolute error between predicted and recorded actions, divided by each dimension's range. It is measured on 400 frames of two recorded training episodes (0 and 10), with the checkpoint fed the recorded observations. Diffusion v2 scores 1.5–2.2% on the same check.

## What happened

- **The policy does not reproduce its own training data.** 52% open-loop error on its own training episodes (p1), against 2–4% for every other checkpoint. In the rollouts the hand moves about 6 cm between diagnostic samples (Diffusion p1: 1.3 cm). It never comes within 5 cm of the knife in 49/50 episodes (median closest approach 15 cm). The gripper closes on nothing ~200 times per episode. No object was lifted in any episode ([`failure_modes.md`](failure_modes.md)).
- **The loading is not the cause.** All 812 tensors of `model.safetensors` load unchanged. LeRobot prints `Missing key(s) … embed_tokens.weight`, but that embedding is tied to `lm_head` (shared storage, equal to the checkpoint). The warning is harmless.
- **The newer π0.5 checkpoint does fit.** `cutlery-pi05-baseline-v2-pretrained-20k@aa1633b` (on the Hub since 19 Dec 02:44 UTC, no handoff yet) replays train_v2 episodes 0 and 10 with 2.8% and 2.4% error, in line with Diffusion. It also executes 8 of its 50 predicted steps, where p1 executed all 50. It is the π0.5 checkpoint worth a rollout.

![end frame, episode 0](frames/pi05_ep000_end.png)

## Runs and reproduction

- Run: `p1_pi05` · config `configs/experiments/p1_pi05_development.yaml` · manifest [`runs/p1_pi05`](runs/p1_pi05/manifest.json) · `--diagnose`; smoke 3/3 failed.
- Software: Transformers `dcddb97` (patched, required by LeRobot's π0.5) in `.venv-sim`.
- Hardware and time: GlowsAI L40S (driver 580.126.09), 2026-12-18 18:10–18:46 UTC for 50 episodes. Code `0a53388`.

```bash
python scripts/team/evaluate.py configs/experiments/p1_pi05_development.yaml --diagnose   # simulator shell, patched Transformers
D=results/evaluation/development_seed7101_20261218/runs
uv run python scripts/team/failure_modes.py --manifest pi05_p1=results/evaluation/pi05_p1_seed7101_20261219/runs/p1_pi05/manifest.json \
  --manifest p1_diffusion=$D/p1_diffusion/manifest.json --manifest p1_act=$D/p1_act/manifest.json \
  --manifest v2_200k=results/evaluation/v2_200k_seed7101_20261218/runs/v2_diffusion_200k/manifest.json --out results/evaluation/pi05_p1_seed7101_20261219
```

## Limitations

- The open-loop check covers 2 episodes × 400 frames per checkpoint. It shows fit, not closed-loop skill.
- Why p1 fit so poorly (8k updates only, or a training-side issue) is for the policy owner. Evaluation only shows that loading and inference are not the cause.
