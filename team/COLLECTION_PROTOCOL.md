# Recording and acceptance

Use the pinned task and recorder contract in PROJECT.md and INTERFACES.md. The coordinator owns the original policy. All contributors use the same shared collector except keyboard operators, who follow TELEOP_GUIDE.md.

## Assignment cycle

1. Refresh the approved Issue and exact config commit. Confirm owner, method, distribution, successful count, seeds, caps, unique destination and reviewer. A changed assignment requires a new recorded revision. Resolve conflicts before the affected run.
2. Pilot 5–10 valid demonstrations under explicit attempt and time limits. Use course camera, recording and LeRobot recorder flags together. Per PDF §5.4 scripted `--num_demos` counts attempts. Always pass `--seed` and `--attempt_log`. The log records the state machine's check and the official task check per attempt. Track attempted, state-machine saved, rejected and QA-accepted totals separately. Stop at the approved bound or target. Finalize gracefully with Ctrl+C if needed. Never hard-kill or append to frozen output. For approved scripted batches, `scripts/team/collect.py <approved config>` does this: it passes the seeds, attempt log and targeted ranges, stops with SIGINT at the target or a cap, and writes a manifest. Run it with `--dry-run` first.
3. Compare completion against official task success. Inspect first and last frames, both cameras, task text, curves, timing, object columns, lighting, valid actions and video decoding. Check counts, features and first recorded factors. Review ambiguous outcomes manually and quarantine invalid episodes with reasons. Keep raw data immutable. Confirm load and store ingestion. A missing field is an error. A legitimate coverage violation is a finding.
4. Publish the approved raw batch to a per-contributor HF repo. Resolve commit SHA and reload a pinned download. Link the attempt log, config, code, per-episode provenance, QA evidence, cost and throughput in the Issue. A technical peer reviews behavior, compatibility, evidence and deviations. Only count pilot data toward a quota when approved, compatible and deduplicated.
5. Team approves scale-up in the Issue and linked YAML. Report shortfalls, rejection rates and stop reason at limits. Never loop to fill a quota without bounds. Refresh before each batch. Data-only publication needs an evidence update, with PRs for tracked changes.

## Planning numbers

Original about 100 accepted, each variant about 100, fresh standard and targeted additions about 50 each. These are estimates subject to pilots. Only ten successful teleop demos per member are fixed. Scale matched arms together. Keep method and environment sampling separate.

## Target request from evaluation

Open a GitHub Issue using assignments/TEMPLATE.md. Include baseline dataset and checkpoint revisions, spec and development log, failures/trials by region, uncertainty, competing explanation, desired object and ranges in environment-relative metres, other factors to hold fixed, matched count, priority and deadline. Data checks feasibility and translates into collection settings. Coordinator coordinates team approval and assigns the work. Evaluation checks achieved coverage afterward. Do not change official evaluation. If targeting fails, document rejection cost and request revised bounds or counts before continuing.
