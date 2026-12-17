# Interface agreement

Shared base: branch `feat/shared-collection` on the team fork, built on course `main` at `60e3e6e`. "Verified" below means read in that source; "run" means executed, with the evidence linked. Details and file:line references are in [evidence/bootstrap_2026-12-15.md](evidence/bootstrap_2026-12-15.md).

## Course behavior documented in PDF §§4–5 (verified in source)

Simulator shell (`make launch-sim` or `source scripts/sim_env.sh`): `scripts/datagen/generate.py`, `scripts/teleop.py`, `scripts/rollout.py`. This shell sets `HF_LEROBOT_HOME=<repo>/datasets`, so `--lerobot_dataset_repo_id A/B` records to `datasets/A/B`. Recording from any other shell writes to the Hugging Face cache instead.

General shell (`make launch-gen` or `source .venv/bin/activate`): `lerobot-train`, `lerobot-dataset-viz`, `hf`, `uv run python scripts/store.py ingest|verify|compare|explore|query`, `make test`, `make test-team`.

Set `HF_USER`, `hf auth login` and `wandb login` again in each shell you use.

| Feature | Contract |
|---|---|
| observation.state | float32 (9,), seven arm positions in radians then two fingers in metres |
| observation.images.front and observation.images.wrist | each uint8 RGB HWC (480, 640, 3) |
| task | episode instruction string |
| action | float32 (8,), seven absolute joint position targets in radians then gripper −1 close or +1 open |
| object_position.<name> | float32 (3,) metres relative to environment origin, fork and knife, no fixed plate |
| lighting.rect_light | float32 (2,) intensity and color temperature |
| object_color.<name> and task_index | float32 RGB (3,) and int64 task reference |

Preserve recorder v3 metadata, features, video references, task mapping, 60 fps and five skipped reset steps (leisaac `_skip_frames = 5`). Policies only read `observation.*` and `action*` keys (lerobot `dataset_to_policy_features`), so the verification columns never reach a policy. Verify preprocessing and normalization with the checkpoint.

### Facts that change how we work

- **Conda breaks the simulator's renderer.** A Conda `__EGL_VENDOR_LIBRARY_DIRS` in the shell (also inherited by tmux sessions) makes Isaac Sim fail with `vkCreateInstance ... ERROR_INCOMPATIBLE_DRIVER` and then spin without rendering. Unset it before `source scripts/sim_env.sh` (team/TELEOP_GUIDE.md).
- **Standard collection now samples exactly what evaluation samples.** The course task config started both utensils in boxes that do not overlap the evaluation's, with narrower lighting and 1% color wording. By team decision on 2026-12-15 it now matches `eval/cutlery_arrangement_eval.py` (commit "Match cutlery collection randomization to the evaluation file"). `tests/team/test_collection_matches_eval.py` fails if the two files drift apart. The evaluation file itself is unchanged.
- **The state machine saves more than the official success check accepts.** The state machine's own check accepts a utensil anywhere within 15 cm of the plate on the correct side. The task's success term, which is the same as the evaluation file's, requires each utensil inside its 10 × 10 cm square centred 12 cm from the plate. By default `generate.py` saves by the state machine's check. `--attempt_log` records both checks. `--accept_on task` saves only officially successful attempts, and is recommended for team batches once the pilot confirms it (see the progress file).
- **Seeds.** `generate.py` and `teleop.py` default to `int(time.time())`, so always pass `--seed`. Rollout defaults to 42. During collection, the object starts come from torch's global generator, which the original state machine's grasp jitter also draws from. Starts are therefore reproducible per seed only while the policy and its fall-aborts match. Do not claim paired starts across methods; compare the first recorded `object_position.*` instead. Variants must draw their own randomness from `EpisodeRng`.
- **`--num_demos`.** In `generate.py` it counts attempts and must be greater than 0. In `teleop.py` it counts saved (N-pressed) episodes, and 0 means run until Ctrl+C. With `--resume`, episodes already saved count toward `--num_demos` in both scripts.
- **Teleop keys.** In this repo's code only N (save and reset) and R (discard and reset) are bound. B ("start control") is documented but handled in leisaac, so it is unverified here. `franka_keyboard.py` maps A to −y and D to +y in its own key frame, while its on-screen table and the docs say A +y, D −y. Trust what you see in the window.

## Team commands

Run from the repository root. Each invocation performs one stage. A config path given to a module must be a resolved, approved copy. Arbitrary YAML keys are never passed through as raw flags.

| Module | Status | Config directory | Input → output |
|---|---|---|---|
| `scripts/datagen/generate.py --scripted_policy … --attempt_log …` | **implemented** (data) | — | policy choice → raw dataset and attempt log |
| `scripts/team/collection_config.py <yaml…>` | **implemented** (data) | configs/collection | config → validation report |
| `scripts/team/collect.py <approved.yaml> [--num_envs N] [--dry-run]` | **implemented** (data) | configs/collection | approved config → generate.py runs per seed, SIGINT stop at target or cap, `outputs/collection/<name>/manifest.json` |
| `scripts/team/validate_dataset.py --dataset <dir> [--config <yaml>] [--attempt_log …]` | **implemented** (data) | configs/collection | recorded dataset (+ attempt logs) → per-episode QA records, official success recomputed with the plate where it ended |
| index_datasets | proposed (data) | configs/datasets | pinned sources and QA → episode catalog |
| build_dataset | implemented (data): `scripts/team/build_dataset.py` | configs/datasets/builds | pinned sources → merged, per-episode-verified HF dataset and lineage manifest; catalog in team/DATASETS.md |
| train | proposed (policy) | configs/experiments | pinned dataset → checkpoint, processors and W&B record |
| evaluate | proposed (evaluation) | configs/experiments | pinned checkpoint and phase → rollout JSONL |
| analyze | proposed (evaluation) | configs/experiments | dataset and specs, optionally rollout log → coverage, comparison and summaries |

Proposed modules use `python scripts/team/<module>.py --config <path>`; the implemented ones take the config path as their first argument. Teleop keeps the course GUI; record the equivalent collection metadata by hand. No wrapper depends on another owner's internals.

## YAML and records

- `name` is a descriptive unique config name. `status: template` blocks execution. Approved batch copies live in `configs/collection/batches/`, named after their `name`. Create an approved copy with `status: approved`, an `assignment` Issue reference (`#12`) and every stage-required value resolved. `scripts/team/collection_config.py` enforces this for collection configs: allowed fields, types, bounds, registered policy and parameters, seeds, caps, neutral collector ID (`collector_03`) and an `<org>/<batch>` destination. Use new copies for different stages or batches. Preserve prior inputs.
- Collection uses `policy`, `parameters`, `sampling`, `seeds`, `success_target`, `attempt_cap`, `minutes_cap`, `collector`, `destination` and `task`, plus optional `accept_on`. Standard sampling leaves targets empty. Targeting needs explicit bounds in environment-relative metres, an object and approved evidence. A targeted batch runs `generate.py --start_ranges '<json>'`: bounds in env-frame metres, the frame of `init_state` and of the recorded `object_position.<name>` columns, e.g. `{"knife": {"x": [6.90, 6.94]}}`. An axis that is left out keeps its standard range. Bounds must stay inside the standard (= evaluation) box, and boxes that cannot keep the 8 cm separation are rejected. Both checks happen before Isaac Sim starts. `python scripts/team/collection_config.py --start-ranges-arg <config>` prints the value for an approved targeted config. The attempt-log header records the bounds used (`simulator/datagen/start_ranges.py`). Parameters belong only to the selected policy.
- Dataset `sources` maps descriptive aliases to an immutable HF `repo_id` and `revision` plus `qa_manifest`. Each `selection` row names a source and a rule: explicit `episodes`, seeded `random` with a count, `all` for a frozen source, or `filtered` with criteria and a count. Never duplicate ancestry. The destination is a new HF dataset. LeRobot 0.4.4 `lerobot-edit-dataset` (delete_episodes, split, merge) and `dataset_tools.merge_datasets` keep custom columns declared in `info.json`. Always pass `--new_repo_id`; without it the source is moved to `<dir>_old`. Pushing is public by default.
- Experiment `dataset` and `checkpoint` use an HF repo ID and commit SHA. Fill the checkpoint after training, in a linked evaluation copy. Training needs `training`, `model_destination` and `wandb`. Coverage-only analysis needs the dataset and `specs`. Evaluation needs the matching policy type, checkpoint and `evaluation` settings. Comparison also needs `rollout_log` and the matching dataset and specs. Keep held-out settings reserved until the final runs.
- Proposed immutable `manifests/<stage>/<run_name>.json` records:
  - **All stages:** name, stage, assignment, status, code SHA, environment versions, resolved config, input manifest links, actual seeds, counts, times, hardware, credits, errors, evidence and output URIs with immutable revisions. Record unknowns explicitly and use fresh names. Link bulky logs externally.
  - **Collection** adds attempts, successes, rejections and the stop reason, using the `--attempt_log` JSONL.
  - **Curation** links the episode map.
  - **Training** adds the policy type, steps, processor files, checkpoint SHA and W&B run ID.
  - **Evaluation** adds the eval file revision, trial count, horizon, timeout, specs and log path.
  - Keep compact figures in `results/`.
- Episode identity is (source repo ID, commit SHA, source episode index). Map each output index through intermediate versions to its raw ancestry. With each record, store the collector, method, policy parameters, task, seed, code and config, first recorded factors, frames, duration and QA status.

## Scripted-policy selector (implemented)

Data owns the reviewed name-to-factory mapping `SCRIPTED_POLICIES` in `packages/simulator/src/simulator/datagen/selection.py`. The task stays fixed (`--task`).

```bash
# simulator shell; default and explicit original are identical
python scripts/datagen/generate.py --task HCIS-CutleryArrangement-SingleArm-v0 --num_demos 10 --seed 1001 \
  --device cuda --enable_cameras --headless --record --use_lerobot_recorder \
  --lerobot_dataset_repo_id <org>/<unique_batch> \
  --scripted_policy selector_example \
  --attempt_log outputs/collection/<unique_batch>.jsonl
```

- `--scripted_policy` omitted or `original_scripted` → `TASK_REGISTRY[task]` class, constructed as `SMClass()` exactly as before.
- `selector_example` → `variants/selector_example.py`. It delegates every hook to the original, exists only to exercise the selector and is never counted as a method.
- An unknown name, a policy not registered for the task, an unknown parameter or an out-of-range value is rejected with an argparse error before Isaac Sim starts.
- `--scripted_policy_params '{"lift_offset_m": 0.02}'` is validated against the registration's `ParamSpec`s (type, bounds, choices, required, default).
- `--accept_on state_machine|task|both` (default `state_machine`) and `--attempt_log <new file>` are optional. Without them, behavior is the course's.

**Writing a variant.** Copy `variants/selector_example.py`. It lists every hook in the order `generate.py` calls it. Keep the hooks you don't change as plain delegation and change one thing. Take parameters as keyword arguments in `__init__`. Draw your own randomness from `variants/episode_rng.py`, and return sampled values from `episode_info()` so they appear in the attempt log. Batching: all envs run in lockstep with one episode clock, and `get_action` returns `(num_envs, 8)` on `env.device`. Shared code owns the environment, sampling, cameras, success validation, recorder, bounds and shutdown.

**Testing before registration.** `export PAI_ALLOW_DEV_POLICY=1`, then `--scripted_policy dev:simulator.datagen.state_machine.variants.<module>:<Class>`. Only classes in the variants package are accepted. Parameters pass unvalidated, and the attempt log marks the run `registered: false`, so it never counts toward a quota. Put unit tests in `tests/team/test_<module>.py`; they must run without Isaac Sim (`make test-team`).

**Requesting registration.** Open a PR that touches only your owned files. In it, give the data owner the name, factory, each parameter's kind, bounds and default with units, your tests, and a pilot attempt log. Data adds the `SCRIPTED_POLICIES` entry in a separate reviewed commit. No contributor edits the shared lookup.

## Bootstrap verification record

See [evidence/bootstrap_2026-12-15.md](evidence/bootstrap_2026-12-15.md) for the code SHA, versions, verified commands by shell, API signatures, test outcomes, pilot results and the remaining blockers with their owners.
