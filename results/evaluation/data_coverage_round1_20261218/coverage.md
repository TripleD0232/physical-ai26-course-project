# Training data vs the capabilities the rollouts lack

Written by `scripts/team/data_coverage.py` from per-frame object positions and gripper actions (no video).

| Batch | Episodes (h) | Order (first lifted) | 2nd utensil picked after 1st placed | Starts with knife placed | Re-grasp episodes (miss closes) | Knife start column low/mid/high | First lift s (p10/50/90) | Length s (p10/50/90; distinct) | Carry height halfway, knife / fork cm (p10/50/90) | Knife knocked > 2 cm after placing |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_baseline | 101 (0.68) | knife-fork 101 | fork after knife 101 | 0 | 0 (0) | 49/29/23 | [5.9, 6.0, 6.1] | [24.1, 24.1, 24.1]; 1 | [18.8, 20.3, 21.4] / [15.6, 16.3, 17.2] | 23/101 |
| knife_placed | 52 (0.23) | fork 52 | fork after knife 52 | 52 | 0 (0) | 0/0/0 | [9.5, 9.6, 9.6] | [15.7, 15.7, 15.7]; 1 | None / [15.5, 16.5, 17.2] | 0/52 |
| knife_xedge_p1 | 30 (0.2) | knife-fork 30 | fork after knife 30 | 0 | 0 (0) | 30/0/0 | [5.9, 6.0, 6.1] | [24.1, 24.1, 24.1]; 1 | [19.2, 20.2, 21.1] / [15.7, 16.4, 17.3] | 4/30 |
| knife_xedge_p2 | 31 (0.21) | knife-fork 31 | fork after knife 31 | 0 | 0 (0) | 0/0/31 | [6.0, 6.0, 6.1] | [24.1, 24.1, 24.1]; 1 | [20.1, 21.4, 22.0] / [15.5, 16.3, 17.2] | 8/31 |
| fork_first | 55 (0.37) | fork-knife 55 | knife after fork 55 | 0 | 0 (0) | 24/19/12 | [5.9, 5.9, 5.9] | [24.1, 24.1, 24.1]; 1 | [18.8, 20.0, 21.6] / [15.8, 16.6, 17.8] | 1/55 |
| carry_height | 52 (0.35) | knife-fork 52 | fork after knife 52 | 0 | 0 (0) | 19/18/15 | [5.9, 6.0, 6.1] | [24.1, 24.1, 24.1]; 1 | [18.0, 20.0, 22.0] / [13.9, 15.9, 17.4] | 3/52 |
| teleop01 | 9 (0.07) | fork-knife 9 | knife after fork 9 | 0 | 3 (4) | 1/4/4 | [6.5, 7.5, 9.4] | [23.0, 25.6, 29.8]; 9 | [6.6, 8.8, 14.4] / [5.9, 6.9, 12.9] | 0/9 |
| teleop02 | 10 (0.04) | fork-knife 10 | knife after fork 10 | 0 | 0 (0) | 5/1/4 | [4.8, 5.2, 5.7] | [14.4, 15.5, 16.3]; 10 | [6.0, 8.2, 11.8] / [7.1, 9.4, 10.9] | 0/10 |
| teleop03 | 11 (0.06) | fork-knife 11 | knife after fork 11 | 0 | 2 (3) | 0/7/4 | [5.0, 5.2, 6.7] | [14.4, 17.2, 23.1]; 11 | [5.0, 7.1, 8.3] / [4.3, 5.3, 6.7] | 0/11 |
| teleop04 | 10 (0.04) | fork-knife 9, knife-fork 1 | fork after knife 1, knife after fork 9 | 0 | 0 (0) | 3/2/5 | [4.9, 4.9, 5.1] | [14.0, 14.9, 16.3]; 10 | [2.6, 4.0, 5.9] / [4.7, 5.5, 7.5] | 0/10 |

Datasets: v2_baseline = `pai26NTUteam1/cutlery_baseline_train_v2@dd98947`; knife_placed = `pai26NTUteam1/cutlery_knife_placed_20261218@1180d41`; knife_xedge_p1 = `pai26NTUteam1/cutlery_knife_xedge_20261218_p1@f9d748f`; knife_xedge_p2 = `pai26NTUteam1/cutlery_knife_xedge_20261218_p2@8880f7d`; fork_first = `pai26NTUteam1/cutlery_sequence_variation_20261218@c551177`; carry_height = `pai26NTUteam1/cutlery_trajectory_variation_20261218@73aa219`; teleop01 = `pai26NTUteam1/cutlery_teleop_collector01_20261216@b717d61`; teleop02 = `pai26NTUteam1/cutlery_teleop_collector02_20261218@f3a4f04`; teleop03 = `pai26NTUteam1/cutlery_teleop_collector03_20261218@271025d`; teleop04 = `pai26NTUteam1/cutlery_teleop_collector04_20261217@0462ce8`

