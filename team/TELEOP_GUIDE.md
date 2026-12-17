# Ten accepted keyboard demonstrations per member

Six members × ten = 60. These are demonstrations for data analysis or training. Learned-policy rollouts are separate.

## Before starting

Get your collector ID, destination and seed from team/DATASETS.md (Planned and in progress), time limit and simulator slot. Confirm a Linux x86_64 Ubuntu 22.04+ desktop with RTX RT cores, at least 16 GB VRAM (12 GB has worked headless), NVIDIA driver 580.x only (590 and newer crash Isaac Sim 5.1 at startup in `librtx.scenedb`; seen on 595 and 620), about 40 GB for the environment plus data space. A100/H100 are training-only here. Check Python 3.11, uv, make, Git submodules, ffmpeg, build tools and `nvidia-smi`. Leave active Conda environments (`conda deactivate`, also in tmux, which keeps the environment it was started with). If Isaac Sim logs `vkCreateInstance failed` / `ERROR_INCOMPATIBLE_DRIVER` or `GPU Foundation is not initialized` and then hangs, run `env | grep -E '__EGL_VENDOR_LIBRARY_DIRS|LD_LIBRARY_PATH'`. A Conda path there stops the NVIDIA Vulkan driver from loading: `unset __EGL_VENDOR_LIBRARY_DIRS` and start again (seen 2026-12-15 on a lab workstation). Have the agent check pinned course instructions and guide installation.

Host sequence (verified in the pinned source, 2026-12-15): install once with `make install-sim`, then run `make launch-sim` from the desktop session. The simulator shell sets `HF_LEROBOT_HOME=<repo>/datasets`, so recordings land in `datasets/<org>/<batch>`; recording from another shell puts them in the Hugging Face cache. Use the documented container if needed. Check the simulator shell, display and keyboard focus. Teleop needs the GUI, so never use `--headless`. For transfer, authenticate privately with `hf auth login` and check `hf auth whoami` in the relevant shell. Confirm organization write access. Never paste credentials in chat.

Have the agent fill in this command. It needs a fresh destination and your approved seed; the default seed is the clock time, which is not reproducible. In `teleop.py`, `--num_demos` counts **saved** (N-pressed) episodes, not attempts. Start with one save, then use a fresh batch for the balance, or `--resume` on the same batch (episodes already saved count toward `--num_demos`).

```bash
python scripts/teleop.py --task HCIS-CutleryArrangement-SingleArm-v0 \
  --teleop_device keyboard --device cuda --enable_cameras \
  --record --use_lerobot_recorder --seed <approved_seed> \
  --lerobot_dataset_repo_id <organization>/<unique_batch> --num_demos 1
```

## In the Isaac Sim window

| Keys | Action |
|---|---|
| B | Begin control and recording after each reset |
| W / S | Forward / backward |
| A / D | Left / right (see note below the table) |
| J / K | Up / down |
| H / L | Roll − / + |
| U / I | Pitch − / + |
| Q / E | Yaw − / + |
| C / M | Open / close |
| N / R | Save and reset / discard and reset |

Notes from the source (key table checked against `franka_keyboard.py`, 2026-12-17; thanks to collector_03): only N and R are bound in this repository; B is handled by leisaac and is documented, not verified here. `franka_keyboard.py` maps A and D with the opposite sign to its own on-screen table, so the first time, tap A and D to see which way the hand moves, and trust the window. The standard start positions now match the evaluation's (PROJECT.md).

**Finish within 40 seconds** of pressing B: QA rejects longer episodes (the graded episode limit). Practise before recording. **Don't touch the plate:** teleop has no attempt log, so QA measures the squares from the plate's start position; press R if the plate moves. Lift one utensil at a time and don't knock the other (team decision 2026-12-17).

Approach above an object, lower, close, lift, move, lower and release. Repeat for the other utensil. Confirm the fork is on the robot's left (smaller x) and knife on the right (larger x), each inside a 10 × 10 cm square centered 12 cm from the plate center. The script trusts N. Discard uncertain attempts with R. Press B again after reset. Saved count controls the limit. Allow reset and finalization, use Ctrl+C for early exit and verify the dataset reopens.

## Before claiming completion

Inspect both videos, reset and final frames, state curves, metadata and verified placement. Have the agent check LeRobot load and ingestion in the general shell. Record discards, QA rejections and accepted counts. Replace rejected episodes within approved bounds. Upload your own batch to the approved HF dataset repository, record its exact SHA and episode indices, and check a pinned download. Post your manifest and visual evidence link in your Issue. Tell data which ten passed. Existing data requires the same traceability and approval.
