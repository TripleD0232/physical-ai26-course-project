# Policy learning

Choose the common architecture and training method independently. Own training configuration, wrapper, W&B logging and checkpoints.

## Start and ownership

Read AGENTS.md, team/PROJECT.md, team/OWNERSHIP.md, team/INTERFACES.md, both protocols, TIMELINE.md and TELEOP_GUIDE.md. Refresh your approved Issue and progress. Complete your own ten successful teleop episodes separately.

Use the paths assigned in OWNERSHIP.md. Own your module tests and evidence.

**Inputs and dependencies** — Verified rollout contract, pinned curated dataset, approved compute and training copy.

## Implementation order

1. Choose an architecture compatible with the pinned rollout loader and available hardware. Explain tradeoffs and communicate preprocessing, memory and horizon requirements early.
2. Verify general-shell training flags and local dataset root behavior. Download the exact revision. Confirm features and processors. Use a fresh output directory and verify W&B run visibility without exposing credentials.
3. Benchmark memory and steps per second on a short run. Estimate full run hours and cost. Agree on a comparable update budget, seed strategy and checkpoint rule before comparison.
4. Train the original baseline first. Release a usable development checkpoint promptly. Apply the locked recipe to both expansions and record deviations. Keep optional tuning separate from held-out results.

## Pilot and acceptance

On a tiny valid dataset obtain finite loss, save and reload model, config and processors, and check finite eight-value actions with the rollout adapter. Confirm a clean pinned download and matching policy type. Report loader or memory failures immediately.

## Decisions and delivery

Handle local implementation and debugging independently. Coordinate contract or experimental changes with affected owners. Escalate blockers with evidence, alternatives and a recommendation. Respect approved cost and runtime limits.

Publish HF model repo and SHA, W&B link, curves, resolved training settings, processor details, timing and manifest to evaluation. Provide report-ready architecture and optimization notes.

Update `team/progress/policy_learning.md` and the Issue with actual evidence, pending checks and next recipient.

The local Diffusion pilot template uses PyAV and offline W&B logging. Set `wandb.mode: online` in an approved local copy to stream to the team project.

## Glows.ai deployment on one RTX 4090

Use the curated 101-episode `pai26NTUteam1/cutlery_baseline_train_v2` at `dd9894794ee991da07b33cc9d3772563d466d18d`. Start with Diffusion. The ACT template uses the overnight development recipe. The Glows π0.5 template follows the course RTX 4090 recipe at batch size 8 with BF16, gradient checkpointing and expert-only updates. Verify memory and throughput with a short batch-8 run on the target instance before choosing a full budget. π0.5 initializes the course architecture from scratch and trains its expert with the vision-language backbone frozen. Simulation and task-success measurement belong on the evaluation server.

### Before renting

1. Record the approved rate, rental start/end, credit ceiling, storage allocation and person responsible for release on Issue #3. Use the price quoted for the selected instance. Include setup, transfers, verification and idle time in the rental allowance. [Pricing](https://glows.ai/gpu-pricing)
2. Select a Linux GPU image with one RTX 4090, CUDA-capable driver, Python 3.11, ffmpeg, Git, tmux and GNU coreutils. Attach a writable **DataDrive at creation**. The tested checkpoint intervals retain approximately 30 GiB of Diffusion checkpoints, 2.4 GiB of ACT checkpoints, and 37 GiB of π0.5 checkpoints for the full recipes. Allow additional space for datasets, logs and transfers. Record the image and mount path. [Create an instance](https://docs.glows.ai/docs/create-new) · [Access and mount details](https://docs.glows.ai/docs/my-instance)
3. Use the SSH command shown under **Access**. Confirm the row in `nvidia-smi` reports RTX 4090. Substitute your actual mount path below. The instance operator must release compute in the platform when work finishes or the rental deadline arrives. DataDrive survives release and has separate storage billing. [Storage and billing](https://docs.glows.ai/docs/faqs)

### Bootstrap the training shell

Run on the instance after approval. Set `CODE_SHA` to the reviewed Git commit containing these templates, recorded in the Issue. Use the same absolute mount path when recovering a rental.

```bash
export DRIVE=/datadrive
findmnt -M "$DRIVE" && df -h "$DRIVE"
nvidia-smi
git clone https://github.com/TripleD0232/physical-ai26-course-project.git
cd physical-ai26-course-project
git checkout --detach "${CODE_SHA:?set CODE_SHA to the reviewed commit}"
python3.11 -m venv .venv
.venv/bin/python -m pip install uv
.venv/bin/uv pip install --python .venv/bin/python \
  lerobot==0.4.4 torch==2.7.0 torchvision==0.22.0 torchcodec==0.5 \
  diffusers==0.35.2 av==15.1.0 huggingface-hub==0.35.3
.venv/bin/hf auth login
.venv/bin/hf auth whoami
.venv/bin/wandb login
export TRAIN_PY="$PWD/.venv/bin/python"
"$TRAIN_PY" -c 'import torch; print(torch.cuda.get_device_name(0))'
```

For π0.5, use a separate interpreter with the patched Transformers revision from the successful pilot. Accept the PaliGemma terms using the same Hugging Face account. Install the base packages in this environment too. [Gated tokenizer](https://huggingface.co/google/paligemma-3b-pt-224)

```bash
python3.11 -m venv .venv-pi05
export TRAIN_PY="$PWD/.venv-pi05/bin/python"
.venv/bin/uv pip install --python "$TRAIN_PY" \
  lerobot==0.4.4 torch==2.7.0 torchvision==0.22.0 torchcodec==0.5 av==15.1.0 \
  huggingface-hub==0.35.3 sentencepiece==0.2.3 'tokenizers>=0.21,<0.22' \
  'transformers @ https://github.com/huggingface/transformers/archive/dcddb970176382c0fcf4521b0c0e6fc15894dfe0.tar.gz'
```

### Run, monitor and recover

Select `diffusion`, `act` or `pi05`. The first acceptance run uses a copy with a unique name, 100 steps and save frequency 50. When publishing, also set a distinct smoke-test model destination (e.g. `pai26NTUteam1/cutlery-diffusion-baseline-v2-smoke`). Use a separately approved copy with the original step budget for full training. Fill in `status: approved`, the actual timezone-aware ISO rental start, approved minutes, hourly compute credits and total compute credit cap. Keep the same rental start across all jobs sharing one rental budget. For example, two jobs in a four-hour rental both use the same four-hour deadline. All three Glows templates stream training curves to the [pai26_ntu_team1 W&B project](https://wandb.ai/pai26_ntu_team1/pai26_ntu_team1). Log in privately with `wandb login` on the instance or inject `WANDB_API_KEY` through the platform secret mechanism available to your account. Keep login credentials out of DataDrive, YAML, tmux commands and Git.

```bash
POLICY=diffusion
mkdir -p "$DRIVE/configs"
CFG="$DRIVE/configs/${POLICY}-smoke.yaml"
cp -n "configs/experiments/glows_${POLICY}_training.yaml" "$CFG"
${EDITOR:-vi} "$CFG"
RUN_NAME=$("$TRAIN_PY" -c 'import sys,yaml; print(yaml.safe_load(open(sys.argv[1]))["name"])' "$CFG")
RUN="$DRIVE/outputs/train/$RUN_NAME"
"$TRAIN_PY" scripts/team/train.py --config "$CFG" --datadrive "$DRIVE" --dry-run
tmux new-session -d -s "$RUN_NAME" "$TRAIN_PY" "$PWD/scripts/team/train.py" --config "$CFG" --datadrive "$DRIVE"
tail -F "$RUN/console.log"
```

Open the URL in `$RUN/wandb-url.txt` after W&B initializes. The run workspace plots `train/loss` against Step, with learning rate, gradient norm and timing also logged. Logging occurs every 20 updates or more frequently for short checkpoint intervals. LeRobot persists the W&B run ID in each checkpoint and uses it when resuming. Share project access with teammates from W&B settings. Look for increasing steps, finite loss and a numbered checkpoint under `trainer/checkpoints`. A clean finish writes `verification.json` after a separate process reloads both processors and checks a real recorded observation. `training.yaml`, `code_sha`, `attempts.jsonl` and the trainer's resolved `train_config.json` identify the run. Record the environment with `"$TRAIN_PY" -m pip freeze > "$RUN/environment.txt"` when using a seeded venv. If CUDA is missing, check the image driver and GPU assignment. A missing private dataset usually requires `hf auth whoami` and team membership. A π0.5 tokenizer error requires gated access. A timeout leaves completed checkpoints on DataDrive.

After interruption, remount the original DataDrive, restore the recorded Git SHA and environment, and use the same config. For an approved replacement rental update the billing fields in the operator copy. The trainer takes its remaining time from the rental start and reserves two minutes for release. Record additional time for uploads or perform them from DataDrive after releasing compute. If interrupted before the first checkpoint, start an approved fresh run with a new name.

```bash
tmux new-session -d -s "$RUN_NAME" "$TRAIN_PY" "$PWD/scripts/team/train.py" --config "$CFG" --datadrive "$DRIVE" --resume
# Repeat final verification independently if needed
"$TRAIN_PY" scripts/team/train.py --config "$CFG" --datadrive "$DRIVE" --verify
```

### Deliver the checkpoint

Read `verification.json` and copy the verified `pretrained_model` directory with all processor files to the evaluation server, or publish to the assigned private HF model repository. For HF publication use a fresh authorized destination. The following uploads only the inference artifact, downloads a clean copy at the returned SHA, and compares every uploaded file. Run it with `RUN` and `MODEL_REPO` exported, using a login that can write to the destination.

```bash
export RUN MODEL_REPO
"$TRAIN_PY" - <<'PY'
import filecmp, json, os, tempfile
from pathlib import Path
from huggingface_hub import HfApi, snapshot_download
run = Path(os.environ["RUN"])
record = json.loads((run / "verification.json").read_text())
source = Path(record["checkpoint"])
repo = os.environ["MODEL_REPO"]
api = HfApi()
api.create_repo(repo, repo_type="model", private=True)
sha = api.upload_folder(repo_id=repo, folder_path=source).oid
with tempfile.TemporaryDirectory() as clean:
    files = Path(snapshot_download(repo, revision=sha, local_dir=clean))
    for item in source.rglob("*"):
        if item.is_file() and not filecmp.cmp(item, files / item.relative_to(source), shallow=False):
            raise ValueError(item)
(run / "model_release.json").write_text(json.dumps({"repo_id": repo, "revision": sha}, indent=2))
print(repo, sha)
PY
```

Give evaluation the model repo and SHA (or verified directory), policy type, dataset SHA, action horizon and environment revision. π0.5 needs the patched Transformers version on the evaluation server. Confirm artifacts are readable on DataDrive, release the instance via **My Instance**, then check the billing end time and post actual credits and checkpoint details on Issue #3.

### Instance disk with final private model export

On the running Glows container without DataDrive, store the approved YAML on the instance and give each run a fresh private team model destination. For example, assign `model_destination: pai26NTUteam1/cutlery-diffusion-v2-<run-name>`, substituting a unique run name. Give smoke tests their own destinations. Log in on the instance with an HF token that can create and write private models in the team. In the launch, resume and verify commands, use `--instance-disk /root/pai-work` in place of `--datadrive "$DRIVE"`. Monitor `/root/pai-work/outputs/train/$RUN_NAME`. The same approved credit and rental window apply.

After final action verification the wrapper uploads weights, `config.json`, `train_config.json` and inference processors, verifies their bytes against a pinned Hub revision and writes `model_release.json`. Share the SHA with evaluation. If upload was interrupted during the approved window, rerun `--verify` on the intact instance to finish publication. Allow time for transfer and confirm the receipt before releasing the GPU. Intermediate checkpoints and optimizer, scheduler and RNG state live on the instance disk and disappear at release. For exact training recovery, copy a complete training checkpoint and run metadata before release.

Evaluation can materialize any private release from its record on the destination server. Authenticate with team read access, set `MODEL_REPO` and `MODEL_SHA` from the receipt, and run:

```bash
.venv/bin/hf download "$MODEL_REPO" --repo-type model --revision "$MODEL_SHA" --local-dir "models/${MODEL_REPO##*/}/$MODEL_SHA"
```

Use the resulting directory as the course rollout checkpoint path and select the matching policy type. The p1 development models use 53 episodes. The current v2 Glows recipe uses 101 episodes.
