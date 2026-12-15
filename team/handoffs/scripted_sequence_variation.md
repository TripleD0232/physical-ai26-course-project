# Sequence variation

How does utensil order affect trajectories and completion?

## Start and ownership

Read AGENTS.md, team/PROJECT.md, team/OWNERSHIP.md, team/INTERFACES.md, both protocols, TIMELINE.md and TELEOP_GUIDE.md. Refresh your approved Issue and progress. Complete your own ten successful teleop episodes separately.

Own `packages/simulator/src/simulator/datagen/state_machine/variants/sequence_variation.py` (start from `selector_example.py` there), `configs/collection/sequence_variation.yaml` and distinct batch copies, plus `tests/team/test_sequence_variation.py`. Keep shared registration, recorder, evaluation and other policies untouched.

**Inputs and dependencies** — Pinned original policy, selector example, approved sequence_variation config, common pilot seeds and collector access.

## Implementation order

1. Trace original and example in the pinned checkout. Create only your owned files. Use a deterministic per-episode random stream separate from scene sampling. Note the team reach fix in `_phase_lift` (see team/PROJECT.md): include far-knife starts (y 3.17–3.20, via `--start_ranges`) in every check.
2. Trace where object references, destination signs and completion flags are bound. Verify the original order before defining its reverse.
3. Create an ordered list of object and destination pairs. Reuse original per-object motions. Keep fork left and knife right regardless of order. Choose once per episode and reset all order state.
4. Pilot reversed order first. If stable, consider a deterministic nearer-first rule with a documented tie break and logged choices. Inspect interference with the already placed object.
5. Before registration, run your class locally with `PAI_ALLOW_DEV_POLICY=1` and `--scripted_policy dev:simulator.datagen.state_machine.variants.sequence_variation:<Class>` (see team/INTERFACES.md). Then request selector integration from data with factory, parameter bounds and tests. Run a bounded pilot after approval. Review clips with a technical peer before scaling.

## Pilot and acceptance

Check both orders on shared starts. Confirm the second utensil is attempted exactly once and destinations never swap. Report completion by order and second-object failures. Test repeatability, bounds, invalid values and reset isolation. Save 5–10 valid pilot episodes if caps allow. Verify official success, both cameras, schema and pinned reload. Report actual attempts and shortfalls. By Dec 17 simplify if necessary. Use fixed reverse order with the original per-object routines.

## Decisions and delivery

Handle local implementation and debugging independently. Stay within this strategy. Require peer review of behavior changes and team approval for quota or distribution changes. Escalate blockers with evidence, alternatives and a recommendation. Respect approved cost and runtime limits.

Publish approved raw HF revision, parameter log, config, code SHA, QA manifest, throughput, failures and method summary. Send to data for curation and evaluation for descriptive comparison. Execute later assignments through config.

Update `team/progress/scripted_sequence_variation.md` and the Issue with actual evidence, pending checks and next recipient.
