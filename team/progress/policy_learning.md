# Policy learning · Issue #3

2026-12-16 · @ChanHungYu · branch `feat/policy-training` · [PR #14](https://github.com/TripleD0232/physical-ai26-course-project/pull/14) for review

Diffusion Policy predicts action sequences from two RGB cameras and the joint state. The pilot uses the LeRobot 0.4.4 diffusion preset with 2 observation steps, a 16-step prediction horizon and 8 executed actions per inference. Proposed smoke test: 100 updates, batch size 2, seed 42, final checkpoint. The comparative budget depends on measured throughput. Source checks: course revision `60e3e6e` (training guide and rollout adapter) and the 0.4.4 wheel (dataset revision forwarding, diffusion config, trainer and W&B flags).

The pilot input is the 53-episode first part, `pai26NTUteam1/cutlery_baseline_std_20261216_p1`. HF metadata for tag `v3.0` resolved to `1032924b207ee9b7f4e3f0a11b97eed2838eb5d0`. Data owns the curated baseline combining both parts.

## Verification

- `python3 scripts/team/train.py --config configs/experiments/baseline_pilot_training.yaml --dry-run` rendered the pinned command. The template exposes pending W&B settings and time cap. Execution requires an approved copy.
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q tests/team/test_train.py` passed all 12 policy tests, including subprocess status propagation with a fake trainer.
- The host lacks uv. A temporary Python 3.11 environment runs the same pytest suite directly. Its initial PyArrow required a newer NumPy, causing two Parquet tests to fail. No shared test edits.
- After installing the lockfile NumPy, pandas and PyArrow versions in the temporary environment, `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q tests/team` passed all 142 tests. Host Torch warned about its NumPy bridge in one selector test.
- Local hardware: Ubuntu 24.04, two RTX 3080 Ti GPUs, 12 GiB each, driver 565.57.01. Pilot uses one GPU. Available hours are unconfirmed.
- Training updates executed: 0. Credits spent: 0. No measured training time, loss, throughput, peak memory, checkpoint, W&B run, or teleop episodes from this work.

## Handoff

Policy owner: confirm W&B entity/project, visibility, pilot minutes and local GPU slot on #3. After approval, benchmark locally and verify checkpoint plus processors in a fresh process on a recorded observation (one finite 8-value action). Publish a checked model SHA for the separate evaluation server. Evaluation owns Isaac Sim rollout. Use a pinned curated dataset and agreed equal update budget for the full comparison.

## 2026-12-17 · local diffusion smoke test

GPU 0, RTX 3080 Ti, offline W&B, 30 approved local minutes, zero credits. The first attempt stopped after 31 seconds before update 1. TorchCodec reported no valid stream for the AV1 recordings. PyAV decoded a frame from all three camera files. A fresh run with `--dataset.video_backend=pyav --wandb.mode=offline` completed 100 updates at batch size 2 on the pinned p1 revision. All logged losses were finite (range 0.829–1.350, final 1.247). The progress bar reached step 100 in 11 seconds; wall time including data loading and checkpoint save was 38 seconds. Peak sampled device memory was 6,280 MiB at 2-second sampling intervals.

Reloaded the step-100 local checkpoint and both processors in a fresh process and decoded row 0 with PyAV. Diffusion inference returned a finite tensor of shape (1, 8). Local run directory: `outputs/train/diffusion_gpu0_pyav`. Offline logs and verification: `outputs/pilot-offline`. No HF model release or simulator evaluation.

### Additional local pilots and overnight development

ACT and π0.5 completed 100 updates each on the same pinned p1, with PyAV and offline W&B. ACT used batch 2, chunk size 100 and 8 actions per inference. Final loss was 6.067. π0.5 used batch 1, bfloat16, gradient checkpointing and expert-only training with the course architecture initialized from scratch. Final loss was 1.187. Loss scales differ across architectures. Both local step-100 checkpoints returned finite (1, 8) actions on row 0 after processor reload. No task success measured.

The isolated π0.5 environment used the patched Transformers revision dcddb970176382c0fcf4521b0c0e6fc15894dfe0. uv rejected an archive URL lacking an extension; the GitHub .tar.gz URL for that commit worked. π0.5's loader warned about a missing embedding name; safetensors metadata maps that name to the tied language-model head. All serialized tensors compared equal after reload. LeRobot omitted list-valued per-dimension loss from W&B and logged the scalar loss. Local evidence: `outputs/act-pilot` and `outputs/pi05-pilot`.

The owner approved one longer local development run with a four-hour hard cap. Started a fresh diffusion run on GPU 0 using p1 only, seed 42, batch 2, 100,000-update target and checkpoints every 10,000. Start 00:49:59 Taipei, Dec 17. Output and local completion report: `outputs/diffusion-night`. This is a development checkpoint for eventual server evaluation.

### Sequential overnight queue · Dec 17

The policy owner approved two additional local GPU 0 slots of up to one hour each after Diffusion. The detached session `act-then-pi05` waits for the Diffusion trainer to exit, runs ACT, checks its latest checkpoint, then runs π0.5 last and checks its latest checkpoint. Each slot caps training at 3,380 seconds and verification at 200 seconds within the hour. Both use the same pinned p1 dataset, seed 42, PyAV and offline W&B. These exploratory runs start from scratch and use different update budgets.

| Policy | Target updates | Batch | Checkpoint interval | Configuration |
|---|---:|---:|---:|---|
| ACT | 40,000 | 2 | 10,000 | Chunk 100, execute 8 actions |
| π0.5 | 8,000 | 1 | 2,000 | Expert-only, bfloat16, gradient checkpointing, patched Transformers from pilot |

Queue log and results are local under `outputs/night-queue`. Completion reporter posts the trainer exit, latest checkpoint and reload/action check to #3. At setup both jobs were queued and Diffusion was still training.

## Glows.ai single RTX 4090 pipeline · Dec 17

The three training templates now use the curated baseline v1 revision verified through the HF API (104 episodes). The policy handoff includes the Glows.ai instance setup, environment pins, operator budget, persistent storage, recovery and checkpoint delivery steps. Each template uses online W&B, the trainer's scalar metrics, and a run ID saved with the checkpoint. DataDrive holds the live URL, training state, logs and verified checkpoint metadata. Publication is a separate operator action.

Local verification: all 148 team tests passed, including mocked online launch and same-run resume. The existing host Torch/NumPy warning appeared in a selector test. A real two-update ACT rehearsal on the lab 3080 Ti restored training state from the step-1 checkpoint in the pinned LeRobot environment, completed step 2 and passed the recorded-action check. It used offline logging, the cached pilot dataset and a simulated 4090 hardware check. Glows hardware, provider release, online teammate visibility and full-baseline training remain to be exercised on deployment. No instance provisioned and zero cloud credits spent.

The owner selected `pai26_ntu_team1/pai26_ntu_team1` for online tracking. The team already existed. The policy owner created the project and verified a [six-update ACT loss curve](https://wandb.ai/pai26_ntu_team1/pai26_ntu_team1/runs/a3ca734381c7) on the local GPU. The first history query returned no rows. A subsequent API history read confirmed six finite `train/loss` values at steps 1 through 6. All three Glows templates now name this team and project. All 148 team tests passed.

## Private model releases and current baseline

The three verified local development checkpoints are available for the evaluation handoff in #4. Start with Diffusion for the rollout pipeline check.

| Policy type | Optimizer step | `n_action_steps` | Private pinned model |
|---|---:|---:|---|
| `diffusion` | 100,000 | 8 | [cutlery-diffusion-p1-development](https://huggingface.co/pai26NTUteam1/cutlery-diffusion-p1-development/tree/6ebf144629ffda373a69859e955dc644f456a3fd) |
| `act` | 40,000 | 8 | [cutlery-act-p1-development](https://huggingface.co/pai26NTUteam1/cutlery-act-p1-development/tree/70356fb69d509bbc5d517bace7bb448f42a9f448) |
| `pi05` | 8,000 | 50 | [cutlery-pi05-p1-development](https://huggingface.co/pai26NTUteam1/cutlery-pi05-p1-development/tree/d752df5cc5ef3bea5c842482a0694ecdc6c83433) |

Each used all 53 episodes (0–52) of [cutlery_baseline_std_20261216_p1](https://huggingface.co/datasets/pai26NTUteam1/cutlery_baseline_std_20261216_p1/tree/1032924b207ee9b7f4e3f0a11b97eed2838eb5d0) and LeRobot 0.4.4. Each rollout loader needs the policy config, weights and both processors. π0.5 used expert-only updates with a randomly initialized frozen backbone and the patched Transformers revision `dcddb970176382c0fcf4521b0c0e6fc15894dfe0`. Verified all three Hub revisions against their local files. A clean Diffusion download reloaded on CPU and returned eight finite actions on a recorded observation. Simulator success remains to be measured.

The pending Glows templates now pin the coordinator's v2 dataset (101 episodes). PR #14 supports instance-disk runs with a final-only private Hugging Face export after checkpoint verification. All 150 team tests passed, with the previously recorded host Torch/NumPy warning. No Glows training was started.

## 2026-12-19 · Training handoff and PR review

The pinned 101-episode v2 dataset produced [Diffusion at 200k](https://github.com/TripleD0232/physical-ai26-course-project/issues/4#issuecomment-7835632512), [T3 Diffusion at 60k and 120k](https://github.com/TripleD0232/physical-ai26-course-project/issues/4#issuecomment-7853513775), and [ACT at 120k and pretrained π0.5 at 20k](https://github.com/TripleD0232/physical-ai26-course-project/issues/4#issuecomment-7861960225). These runs used the team W&B project and verified private Hub checkpoints. T3 and pretrained π0.5 training state was also backed up to server 1007.

The local pilot now selects PyAV and explicitly uses offline W&B, matching the successful smoke test. Online mode remains available for approved local runs and required for Glows. Final private Hub exports include and verify `train_config.json`. Set a unique destination in the approved config before a Glows instance-disk run. The [v3 training handoff](https://github.com/TripleD0232/physical-ai26-course-project/issues/3#issuecomment-7864828082) records the episode-filtered Diffusion launcher and the proposed ACT comparison.
