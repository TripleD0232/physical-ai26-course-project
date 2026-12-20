# Failure modes

Stages come from scripts/team/diagnose_rollout.py (not_reached: hand never within 5 cm; reached: never lifted 3 cm; lifted: carried but ended outside its 10 cm square; placed; off_table).

| Checkpoint | Success | Failed | Fork stage in failures | Knife stage in failures | Swapped | Plate pushed >2 cm | First move (median s) |
|---|---|---|---|---|---|---|---|
| act_v3_final_9101 | 48/50 | 2 | lifted 2 | placed 2 | 1 | 0 | 5.53 |
| act_v3_final_9102 | 48/50 | 2 | placed 1, off_table 1 | reached 1, placed 1 | 0 | 1 | 5.55 |
| act_v2_te_9101 | 48/50 | 2 | reached 1, placed 1 | reached 1, lifted 1 | 0 | 0 | 5.65 |
| act_v2_te_9102 | 44/50 | 6 | reached 3, placed 3 | lifted 3, placed 3 | 0 | 2 | 5.65 |

Funnel (lead metric, #4): episodes reaching each step; each step is inside the previous one.

| Checkpoint | Knife lifted | Knife placed | Fork reached | Success |
|---|---|---|---|---|
| act_v3_final_9101 | 50/50 | 50 | 50 | 48 |
| act_v3_final_9102 | 49/50 | 49 | 49 | 48 |
| act_v2_te_9101 | 49/50 | 48 | 48 | 48 |
| act_v2_te_9102 | 50/50 | 47 | 47 | 44 |

## act_v3_final_9101

Failure patterns:

- fork lifted / knife placed: 2

Gripper: 6 closes lifted nothing (in 5 episodes); re-grasp after a miss in 4 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 4/19 (1 of them failed); knife 6/32 (0 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 0/18, low 2/14, mid 0/18
- fork_y: high 1/20, low 0/18, mid 1/12
- knife_x: high 1/12, low 0/24, mid 1/14
- knife_y: high 1/17, low 0/19, mid 1/14
- intensity: high 0/13, low 1/16, mid 1/21
- temperature: high 2/16, low 0/18, mid 0/16
- wording: color 1/27, name 1/23

## act_v3_final_9102

Failure patterns:

- fork off_table / knife placed: 1
- fork placed / knife reached: 1

Gripper: 13 closes lifted nothing (in 4 episodes); re-grasp after a miss in 3 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 3/28 (0 of them failed); knife 4/22 (0 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 0/16, low 1/16, mid 1/18
- fork_y: high 0/15, low 1/16, mid 1/19
- knife_x: high 1/15, low 0/18, mid 1/17
- knife_y: high 0/19, low 1/13, mid 1/18
- intensity: high 0/17, low 1/14, mid 1/19
- temperature: high 1/20, low 1/20, mid 0/10
- wording: color 2/21, name 0/29

## act_v2_te_9101

Failure patterns:

- fork placed / knife lifted: 1
- fork reached / knife reached: 1

Gripper: 1 closes lifted nothing (in 1 episodes); re-grasp after a miss in 0 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/1 (0 of them failed); knife 13/49 (1 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 1/18, low 1/14, mid 0/18
- fork_y: high 1/20, low 1/18, mid 0/12
- knife_x: high 0/12, low 1/24, mid 1/14
- knife_y: high 1/17, low 0/19, mid 1/14
- intensity: high 0/13, low 2/16, mid 0/21
- temperature: high 1/16, low 1/18, mid 0/16
- wording: color 1/27, name 1/23

## act_v2_te_9102

Failure patterns:

- fork reached / knife placed: 3
- fork placed / knife lifted: 3

Gripper: 2 closes lifted nothing (in 2 episodes); re-grasp after a miss in 0 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/3 (0 of them failed); knife 12/50 (3 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 3/16, low 2/16, mid 1/18
- fork_y: high 0/15, low 5/16, mid 1/19
- knife_x: high 4/15, low 1/18, mid 1/17
- knife_y: high 2/19, low 2/13, mid 2/18
- intensity: high 1/17, low 3/14, mid 2/19
- temperature: high 3/20, low 3/20, mid 0/10
- wording: color 3/21, name 3/29

## Across checkpoints

0 shared episodes; failed by every checkpoint: 0; solved by at least one: 0.

