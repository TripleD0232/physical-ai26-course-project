# CLI verification against the course repo (SOURCE INSPECTION ONLY, nothing was executed)

Repo: `<repo>`, HEAD `60e3e6ec4c347115e1da25fcbc75410c79f1bafd` (verified with `git log -1`).
All paths below are relative to that repo. No file in it was modified. Nothing was run: no make target, no script, no import. Behaviour claims come from reading code and docs.

`dependencies/IsaacLab` is an UNINITIALIZED submodule (`git submodule status` prints `-4df6560e...`, directory empty; `.gitmodules`: https://github.com/isaac-sim/IsaacLab.git). So the flags added by `AppLauncher.add_app_launcher_args` (`--headless`, `--enable_cameras`, `--device`, `--livestream`, `--kit_args`, `--experience`, `--visualizer`, ...) are NOT locally inspectable. The repo only shows that scripts call `AppLauncher.add_app_launcher_args(parser)` (teleop.py:70, rollout.py:162, generate.py:54) and that docs use `--device cuda`, `--enable_cameras`, `--headless`. leisaac is not in the repo either (installed from git into .venv-sim), so the B-key handler and `SO101Keyboard` internals are not inspectable.

---------------------------------------------------------------------------
## (A) Environment / setup

### A1. Makefile targets (`Makefile`)

| Target | Line | Exact commands | Preconditions checked | Installs where |
|---|---|---|---|---|
| `check-uv` | 58-63 | `command -v uv` else message + `exit 1` | uv present | none |
| `check-ffmpeg` | 67-71 | `command -v ffmpeg` else message (`sudo apt-get install -y ffmpeg`) + exit 1. Check only, never installs | ffmpeg present | none |
| `submodules` | 50-51 | `git submodule update --init --recursive` | none | `dependencies/IsaacLab` |
| `submodules-pull` | 53-54 | `git submodule update --remote --recursive` | none | |
| `install-gen` | 73-74 | deps: `check-uv check-ffmpeg submodules`; then `uv sync` | uv, ffmpeg | `.venv` (uv workspace root `general`, python >=3.10,<3.12; pyproject.toml:11) |
| `install-dev` | 76-77 | same deps; `uv sync --extra dev` | uv, ffmpeg | `.venv` |
| `test` | 79-86 | `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 uv run --extra dev pytest tests/test_external_task_resolver.py tests/test_rollout_wiring.py tests/test_object_position_coverage.py tests/test_rollout_comparison.py tests/test_image_augmentation_and_object_property.py tests/test_episode_buffers.py` | none | uses `.venv` |
| `launch-gen` | 89-90 | `bash --rcfile scripts/gen_env.sh -i` | gen_env.sh requires `.venv/bin/activate` else "Run 'make install-gen' first" and exit | activates `.venv`, cd to repo root |
| `install-sim` | 95-96 | dep: `submodules`; `bash scripts/install_sim_host.sh` | see A2 | `.venv-sim` (Python 3.11) |
| `launch-sim` | 99-100 | `SIM_RCFILE=1 bash --rcfile scripts/sim_env.sh -i` | `.venv-sim/bin/activate` exists else "Run 'make install-sim' first" | activates `.venv-sim` |
| `build-isaaclab` | 103-104 | dep `submodules`; `docker build -f Dockerfile -t leisaac-isaaclab:latest .` | docker | image |
| `launch-isaaclab` | 107-143 | dep `build-isaaclab`; `xhost +local:root`; `docker run --rm -it --gpus '"device=$(GPU)"' --net=host --ipc=host ...` mounts repo at `/workspace/physicalai`, `datasets/` -> `/root/.cache/huggingface/lerobot`; inside runs `nvidia-smi`, picks Vulkan ICD, checks libGLU/libXt/libX11/libvulkan via `ldconfig -p`, opens `/bin/bash`, on exit `chown -R HOST_UID:HOST_GID /workspace/physicalai/datasets /workspace/physicalai/outputs` | docker, nvidia container toolkit, X display | container |
| `launch-isaaclab-glowsai-4090` | 146-186 | same, GPU device 0, `--shm-size=16g`, DISPLAY=:1, USE_VNC=1 | GlowsAI-specific (hard-coded `/home/glows/.Xauthority`) | container |
| `launch-isaaclab-glowsai-l40s` | 189-232 | as above plus VirtualGL (`/opt/VirtualGL`, `VGL_DISPLAY=egl0`) | GlowsAI-specific | container |
| `fix-perms` | 236-237 | `docker exec $(CONTAINER_NAME) sh -c 'chown -R HOST_UID:HOST_GID /workspace/physicalai/datasets /workspace/physicalai/outputs 2>/dev/null || true'` | container named `isaaclab` must be running | |
| `check-isaaclab-gpu` | 240-258 | `docker run --rm --device nvidia.com/gpu=all ... $(IMAGE) bash -lc '... nvidia-smi; ldconfig -p | grep libGLU/libXt; python -c "import torch ..."; vulkaninfo --summary'` | docker + CDI GPU | |

Config defaults (Makefile:9-17): `IMAGE=leisaac-isaaclab:latest`, `GPU=all`, `CONTAINER_NAME=isaaclab`, `HOST_UID/GID=$(id -u/-g)`.
The Makefile does NOT check `nvidia-smi` or `conda` on the host (nvidia-smi appears only inside docker targets). It never mentions a download size. The "~20 GB" is only in `docs/getting_started.md:185` ("downloads about 20 GB, takes a while").

### A2. `scripts/install_sim_host.sh` (what `make install-sim` does)

| Step | Line | Detail |
|---|---|---|
| env vars | 18-21 | `ACCEPT_EULA=Y OMNI_KIT_ACCEPT_EULA=YES PRIVACY_CONSENT=Y CMAKE_POLICY_VERSION_MINIMUM=3.5` |
| uv check | 23-28 | exits if uv missing |
| glibc | 30-34 | needs glibc >= 2.35 (Ubuntu 22.04+) |
| host libs | 36-48 | needs `libvulkan.so.1 libGLU.so.1 libXt.so.6 libX11.so.6` in ldconfig; else points to `bash scripts/setup_brev_host.sh` or `sudo apt-get install -y libvulkan1 libglu1-mesa libxt6 libx11-6` |
| build tools | 49-56 | `cmake gcc g++ make` required |
| EGL vendor file | 57-67 | if `libEGL_nvidia.so.0` exists but `/usr/share/glvnd/egl_vendor.d/10_nvidia.json` missing -> exit with fix instructions (needs sudo) |
| libcuda symlink | 69-75 | if `libcuda.so.1` exists but `libcuda.so` missing -> exit (needs sudo `ln -s`) |
| submodules | 77-78 | `git submodule update --init --recursive` |
| venv | 80-83 | `uv venv .venv-sim --python 3.11 --seed --prompt simulator` (override dir with `SIM_VENV`) |
| pinned packages | 85-90 | `uv pip install --no-deps --index-strategy unsafe-best-match --extra-index-url https://pypi.nvidia.com --extra-index-url https://download.pytorch.org/whl/cu128 -r requirements-sim.txt` |
| editable installs | 92-100 | Isaac Lab `source/isaaclab, isaaclab_assets, isaaclab_contrib, isaaclab_mimic, isaaclab_rl, isaaclab_tasks` and `packages/simulator`, `--no-deps --no-build-isolation` |
| import check | 102-109 | prints isaacsim/isaaclab/leisaac/lerobot/simulator/torch/numpy versions and `torch.cuda.is_available()` |

Note: needs network, git, and (in two cases) sudo; it does not call sudo itself, it exits and prints the command.

### A3. `scripts/sim_env.sh` (sourced by `make launch-sim` or `source scripts/sim_env.sh`)
- If `SIM_RCFILE` set, sources `~/.bashrc` first (line 122-125). Plain `source` does not.
- Activates `.venv-sim/bin/activate` (136); error "No simulator environment ... Run 'make install-sim' first" (131).
- Exports `ACCEPT_EULA=Y OMNI_KIT_ACCEPT_EULA=YES PRIVACY_CONSENT=Y` (139).
- Exports `HF_LEROBOT_HOME=<repo>/datasets` (143). This is why `--lerobot_dataset_repo_id U/n` lands in `datasets/U/n`.
- Sets `VK_ICD_FILENAMES` to the NVIDIA ICD if found (146-150).
- `cd` to repo root (152). Does NOT export HF_USER, does not log in to hf/wandb.
- Uses `BASH_SOURCE[0]:-$0`; written for bash. User default shell is zsh: `make launch-sim` runs bash explicitly (fine); `source scripts/sim_env.sh` from zsh is plausible via `$0` fallback but not verified.

### A4. `scripts/gen_env.sh`
Sources `~/.bashrc`, activates `.venv`, cd repo root, prints "General environment active" (lines 160-176).

### A5. `requirements-sim.txt` pins (installed `--no-deps`, so the file is the whole env; header lines 178-192)

| Package | Pin | Line |
|---|---|---|
| isaacsim (+ all `isaacsim-*` subpackages) | `5.1.0.0` | 293-317 |
| Isaac Lab | not in requirements; editable from submodule `dependencies/IsaacLab` @ `4df6560e187f2cc66685b41b21b259f4485d0c22` (currently uninitialized) | install_sim_host.sh:93-100, `git submodule status` |
| leisaac | `leisaac @ git+https://github.com/LightwheelAI/leisaac.git@24d3bcd3f1e4585740fc79921782c41617237812#subdirectory=source/leisaac` (git URL + commit, not PyPI) | 328 |
| lerobot | `0.4.4` | 329 |
| torch | `2.7.0+cu128` | 460 |
| torchvision | `0.22.0+cu128` | 462 |
| torchcodec | `0.10.0` (sim env) vs `0.5` in general env (pyproject.toml:18) | 461 |
| numpy | `1.26.0` | 353 |
| triton | `3.3.0` | 465 |
| transformers | `4.57.6` | 466 |
| huggingface-hub | `0.35.3` | 281 |
| wandb | `0.24.2` | 474 |
| flash_attn | prebuilt wheel v2.8.3.post2 cu12torch2.7 cp311 | 493 |

General env (`pyproject.toml`): lerobot==0.4.4, torch==2.7.0, torchvision==0.22.0, torchcodec==0.5, python >=3.10,<3.12. Docs (README.md:12-13) say Isaac Sim needs NumPy 1.26 / PyTorch 2.7, hence two envs.
Dockerfile pins `isaacsim[all,extscache]==5.1.0` (Dockerfile:92).

---------------------------------------------------------------------------
## (B) Flag tables

Columns: flag | type | default | source | matches PDF? ("n/a" = PDF does not mention it).
AppLauncher flags (`--headless`, `--enable_cameras`, `--device`, ...) are not locally inspectable; the docs use them as `--device cuda --enable_cameras [--headless]`.

### B1. `scripts/datagen/generate.py` (state machine)

| Flag | Type | Default | Source | PDF match |
|---|---|---|---|---|
| `--num_envs` | int | 1 | generate.py:34 | n/a |
| `--task` | str | **required** | :35 | yes; must be one of 3 ids in `TASK_REGISTRY` (:74-78) else ValueError (:270-273). Registered gym ids only; `.py`/`module:Class` forms are NOT accepted here |
| `--seed` | int | None -> `int(time.time())` | :36, :284 | yes ("default: current time") |
| `--record` | flag | off | :37 | yes |
| `--step_hz` | int | 60 | :38 | n/a |
| `--dataset_file` | str | `./datasets/dataset.hdf5` | :39-41 | n/a (only matters without lerobot recorder) |
| `--resume` | flag | off | :42 | partly (see C5) |
| `--num_demos` | int | 0; **<=0 raises ValueError** ("must be greater than 0") | :43-48, :286-287 | yes. Help: "Number of episodes to run (successful or not)" = attempts |
| `--quality` | flag | off | :49 | n/a |
| `--use_lerobot_recorder` | flag | off | :50 | yes |
| `--lerobot_dataset_repo_id` | str | None | :51 | yes |
| `--lerobot_dataset_fps` | int | 60 | :52 | n/a |
| AppLauncher flags | | | :54 | not inspectable |

Behaviour: aborts an attempt if a task object z < 0 (:181, :377-385); prints `[Data Usage]k/N success|fail` (:359-362) and `Successful episodes: [...]` at end (:404). Ctrl+C: SIGINT handler sets flag, `finally` calls `recorder_manager.finalize()` (:328-402). Only the successful attempts are exported (EXPORT_SUCCEEDED_ONLY, :135).

### B2. `scripts/teleop.py`

| Flag | Type | Default | Source | PDF/team match |
|---|---|---|---|---|
| `--num_envs` | int | 1 (with `--record` anything else -> parser.error) | :17, :73-75 | n/a |
| `--teleop_device` | str choices keyboard, gamepad, so101leader, bi-so101leader, lekiwi-keyboard, lekiwi-gamepad, lekiwi-leader | keyboard | :18-32 | yes |
| `--port` | str | /dev/ttyACM0 | :33-35 | n/a |
| `--left_arm_port` / `--right_arm_port` | str | /dev/ttyACM0 / /dev/ttyACM1 | :36-47 | n/a |
| `--task` | str | **None, but effectively required**: `resolve_task(None)` raises ValueError "--task spec must be a non-empty string" (external.py `resolve_task`) | :48, :155 | yes (given in command). Accepts gym id, `.py` path, or `module:Class` |
| `--seed` | int | None -> `int(time.time())` | :49, :159 | team guide silent |
| `--sensitivity` | float | 1.0 | :50 | yes. For Franka keyboard: pos 0.004*s, rot 0.02*s per step (franka_keyboard.py:55-58) |
| `--record` | flag | off | :53 | yes |
| `--step_hz` | int | 60 | :54 | n/a |
| `--dataset_file` | str | ./datasets/dataset.hdf5 | :55-57 | n/a |
| `--resume` | flag | off | :58 | n/a |
| `--num_demos` | int | **0 = infinite** (help: "Number of demonstrations to record. Set to 0 for infinite.") | :59-61 | yes: `--num_demos 1` stops after 1 SAVED episode |
| `--recalibrate` | flag | off | :63 | n/a |
| `--quality` | flag | off | :64 | n/a |
| `--use_lerobot_recorder` | flag | off | :65 | yes |
| `--lerobot_dataset_repo_id` | str | None | :66 | yes |
| `--lerobot_dataset_fps` | int | 60 | :67 | n/a |
| AppLauncher flags | | | :70 | not inspectable |

### B3. `scripts/rollout.py`

| Flag | Type | Default | Source | PDF match |
|---|---|---|---|---|
| `--task` | str | None (effectively required; resolve_task fails on None) | :88-93, :611 | yes. Gym id, eval `.py` path, or `module:Class` |
| `--step_hz` | int | 60 | :94-96 | n/a |
| `--seed` | int | **42** | :97-102 | yes |
| `--episode_length_s` | float | None -> task's `episode_length_s` (cutlery eval = 40 s) | :103-108, :621-623; eval/cutlery_arrangement_eval.py:156 | yes (optional) |
| `--eval_rounds` | int | **0** (= no timeout, runs forever until Ctrl+C/closing app; no final success rate) | :109-117, :625-628, :771 | yes (50 given); PDF must always pass a positive value |
| `--policy_type` | str, choices lerobot-{diffusion,act,smolvla,pi0,pi05,vqbet,tdmpc,sac,groot,xvla} | **required** | :118-124, :72-83 | yes |
| `--policy_action_horizon` | int | None -> checkpoint `n_action_steps` | :125-133 | yes |
| `--policy_language_instruction` | str | None -> each episode's own task text from eval cfg | :134-139, :655-661 | yes |
| `--policy_checkpoint_path` | str | **required** | :140-145 | yes |
| `--debug_policy_shapes` | flag | off | :146-150 | n/a |
| `--num_envs` | int | 1 | :151-159 | yes |
| AppLauncher flags | | | :162 | not inspectable |

Docs note (rollout.md): `--policy_type` values vqbet/tdmpc/sac are accepted by argparse but documented as not supported. Rollout only supports Franka tasks (`robot_name == "franka_panda"`, :615-616).

### B4. `scripts/store.py` (subcommands; run with `uv run python scripts/store.py ...` in the general env)

| Subcommand | Flag | Type | Default | Source | PDF match |
|---|---|---|---|---|---|
| ingest | `--dataset` | Path | **required** | store.py:198 | yes |
| ingest | `--name` | str | dataset dir name | :199 | n/a |
| ingest | `--task` | str | None | :200 | n/a |
| ingest | `--stores` | Path | `stores` | :201, store.py(pkg):40 | n/a |
| verify | `--store` | Path | **required** | :205 | yes |
| verify | `--spec` | Path, nargs="+", extend | **required** | :206-210 | yes |
| verify | `--format` | auto/table/text | auto | :211 | yes |
| verify | `--no-figures` | flag | off | :212 | yes |
| verify | `--strict` | flag | off (exit 1 on warnings if set) | :213, :100 | yes |
| verify | `--json` | Path | None | :214 | yes (takes a path argument) |
| verify | `--extra-shapes` | Path, append | [] | :215 | n/a |
| compare | `--store` | Path | **required** | :219 | yes |
| compare | `--spec` | Path, nargs="+" | **required** | :220 | yes |
| compare | `--rollout-log` | Path, nargs="+" | **required** | :221-224 | yes |
| compare | `--no-figures` | flag | off | :225 | n/a |
| compare | `--format` | auto/table/text | auto | :226 | yes |
| compare | `--no-save` | flag | off | :227 | n/a |
| compare | `--no-hints` | flag | off | :228 | yes (compare only, not verify) |
| compare | `--strict`, `--json` | flag, Path | off, None | :229-230 | yes |
| query | `--store` | Path | **required** | :234 | yes |
| query | `--query-file` / `--query-text` | Path / str | mutually exclusive, one **required** | :235-237 | yes |
| query | `--format` | table/csv/json | table | :238 | yes |
| query | `--with-ontology` | flag | off | :239 | n/a |
| explore | `--store` | Path | **required** | :243 | yes |

Store output dir is `stores/<dataset-dir-name>`; ingest prints the suggested verify command (:56).

---------------------------------------------------------------------------
## (C) Discrepancies and subtleties, most important first

Overall: the PDF / team commands are consistent with the repo at this commit as far as flag names and defaults go. No renamed or removed flag was found. The real risks are about shells, defaults that silently differ from expectation, and a few semantics.

1. **Two shells, and the PDF-style commands must be run in the right one.** `generate.py`, `teleop.py`, `rollout.py` run ONLY in the simulator shell (`.venv-sim`, `make launch-sim` / `source scripts/sim_env.sh`). `lerobot-train`, `lerobot-dataset-viz`, `hf`, `store.py` (via `uv run`), `make test` run in the general shell (`.venv`). The `uv run` inside the sim shell silently uses `.venv` and warns about VIRTUAL_ENV mismatch (README.md:25-26). `HF_USER`, `hf auth login`, `wandb login` are per-shell/per-terminal ("set again in every new terminal, including the simulator shell", getting_started.md:170-171). `HF_LEROBOT_HOME=datasets` is only set by `sim_env.sh`; recording from any other shell (not container, not sim_env) writes to the default HF cache instead of `datasets/` and later `store.py ingest --dataset datasets/...` and `--dataset.root=datasets/...` would not find it.
2. **teleop `--num_demos` counts SAVED (N-pressed) episodes, not attempts, and 0 = infinite** (teleop.py:59-61, :402-409). The check runs only at the reset right after N/R, then `break`. Datagen `--num_demos` counts ATTEMPTS and must be >0 (generate.py:286). The PDF's "num_demos is the number of attempts" is correct for generate.py only. `--num_demos 1` in teleop exits after the first successful save; pressing R any number of times does not count.
3. **teleop does NOT apply the task's success check.** It sets `terminations.success = None`, then replaces it with an all-False term when `--record` (teleop.py:187-190, :214-218); N forces success True before reset (`manual_terminate(env, True)`, :378-382, :342-343), R forces False (:383-391). Only N-marked episodes are exported (EXPORT_SUCCEEDED_ONLY). `docs/data_collection.md` confirms ("The script does not apply the task's success check"). Without `--record`, N and R only reset. The operator must judge success by the task's definition (Cutlery: fork and knife each in a 10x10 cm square centred 12 cm from plate centre; fork at smaller x / robot's left, knife larger x; data_collection.md table).
4. **Key semantics.** In code only `R` and `N` are bound (teleop.py:342-343): `R` = reset + drop episode (success=False); `N` = mark success, reset, saves episode. `B` is NOT defined anywhere in this repo (not in teleop.py or franka_keyboard.py); data_collection.md:~120 says "B: Start control; recording of the episode starts here" and "After every reset, B starts control again", and the troubleshooting row says keyboard does nothing if B was not pressed. The code shows `actions = teleop_interface.advance()`; `if actions is None: env.render()` else step and print "Start Recording!!!" (:411-419), so B is presumably handled in leisaac's `Device` base class (not inspectable here). Treat "press B first" as documented-but-unverified-in-source. Franka keys (franka_keyboard.py:106-118 display table, :231-262 handler and bindings): W/S +/-x, A/D -/+y (NOTE the code maps A to -y and D to +y, but its own control-table rows list "A +y, D -y" at franka_keyboard.py:110 and docs say "A / D = +y / -y"; CONFIRMED code vs. display/doc sign mismatch (franka_keyboard.py:253-254 vs :110): `"A": [0,-p,...]`, `"D": [0,+p,...]`), J/K +/-z, H/L roll -/+, U/I pitch -/+, Q/E yaw -/+, C open gripper, M close gripper. The keyboard window needs focus; `--headless` makes teleop unusable.
5. **`--resume`.** generate.py with `--use_lerobot_recorder`: mode `EXPORT_SUCCEEDED_ONLY_RESUME` (appends to the existing LeRobot dataset with same repo id). The existing episode count is read and counts toward `--num_demos` as already-used attempts: `next_episode_idx = min(resume_count, len(episodes))`; if resume_count >= num_demos prints "nothing to do" and exits (generate.py:311-323). So "--resume appends" is true, but to get 50 NEW attempts after 20 saved episodes one must pass `--num_demos 70` (saved episodes, not attempts, are subtracted). teleop `--resume` likewise (teleop.py:353-357, :394-406): existing saved episodes count toward `--num_demos`. Without `--resume` and an existing dataset folder, recording stops with `FileExistsError` (data_collection.md §5). Without `--use_lerobot_recorder`, `--resume` asserts the hdf5 exists.
6. **Seed.** datagen and teleop: default `int(time.time())` (generate.py:284, teleop.py:159), so runs are not reproducible unless `--seed` is given. Rollout default is 42 (rollout.py:100), and the eval file also calls `configure_seed(42)` at import (eval/cutlery_arrangement_eval.py:47). Rollout logs `seed` in the header. Per rollout.md, factor assignment depends only on global episode index, so `--num_envs` and `--eval_rounds` do not change which factors episode k gets.
7. **Rollout `--eval_rounds` default 0 = infinite, no final success rate** (rollout.py:625-628, :771). The PDF command passes 50, fine. With `--num_envs N`, `--eval_rounds` is the TOTAL count; last round is partial (`batch = min(num_envs, remaining)`, :701-705); extras are marked done and not counted (:733). `R` key in the sim window aborts the current round; those episodes are logged as `aborted` (:757, controller :293-297) and still counted in `episodes_done` and in the denominator of the printed success rate (:762-769). Episode time limit comes from the task, 40 s for Cutlery (eval/cutlery_arrangement_eval.py:156), unless `--episode_length_s` is set. The eval is graded at the task default, so overriding `--episode_length_s` changes what the log header records (`episode_length_s`, :583).
8. **`--task` forms.** generate.py accepts only the 3 registered gym ids (not `.py` path). teleop.py and rollout.py use `resolve_task`: gym id, `.py` file path (relative path works from repo root, e.g. `eval/cutlery_arrangement_eval.py`), or `module:Class`. Using the eval file as `--task` for teleop would work mechanically but is not documented. Rollout with a recording id (`HCIS-...`) also works mechanically (docs say eval file defines the graded environment).
9. **Datasets location / id.** `--lerobot_dataset_repo_id U/n` -> `datasets/U/n` ONLY in the sim shell or container (see item 1). teleop PDF command with `<org>/<batch>`: fine; the folder must not already exist unless `--resume`.
10. **`--sensitivity`** matches (float, default 1.0). No upper bound; docs say it scales per-press motion.
11. **`--headless`** for teleop: flag exists via AppLauncher, but keyboard teleop needs a GUI window ("GUI only", data_collection.md table). On a remote machine without a display set `DISPLAY` or use a desktop session; `GLFW initialization failed` = no desktop.
12. **store.py:** PDF-listed options all exist. `--no-hints` exists only on `compare` (not verify). `--json` takes a path. `--spec` and `--rollout-log` accept several files after one flag (`nargs="+"`). `query` requires exactly one of `--query-file`/`--query-text`. `verify` exit code is 1 when check fails (or with `--strict` when warnings exist).
13. **PDF "make install-sim (~20 GB)".** Size appears only in getting_started.md:185; neither the Makefile nor the scripts state it. Installation needs: network, git (IsaacLab submodule), uv, cmake/gcc/g++/make, glibc >= 2.35, Vulkan/GLU/Xt/X11 libs, and for some hosts sudo fixes (EGL vendor json, libcuda.so symlink); the script exits with the command to run rather than doing it. `make install-gen` additionally needs ffmpeg installed on the host.
14. **`make launch-gen/launch-sim` open a NEW bash shell** (`bash --rcfile ... -i`) and need `exit` to leave. Inside this environment (zsh default), `make launch-*` still starts bash; `source scripts/sim_env.sh` is the in-place alternative (bash-oriented, zsh behaviour unverified).
15. **Not in the PDF but in the repo:** `make test`, `make install-dev`, `make fix-perms` (only for the docker path, requires running container `isaaclab`), `check-isaaclab-gpu` (docker only), GlowsAI targets (site-specific, ignore).
16. **IsaacLab submodule is uninitialized in this checkout** and `.venv`/`.venv-sim` do not exist here; so the repo cannot be executed from this copy until `git submodule update --init --recursive` is run (done automatically by `make install-gen` / `install-sim`).

---------------------------------------------------------------------------
## (D) Verified commands for Cutlery Arrangement (source-checked, NOT run)

Task id: `HCIS-CutleryArrangement-SingleArm-v0`; eval file: `eval/cutlery_arrangement_eval.py` (gym id `Public-CutleryArrangement-Eval-v0`, 40 s). Placeholders: `<HF_USER>`, `<repo_name>`, `<job>`, `<timestamp>`.

### D1. One-time setup (repo root, any shell with bash/uv/git)
```bash
make install-gen        # needs uv + ffmpeg on host; creates .venv
make install-sim        # needs glibc>=2.35, vulkan/GLU/Xt/X11, cmake/gcc/g++/make; ~20 GB (per getting_started.md:185); creates .venv-sim
```

### D2. General shell (`make launch-gen`, or `source .venv/bin/activate`)
```bash
make launch-gen
hf auth login --token <YOUR_HF_TOKEN>
wandb login
export HF_USER=<your-huggingface-username>

# inspect (optional)
lerobot-dataset-viz --repo-id ${HF_USER}/<repo_name> --root datasets/${HF_USER}/<repo_name> --episode-index 0 --num-workers 0

# verify
uv run python scripts/store.py ingest --dataset datasets/${HF_USER}/<repo_name>
mkdir -p my_specs
cp specs/cutlery_arrangement/object_pose.ttl my_specs/      # replace every "TODO"
uv run python scripts/store.py verify --store stores/<repo_name> --spec my_specs/object_pose.ttl
uv run python scripts/store.py explore --store stores/<repo_name>
uv run python scripts/store.py query --store stores/<repo_name> --query-file queries/uncovered_cells.rq

# upload (optional) and train
hf upload ${HF_USER}/<repo_name> datasets/${HF_USER}/<repo_name> --repo-type dataset
lerobot-train \
  --dataset.repo_id=${HF_USER}/<repo_name> \
  --dataset.root=datasets/${HF_USER}/<repo_name> \
  --policy.type=diffusion \
  --policy.device=cuda \
  --output_dir=outputs/train/<job> \
  --job_name=<job> \
  --wandb.enable=true \
  --policy.repo_id=${HF_USER}/<policy_name>        # or: --policy.push_to_hub=false
# output_dir must not already exist; checkpoint: outputs/train/<job>/checkpoints/last/pretrained_model
# optional: --batch_size=8 (default 8), --steps=100000, --save_freq=20000, --policy.n_action_steps=...

# after a rollout (written by rollout.py to outputs/rollout/<timestamp>.jsonl)
uv run python scripts/store.py compare --store stores/<repo_name> \
    --spec my_specs/object_pose.ttl --rollout-log outputs/rollout/<timestamp>.jsonl [--no-hints]
```
(Specs for Cutlery exist: `specs/cutlery_arrangement/{object_pose,image_augmentation,object_property}.ttl`.)

### D3. Simulator shell (`make launch-sim`, or `source scripts/sim_env.sh`)
```bash
make launch-sim
export HF_USER=<your-huggingface-username>     # set again in this shell; hf/wandb login not needed for local recording

# state machine
python scripts/datagen/generate.py \
    --task HCIS-CutleryArrangement-SingleArm-v0 \
    --num_demos 50 \
    --device cuda --enable_cameras --headless \
    --record --use_lerobot_recorder \
    --lerobot_dataset_repo_id ${HF_USER}/<repo_name>
# add --seed N for reproducibility (default time-based); --num_envs N for parallel; --resume to append

# keyboard teleop (needs GUI window with keyboard focus; do not use --headless)
python scripts/teleop.py \
    --task HCIS-CutleryArrangement-SingleArm-v0 \
    --teleop_device keyboard \
    --device cuda --enable_cameras \
    --record --use_lerobot_recorder \
    --lerobot_dataset_repo_id ${HF_USER}/<batch> \
    --num_demos 1
# keys: N = save episode + reset, R = discard + reset, (B = start control, per docs, handler not in repo), Ctrl+C = finalize and close dataset

# rollout / evaluation
python scripts/rollout.py \
    --task=eval/cutlery_arrangement_eval.py \
    --policy_type=lerobot-diffusion \
    --policy_checkpoint_path=outputs/train/<job>/checkpoints/last/pretrained_model \
    --device=cuda --enable_cameras \
    --eval_rounds=50
# optional: --num_envs N, --policy_action_horizon N, --policy_language_instruction "...", --episode_length_s S, --seed 42 (default), --headless
```
Per-run log: `outputs/rollout/<YYYYmmdd-HHMMSS>.jsonl` (rollout.py:575), relative to the CWD the script was started from (repo root).

### D4. teleop details (answers to task item 3, from code)
- Task choice: `--task` only (no default) via `resolve_task` (teleop.py:155); None -> error.
- `--num_demos`: stop condition `exported_successful_episode_count + resume_count >= num_demos` evaluated right after a reset (teleop.py:402-409). Saved episodes only. `0` = never stops.
- Seed: `env_cfg.seed = args_cli.seed if not None else int(time.time())` (:159).
- Success check: not applied; operator's N decides (see C3).
- Ctrl+C: SIGINT handler sets `interrupted`; loop exits; `finally` restores handler, calls `env.recorder_manager.finalize()` if it exists, then `env.close()`, `simulation_app.close()` (:361-438). So Ctrl+C finalizes the dataset. An episode in progress that was not ended with N is NOT exported (docs say the dataset is closed; episodes are written at reset). Do not `kill -9` (dataset unloadable, per docs).
- `--resume` (lerobot recorder): `EXPORT_SUCCEEDED_ONLY_RESUME`; existing episode count read from the dataset and added to the count (:194-195, :353-357).

### D5. rollout details (answers to task item 4, from code)
- Seeds: `env_cfg.seed = args_cli.seed` (default 42), printed `[rollout] seed = ...` (:619-620). Episode ids are global: `reset_rollout_round(env, episode_start)` sets `env._rollout_episode_ids = [episode_start + env_id ...]` (:602). Round r covers episodes `episodes_done .. episodes_done+batch-1`.
- Log path: `outputs/rollout/<time.strftime('%Y%m%d-%H%M%S')>.jsonl` (:575), opened after first reset; flushed after every round.
- Header fields (:576-586): `type="header"`, `version=1`, `eval_file`, `eval_sha256`, `task`, `seed`, `checkpoint`, `num_envs`, `episode_length_s`, `robot_base`, `fixed_objects`.
- Per-episode fields: `type="episode"`, `episode`, `status` in {succeeded, failed, aborted}, `factors` {`object_position`, `lighting`}, optional `instruction` (rollout_log.py:60-64).
- Success: `reset_terminated` (success DoneTerm) counts as success; time out is failure; first outcome per env latched (:747-750).
- `--episode_length_s`: None -> `env_cfg.episode_length_s` of the task (40 for Cutlery eval, :156 of the eval file).

*Source inspection only. Nothing was executed, installed, or imported.*
