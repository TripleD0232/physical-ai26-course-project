# NTU Physical AI | Robot Learning from Evaluation Feedback

Six members, Entry Level only. The NYCU HCIS Lab course guide supplies the shared framework. NTU governs local deadlines and presentation rules.

**Question.** With the same budget of additional successful demonstrations, does targeting observed weaknesses improve held-out Cutlery Arrangement success more than adding standard data?

Use `HCIS-CutleryArrangement-SingleArm-v0`. Preserve `eval/cutlery_arrangement_eval.py` and the 40-second graded limit. Both utensils must be inside their respective 10 × 10 cm squares centered 12 cm from the plate center, fork at smaller x and knife at larger x. Use the official implementation for exact boundary semantics.

## Course obligations

PDF §§2.1, 3, 5–7 require one predefined task, demonstration collection, training, evaluation and verification on at least one justified axis. Show credible before/after evidence, failures, reproducibility and generalization. See TIMELINE.md for submission checks. No assumed grade weights, bonus or mandatory novel architecture.

## Team commitments

- Start the original scripted baseline immediately. Use real feedback, a matched control and separate held-out trials. Prioritize the primary comparison over additional training runs.
- Develop trajectory, sequence and grasp variants independently. All six members also contribute ten successful keyboard demonstrations each. Characterize every method.
- Use the course recorder, simulator, LeRobot and verification tools. Thin YAML-driven modules exchange versioned artifacts. GitHub holds code and small records, HF hosts data and checkpoints, W&B tracks training. No scheduler.
- Local first with 50 shared GlowsAI credits, prioritized for policy training. Other roles find their own compute first and request credits on their Issue only if they have none. Measure capacity before scale-up. Freeze Dec 21, document Dec 22, meet Dec 23, submit Dec 24, 2026.

## Recorded decisions

- **2026-12-15 · Team fork.** https://github.com/TripleD0232/physical-ai26-course-project (default branch `main`). The course repository is `upstream`, fetch only. Role assignments are recorded in the GitHub Issues.
- **2026-12-15 · "Standard" means the evaluation distribution.** The course task config's default collection ranges did not cover the evaluation's start positions, lighting or wording. The task config now samples exactly what `eval/cutlery_arrangement_eval.py` samples, checked by `tests/team/test_collection_matches_eval.py`. The baseline, standard expansion, variants and teleop all use it. Targeted additions use approved sub-ranges inside it, and the evaluation file stays unchanged.
- **2026-12-15 · Our baseline is the course policy plus a reach fix.** The course scripted policy lifted each utensil straight up. When the knife started far from the robot (y > ~3.16, about 40% of evaluation starts), that put the arm at its reach limit, and it dropped the knife on the way to the plate. `_phase_lift` in `cutlery_arrangement.py` now pulls the lift target to at most 0.66 m in front of the robot base; nothing else changed. On paired starts it succeeded 12/12 vs 5/12, and it kept every course success. "Original" in all comparisons, and every variant that builds on the state machine, means this fixed version; the report states the change and cites `team/evidence/bootstrap_2026-12-15.md`.
- **2026-12-15 · Hugging Face organization: `pai26NTUteam1`.** Datasets and models are shared there. Destinations per contributor are assigned in the Issues. Nothing is uploaded until a pilot upload and a clean download have been checked.
- **2026-12-16 · Course announcement (TA, the only one for the final project).** We are team 1. Deadline 2026-12-24 23:59. Advanced Level is closed: Entry Level only, improving our task (data collection, model architecture, training or inference). Deliverables: a written report as the assignment instructions say, and a recorded oral presentation of at most 15 minutes, in Chinese or English, uploaded to YouTube with its link on the report's first page. Groups will peer-review each other's videos. There is no leaderboard and no separate submission platform. GPU account credentials will come in the group announcement; use them carefully. The presentation is made outside this repository. Neither the announcement nor the course PDF states a rule on using or crediting AI tools.
- **2026-12-16 · Placement aim stays at 0.10 m.** The course state machine places fork and knife 0.10 m from the plate, 2 cm short of the evaluation square centres (0.12 m). A paired test (seed 5001, 48 identical starts each, baseline with reach fix) found 0.12 centred the fork (mean miss 2.3 → 0.1 cm) but saved fewer episodes (45 → 44), because the state machine's own success check requires both utensils within 0.15 m of the plate and the knife then lands near that limit. Official successes were 46 vs 47, within noise. The baseline is unchanged; the tested change remains on branch `data/place-offset-012`, unmerged.

Start with OWNERSHIP.md for people, INTERFACES.md for contracts and the two protocols for decisions. No implementation or benchmark is implied by this plan.
