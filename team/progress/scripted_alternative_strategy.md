# Grasp variation · progress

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
