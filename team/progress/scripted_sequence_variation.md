# Sequence variation · progress

- **2026-12-16 · sequence (@lannight93816) · module, tests and local dev pilot** (Issue #6, branch `feat/sequence-variation`)
  - **Status:** module and tests done, dev pilot done, waiting for review and registration.
  - **What it does:** `order: reverse_original` = fork first, then knife. The original is knife first (checked in `_PICK_ORDER`). Grasps, destinations, phase timing and the reach cap are the original's. The order is fixed, so the policy draws no random numbers of its own.
  - **Not done on purpose:** a nearer-first rule. With the standard start boxes the fork is nearer to the robot base in 99.98% of sampled starts (2 million draws), so it would be the reversed order under another name.
  - **Tests:** `make test-team` 155 passed (25 new). The new tests cover step-for-step equality of `order: original` with the original, destinations, one attempt per utensil, far-knife reach cap, reset isolation, fall-aborts and invalid values.
  - **Pilot (run):** headless, RTX 3090, 4 envs, commit `95d5685`, dev mode (`registered: false`, so nothing counts toward a quota). Paired starts: 8 of 8 in both rows.

    | Starts | Policy | Attempts | Official success | State-machine check |
    |---|---|---|---|---|
    | standard, seed 6001 | reversed | 8 | 8 | 8 |
    | standard, seed 6001 | original | 8 | 8 | 8 |
    | far knife (y 3.17–3.20), seed 6002 | reversed | 8 | 8 | 8 |
    | far knife (y 3.17–3.20), seed 6002 | original | 8 | 5 | 6 |

    - The three far-knife failures of the original are misplaced knives. Eight pairs are too few to claim that the reversed order is better.
    - Each utensil was attempted exactly once in all 18 reversed attempts (16 above plus a 2-attempt smoke run, seed 6000). Second-utensil failures: 0.
    - The placed fork did not move while the knife was handled (0.000 m in all 18).
    - Repeatability: seed 6000 run twice gave identical start and final positions.
    - `validate_dataset.py`: 16 of 16 recorded episodes accepted, both cameras decode, logs and episodes reconcile.
  - **Finding, needs a decision: double grasp.** In far-knife attempt 8 the utensils started 2.2 cm apart in x. The gripper closed on both, carried both to the fork's side, then picked the knife up again from beside the plate. It passes the official check and QA. About 2.3% of standard starts (simulated draws) have less than 2.5 cm between the utensils in x, so expect about 2 such episodes per 100 if the spacing is the cause. The attempt log shows it: `halves[0].others_moved_xy_m.knife` was 0.200 m there and at most 0.002 m in the other 17.
    - Recommendation: drop episodes where that value exceeds 0.02 m. Not implemented; it changes which episodes are saved.
  - **Throughput:** 4 envs, 8 attempts: about 25–27 min with recording, 4 min without. Recording writes two PNG files per frame inside the control loop.
  - **Teleop:** 0 of 10 accepted. The GUI works on this machine over VNC through an SSH tunnel (keys, N and R checked). Recording ran at 6 steps/s; with LeRobot's `image_writer_threads=8`, switched on from a local launcher outside the repository, 12 steps/s (real time is 60).
  - **Credits used:** 0.
  - **Pending:** clip review by the reviewer (clips are local until a Hugging Face destination is assigned), upload and pinned reload, teleop seed and destination.
  - **Next:** registration by data, then an approved pilot batch.
- **2026-12-17:** pilot clips uploaded (private) to `pai26NTUteam1/pilot_sequence_variation_20261217`, revision `8a26f80`, tag `v3.0`; a fresh download is byte-identical and the QA from #18 accepts 15 of 16 (episode 15, the double grasp, is rejected by `one_at_a_time` as intended). Original-policy far-knife failures posted on PR #15.
- **2026-12-18, feedback round 1 (#26 request 3): fork-first batch done.**
  - Config `configs/collection/batches/sequence_variation_20261218.yaml` (PR #28): seed 55001, standard starts, `accept_on: both`, target 54, caps 72 attempts / 240 min. Run with `scripts/team/collect.py ... --num_envs 4` on one RTX 3090, commit `f88fdb5`, clean tree.
  - Result: 55 accepted of 56 attempts in 76.5 min (the new background image writer makes recording about 3× faster than in the pilot). The one failure (attempt 31) knocked the knife 2.5 cm while handling the fork, then missed the knife grasp; it was not saved.
  - QA (`validate_dataset.py`, `one_at_a_time` judged with fork first): 55 of 55 accepted, 79,475 frames, official success recomputed 55, logs and episodes reconcile.
  - Uploaded (private) to `pai26NTUteam1/cutlery_sequence_variation_20261218`, revision `c551177d3d0af1f6d45500e10e66ee4f90dbeda1`, tag `v3.0`. A fresh download of that revision is byte-identical (8 of 8 files) and gives the same QA result.
  - Teleop: 0 of 10 so far. Credits used: 0.
