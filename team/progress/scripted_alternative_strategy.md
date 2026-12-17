# Grasp variation · progress

## 2026-12-18 · Paired local developer pilot

[@derickkeat · Issue #7](https://github.com/TripleD0232/physical-ai26-course-project/issues/7#issuecomment-7811195816) · [PR #16 review](https://github.com/TripleD0232/physical-ai26-course-project/pull/16#issuecomment-7798175011)

The +25 mm knife grasp changed the contact location. Both policies succeeded on the same 15 of 16 starts. This small pilot shows no gain in success. Moving the grasp toward the robot also shortens the reach. I recommend the knife-only setting for grasp diversity, pending peer review. These developer runs do not count toward a quota.

| Starts | Seed | Policy | Attempts | State machine | Task | Saved | QA passed | Log elapsed (s) |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| Standard | 5601 | Original | 2 | 2 | 2 | 0 | — | 106.6 |
| Standard | 5601 | Knife +0 mm | 2 | 2 | 2 | 0 | — | 98.5 |
| Standard | 5602 | Original | 8 | 7 | 7 | 7 | 7 | 880.3 |
| Standard | 5602 | Knife +25 mm | 8 | 7 | 7 | 7 | 7 | 825.5 |
| Far knife | 5603 | Original | 8 | 8 | 8 | 8 | 8 | 870.0 |
| Far knife | 5603 | Knife +25 mm | 8 | 8 | 8 | 8 | 8 | 839.0 |

- Seed 5601 ran without recording. Both pairs had identical logged starts, final positions, success flags and step counts (1,450). The zero-offset unit test also checks actions across all phases.
- Seeds 5602 and 5603 matched by attempt, environment and logged start positions. Across the 15 jointly saved pairs, first recorded utensil coordinates differed by at most 0.015 mm. Task text, colors and lighting matched. The variant logged a knife-only world shift of (0, −0.025, 0) m. Wrist views at frames 320 and 468 show contact closer to the handle through lift on standard attempt 1 and far attempt 4 (knife y = 3.1997 m).
- Standard attempt 2 failed both times. The plate moved 383 mm with the original and 121 mm with the shift. The failed attempts have no recorded video, so the cause is unresolved. Neither run logged a fall abort.
- Mean final xy distance to the respective square center, measured from the final plate on jointly saved pairs (original → shifted), was 23.7 → 22.7 mm for the knife and 13.1 → 20.8 mm for the fork on standard starts. On far starts it was 28.3 → 23.7 mm and 15.2 → 16.9 mm respectively. These are descriptive results from one seed per distribution.
- **Review before training.** Waiting-fork motion was at most 1.9 mm, within the 20 mm QA limit. In both policies the placed knife subsequently moved over 20 mm in the same seven successes (one-based standard attempts 4, 5, 7 and far attempts 3, 5, 7, 8). This later movement is report-only. In standard attempt 5, front frame 1137 shows the knife tipping nearly upright during the fork lift. Flag these pairs for the coordinator. Keep raw episodes and QA decisions unchanged.

### Paired camera frames

The original is on the left and the +25 mm knife grasp is on the right. The lower panels show the wrist camera. Compare the blade visible above the fingers at [grasp on standard attempt 1](../../results/grasp_variation/standard_grasp.jpg) and [lift on far attempt 4](../../results/grasp_variation/far_lift.jpg).

In the front views below, the orange knife tips up as the gripper lifts the pink fork on standard attempt 5. Both episodes still pass the final placement check.

![Knife tipping nearly upright during the fork lift under both policies](../../results/grasp_variation/fork_lift.jpg)

### Reproduction and evidence

Local clean merge `36e5c8708ea38ecf4a9bf95d26bfdad27a597797` combines variant `a66fce9` with main `617c7e7`. Team tests passed (277). Arch Linux, RTX 3060 12 GB, NVIDIA 580.196.11, Isaac Sim 5.1, Python 3.11.18, zero cloud credits. The driver change restored the seed 1001 headless smoke test (1/1). The earlier seed 2001 far check (3/4 saved, 3/3 passed the earlier QA) is separate.

Use the simulator shell with this checkout's `packages/simulator/src` first on `PYTHONPATH`. Each attempt log header preserves the full argument list. Use fresh output names for repeats.

- Common command `python scripts/datagen/generate.py --task HCIS-CutleryArrangement-SingleArm-v0 --num_envs 2 --device cuda --enable_cameras --headless --num_demos N --seed SEED --attempt_log outputs/collection/NAME.jsonl` with N and SEED from the table.
- Select `--scripted_policy original_scripted` or set `PAI_ALLOW_DEV_POLICY=1` and pass `--scripted_policy dev:simulator.datagen.state_machine.variants.grasp_variation:GraspVariationStateMachine --scripted_policy_params '{"utensil":"knife","local_handle_offset_m":0.025}'` (0.0 for seed 5601).
- For 5602 and 5603 add `--record --use_lerobot_recorder --accept_on task --lerobot_dataset_repo_id pai_pilot/NAME`. Only 5603 adds `--start_ranges '{"knife":{"y":[3.17,3.20]}}'`. Names follow `pilot_grasp_{equiv,std,farknife}_{orig,v000,v025}_sSEED`. The completed far baseline ends in `_retry`. The first process exited 143 before logging any attempts. Its partial files were preserved and excluded. Both completed far runs exited 0 with a semaphore cleanup warning (908 and 902 s wall time, system-wide GPU peaks 10,179 and 10,445 MiB).
- General shell QA used `python scripts/team/validate_dataset.py --dataset datasets/pai_pilot/NAME --attempt_log outputs/collection/NAME.jsonl --video_backend pyav`, adding `--config outputs/grasp_review/far_bounds.yaml` for the far box (knife x 6.90–7.00 m, y 3.17–3.20 m). All four datasets reconciled, with at most 0.7 mm between logged and first recorded xy. Official success was recomputed for all 30 saves (43,350 frames, 60 Hz). LeRobot loaded both cameras. Local `scripts/store.py ingest` and count queries returned 7, 7, 8 and 8 episodes.
- Local evidence is under `outputs/collection/`, `outputs/qa/` and `outputs/grasp_review/` (paired CSVs, `std.mp4`, `farknife.mp4`, `knife_motion.mp4`). Full video decoding confirmed the expected frame counts in all eight camera streams. No HF upload or pinned remote reload. Peer clip review and registration by @TripleD0232 remain pending. Teleop is separate (collector_06, seed 66001, 0/10 in this worktree).

The local far-range QA file contained the following settings. They describe validation bounds only.

```yaml
task: HCIS-CutleryArrangement-SingleArm-v0
sampling:
  distribution: targeted
  targets:
    - {object: knife, x_bounds_m: [6.9, 7.0], y_bounds_m: [3.17, 3.20]}
```

## Earlier implementation record

- **2026-12-16 · grasp (`@derickkeat`, `collector_06`) · Issue [#7](https://github.com/TripleD0232/physical-ai26-course-project/issues/7)**
  - **Status:** implementation, collection template comments, and non-sim unit tests ready locally on branch `feat/grasp-variation` (base `origin/main` `d52570c`); PR not opened yet, simulator pilot pending host with compatible driver.
  - **Completed work and decisions:**
    - Inspected `Fork/fork.usd`, `Knife/knife.usd`, `cutlery_arrangement_env_cfg.py`, and `cutlery_arrangement.py`:
      - Both utensils use `physics:approximation = boundingCube` and fit inside Franka's 0.08 m gripper opening (`0.04 m` per finger): `fork.usd` is `0.02743 m` wide × `0.19680 m` long (`local y in [-0.1458, +0.0511] m`, spawn `rot=(1,0,0,0)` → handle along local `-y`); `knife.usd` is `0.02459 m` wide × `0.16724 m` long (`local y in [-0.0416, +0.1256] m`, spawn `rot=(0,0,0,1)` 180° yaw → handle along local `+y`, pointing world `-y`).
    - Decided Option 1 (fixed signed `local_handle_offset_m` per batch, no extra `EpisodeRng` jitter in the pilot) in `packages/simulator/src/simulator/datagen/state_machine/variants/grasp_variation.py` (`GraspVariationStateMachine`):
      - Maps `HANDLE_AXIS_LOCAL = {"fork": (0.0, -1.0, 0.0), "knife": (0.0, 1.0, 0.0)}` into world frame via `quat_apply(obj_quat_w, ...)` with `z = 0.0` so baseline grasp height is preserved; positive offset moves further along the handle (toward robot `-y`).
      - Latches the world xy offset once per targeted utensil while flat on the table (cleared in `advance()` when switching objects and in `reset()`) so in-hand tilt during lift/transport never perturbs targets.
      - Shifts pick phases (`_phase_move_above_object`, `_phase_approach_object`, `_phase_grasp`, `_phase_lift`) before calling `super()._phase_*`—preserving step-0 hover interpolation and the `_LIFT_MAX_FORWARD_M = 0.66` reach cap—and adds the same `+offset_w` to `place_pos_w` in `_phase_move_above_place`, `_phase_lower_to_release`, and `_phase_retreat` to compensate the changed object-to-hand transform.
      - Zero offset (`local_handle_offset_m = 0.0`) delegates untouched (`_active_grasp_offset_w = None`) and adds zero global RNG draws.
      - `episode_info()` logs `policy`, `utensil`, `local_handle_offset_m`, and `applied_offsets_w`.
    - Documented factory, parameter bounds, and recommended pilot (`utensil: "knife"`, `local_handle_offset_m: 0.025`) in `configs/collection/grasp_variation.yaml` (`status: template` preserved).
    - Registration request details for `@TripleD0232` (`selection.py`):
      - Policy name: `grasp_variation` (`counts_as_method=True`, task `HCIS-CutleryArrangement-SingleArm-v0`)
      - Factory: `simulator.datagen.state_machine.variants.grasp_variation:GraspVariationStateMachine`
      - Params (`ParamSpec`): `utensil` (`str`, `default="knife"`, `choices=("fork", "knife", "both")`), `local_handle_offset_m` (`float`, `default=0.0`, `low=-0.025`, `high=0.050`, `unit=" m"`).
  - **Branch, commit and PR:** branch `feat/grasp-variation` from `origin/main` (`d52570c`); committed locally (PR not opened yet).
  - **HF repo and revision, W&B or result links:** none yet (waiting on pilot run and HF destination/seed assignment on `#7`).
  - **Test commands, outcomes, limitations and evidence:**
    - `pytest tests/team/test_grasp_variation.py -v` (in `.venv`, using pure-PyTorch in-memory `isaaclab`/`leisaac` stubs): **8 passed** (param bounds, fork/knife handle axes & 90° yaw rotation, 0.0 diff zero-offset equivalence across 14 phases, far-knife `y=3.19` offset + `_phase_lift` `3.06 m` cap + release compensation, batched `num_envs=2` z-projection & latching, reset isolation/repeatability, zero extra global RNG draws, `PAI_ALLOW_DEV_POLICY=1` dev selector check).
    - `pytest tests/team`: **138 passed**.
    - `python scripts/team/collection_config.py configs/collection/*.yaml`: all configs `ok`.
    - Local simulator limitation ([Issue #7 comment](https://github.com/TripleD0232/physical-ai26-course-project/issues/7#issuecomment-7768346235)): installed `.venv-sim` (`torch CUDA: True`), ran 1-attempt headless smoke test (`python scripts/datagen/generate.py --task HCIS-CutleryArrangement-SingleArm-v0 --num_demos 1 --num_envs 1 --seed 1001 --device cuda --enable_cameras --headless`), which segfaulted after 56 s (exit code `139`, peak VRAM `2090 MiB`) inside `librtx.scenedb.plugin.so` (`carbOnPluginStartup`) due to Isaac Sim 5.1 vs NVIDIA driver `620.85.02` incompatibility on Arch Linux.
  - **Suggested dev-pilot commands for reviewer (`@TripleD0232`, simulator shell):**
    - Zero-offset equivalence:
      ```bash
      PAI_ALLOW_DEV_POLICY=1 python scripts/datagen/generate.py \
        --task HCIS-CutleryArrangement-SingleArm-v0 --num_demos 4 --num_envs 1 --seed 1001 \
        --device cuda --enable_cameras --headless \
        --scripted_policy dev:simulator.datagen.state_machine.variants.grasp_variation:GraspVariationStateMachine \
        --scripted_policy_params '{"utensil": "knife", "local_handle_offset_m": 0.0}'
      ```
    - +2.5 cm knife-handle pilot (including far-knife starts):
      ```bash
      PAI_ALLOW_DEV_POLICY=1 python scripts/datagen/generate.py \
        --task HCIS-CutleryArrangement-SingleArm-v0 --num_demos 8 --num_envs 2 --seed 2001 \
        --device cuda --enable_cameras --headless --record --use_lerobot_recorder \
        --accept_on task --lerobot_dataset_repo_id pai_pilot/cutlery_grasp_knife_025_s2001 \
        --start_ranges '{"knife": {"y": [3.17, 3.20]}}' \
        --attempt_log outputs/collection/pilot_grasp_knife_025_s2001.jsonl \
        --scripted_policy dev:simulator.datagen.state_machine.variants.grasp_variation:GraspVariationStateMachine \
        --scripted_policy_params '{"utensil": "knife", "local_handle_offset_m": 0.025}'
      ```
  - **Actual counts, teleop accepted out of 10, elapsed time and credits:**
    - Scripted pilot accepted: `0` (pending simulator pilot by `@TripleD0232`).
    - Teleop accepted: `0` of `10` (`collector_06`, pending desktop simulator access & HF destination/seed on `#7`).
    - GlowsAI credits used: `0`.
  - **Blockers, requested dependencies and responsible role:**
    - Local host cannot run Isaac Sim 5.1 (`SIGSEGV` on driver `620.85.02`, RTX 3060 12 GB) → requested bounded headless pilots from `feat/grasp-variation` and `collector_06` teleop coordination from `@TripleD0232` on `#7`.
    - `selection.py` registration for `grasp_variation` (data owner `@TripleD0232` after reviewing PR).
  - **Next action, recipient and due date:**
    - Commit, push `feat/grasp-variation`, and open PR for `@TripleD0232` review and bounded headless pilot (target: Dec 16–17).
