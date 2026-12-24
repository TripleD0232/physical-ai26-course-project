# Failure modes

Stages come from scripts/team/diagnose_rollout.py (not_reached: hand never within 5 cm; reached: never lifted 3 cm; lifted: carried but ended outside its 10 cm square; placed; off_table).

| Checkpoint | Success | Failed | Fork stage in failures | Knife stage in failures | Swapped | Plate pushed >2 cm | First move (median s) |
|---|---|---|---|---|---|---|---|
| control_69k | 18/50 | 32 | not_reached 30, reached 2 | not_reached 17, reached 6, placed 9 | 0 | 0 | 5.43 |
| T1_240k | 25/50 | 25 | not_reached 13, reached 10, placed 2 | not_reached 8, reached 11, lifted 3, placed 3 | 0 | 0 | 5.73 |
| T3_120k | 23/50 | 27 | not_reached 21, reached 5, placed 1 | not_reached 10, reached 2, lifted 2, placed 13 | 0 | 1 | 5.48 |

Funnel (lead metric, #4): episodes reaching each step; each step is inside the previous one.

| Checkpoint | Knife lifted | Knife placed | Fork reached | Success |
|---|---|---|---|---|
| control_69k | 27/50 | 27 | 20 | 18 |
| T1_240k | 31/50 | 28 | 28 | 25 |
| T3_120k | 38/50 | 36 | 28 | 23 |

## control_69k

Failure patterns:

- fork not_reached / knife not_reached: 17
- fork not_reached / knife placed: 7
- fork not_reached / knife reached: 6
- fork reached / knife placed: 2

Gripper: 78 closes lifted nothing (in 36 episodes); re-grasp after a miss in 4 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/0 (0 of them failed); knife 5/27 (1 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 12/18, low 8/14, mid 12/18
- fork_y: high 12/20, low 11/18, mid 9/12
- knife_x: high 12/12, low 11/24, mid 9/14
- knife_y: high 11/17, low 10/19, mid 11/14
- intensity: high 8/13, low 11/16, mid 13/21
- temperature: high 10/16, low 11/18, mid 11/16
- wording: color 19/27, name 13/23

## T1_240k

Failure patterns:

- fork not_reached / knife reached: 7
- fork not_reached / knife not_reached: 5
- fork reached / knife reached: 4
- fork reached / knife placed: 3
- fork reached / knife not_reached: 3
- fork placed / knife lifted: 2
- fork not_reached / knife lifted: 1

Gripper: 84 closes lifted nothing (in 22 episodes); re-grasp after a miss in 1 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/3 (0 of them failed); knife 3/27 (1 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 11/18, low 7/14, mid 7/18
- fork_y: high 9/20, low 11/18, mid 5/12
- knife_x: high 5/12, low 14/24, mid 6/14
- knife_y: high 11/17, low 10/19, mid 4/14
- intensity: high 8/13, low 7/16, mid 10/21
- temperature: high 8/16, low 10/18, mid 7/16
- wording: color 15/27, name 10/23

## T3_120k

Failure patterns:

- fork not_reached / knife not_reached: 10
- fork not_reached / knife placed: 8
- fork reached / knife placed: 5
- fork not_reached / knife reached: 2
- fork not_reached / knife lifted: 1
- fork placed / knife lifted: 1

Gripper: 67 closes lifted nothing (in 32 episodes); re-grasp after a miss in 7 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/1 (0 of them failed); knife 5/37 (1 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 12/18, low 5/14, mid 10/18
- fork_y: high 10/20, low 13/18, mid 4/12
- knife_x: high 11/12, low 9/24, mid 7/14
- knife_y: high 12/17, low 5/19, mid 10/14
- intensity: high 6/13, low 8/16, mid 13/21
- temperature: high 9/16, low 11/18, mid 7/16
- wording: color 19/27, name 8/23

## Across checkpoints

50 shared episodes; failed by every checkpoint: 11; solved by at least one: 39.

- fork not_reached / knife not_reached: 12
- fork not_reached / knife reached: 6
- fork reached / knife placed: 6
- fork not_reached / knife placed: 4
- fork reached / knife reached: 3
- fork placed / knife lifted: 2
