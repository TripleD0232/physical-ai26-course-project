# Grasp variation

Can modest changes in contact location diversify successful pickups without changing transport or order?

## Start and ownership

Read AGENTS.md, team/PROJECT.md, team/OWNERSHIP.md, team/INTERFACES.md, both protocols, TIMELINE.md and TELEOP_GUIDE.md. Refresh your approved Issue and progress. Complete your own ten successful teleop episodes separately.

Own `packages/simulator/src/simulator/datagen/state_machine/variants/grasp_variation.py` (start from `selector_example.py` there), `configs/collection/grasp_variation.yaml` and distinct batch copies, plus `tests/team/test_grasp_variation.py`. Keep shared registration, recorder, evaluation and other policies untouched.

**Inputs and dependencies** — Pinned original policy, selector example, approved grasp_variation config, common pilot seeds and collector access.

## Implementation order

1. Trace original and example in the pinned checkout. Create only your owned files. Use a deterministic per-episode random stream separate from scene sampling. Note the team reach fix in `_phase_lift` (see team/PROJECT.md): include far-knife starts (y 3.17–3.20, via `--start_ranges`) in every check.
2. Inspect object geometry, local axes, gripper opening, collision shapes and baseline grasp transform. Identify a feasible handle region for each utensil. Never guess world-frame offsets.
3. Begin with one small bounded translation along a validated local handle axis. Apply it consistently to approach and grasp. Preserve object order, transport strategy and placement goals. Account for changed object-to-hand transform at release.
4. Check reachability, finger clearance, contact, slips and final placement on video. Only consider a bounded orientation change after translation works, in a separately logged pilot.
5. Before registration, run your class locally with `PAI_ALLOW_DEV_POLICY=1` and `--scripted_policy dev:simulator.datagen.state_machine.variants.grasp_variation:<Class>` (see team/INTERFACES.md). Then request selector integration from data with factory, parameter bounds and tests. Run a bounded pilot after approval. Review clips with a technical peer before scaling.

## Pilot and acceptance

Verify zero offset reproduces the original. Compare pickup success, slips and final errors by utensil and offset. Confirm actual contact differs. Test repeatability, bounds, invalid values and reset isolation. Save 5–10 valid pilot episodes if caps allow. Verify official success, both cameras, schema and pinned reload. Report actual attempts and shortfalls. By Dec 17 simplify if necessary. Use one verified small offset on one utensil only. If no stable nonzero change works by Dec 17, escalate with clips and retain baseline data separately.

## Decisions and delivery

Handle local implementation and debugging independently. Stay within this strategy. Require peer review of behavior changes and team approval for quota or distribution changes. Escalate blockers with evidence, alternatives and a recommendation. Respect approved cost and runtime limits.

Publish approved raw HF revision, parameter log, config, code SHA, QA manifest, throughput, failures and method summary. Send to data for curation and evaluation for descriptive comparison. Execute later assignments through config.

Update `team/progress/scripted_alternative_strategy.md` and the Issue with actual evidence, pending checks and next recipient.
