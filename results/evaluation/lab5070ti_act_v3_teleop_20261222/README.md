# ACT v3 + teleop comparison: lab 5070 Ti (22–23 Dec)

All runs on the lab RTX 5070 Ti, one job at a time, with Joy's evaluation code (`9fff209`, eval file sha256 `2c2ad6fb…`), `scripts/team/evaluate.py <cfg> --diagnose`. 50 episodes per seed, 4 envs. Ensembling 0.01 unless noted. Seed 7101 is the development seed; 9101 and 9102 are held out.

Each run folder holds the rollout and diagnostics JSONL as written, `manifest.json` (host name and absolute paths replaced, everything else unchanged) and `console_tail.log` (start and end of the console output, progress bars removed).

## Checkpoints

| Label | Checkpoint | Training |
|---|---|---|
| ACT v3 120k | `pai26NTUteam1/cutlery-act-v3noteleop@3491a3760e7ad6011d67c12e3d73a574938e341e` (`step-120000`) | 370 scripted episodes, seed 42 |
| ACT v3 400k | `pai26NTUteam1/cutlery-act-v3noteleop@07f1812616adf8903615bad10f397c54641c38ad` (`step-400000`) | same run |
| ACT v3 + teleop 120k / 400k | `pai26NTUteam1/cutlery-act-v3-withteleop` (`step-120000` / `step-400000`) | ACT v3's recipe, 419 episodes (scripted + teleop, all but 393), seed 42 |

## Results (filled in as runs finish)

| Run | 7101 | 9101 | 9102 | Held out |
|---|---|---|---|---|
| ACT v3 120k | 46/50 | 49/50 | 50/50 | **99/100** |
| ACT v3 400k | 47/50 | 46/50 | 47/50 | **93/100** |
| ACT v3 + teleop 120k | 50/50 | 49/50 | 48/50 | **97/100** |
| ACT v3 + teleop 400k | 47/50 | 49/50 | 49/50 | **98/100** |
| ACT v3 + teleop 400k, no ensembling | 24/50 | | | |

- **ACT v3 120k vs 400k, held out, same machine:** paired 7 / 1 (only 120k / only 400k succeeds), exact two-sided sign test p = 0.07.
- **ACT v3 + teleop 120k vs ACT v3 120k, held out, equal steps:** 97 vs 99, paired 1 / 3 (only teleop run / only ACT v3), p = 0.62.
- **Same comparison on 7101 (development seed):** 50 vs 46, paired 4 / 0, p = 0.12. All three seeds: 147 vs 145, paired 5 / 3, p = 0.73.
- **ACT v3 + teleop 120k vs ACT v3 400k, held out:** 97 vs 93, paired 7 / 3, p = 0.34.
- **ACT v3 + teleop 400k vs ACT v3 400k, held out, equal steps:** 98 vs 93, paired 7 / 2, p = 0.18. All three seeds: 145 vs 140, paired 9 / 4, p = 0.27.
- **ACT v3 + teleop 400k vs its own 120k, held out:** 98 vs 97, paired 3 / 2, p = 1.
- **Without ensembling, 400k, 7101 (replication declared on #4):** ACT v3 + teleop 24/50 vs ACT v3 400k 13/50 (`act_v3_400k_development`, same machine, run 20 Dec, in PR #52), paired 14 / 3, p = 0.013. Episodes with an empty gripper close: 3 vs 5; with a re-grasp: 3 vs 2; fork first: 29 vs 21.
- **ACT v3 400k on the L40S (Joy):** 47 / 48 / 48. Same outcome as on this machine in 44 / 44 / 45 of 50 episodes.

## Folders

| Folder | Config |
|---|---|
| `runs/act_v3_120k_9101`, `runs/act_v3_120k_9102` | `configs/experiments/act_v3_120k_final_9101.yaml` / `_9102.yaml` (copies of `act_v3_final_910x`, only the name and checkpoint changed) |
| `runs/act_v3_120k_7101` | main's `act_v3_120k_te001_development`, unchanged |
| `runs/act_v3_400k_7101`, `_9101`, `_9102` | main's `act_v3_final_te001_development`, `act_v3_final_9101`, `act_v3_final_9102`, unchanged |
| `runs/act_v3wt_120k_7101` | `configs/experiments/act_v3wt_120k_te001_development.yaml` (copy of `act_v3_120k_te001_development`, only the name and checkpoint changed; checkpoint `cutlery-act-v3-withteleop@3f243fe1ada41da6b94060c255b49433c5e1db47`) |
| `runs/act_v3wt_120k_9101` | `configs/experiments/act_v3wt_120k_final_9101.yaml` (copy of `act_v3_120k_final_9101`, only the name and checkpoint changed) |
| `runs/act_v3wt_120k_9102` | `configs/experiments/act_v3wt_120k_final_9102.yaml` (copy of `act_v3_120k_final_9102`, only the name and checkpoint changed) |
| `runs/act_v3wt_400k_7101` | `configs/experiments/act_v3wt_400k_te001_development.yaml` (copy of `act_v3_final_te001_development`, only the name and checkpoint changed; checkpoint `cutlery-act-v3-withteleop@89949f4e726f9d55c0b497533841ef17e34e313a`) |
| `runs/act_v3wt_400k_9101` | `configs/experiments/act_v3wt_400k_final_9101.yaml` (copy of `act_v3_final_9101`, only the name and checkpoint changed) |
| `runs/act_v3wt_400k_9102` | `configs/experiments/act_v3wt_400k_final_9102.yaml` (copy of `act_v3_final_9102`, only the name and checkpoint changed) |
| `runs/act_v3wt_400k_no_te_7101` | `configs/experiments/act_v3wt_400k_development.yaml` (copy of `act_v3_400k_development`, default inference, only the name and checkpoint changed) |
