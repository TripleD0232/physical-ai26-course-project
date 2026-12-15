# Data pipeline and experimental design · progress

- **2026-12-15 · data (coordinator) · bootstrap**
  - **Status:** shared base released on `feat/shared-collection` (see the PR and the team Issue).
  - **Completed:**
    - Team fork created and collaborators invited.
    - Source traced and verified ([evidence/bootstrap_2026-12-15.md](../evidence/bootstrap_2026-12-15.md)).
    - Scripted-policy selector with `selector_example`, attempt log, `--accept_on`, collection config checker, `make test-team`.
  - **Decision:** standard collection = evaluation distribution. The task config is aligned and guarded by a test.
  - **Tests:** `make test-team` 49 passed. Simulator-shell rejection checks 5/5 passed.
  - **Pilot:** see the evidence file (original vs selector_example, seed 1001, 10 attempts each, headless, RTX 3090).
  - **Teleop:** 0 of 10 accepted (waiting for the HF organization and a desktop slot).
  - **Credits used:** 0.
  - **Blockers:** HF organization (coordinator), W&B project (policy), GPU and desktop inventory (coordinator).
  - **Next:**
    - Baseline batch config after pilot review.
    - Targeted-range override for `generate.py` before Dec 18.
    - Validate, index and build modules.
