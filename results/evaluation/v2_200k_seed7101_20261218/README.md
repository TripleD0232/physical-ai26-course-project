# Diffusion v2 at 200k updates, development seed 7101 · 2026-12-18 (evaluation, Issue #4)

Run **E0** of the [v3 plan](https://github.com/TripleD0232/physical-ai26-course-project/pull/35): does training the v2 Diffusion recipe twice as long fix it? Same data, recipe, seed and 50 episodes as the [earlier runs](../development_seed7101_20261218/README.md), so every comparison is paired. Development phase only; held-out seeds 9101/9102 were not touched.

## Result

| Checkpoint | Updates × batch | Passes over its data | Success (95% Wilson) | Knife lifted |
|---|---|---:|---|---:|
| **Diffusion v2 200k** · [`cutlery-diffusion-baseline-v2-200k@e181899`](https://huggingface.co/pai26NTUteam1/cutlery-diffusion-baseline-v2-200k/tree/e181899afae29eafa530158acdb7f69548935750) | 200k × 2 | 2.7 | **4/50 = 8% [3, 19]** | 16/50 |
| Diffusion v2 100k · `cutlery-diffusion-baseline-v2-full@8aa7ad3` | 100k × 2 | 1.4 | 0/50 = 0% [0, 7] | 7/50 |
| Diffusion p1 · `cutlery-diffusion-p1-development@6ebf144` | 100k × 2 | 2.6 | 8/50 = 16% [8, 29] | 16/50 |

Both v2 checkpoints have identical `config.json` and data (train_v2 @ `dd98947`, 101 episodes); only the number of updates differs.

- **200k vs 100k (paired):** 4 episodes solved only by 200k, 0 only by 100k; exact McNemar p = 0.125. Not significant with 50 episodes, but every change points the same way: knife lifted 16/50 vs 7/50, no-contact episodes 29 vs 37 ([`failure_modes.md`](failure_modes.md)).
- **200k vs p1 (paired):** 3 vs 7 discordant, p = 0.34. At matched exposure (2.7 vs 2.6 passes) v2 lifts the knife exactly as often as p1 (16/50 each) but finishes half as often.
- **Offline fit** on a recorded training episode (400 frames): normalized action error 1.5% (100k: 1.9%).

![How far each episode got](figures/progress.png)

## Where it fails

1. **The fork, as before.** Fork never reached in 44 of 46 failures. The knife was set down in its square in 9 episodes. 4 of them succeeded, 4 never went for the fork (eps. 2, 4, 35, 49), and 1 placed both but failed (ep. 44, point 4). In p1, all 12 episodes that placed the knife went on to the fork.
2. **The knife grasp no longer depends on the middle x column.** Knife lifted by knife-x column (low / middle / high): 200k 7/12, 8/21, 1/17; p1 1/12, 14/21, 1/17; 100k 2/12, 5/21, 0/17. The 200k policy grasps in the low column, where p1 never did, and loses the middle. Neither reaches the high column (x 6.967–7.00), which round 1's x-edge batch targets.
3. **New: knife carried to the wrong side, 5/50** (episodes 0, 12, 17, 32, 42; 100k: 1/50). The knife is lifted and set down next to the plate on the *fork's* side (frame below). All five start in the low/middle knife-x columns. It looks like the knife is carried along the y route of the demonstrations without the +x move to its own square.
4. **Knife knocked after placing** (new diagnostic, same 2 cm threshold as QA): the knife moved more than 2 cm after being set down in 3 of 9 placements.
   - Eps. 9 and 28 (successes): it moved 3.1 and 5.3 cm and stayed inside its square.
   - **Ep. 44 failed because of it:** the knife was set down, the fork was then placed in its square, and the fork handling pushed the knife 3.0 cm, to 3 mm outside its square.
   - This is the fork-lift lever effect the coordinator flagged in 22 training episodes (#26), now seen in rollouts. It cost 1 of the 5 episodes that placed both objects.

| | |
|---|---|
| ![knife on the wrong side](frames/v2_200k_ep012_knife_wrong_side_end.png) | ![success](frames/v2_200k_ep009_success_end.png) |
| ep. 12: knife (orange) set down on the fork's side; fork never touched | ep. 9: success (knife moved 3.1 cm after placing, still inside) |

![Knife lifted by start cell](figures/knife_progress_by_cell.png)

## What it means for v3

- **Exposure is part of the problem.** Doubling the updates moved v2 from 0/50 to 4/50 and doubled the knife grasps, with the same data. It supports changing the batch size for v3 (R2 in the plan; batch 16 × 120k ≈ 4 passes of v3, 13 of v2) rather than training v3 at batch 2, where it would see each frame 0.85 times.
- **It is not the whole problem.** At matched exposure v2 still trails p1 (4 vs 8), never solves the second subtask reliably, and adds a new wrong-side failure. The capability gaps from the first report (fork after the knife, recovery, knife at the x edges) remain the data targets of round 1.

## Runs and reproduction

| Label | Config | Manifest | Notes |
|---|---|---|---|
| v2_diffusion_200k | `configs/experiments/v2_diffusion_200k_development.yaml` | [`runs/v2_diffusion_200k`](runs/v2_diffusion_200k/manifest.json) | 4 env, `--diagnose` with `placed_s` / `moved_after_placed_m`; smoke 3/3 failed (as 100k and p1) |
| v2_100k, p1_diffusion, p1_act | see [the first report](../development_seed7101_20261218/README.md) | `../development_seed7101_20261218/runs/` | compared, not rerun |

Hardware: GlowsAI L40S (driver 580.126.09), Isaac Sim 5.1.0 image, 2026-12-18 12:23–14:19 UTC (setup 30 min, smoke 8 min, 50 episodes 76 min), ≈ 1.9 h ≈ 1.6 credits. Instance cancelled, SSH credentials removed. Code `cab2dad`.

```bash
python scripts/team/evaluate.py configs/experiments/v2_diffusion_200k_development.yaml --diagnose   # simulator shell
M="--manifest v2_200k=results/evaluation/v2_200k_seed7101_20261218/runs/v2_diffusion_200k/manifest.json \
   --manifest v2_100k=results/evaluation/development_seed7101_20261218/runs/v2_diffusion/manifest.json \
   --manifest p1_diffusion=results/evaluation/development_seed7101_20261218/runs/p1_diffusion/manifest.json"
uv run python scripts/team/analyze.py configs/experiments/v2_diffusion_200k_development.yaml $M --out results/evaluation/v2_200k_seed7101_20261218/analyze
uv run python scripts/team/failure_modes.py $M --out results/evaluation/v2_200k_seed7101_20261218
uv run python -m scripts.team.failure_figures $M --out results/evaluation/v2_200k_seed7101_20261218/figures
```

## Limitations

- One seed, 50 episodes; 200k vs 100k is not significant at this size (p = 0.125). The column-level knife numbers are descriptive.
- One training seed per checkpoint: some of the 100k→200k difference may be run-to-run variation.
- The wrong-side reading comes from final poses and one end frame per episode, not video.
- The v2 100k diagnostics predate the TCP fix; its reach/no-reach split uses object motion only.
