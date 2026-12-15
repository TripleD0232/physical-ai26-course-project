# Data pipeline and experimental design

Turn traceable raw demonstrations into reproducible training datasets. Own shared infrastructure, original baseline, QA, curation and experiment coordination. Start after the master bootstrap.

## Start and ownership

Read AGENTS.md, team/PROJECT.md, team/OWNERSHIP.md, team/INTERFACES.md, both protocols, TIMELINE.md and TELEOP_GUIDE.md. Refresh your approved Issue and progress. Complete your own ten successful teleop episodes separately.

Use the paths assigned in OWNERSHIP.md. Own your module tests and evidence.

**Inputs and dependencies** — Approved collection settings, raw HF revisions, pinned editing APIs and evaluation requests.

## Implementation order

1. Run the original scripted pilot and freeze a representative baseline early. Benchmark transfer, collection and storage. Give policy and evaluation the same pinned dataset immediately.
2. Build validation and a CPU-friendly metadata catalog. Use the episode identity in INTERFACES.md. Keep raw data immutable. Record missing fields and exclude records that cannot support the requested selection.
3. Inspect installed LeRobot selection and merge capabilities on a small copy. Implement explicit lists, deterministic random subsets, per-method counts and condition filters. Reject incompatible schemas, duplicate ancestry and insufficient candidates. Never concatenate Parquet or video files manually.
4. Check indices, video offsets, timestamps, task references, statistics, normalization and custom fields after editing. If editing drops metadata, stop publication and propose a supported alternative. Keep baseline work moving.
5. Review variant registration and QA independently. Translate approved evaluation requests into bounded fresh batches. Build both expansions from the identical baseline and disjoint additions.

## Pilot and acceptance

Rebuild a tiny mixed subset twice and compare source identities. Test duplicate, insufficient and incompatible inputs. Reload pinned HF output, decode first and last samples, reconcile all counts, run official ingestion and verify. Explain any coverage violations.

## Decisions and delivery

Handle local implementation and debugging independently. Coordinate contract or experimental changes with affected owners. Escalate blockers with evidence, alternatives and a recommendation. Respect approved cost and runtime limits.

Publish loadable HF datasets, exact commits, output-to-source maps, measured costs and manifests to policy and evaluation. Coordinate the joint smoke test in MASTER_HANDOFF.md.

Update `team/progress/data_pipeline.md` and the Issue with actual evidence, pending checks and next recipient.
