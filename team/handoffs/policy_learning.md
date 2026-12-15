# Policy learning

Choose the common architecture and training method independently. Own training configuration, wrapper, W&B logging and checkpoints.

## Start and ownership

Read AGENTS.md, team/PROJECT.md, team/OWNERSHIP.md, team/INTERFACES.md, both protocols, TIMELINE.md and TELEOP_GUIDE.md. Refresh your approved Issue and progress. Complete your own ten successful teleop episodes separately.

Use the paths assigned in OWNERSHIP.md. Own your module tests and evidence.

**Inputs and dependencies** — Verified rollout contract, pinned curated dataset, approved compute and training copy.

## Implementation order

1. Choose an architecture compatible with the pinned rollout loader and available hardware. Explain tradeoffs and communicate preprocessing, memory and horizon requirements early.
2. Verify general-shell training flags and local dataset root behavior. Download the exact revision. Confirm features and processors. Use a fresh output directory and verify W&B run visibility without exposing credentials.
3. Benchmark memory and steps per second on a short run. Estimate full run hours and cost. Agree on a comparable update budget, seed strategy and checkpoint rule before comparison.
4. Train the original baseline first. Release a usable development checkpoint promptly. Apply the locked recipe to both expansions and record deviations. Keep optional tuning separate from held-out results.

## Pilot and acceptance

On a tiny valid dataset obtain finite loss, save and reload model, config and processors, and check finite eight-value actions with the rollout adapter. Confirm a clean pinned download and matching policy type. Report loader or memory failures immediately.

## Decisions and delivery

Handle local implementation and debugging independently. Coordinate contract or experimental changes with affected owners. Escalate blockers with evidence, alternatives and a recommendation. Respect approved cost and runtime limits.

Publish HF model repo and SHA, W&B link, curves, resolved training settings, processor details, timing and manifest to evaluation. Provide report-ready architecture and optimization notes.

Update `team/progress/policy_learning.md` and the Issue with actual evidence, pending checks and next recipient.
