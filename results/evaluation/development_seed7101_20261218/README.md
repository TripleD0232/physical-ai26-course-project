# Development evaluation, seed 7101 · 2026-12-18 (evaluation, Issue #4)

First simulator results for the four handed-over checkpoints. Development phase only: seed 7101, 50 episodes per checkpoint, official `eval/cutlery_arrangement_eval.py` (40 s). Held-out seeds 9101/9102 were not touched.

## Results

| Checkpoint | Training data | Success (95% Wilson) | Where it breaks |
|---|---|---|---|
| Diffusion v2 · [`cutlery-diffusion-baseline-v2-full@8aa7ad3`](https://huggingface.co/pai26NTUteam1/cutlery-diffusion-baseline-v2-full/tree/8aa7ad32c7cb523c59085ade27306285a0b6b11b), 100k steps | train_v2@dd98947, 101 ep. | **0/50 = 0% [0, 7]** | no contact with the knife in 37/50; when it misses, it plays out the rest of the motion empty-handed |
| Diffusion p1 · [`cutlery-diffusion-p1-development@6ebf144`](https://huggingface.co/pai26NTUteam1/cutlery-diffusion-p1-development/tree/6ebf144629ffda373a69859e955dc644f456a3fd), 100k | p1@1032924, 53 ep. | **8/50 = 16% [8, 29]** | grasps the knife only near the middle of its x range: knife lifted 15/25 within ~1.7 cm of x = 6.95, 1/25 further out |
| ACT p1 · [`cutlery-act-p1-development@70356fb`](https://huggingface.co/pai26NTUteam1/cutlery-act-p1-development/tree/70356fb69d509bbc5d517bace7bb448f42a9f448), 40k | p1, 53 ep. | **2/50 = 4% [1, 13]** | places the knife in 22/50, then stops above the knife target and never starts the fork |
| π0.5 p1 · `cutlery-pi05-p1-development@d752df5`, 8k | p1, 53 ep. | **not run** | blocked: its tokenizer step loads the gated `google/paligemma-3b-pt-224` (HTTP 403 for our token) |

![How far each episode got](figures/progress.png)

- **Diffusion p1 beat Diffusion v2 on the same 50 episodes**: paired, 8 vs 0 discordant, exact McNemar p = 0.008 ([`analyze/diffusion_p1_vs_v2_paired`](analyze/diffusion_p1_vs_v2_paired/summary.md)). Configs and normalizers of the two are identical; v2 saw each frame ~1.4 times (100k × batch 2 / 146k frames) against ~2.6 for p1. Under-training is the leading hypothesis, not data quality.
- **ACT vs Diffusion p1**: −12 pp, McNemar p = 0.11 (not significant at 50 episodes).
- No success in any lighting bin or wording form beyond what the table shows; wording cannot matter for Diffusion or ACT (no text input). The p1 Diffusion split 7/24 (name) vs 1/26 (color), p = 0.02, is chance among ~10 splits. Per-cell and per-bin tables are in [`analyze/`](analyze/).

## Failure modes

Stages come from `scripts/team/diagnose_rollout.py` (runs `scripts/rollout.py` unchanged and records object poses, the gripper-centre (TCP) path every 0.5 s and the first/last front-camera frame). Full tables: [`failure_modes.md`](failure_modes.md).

![Gripper paths](figures/tcp_paths.png)

1. **Common to every checkpoint: the second subtask and recovery.** The fork was placed only in the 10 successful episodes out of 150. No checkpoint ever re-grasped after a miss.
2. **Diffusion: imprecise knife grasp, then open-loop continuation.** In 36 of 42 p1 failures the gripper ends at the fork target holding nothing (it ran through the demonstrated motion). Closest TCP-to-knife distance in failures: median 6.8 cm (quartiles 3.7–8.7) against 0.9–3.1 cm in successes. The grasp point does not follow the knife across x: knife lifted 14/21 in the middle x column, 2/29 in the outer columns (figure below; near-vs-far half split Fisher p = 3e-5, chosen after looking, so confirm on a second seed).
3. **ACT: stalls after the knife.** In the 20 failures where ACT placed the knife, the gripper hovers above the knife target (x ≈ +0.105 m from the plate, ~9 cm up) until time-out; fork never reached in 45/48 failures. ACT's knife pick does not depend on knife x (11/25 near, 15/25 far). It is also slow: first object moves at a median 13.2 s (demonstrations: 6.0 s).
4. **v2 Diffusion**: like p1 Diffusion but weaker (knife lifted 7/50).

![Knife lifted by start cell](figures/knife_progress_by_cell.png)

Example frames: [`frames/`](frames/) (a success, an empty-handed failure, ACT stalled above the knife target, start-frame render ghosting).

## Why (what the data contain)

- The policies learned the demonstrations: replaying a recorded training episode offline, normalized action error is 2.2% (Diffusion v2) and 4.0% (ACT). The failures are closed-loop.
- **All 101 train_v2 demonstrations are the same script**: knife first in 101/101 (lift at 6.0 s), fork at 18.0 s, exactly 4 gripper toggles, every episode 1445 frames = 24.08 s. No missed grasp, retry, pause, other order or other speed exists in the data, so the policies never saw how to recover, and the time-structured transition knife → fork is all they know.
- Evaluation fidelity was checked: observation/action shapes, robot start pose and control settings match training; the camera maps world to pixels identically in training and evaluation (−523 vs −539 px/m, r = −0.99 both). A **1-env control** (training was recorded with 1 env; these runs used 4) gave the same outcomes on the same 7 episodes (0/7 vs 0/7, [`analyze/v2_diffusion_1env_control`](analyze/v2_diffusion_1env_control/summary.md)). Start frames after a reset show render ghosting in both 1- and 4-env runs that the training frame 0 does not; outcomes did not change, but it is noted as a limitation.

## Data recommendations (prioritized; the request Issue has counts and owners)

1. Recovery and re-grasp demonstrations (missed or slipped grasp → re-open → re-align → grasp), knife and fork.
2. Second-subtask starts: knife already in its square, fork to place.
3. Fork-first order (sequence variant, ready).
4. Speed / timing / carry-height variation (trajectory variant), so a timed replay no longer fits the data.
5. Knife at the x edges of its area (6.90–6.93, 6.97–7.00) for Diffusion's grasp precision.
6. Teleop from every member (natural corrections).

Not requested: more of the identical script, lighting, wording.

## Runs and reproduction

| Label | Config | Manifest | Notes |
|---|---|---|---|
| v2_diffusion | `configs/experiments/baseline_standard_development.yaml` | [`runs/v2_diffusion`](runs/v2_diffusion/manifest.json) | 4 env; diagnostics from the first wrapper version (hand origin, no TCP path or frames; stages re-derived from object motion) |
| p1_diffusion | `configs/experiments/p1_diffusion_development.yaml` | [`runs/p1_diffusion`](runs/p1_diffusion/manifest.json) | 4 env |
| p1_act | `configs/experiments/p1_act_development.yaml` | [`runs/p1_act`](runs/p1_act/manifest.json) | 4 env; shared the GPU with the control (timing only) |
| v2_diffusion_1env_control | `configs/experiments/v2_diffusion_1env_control_development.yaml` | [`runs/v2_diffusion_1env_control`](runs/v2_diffusion_1env_control/manifest.json) | 1 env; stopped by its 45-min cap after 7 of 12 episodes |
| p1_pi05 (blocked) | `configs/experiments/p1_pi05_development.yaml` | [`runs/p1_pi05_smoke_blocked`](runs/p1_pi05_smoke_blocked/manifest.json) | 403 on the gated tokenizer repo |

Hardware: GlowsAI L40S (driver 580.126.09), Isaac Sim 5.1.0 image, 2026-12-17 16:48 – 21:31 UTC, ≈4.7 h ≈ 3.9 credits (0.83/h). Each run folder holds the manifest (code SHA, eval-file SHA-256, checkpoint file hashes, versions), the rollout log, the diagnostics and the console tail.

```bash
# simulator shell
python scripts/team/evaluate.py configs/experiments/p1_diffusion_development.yaml --diagnose
# general shell
uv run python scripts/team/analyze.py configs/experiments/p1_diffusion_development.yaml --manifest p1_diffusion=<manifest> --store stores/cutlery_baseline_std_20261216_p1
uv run python scripts/team/failure_modes.py --manifest p1_diffusion=<manifest> --out <dir>
uv run python -m scripts.team.failure_figures --manifest p1_diffusion=<manifest> --out <dir>/figures
```

To run π0.5: accept the licence at https://huggingface.co/google/paligemma-3b-pt-224 with the account whose token the instance uses, install the patched Transformers (`dcddb970176382c0fcf4521b0c0e6fc15894dfe0`) into `.venv-sim`, then `evaluate.py configs/experiments/p1_pi05_development.yaml --smoke 3 --diagnose` and the full run.

## Limitations

- One development seed and 50 episodes per checkpoint; the near/far knife split was chosen after looking.
- Failure stages come from poses and the TCP path, not video review; thresholds: reach 5 cm (TCP), lift 3 cm, move 1 cm.
- The v2 diagnostics predate the TCP fix, so its reach/no-reach split uses object motion only.
- π0.5 not evaluated.
