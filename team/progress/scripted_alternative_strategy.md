# Grasp variation · progress

## 2026-12-19 · Registered knife re-grasp batch

**50 usable recoveries from 56 attempts.** [Coordinator approval](https://github.com/TripleD0232/physical-ai26-course-project/issues/26#issuecomment-7848338539) · [config](../../configs/collection/batches/knife_regrasp_20261219.yaml) · [manifest](../../results/grasp_variation/knife_regrasp_20261219/manifest.json) · [attempt log](../../results/grasp_variation/knife_regrasp_20261219/attempts_seed56001.jsonl) · [QA summary](../../results/grasp_variation/knife_regrasp_20261219/qa_summary.json) · [episode measurements](../../results/grasp_variation/knife_regrasp_20261219/recovery.csv).

- Collector 06 ran the registered policy on clean commit `e3f9a30` using the approved standard starts, seed 56001 and two environments. The local RTX 3060 took 69.4 minutes (03:26–04:36 Taipei, 43.2 usable episodes per hour, zero cloud credits). The collector stopped at its target. Both environments succeeded in the last round, so 51 episodes passed both success checks and were saved. The generator finalized on the collector's SIGINT and exited 0 with a Python semaphore cleanup warning.
- **Keep all 51 raw episodes. Exclude zero-based episode 30 at build time.** In [episode 30](../../results/grasp_variation/knife_regrasp_20261219/episode_30.jpg) the waiting fork shifted 38.7 mm during knife handling, exceeding 20 mm. The shift began near the second close. Both utensils still finished inside their squares. Keep the 15 later knife-motion flags under the Dec 18 decision. Their indices are 0, 4, 10, 12, 15, 23, 24, 27, 32, 35, 36, 39, 42, 48 and 49.
- [Episode 0, front and wrist views](../../results/grasp_variation/knife_regrasp_20261219/episode_0.jpg) shows the empty close, reopening, retry and lift. All 50 usable episodes met the pilot recovery criteria below. The finger gap reached about 0.2 mm and reopened to 80 mm. Knife motion during the miss was at most 0.15 mm. After the retry, the knife rose 262–281 mm. The existing 2.5-second coverage metric counted 13/50. In the other 37, the second close at frame 305 lifted the knife above 3 cm by frame 359, inside the first close's window starting at frame 210. These are scripted demonstrations. Learned recovery still requires rollout evaluation.
- Failed attempts 15, 17, 24, 32 and 36 (one-based) all used a negative x displacement. Four started in the highest knife x third. Negative shifts saved 23/28 and positive shifts saved 28/28. These are descriptive counts from one seed. Failed attempts have no saved clips, so the cause is unresolved.

### Verification

After a dry run, collection used `python scripts/team/collect.py configs/collection/batches/knife_regrasp_20261219.yaml --num_envs 2` in the simulator shell. QA used the following command in the general shell.

```bash
python scripts/team/validate_dataset.py \
  --dataset datasets/pai26NTUteam1/cutlery_knife_regrasp_20261219 \
  --config configs/collection/batches/knife_regrasp_20261219.yaml \
  --attempt_log outputs/collection/knife_regrasp_20261219/attempts_seed56001.jsonl \
  --video_backend pyav
```

LeRobot reopened both cameras. The log and recorded starts matched to within 3.3 mm at QA precision. Local store ingestion and the episode count query returned 51. Full decoding returned 73,695 frames per camera. The raw data, videos and stores stay out of Git. Local paths in the manifest and log have been shortened for publication. Collection and analysis used Codex assistance.

[Private raw dataset](https://huggingface.co/datasets/pai26NTUteam1/cutlery_knife_regrasp_20261219/tree/4c1482bb610ca6bc164dd5e739e0152a48bee1cb) · `pai26NTUteam1/cutlery_knife_regrasp_20261219` · tag `v3.0` · revision `4c1482bb610ca6bc164dd5e739e0152a48bee1cb`

**Verified Dec 19 before 07:51 Taipei.** A fresh download at the pinned revision matched all 17 files by SHA-256. LeRobot reopened both cameras. QA reproduced 51 raw episodes, 73,695 frames, 50 accepted episodes, the exclusion of episode 30 and the same 15 later knife-motion flags. The six developer episodes remain local. [Handoff to data for v3](https://github.com/TripleD0232/physical-ai26-course-project/issues/26#issuecomment-7856688663) · [Grasp issue update](https://github.com/TripleD0232/physical-ai26-course-project/issues/7#issuecomment-7856688970).

## 2026-12-18 · Scripted knife recovery pilot

[Coordinator decision on #26](https://github.com/TripleD0232/physical-ai26-course-project/issues/26#issuecomment-7826291292) · [Grasp assignment #7](https://github.com/TripleD0232/physical-ai26-course-project/issues/7) · Local code `2c2450326c6caf61cbb5afa3bd6fdcb997e728ed` from `origin/main` at `315d88c`.

The new developer policy `KnifeRegraspStateMachine` extends the validated knife +25 mm setting. Each environment draws one signed x displacement (20–40 mm) per episode from a private `EpisodeRng`. In the 130-step knife approach the hand descends off center, closes 30 mm above the normal grasp target to clear the handle, opens and raises to 55 mm above that target, recenters, and descends. The existing grasp, capped lift, placement and fork phases then run unchanged. The retry is unconditional. The first close represents a near miss in air. This pilot does not test slipping after contact or a learned controller.

The first close starts at approach step 35, reopening at 55, recentering at 70 and descent at 90. Each full run uses 1,450 steps, including five unrecorded reset steps. This keeps the shared 720-frame knife window for QA. The registered `grasp_variation` policy, selector, training code and graded evaluation are unchanged.

### Evidence

| Distribution | Seed | Attempts | State machine | Official | Saved | QA | Verified retries | Log elapsed |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Standard | 5604 | 4 | 4 | 4 | 4 | 4 | 4 | 309.4 s |
| Far knife (y 3.17–3.20 m) | 5605 | 2 | 2 | 2 | 2 | 2 | 2 | 152.8 s |

All six clips show an empty close and a successful second grasp in the sampled front and wrist frames. Across the six episodes the finger gap reached 0.20 mm, reopened to 80 mm, then averaged 17.8–18.3 mm during the early lift. The knife moved less than 0.01 mm during the miss and rose 264–275 mm after the retry. Signed x shifts in attempt order were −30.2, −22.5, +34.0 and −26.0 mm on standard starts, then +25.9 and +25.0 mm on far starts.

[Standard attempt log](../../results/grasp_variation/pilot_regrasp_std_s5604.jsonl) · [Far attempt log](../../results/grasp_variation/pilot_regrasp_far_s5605.jsonl). For each attempt, use `env_id` to index `policy_info.miss_x_m`.

**Coverage cross-check.** Running [PR #31's episode_features at 68b9a78](https://github.com/TripleD0232/physical-ai26-course-project/blob/68b9a78033827fa83382d6f291d7de2274928678/scripts/team/data_coverage.py#L95-L102) on the same local recordings counted 1/4 standard and 2/2 far recoveries. Its 2.5 s window includes the second close. Following the first close at frame 210 and the second at 305, the first knife lift above 3 cm occurred at frames 361, 359, 357 and 359 (standard), then 361 and 362 (far). Standard episodes 1–3 therefore show a lift inside the first close's window. For pilot review, check for a lift between each close and its next reopening alongside the current metric. No evaluation code changed.

Both runs exited 0 with a Python semaphore cleanup warning. LeRobot reopened both datasets. The logs reconciled to within 0.5 mm at the start. Full video decoding returned 5,780 and 2,890 frames per camera, and store ingestion and count queries returned 4 and 2 episodes. No waiting fork moved more than 1 mm at QA precision. No remote upload or pinned download. Both runs used the developer selector and count toward no quota.

**Request for @TripleD0232.** Can you review the clips, register `knife_regrasp` for `HCIS-CutleryArrangement-SingleArm-v0` with factory `simulator.datagen.state_machine.variants.grasp_variation:KnifeRegraspStateMachine` and no parameters, and confirm the standard batch seed, caps and destination before the Dec 19 noon cutoff? I recommend this fixed timing because it preserves the existing one-at-a-time check. The sample is small and provides no estimate of learned recovery performance.

The recorder shows gripper command changes at frames 210, 230, 305, 670, 1030 and 1395 (zero-based). For an independent recovery check, sum the two finger positions in `observation.state`. Check that the first close reaches a gap under 5 mm, the hand reopens past 60 mm and the knife moves less than 5 mm in 3D from frame 210 up to the retry at 305. Verify the mean gap for frames 325–404 exceeds 10 mm and the knife rises at least 30 mm from frame 305 before release. These are local pilot diagnostics. The shared QA rules remain unchanged.

[Standard episode 2 during the fork lift](../../results/grasp_variation/knife_regrasp_fork_lift.jpg) shows the earlier placed knife tipping up and dropping back. Its peak xy movement was 36.8 mm at frame 1124 and peak rise was 67.3 mm at frame 1119. The knife ended inside its target square. This later movement is flagged under the team's Dec 18 decision. It occurs after the knife retry.

[Standard attempt 1, front and wrist views](../../results/grasp_variation/knife_regrasp.jpg). The panels show the empty close, reopening, corrected grasp and lift. The first attempt starts with the knife at x 6.9026 m and y 3.1805 m. The applied x displacement is −30.2 mm.

### Reproduction

Local RTX 3060 12 GB, driver 580.196.11, Python 3.11.18, Isaac Sim 5.1. No cloud credits. Use the simulator shell with this checkout first on `PYTHONPATH`, unset `__EGL_VENDOR_LIBRARY_DIRS` and use fresh names. Limit each invocation to 20 minutes with SIGINT. The standard run used the following command.

```bash
name=pilot_regrasp_std_s5604
PAI_ALLOW_DEV_POLICY=1 timeout --signal=INT 20m python -u scripts/datagen/generate.py \
  --task HCIS-CutleryArrangement-SingleArm-v0 --num_demos 4 --num_envs 2 --seed 5604 \
  --device cuda --enable_cameras --headless --record --use_lerobot_recorder --accept_on both \
  --lerobot_dataset_repo_id "pai_pilot/$name" \
  --scripted_policy dev:simulator.datagen.state_machine.variants.grasp_variation:KnifeRegraspStateMachine \
  --attempt_log "outputs/collection/$name.jsonl"
```

The general shell ran `python -m pytest -q tests/team` (300 passed, one torchvision deprecation warning) and `python scripts/team/collection_config.py configs/collection/grasp_variation.yaml` (passed). An early run during test development drew random offsets before reset. The fixture now follows the collector's setup and reset order. All ten grasp tests pass, including full-timeline checks with four simulated input streams and a comparison against the existing +25 mm variant.

For the far run use `pilot_regrasp_far_s5605`, two attempts, seed 5605 and add `--start_ranges '{"knife":{"y":[3.17,3.20]}}'`. In the general shell run the following for each dataset. For the far run only, append `--config outputs/regrasp_review/far_bounds.yaml` to validation using the same QA bounds shown in the earlier pilot below.

```bash
python scripts/team/validate_dataset.py --dataset "datasets/pai_pilot/$name" \
  --attempt_log "outputs/collection/$name.jsonl" --video_backend pyav
python scripts/store.py ingest --dataset "datasets/pai_pilot/$name" \
  --task HCIS-CutleryArrangement-SingleArm-v0 --stores outputs/regrasp_review/stores
```

Local attempt logs and QA reports are in `outputs/collection/` and `outputs/qa/`. The half-speed review clip, measurements, frame samples and local stores are in `outputs/regrasp_review/`. The datasets and videos stay out of Git. Implementation, tests and analysis used Codex assistance. The technical peer review and any training use are pending.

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

## 2026-12-19 · Collector 06 keyboard demonstrations

**10 of 10 usable.** [Private raw batch](https://huggingface.co/datasets/pai26NTUteam1/cutlery_teleop_collector06_20261219/tree/90c6396c0b70d1e09c04c2b665220b18678c8ed4) · [Manifest and seeds](https://huggingface.co/datasets/pai26NTUteam1/cutlery_teleop_collector06_20261219/blob/90c6396c0b70d1e09c04c2b665220b18678c8ed4/review/manifest.json) · [QA](https://huggingface.co/datasets/pai26NTUteam1/cutlery_teleop_collector06_20261219/blob/90c6396c0b70d1e09c04c2b665220b18678c8ed4/review/qa_summary.json) · [Fork retry](https://huggingface.co/datasets/pai26NTUteam1/cutlery_teleop_collector06_20261219/blob/90c6396c0b70d1e09c04c2b665220b18678c8ed4/review/wrist17.jpg) · [Plate movement](https://huggingface.co/datasets/pai26NTUteam1/cutlery_teleop_collector06_20261219/blob/90c6396c0b70d1e09c04c2b665220b18678c8ed4/review/close_18.png)

Pin `pai26NTUteam1/cutlery_teleop_collector06_20261219` at `90c6396c0b70d1e09c04c2b665220b18678c8ed4` (LeRobot tag `v3.0`). This batch arrived after the noon Taipei cutoff. Data will decide which build includes it.

- Keep zero-based indices `[3, 4, 5, 7, 12, 14, 17, 19, 21, 22]`.
- Set `exclude: [0, 1, 2, 6, 8, 9, 10, 11, 13, 15, 16, 18, 20]` when building the training dataset.

The 10 selected demonstrations contain 10,147 frames at 60 Hz. Five start with the knife and five with the fork. Episodes 4 and 17 show a miss and recovery, one episode short of the approximate target of three. The placed knife slid 6 mm during fork pickup in episode 22. It stayed down and both utensils finished in their squares.

The operator recorded 23 saves on a local RTX 3060 with no cloud credits. The validator accepted 17. Motion and camera review excluded seven more for wrist flicks or plate movement. Both views decoded all 21,645 frames, the store query returned 23 episodes, and all 46 uploaded files matched a fresh download pinned to the commit. Repeating QA on that download reproduced the same six placement failures.

The [keyboard recorder](https://github.com/TripleD0232/physical-ai26-course-project/blob/10f201b726d62341a5c5653d3ca36d5d81797f23/scripts/teleop.py) used standard starts and session seeds 66001, 66101, 66201, 66301, 66401, 66501, 66601, 66701, 66801. Session 66101 produced no saves. Teleop does not log discarded attempts, so total attempts and wall-clock throughput are unknown. Derick operated the robot. Codex assisted with setup, QA and reporting.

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
