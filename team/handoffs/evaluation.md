# Evaluation and generalization

Own coverage, quality analysis, official rollout, uncertainty and feedback requests. Begin before the first checkpoint.

## Start and ownership

Read AGENTS.md, team/PROJECT.md, team/OWNERSHIP.md, team/INTERFACES.md, both protocols, TIMELINE.md and TELEOP_GUIDE.md. Refresh your approved Issue and progress. Complete your own ten successful teleop episodes separately.

Use the paths assigned in OWNERSHIP.md. Own your module tests and evidence.

**Inputs and dependencies** — Pinned dataset and catalog, official task specs, then matching checkpoint, processors and evaluation copy.

## Implementation order

1. Inspect official evaluation bounds and axis docs. Propose justified Object Poses requirements and separate development and held-out seeds. Copy the official template into my_specs/ and resolve every TODO. Preserve wording.
2. Ingest each dataset in a uniquely named store. Verify and archive findings and plots before reruns. Distinguish tool errors from genuine violations. Derive plate-relative metrics only from a validated scene reference.
3. Use the simulator shell and matching policy type, eval file, horizon, positive rounds and 40-second limit. Capture JSONL, screenshots and realized factors. Run general-shell compare against the corresponding training store with identical specs.
4. Classify failure stages such as missed grasp, dropped object, misplacement and timeout. Separate observations from hypotheses. Open a prioritized Issue for data using assignments/TEMPLATE.md. Include ranges, counts and alternatives. Leave work assignment to the coordinator.
5. Compare held-out policies in fixed strata and official per-dataset strata. Analyze all demonstration methods. Report uncertainty, empty bins and remaining limitations.

## Pilot and acceptance

Check ingestion and verification on pilot data. With a reloadable checkpoint, complete 2–3 trials and reconcile JSONL episode totals, statuses and success arithmetic with the official summary. Confirm comparison output and archived figures.

## Decisions and delivery

Handle local implementation and debugging independently. Coordinate contract or experimental changes with affected owners. Escalate blockers with evidence, alternatives and a recommendation. Respect approved cost and runtime limits.

Publish specs, manifest, compact tables, linked logs, screenshots and plots. Send development feedback to data and final results to the coordinator.

Update `team/progress/evaluation.md` and the Issue with actual evidence, pending checks and next recipient.
