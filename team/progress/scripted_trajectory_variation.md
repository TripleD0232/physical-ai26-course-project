# Trajectory variation · progress

- **2026-12-17 · yrzheng0419 (trajectory variant, Issue #5) · dev pilot done, bounds set**
  - **Status:** module, unit tests and config template on `feat/trajectory-variation`; local dev pilot finished; ready for clip review and registration.
  - **Completed:**
    - `TrajectoryVariationStateMachine`: after the grasp, the lift (phase 3) and move-above-place (phase 4) targets are raised by one offset per env and episode, drawn from `EpisodeRng` in `[lift_offset_low_m, lift_offset_high_m]`. Equal bounds give one fixed offset; 0/0 is the original. Approach, grasp, order, release, retreat, goals, durations and the reach cap are unchanged.
    - `episode_info()` logs the bounds, RNG episode and seed, each env's offset, and per utensil the peak end-effector height, the carry height at the end of transport and the path length over phases 3–4.
  - **Decision:** allowed range **−0.05 to +0.03 m** (was ±0.05). Reason below.
  - **Tests:** `make test-team` passed on the server after each commit (154 with the first commit). Unit tests run without Isaac Sim: 0/0 reproduces the original actions and global RNG draws exactly; the offset changes only the phase 3–4 height; the reach cap still holds; same seed reproduces offsets; out-of-range, reversed, non-numeric and non-finite bounds are rejected; reset clears the episode.
  - **Pilot** (lab server, 1× RTX 3090, headless, 4 envs × 2 rounds per arm, `--accept_on both`; arms with the same seed start from the same object positions):

    | Arm | Starts | Seed | Offset (m) | Official success | Notes |
    | --- | --- | --- | --- | --- | --- |
    | far_zero | far knife (y 3.17–3.20) | 5401 | 0 | 7/8 | |
    | far_high | far knife | 5401 | +0.05 | 4/8 | one round aborted: plate fell off the table (env 0) |
    | far_low | far knife | 5401 | −0.05 | 8/8 | |
    | far_zero_b | far knife | 5403 | 0 | 8/8 | carry height 0.906–0.909 |
    | far_high_b | far knife | 5403 | +0.05 | 4/8 | state machine 8/8, no falls: 4 placements failed the task check |
    | far_sampled_b | far knife | 5403 | −0.050…+0.032 | 8/8 | carry height 0.853–0.940, follows the offset |
    | std_zero | standard | 5402 | 0 | 6/8 | |
    | std_sampled | standard | 5402 | −0.031…+0.040 | 7/8 | |

    - The offset moves the carry height over the plate almost one to one (e.g. +0.032 → +0.032 m, −0.050 → −0.055 m). The peak height stays about 1.08 m because the original lift target follows the held object; the variation is in the carry, not the peak.
    - +0.05 is the only setting that failed: 8/16 against 15/16 at 0 on the same far-knife starts. Everything from −0.05 to about +0.04 matched the baseline.
  - **Limitations:** 8 attempts per arm; failed attempts are not recorded, so the +0.05 failure mode is inferred from final object positions. Standard-start arms ran before the carry-height metric was added.
  - **Teleop:** 0 of 10 accepted. Keyboard teleop on the headless server verified through Isaac Sim WebRTC livestream (`--livestream 2`); waiting for seed and destination.
  - **Credits used:** 0.
  - **Blockers:** none. Registration in `SCRIPTED_POLICIES` (data owner) and reviewer approval of clips.
  - **Next:** clip review (reviewer), PR and registration request (data owner), then an approved batch config (about 100 episodes, −0.05 to +0.03, standard distribution) after approval.
