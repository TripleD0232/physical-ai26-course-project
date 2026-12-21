# Failure modes

Stages come from scripts/team/diagnose_rollout.py (not_reached: hand never within 5 cm; reached: never lifted 3 cm; lifted: carried but ended outside its 10 cm square; placed; off_table).

| Checkpoint | Success | Failed | Fork stage in failures | Knife stage in failures | Swapped | Plate pushed >2 cm | First move (median s) |
|---|---|---|---|---|---|---|---|
| control_69k | 10/50 | 40 | not_reached 39, reached 1 | not_reached 25, reached 11, placed 4 | 0 | 0 | 5.5 |
| T1_240k | 30/50 | 20 | not_reached 4, reached 13, lifted 2, placed 1 | not_reached 6, reached 6, lifted 2, placed 5, off_table 1 | 0 | 4 | 5.6 |
| T3_120k | 19/50 | 31 | not_reached 27, reached 4 | not_reached 15, reached 4, placed 12 | 0 | 1 | 5.4 |

Funnel (lead metric, #4): episodes reaching each step; each step is inside the previous one.

| Checkpoint | Knife lifted | Knife placed | Fork reached | Success |
|---|---|---|---|---|
| control_69k | 14/50 | 14 | 11 | 10 |
| T1_240k | 38/50 | 36 | 36 | 30 |
| T3_120k | 31/50 | 31 | 23 | 19 |

## control_69k

Failure patterns:

- fork not_reached / knife not_reached: 25
- fork not_reached / knife reached: 11
- fork not_reached / knife placed: 3
- fork reached / knife placed: 1

Gripper: 78 closes lifted nothing (in 42 episodes); re-grasp after a miss in 2 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/0 (0 of them failed); knife 5/14 (0 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 15/20, low 10/13, mid 15/17
- fork_y: high 10/17, low 13/13, mid 17/20
- knife_x: high 17/17, low 6/12, mid 17/21
- knife_y: high 14/17, low 12/17, mid 14/16
- intensity: high 19/21, low 11/15, mid 10/14
- temperature: high 9/12, low 17/20, mid 14/18
- wording: color 22/26, name 18/24

## T1_240k

Failure patterns:

- fork reached / knife placed: 5
- fork reached / knife not_reached: 4
- fork reached / knife reached: 3
- fork not_reached / knife reached: 2
- fork not_reached / knife not_reached: 2
- fork lifted / knife lifted: 1
- fork placed / knife reached: 1
- fork reached / knife lifted: 1
- fork lifted / knife off_table: 1

Gripper: 65 closes lifted nothing (in 20 episodes); re-grasp after a miss in 4 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 1/2 (0 of them failed); knife 10/36 (2 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 10/20, low 6/13, mid 4/17
- fork_y: high 7/17, low 6/13, mid 7/20
- knife_x: high 7/17, low 5/12, mid 8/21
- knife_y: high 7/17, low 4/17, mid 9/16
- intensity: high 7/21, low 7/15, mid 6/14
- temperature: high 5/12, low 7/20, mid 8/18
- wording: color 10/26, name 10/24

## T3_120k

Failure patterns:

- fork not_reached / knife not_reached: 15
- fork not_reached / knife placed: 8
- fork not_reached / knife reached: 4
- fork reached / knife placed: 4

Gripper: 83 closes lifted nothing (in 38 episodes); re-grasp after a miss in 8 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/0 (0 of them failed); knife 5/31 (0 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 15/20, low 3/13, mid 13/17
- fork_y: high 8/17, low 11/13, mid 12/20
- knife_x: high 16/17, low 4/12, mid 11/21
- knife_y: high 11/17, low 10/17, mid 10/16
- intensity: high 16/21, low 8/15, mid 7/14
- temperature: high 8/12, low 14/20, mid 9/18
- wording: color 16/26, name 15/24

## Across checkpoints

50 shared episodes; failed by every checkpoint: 9; solved by at least one: 41.

- fork not_reached / knife not_reached: 13
- fork reached / knife placed: 5
- fork not_reached / knife placed: 3
- fork not_reached / knife reached: 3
- fork reached / knife not_reached: 1
- fork reached / knife lifted: 1
- fork lifted / knife off_table: 1
