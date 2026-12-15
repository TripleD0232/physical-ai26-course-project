# Bootstrap verification record · 2026-12-15

Owner: data. Status labels: **read** = source inspection only; **run** = executed, with its outcome below.

## Code and environment

| Item | Value |
|---|---|
| Team fork | https://github.com/TripleD0232/physical-ai26-course-project (default branch `main`) |
| Course repository | https://github.com/HCIS-lab/physical-ai26-course-project, remote `upstream`, fetch only |
| Base | course `main` = `60e3e6ec4c347115e1da25fcbc75410c79f1bafd` (2026-12-13, PR #4 "control consistency and seeding") |
| Shared branch | `feat/shared-collection`; commits listed in the PR |
| Isaac Lab submodule | `4df6560e187f2cc66685b41b21b259f4485d0c22` |
| Simulator environment (run, lab workstation, RTX 3090 24 GB, driver 580, Ubuntu 24.04, glibc 2.39) | `make install-sim` exit 0 in 13 min 33 s. Import check: isaacsim 5.1.0.0, isaaclab 0.54.3, leisaac 0.4.0 (git `24d3bcd3`), lerobot 0.4.4, simulator 0.3.0, torch 2.7.0+cu128, numpy 1.26.0, `torch.cuda.is_available()` True. No sudo was needed; every host library check passed. |
| General environment (run, control machine without GPU work) | `uv sync` (the `make install-gen` steps without the ffmpeg check, since ffmpeg is absent there) exit 0 in 4 min 35 s, `.venv` 7.4 GB. python 3.11.17, torch 2.7.0, torchvision 0.22.0, lerobot 0.4.4, data-verification 0.1.0, rdflib 7.6.0, pyshacl 0.40.1, PyYAML 6.0 |

## Traced collection lifecycle (read, `scripts/datagen/generate.py` on this branch)

1. Arguments are parsed. The **team selector validates `--scripted_policy` / params (line 82) before `AppLauncher` starts Isaac Sim (line 89).**
2. `TASK_REGISTRY[task]` → `(StateMachineClass, "keyboard")` (line 318). `parse_env_cfg`, `use_teleop_device`, then `env_cfg.seed = --seed or int(time.time())`.
3. `_configure_env_cfg` removes `time_out` and `success`. With `--record` it installs an all-false `success` term, and `auto_terminate` later swaps in the per-env mask the recorder reads at reset.
4. `gym.make(task)`, the recorder is replaced by the repository's `LeRobotRecorderManager` (all envs, verification columns), `env.initialize()`.
5. `sm = sm_factory()` (line 354; `SMClass` itself by default), `sm.setup(env)`, `env.reset()`, `sm.reset()`.
6. Each step: `sm.pre_step(env)`, `actions = sm.get_action(env)`, `env.step(actions)`, `sm.advance()` (lines 479–482). If a task object is below z = 0, the generator sets `sm._episode_done = True` (line 492).
7. At episode end: `success_mask = sm.success_mask(env)` (or the `--accept_on` override, line 258) → `auto_terminate(env, mask)` → `env.reset()` exports successful episodes and drops failed ones → `sm.reset()`.
8. Ctrl+C or the end: `recorder_manager.finalize()` (line 511). A `kill -9` leaves an unreadable dataset.

The recorder writes one frame per `env.step` at 60 fps and skips the first 5 steps after each reset (leisaac `_skip_frames = 5`). Datasets go to `HF_LEROBOT_HOME/<repo_id>`, which is `datasets/<repo_id>` in the simulator shell. An existing folder raises `FileExistsError` unless `--resume` is given.

## Discrepancies found (read)

| # | Finding | Effect | Owner / action |
|---|---|---|---|
| 1 | Course collection ranges ≠ evaluation ranges. Knife start x 6.75–6.85 vs 6.90–7.00 and y 3.00–3.10 vs 3.10–3.20. Fork x 7.12–7.15 vs 7.00–7.10. Light 4500–5500 / 5300–5900 K vs 2500–8000 / 3000–6500 K. Color wording 1% vs 50%. | Default data never covers the evaluation starts. | **Resolved:** team decision, task config aligned, guarded by `tests/team/test_collection_matches_eval.py`. |
| 2 | The state machine's success check (within 15 cm of the plate, correct side) is looser than the task and evaluation success term (inside a 10 × 10 cm square centred 12 cm from the plate). | The default generator may save episodes that the evaluation would count as failures. | Data: `--attempt_log` records both checks, and `--accept_on task` saves only official successes. Pilot measures the gap (below). |
| 3 | Comments in `cutlery_arrangement.py` say "fork first", but `_PICK_ORDER = (knife, fork)`. Places at ±0.10 m from the plate in x, inside the official squares (0.07–0.17 m). | Sequence-variation owner must start from the actual order: knife first. | Sequence variant |
| 4 | During collection, object starts come from torch's global generator, which the state machine's grasp-yaw jitter also uses. Light and wording use private seeded generators. | Starts are reproducible per seed only while policies draw identically and fall-aborts match. | Variants use `EpisodeRng`; compare recorded first-frame factors, never assume paired starts. |
| 5 | `generate.py` / `teleop.py` default seed is `int(time.time())`. Rollout default is 42, and the eval file calls `configure_seed(42)` on import. | Runs without `--seed` cannot be reproduced. | All: always pass `--seed`. |
| 6 | `--num_demos` counts attempts in `generate.py` but saved episodes in `teleop.py` (0 = unlimited). With `--resume`, saved episodes count toward it. | Wrong batch sizes. | Teleop guide updated. |
| 7 | Teleop: only N and R are bound in this repository; B is in leisaac and unverified here. `franka_keyboard.py` A/D signs are opposite to its own on-screen table. | Operator confusion. | Teleop guide updated: tap A and D first and trust the window. |
| 8 | `rollout.py --eval_rounds` defaults to 0 (unlimited, no success rate). Aborted (R) episodes stay in the denominator. | Ungraded or skewed evaluation runs. | Evaluation |
| 9 | `lerobot-edit-dataset` without `--new_repo_id` moves the source to `<dir>_old`. `push_to_hub` is public by default. | Data loss or premature publication. | Data |
| 10 | The course test `tests/test_rollout_comparison.py::test_rollout_writes_log_after_each_reset` fails on course `main` `60e3e6e`: it searches `scripts/rollout.py` for a code string that is not there. | Pre-existing; not caused by team changes. | Reported upstream by the coordinator (optional). |

Full flag tables and command checks: [cli_verification_2026-12-15.md](cli_verification_2026-12-15.md). LeRobot 0.4.4 / leisaac API signatures: [lerobot_leisaac_apis_2026-12-15.md](lerobot_leisaac_apis_2026-12-15.md).

## Tests (run)

| Command | Where | Outcome |
|---|---|---|
| `make test-team` | general env, this branch | 49 passed (selector, configs, task-vs-eval alignment) |
| `make test` (course suite) | general env, course `main` | 134 passed, 2 failed: `test_episode_buffers…` (libtorchcodec needs ffmpeg, absent on that machine: environmental) and `test_rollout_writes_log_after_each_reset` (pre-existing, #10) |
| `make test` (course suite) | general env, this branch | 134 passed, the same 2 failures as course `main`. One course expectation (cutlery wording weights 0.99/0.01) was updated to the team decision; every other assertion is unchanged. |
| Bad choices to `generate.py` in the simulator shell: unknown name, bad params, dev policy without opt-in, wrong task, params on the original | simulator env | 5 of 5 exit 2 with an argparse error in 0.2–0.3 s, before Isaac Sim starts |

## Pilot (run)

Headless, one env, `--record --use_lerobot_recorder --attempt_log`, commit `9b3163e`, on a lab workstation (RTX 3090) shared with another user's CPU-heavy jobs (load average about 50 on 10 cores).

| Arm | Command (abridged) | Attempts | Saved | Official success | Wall time |
|---|---|---|---|---|---|
| course original | `generate.py --task …Cutlery… --num_demos 10 --seed 1001 … --lerobot_dataset_repo_id pai_pilot/cutlery_original_s1001` | 10 | 4 | 4 (no saved episode failed the official check) | 40.5 min |
| `selector_example` | the same plus `--scripted_policy selector_example` | 10 | 4 | 4 | 38.1 min |

- **Equivalence (run):**
  - The two arms succeeded on the same attempts: 2, 6, 8 and 10.
  - The 4 paired saved episodes have identical first-frame object positions, light, task text and frame counts.
  - The first 30 actions differ by at most 0.0.
- **Dataset (run):**
  - LeRobot reopen: v3.0, 60 fps, 4 episodes × 1445 frames (the 1450 steps minus the 5 skipped after reset).
  - Two cameras, `observation.images.wrist` and `observation.images.front`, 480×640. First and last frames decode and are not blank.
  - Custom columns present: `object_position.{fork,knife}`, `lighting.rect_light`, `object_color.{fork,knife}`.
  - Both task phrasings occur.
- **QA (run):** `scripts/team/validate_dataset.py`, on the stacked PR, accepted 4/4. The official success recomputed from the last frames is 4/4. The attempt log reconciles: 4 accepted attempts = 4 episodes.
- **Store (run):** `store.py ingest` in the general env wrote a store with 4 episodes in 4.5 s; a count query returns 4.
- **Video decoding in the simulator shell:** the shell pins `torchcodec==0.10.0` with `torch==2.7.0`, and torchcodec fails to load there (undefined `c10_cuda_check_implementation`). Decode with `video_backend="pyav"` in that shell, or use the general env, whose torchcodec 0.5 matches torch 2.7.

### Follow-up runs on an idle workstation (RTX 3080 Ti), stacked PR code

| Run | Policy | Starts | Attempts | Official success | Time per attempt |
|---|---|---|---|---|---|
| 4 envs × 2 rounds, seed 3001 | course original | standard (= evaluation) | 8 | 5 | 98 s (one env: about 122 s) |
| `collect.py` smoke, seed 2001 | course original | knife x 6.90–6.93, y 3.17–3.20 | 4 | 0 | 122 s |
| phase probe, 2 envs, seed 2001 | course original (dev probe) | same far-knife box | 4 | 0 | — |
| reach-fix trial, 2 envs, seed 2001 (same starts as the probe) | lift pulled back to y ≤ 3.06 (dev only) | same far-knife box | 4 | **4** | — |

- **The course policy fails when the knife starts far from the robot.**
  - With known starts, every success had the knife at y ≤ 3.146 and every failure at y ≥ 3.168.
  - The phase probe shows why. The straight-up lift puts the gripper about 0.77 m out from the base at 1.05 m height, the Franka's reach limit. From there the arm cannot follow the move to the plate: it sinks to z ≈ 0.77 m, stalls near y 3.0 and drops the knife on the plate. The fork phase then starts from that pose, and the gripper closes 3–11 cm from the fork.
  - The evaluation samples the knife's y uniformly in 3.10–3.20, so about 40% of evaluation starts are in this region.
- **Throughput is CPU-bound:** 4 envs use 5.5 GB of GPU memory at about 11% utilization, and the per-attempt time drops only from about 122 s to 98 s.
- **The tmux environment can block the renderer:** the first smoke run hung because a tmux server started from a Conda shell passed `__EGL_VENDOR_LIBRARY_DIRS`, and Isaac Sim's Vulkan driver failed with `ERROR_INCOMPATIBLE_DRIVER`. This is now documented in the teleop guide.

## Remaining blockers and owners

- Shared Hugging Face organization and per-contributor dataset destinations: coordinator (human step). Until then, batches stay local.
- W&B team and project: policy owner.
- GPU and desktop inventory for teleop (RTX with 16 GB or more, a desktop session) and GlowsAI rates and spending approver: coordinator.
- NTU-specific rules (AI use, group ID, presentation, cutoff): coordinator.
- Targeted-range override for `generate.py` (needed by Dec 18): data.
