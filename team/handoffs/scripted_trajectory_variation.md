# Trajectory variation

Can transport path diversity improve demonstrations while preserving grasp and order?

## Start and ownership

Read AGENTS.md, team/PROJECT.md, team/OWNERSHIP.md, team/INTERFACES.md, both protocols, TIMELINE.md and TELEOP_GUIDE.md. Refresh your approved Issue and progress. Complete your own ten successful teleop episodes separately.

Own `packages/simulator/src/simulator/datagen/state_machine/variants/trajectory_variation.py` (start from `selector_example.py` there), `configs/collection/trajectory_variation.yaml` and distinct batch copies, plus `tests/team/test_trajectory_variation.py`. Keep shared registration, recorder, evaluation and other policies untouched.

**Inputs and dependencies** — Pinned original policy, selector example, approved trajectory_variation config, common pilot seeds and collector access.

## Implementation order

1. Trace original and example in the pinned checkout. Create only your owned files. Use a deterministic per-episode random stream separate from scene sampling.
2. Trace the original lift, transport and descent phases. Note the team reach fix in `_phase_lift` (lift target capped 0.66 m in front of the robot base, see team/PROJECT.md): a higher lift moves the gripper back toward the reach limit, so include far-knife starts (y 3.17–3.20) in every check. Identify safe clearances and coordinate frames from the actual scene.
3. Keep approach, grasp, order, release and goals fixed. Introduce one bounded transport-height change after grasp. Derive feasible limits from workspace and object clearance. Log the sampled offset per attempt.
4. Only after stable lifts consider one intermediate waypoint. Hold speed and all unrelated parameters fixed. Check phase transitions, collisions, slips and timeout.
5. Before registration, run your class locally with `PAI_ALLOW_DEV_POLICY=1` and `--scripted_policy dev:simulator.datagen.state_machine.variants.trajectory_variation:<Class>` (see team/INTERFACES.md). Then request selector integration from data with factory, parameter bounds and tests. Run a bounded pilot after approval. Review clips with a technical peer before scaling.

## Pilot and acceptance

Compare path length, peak lift, duration and drops on common starts. Confirm zero offset restores original behavior. Test repeatability, bounds, invalid values and reset isolation. Save 5–10 valid pilot episodes if caps allow. Verify official success, both cameras, schema and pinned reload. Report actual attempts and shortfalls. By Dec 17 simplify if necessary. Use a single validated lift-height offset and remove extra waypoints.

## Decisions and delivery

Handle local implementation and debugging independently. Stay within this strategy. Require peer review of behavior changes and team approval for quota or distribution changes. Escalate blockers with evidence, alternatives and a recommendation. Respect approved cost and runtime limits.

Publish approved raw HF revision, parameter log, config, code SHA, QA manifest, throughput, failures and method summary. Send to data for curation and evaluation for descriptive comparison. Execute later assignments through config.

Update `team/progress/scripted_trajectory_variation.md` and the Issue with actual evidence, pending checks and next recipient.
