# Training data vs the capabilities the rollouts lack

Written by `scripts/team/data_coverage.py` from per-frame object positions and gripper actions (no video).

| Batch | Episodes (h) | Order (first lifted) | 2nd utensil picked after 1st placed | Starts with knife placed | Re-grasp episodes (miss closes) | Knife start column low/mid/high | First lift s (p10/50/90) | Length s (p10/50/90; distinct) | Carry height halfway, knife / fork cm (p10/50/90) | Knife knocked > 2 cm after placing |
|---|---|---|---|---|---|---|---|---|---|---|
| v2_baseline | 101 (0.68) | knife-fork 101 | fork after knife 101 | 0 | 0 (0) | 49/29/23 | [5.9, 6.0, 6.1] | [24.1, 24.1, 24.1]; 1 | [18.8, 20.3, 21.4] / [15.6, 16.3, 17.2] | 23/101 |
| v3_scripted | 370 (2.35) | fork 52, fork-knife 55, knife-fork 263 | fork after knife 315, knife after fork 55 | 52 | 13 (13) | 134/85/99 | [5.9, 6.0, 9.6] | [15.7, 24.1, 24.1]; 2 | [18.5, 20.1, 21.6] / [15.5, 16.4, 17.3] | 54/370 |
| v3_teleop | 49 (0.25) | fork-knife 41, knife 1, knife-fork 4, none 3 | fork after knife 4, knife after fork 41 | 0 | 6 (18) | 12/18/19 | [4.9, 5.5, 8.0] | [14.4, 16.1, 25.6]; 47 | [2.5, 6.3, 10.3] / [3.4, 6.1, 10.1] | 0/49 |

Datasets: v2_baseline = `pai26NTUteam1/cutlery_baseline_train_v2@dd98947`; v3_scripted = `pai26NTUteam1/cutlery_train_v3@f72d33e`; v3_teleop = `pai26NTUteam1/cutlery_train_v3@f72d33e`

