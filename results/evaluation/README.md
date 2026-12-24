# Evaluation results (evaluation, Issue #4)

One folder per summary, written by `scripts/team/analyze.py` from rollout logs that `scripts/team/evaluate.py` produced.

- **[`summary_20261220/`](summary_20261220/README.md): the report summary**: held-out funnel figure, the seed-7101 chain and caveats.
- [`lab5070ti_t3_t1_act_20261221/`](lab5070ti_t3_t1_act_20261221/README.md) (lab 5070 Ti, Oscar): **T1 240k: 7101 30/50, held out 55/100** (vs T3 60k 49 / 5, p = 4 × 10⁻¹⁰; **vs its exposure-matched control 38/100: 35 / 18, p = 0.027; high-x knives 16/27 vs 0/27**; vs T3 120k on the same machine 45/100, 30 / 20, p = 0.20); T3 60k and 120k reproduce the L40S (146 and 139 of 150 episodes); ACT v2 seed 2 47/50; ACT v2 without the pretrained backbone **14/50**.
- [`lab3080ti_crosscheck_seed7101_20261221/`](lab3080ti_crosscheck_seed7101_20261221/README.md) (lab 3080 Ti, Oscar): ACT v2 47/50 and ACT v3 46/50 reproduce the L40S; **ACT v3 training seed 2: 48/50**; fork-first order is not stable across machines or seeds.
- [`t3_r2_60k_l40s_20261220/`](t3_r2_60k_l40s_20261220/README.md): T3 at 60k (matched exposure for T1 240k), L40S: **7101 4/50, held out 11/100** (T3 120k 47/100, paired 2 / 38, p = 1.5 × 10⁻⁹); no better than p1. Not a declared-pair arm (those run on the lab lane).
- [`act_v3_final_heldout_20261220/`](act_v3_final_heldout_20261220/README.md): **held out** 9101 + 9102: **ACT v3 final 400k + ensembling 96/100** (48/50, 48/50) vs ACT v2 92/100: paired 6 / 2, p = 0.29 (not significant); knife placed 99 vs 95; re-grasps in 7 episodes (v2: 0).
- [`act_v3_final_te001_seed7101_20261220/`](act_v3_final_te001_seed7101_20261220/README.md): ACT v3 final 400k + ensembling on 7101: **47/50**, the same as 120k and ACT v2 (ceiling).
- [`development_seed7101_20261218/`](development_seed7101_20261218/README.md): Diffusion v2 0/50, Diffusion p1 8/50, ACT p1 2/50 (π0.5 blocked); failure stages with `evaluate.py --diagnose`, `failure_modes.py` and `failure_figures.py`.
- [`v2_200k_seed7101_20261218/`](v2_200k_seed7101_20261218/README.md): Diffusion v2 at 200k updates 4/50 (100k: 0/50, paired p = 0.125; p1: 8/50); knife carried to the wrong side, knife knocked after placing.
- [`t3_r2_120k_seed7101_20261219/`](t3_r2_120k_seed7101_20261219/README.md): T3 Diffusion v2 under R2 at 120k, full 50: **22/50** (vs v2 200k 4/50, p < 0.0001; vs ACT v2 25/50, p = 0.65).
- [`pi05_v2_20k_seed7101_20261219/`](pi05_v2_20k_seed7101_20261219/README.md): π0.5 v2 20k 1/50; smooth motion and reaches the knife, but rarely grasps (knife lifted 3/50).
- [`teleop_act_40k_te001_seed7101_20261220/`](teleop_act_40k_te001_seed7101_20261220/README.md): teleop-only ACT 40k + ensembling **34/50** on the 49 teleop episodes (teleop-only Diffusion 0/50); fork-first, re-grasps in 12 episodes.
- [`teleop_diffusion_40k_seed7101_20261220/`](teleop_diffusion_40k_seed7101_20261220/README.md): teleop-only Diffusion 40k **0/50**; it fits offline (joints 1.4–7.9%) but never approaches the utensils closed-loop.
- [`heldout_p1_t3_20261220/`](heldout_p1_t3_20261220/README.md): **held out** 9101 + 9102: Diffusion p1 **10/100**, T3 120k **47/100** (ACT v2 + ensembling 92/100); paired p < 10⁻⁸ for each step.
- [`act_v3_120k_te001_seed7101_20261220/`](act_v3_120k_te001_seed7101_20261220/README.md): ACT v3 at 120k (intermediate) with ensembling **47/50**, the same as ACT v2 120k (2 vs 2 discordant); v3 re-grasps after a miss (2 episodes), v2 never does.
- [`act_v2_te001_heldout_20261219/`](act_v2_te001_heldout_20261219/README.md): **held out** 9101 + 9102: ACT v2 120k with ensembling **92/100** (48/50, 44/50), the headline's "before".
- [`act_v2_120k_te001_seed7101_20261219/`](act_v2_120k_te001_seed7101_20261219/README.md): ACT v2 120k with temporal ensembling 0.01: **47/50** (default 25/50; paired p = 3e-6). The fork stall is gone.
- [`act_v2_120k_seed7101_20261219/`](act_v2_120k_seed7101_20261219/README.md): ACT on train_v2 at 120k **25/50** (paired vs Diffusion p1 8/50: p = 0.0015); knife solved (48 → 47 placed); every failure is a stall over the fork.
- [`t3_r2_partial_seed7101_20261219/`](t3_r2_partial_seed7101_20261219/README.md): T3 Diffusion v2 under R2, episodes 0–27 only (cap): 120k 8/28 vs v2 200k 2/28 (paired p = 0.07); knife placed 17/28, fork the bottleneck.
- [`pi05_p1_seed7101_20261219/`](pi05_p1_seed7101_20261219/README.md): π0.5 p1 0/50; open-loop action error 52% on its own training data (loading verified correct); the newer π0.5 v2 20k fits (2.6%).
- [`data_coverage_v3_20261219/`](data_coverage_v3_20261219/README.md): the pinned v3 build, scripted (370) vs teleop (49) vs v2: recovery 0 → 49, high-x knives 27%; teleop carries 2.5–10 cm and is fork-first.
- [`data_coverage_round1_20261218/`](data_coverage_round1_20261218/README.md): how much of each missing capability the v3 sources demonstrate (`scripts/team/data_coverage.py`); recovery still the main gap (5 re-grasp episodes in 361).

## How a result is made

```bash
# simulator shell (source scripts/sim_env.sh), from the repository root
python scripts/team/evaluate.py configs/experiments/<approved development copy>.yaml --dry-run    # checks + exact commands
python scripts/team/evaluate.py configs/experiments/<approved development copy>.yaml --smoke 3    # phase 0: 3 episodes
python scripts/team/evaluate.py configs/experiments/<approved development copy>.yaml              # seed 7101, 50 trials
python scripts/team/evaluate.py configs/experiments/<approved final copy>.yaml                    # seeds 9101, 9102 (held out)

# general shell
uv run python scripts/team/analyze.py configs/experiments/<copy>.yaml \
    --manifest <label>=outputs/evaluation/<name>/<run id>/manifest.json \
    --store stores/cutlery_baseline_train_v1 --exclude-episodes 71,81,96
```

`evaluate.py` writes `outputs/evaluation/<name>/<run id>/` (git-ignored): `manifest.json` (config, code SHA, eval file SHA-256, checkpoint repo/revision/local folder and file hashes, policy type, seeds, rounds, envs, action horizon, GPU and driver, times, exit codes, errors, smoke flag) plus each seed's console log and a copy of its rollout log. Archive the manifest and logs with the result before re-running anything.

## What a folder holds

| File | Content |
|---|---|
| `summary.md` | Success / finished trials with 95% Wilson intervals, per seed, per object start cell (fork, knife; 3 × 3 from `my_specs/object_pose.ttl`, top row = largest y, so the knife's far row y 3.167–3.20 is its own row), per light bin (3 × 3 from `my_specs/image_augmentation.ttl`), per wording (name vs color); comparisons between checkpoints |
| `summary.json` | The same numbers, machine-readable |
| `cells_<label>.png` | Heatmaps of successes / runs per cell (+y up) |
| `success_by_label.png` | Overall rate and Wilson interval per checkpoint (when comparing) |
| `failure_review_<label>.csv` | Every failed episode with its start factors and empty `stage` columns for a human review |
| `store_compare.txt`, `run_outcomes_by_cell.csv`, `dataset_cells.csv` | With `--store`: the official `store.py compare` report, `queries/run_outcomes_by_cell.rq`, and dataset episodes per cell with and without the excluded episodes |

## Rules the tools enforce

- The official `eval/cutlery_arrangement_eval.py` and its graded 40 s only; config keys are never passed as raw rollout flags.
- Development summaries refuse any seed a final config holds out (9101, 9102). Smoke manifests are refused unless `--allow-smoke`, and smoke runs on a final config are refused.
- Aborted episodes are reported and left out of every denominator. Rollout's own printed "Final success rate" divides by `--eval_rounds`, so it counts aborts as failures; the summary notes any difference.
- Two checkpoints are called paired only when every shared (seed, episode) starts with the same positions (0.1 mm), lighting and instruction. Then the summary gives the discordant counts and the exact McNemar p-value; otherwise it says unpaired and gives a Newcombe interval for independent samples.

## Known limits

- **Failure stage is not in the rollout log.** The log records only status and start factors per episode; a failure is always the 40 s time-out. Missed grasp, drop and misplacement need a video or GUI review (the review CSV), or extra logging of final object poses or per-step object heights and gripper commands, which rollout.py does not do.
- **Training excluded episodes 71, 81 and 96** of `cutlery_baseline_train_v1` (team/DATASETS.md), but the store holds all 104. `compare` cannot exclude episodes, so `--exclude-episodes` recounts the position cells without them and lists any cell that drops below its minimum. Lighting and wording counts are not recounted. Once the curated dataset exists, ingest it into its own store and compare against that instead.
- `store.py compare --json` fails with the lighting or wording spec (`Decimal is not JSON serializable`, seen 2026-12-17), so `analyze.py` keeps the text report only.
