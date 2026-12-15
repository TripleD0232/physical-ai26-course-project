# Workstream directory

Assign real people in Issues. All six also follow [TELEOP_GUIDE.md](TELEOP_GUIDE.md). Paths are relative to the fork; the simulator paths were resolved at bootstrap (2026-12-15). `<sm>` below is `packages/simulator/src/simulator/datagen/state_machine`. Only the data owner edits common selector wiring.

| Handoff | Owned implementation and dependency |
|---|---|
| [Data and experimental design](handoffs/data_pipeline.md) | Shared contracts, collector and selector (`packages/simulator/src/simulator/datagen/{selection,attempt_log,start_ranges}.py`, the team hooks in `scripts/datagen/generate.py`, `<sm>/variants/{selector_example,episode_rng}.py`), original policy, scripts/team/{collection_config,collect,validate_dataset,index_datasets,build_dataset}.py, collection templates, dataset configs and catalog. Receives approved requests and raw batches. |
| [Policy learning](handoffs/policy_learning.md) | scripts/team/train.py, training settings and checkpoint publication. Needs pinned data. |
| [Evaluation](handoffs/evaluation.md) | scripts/team/{evaluate,analyze}.py, filled specs in my_specs/, evaluation copies of experiment configs and results. Needs data first, then checkpoints. |
| [Trajectory](handoffs/scripted_trajectory_variation.md) | `<sm>/variants/trajectory_variation.py`, `configs/collection/trajectory_variation.yaml` and batch copies, `tests/team/test_trajectory_variation.py`. Needs selector example. |
| [Sequence](handoffs/scripted_sequence_variation.md) | `<sm>/variants/sequence_variation.py`, `configs/collection/sequence_variation.yaml` and batch copies, `tests/team/test_sequence_variation.py`. Needs selector example. |
| [Grasp](handoffs/scripted_alternative_strategy.md) | `<sm>/variants/grasp_variation.py`, `configs/collection/grasp_variation.yaml` and batch copies, `tests/team/test_grasp_variation.py`. The alternative strategy filename now refers exclusively to grasp variation. |

Data maintains shared templates and original collection configs. Variant owners create distinct approved copies. Policy owns training copies under configs/experiments/ with a training suffix. Evaluation creates separate development and final copies linked to training manifests. Coordinator reviews comparable settings. Each owner edits only their own progress, run records, tests, report evidence and assigned documentation.

Use short `feat/<descriptive-work>` branches from the agreed base. Review (decided 2026-12-15): the coordinator reviews the three variant owners' PRs and pilots. Data, policy and evaluation owners review and merge their own routine PRs, and they flag changes that affect another role on that role's Issue. Coordinate interfaces with affected owners and experiments with the coordinator and team. Describe change, reason, dependencies, actual tests, limitations and evidence. Request branch protection if available. Post reachable updates early. Data-only work uses HF and Issues. Use assignments/TEMPLATE.md to hand work between roles.
