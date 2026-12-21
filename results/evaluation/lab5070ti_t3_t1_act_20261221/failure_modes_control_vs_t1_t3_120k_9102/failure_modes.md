# Failure modes

Stages come from scripts/team/diagnose_rollout.py (not_reached: hand never within 5 cm; reached: never lifted 3 cm; lifted: carried but ended outside its 10 cm square; placed; off_table).

| Checkpoint | Success | Failed | Fork stage in failures | Knife stage in failures | Swapped | Plate pushed >2 cm | First move (median s) |
|---|---|---|---|---|---|---|---|
| control_69k | 20/50 | 30 | not_reached 29, reached 1 | not_reached 24, reached 4, placed 2 | 0 | 0 | 5.57 |
| T1_240k | 30/50 | 20 | not_reached 6, reached 7, placed 7 | not_reached 6, reached 5, lifted 5, placed 4 | 0 | 2 | 5.82 |
| T3_120k | 22/50 | 28 | not_reached 24, reached 4 | not_reached 12, placed 16 | 0 | 0 | 5.3 |

Funnel (lead metric, #4): episodes reaching each step; each step is inside the previous one.

| Checkpoint | Knife lifted | Knife placed | Fork reached | Success |
|---|---|---|---|---|
| control_69k | 22/50 | 22 | 21 | 20 |
| T1_240k | 39/50 | 34 | 34 | 30 |
| T3_120k | 38/50 | 38 | 26 | 22 |

## control_69k

Failure patterns:

- fork not_reached / knife not_reached: 24
- fork not_reached / knife reached: 4
- fork not_reached / knife placed: 1
- fork reached / knife placed: 1

Gripper: 68 closes lifted nothing (in 34 episodes); re-grasp after a miss in 4 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/0 (0 of them failed); knife 4/22 (0 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 9/16, low 11/16, mid 10/18
- fork_y: high 10/15, low 11/16, mid 9/19
- knife_x: high 15/15, low 3/18, mid 12/17
- knife_y: high 15/19, low 6/13, mid 9/18
- intensity: high 9/17, low 9/14, mid 12/19
- temperature: high 11/20, low 15/20, mid 4/10
- wording: color 14/21, name 16/29

## T1_240k

Failure patterns:

- fork not_reached / knife reached: 5
- fork placed / knife lifted: 5
- fork reached / knife placed: 4
- fork reached / knife not_reached: 3
- fork placed / knife not_reached: 2
- fork not_reached / knife not_reached: 1

Gripper: 55 closes lifted nothing (in 19 episodes); re-grasp after a miss in 7 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/11 (0 of them failed); knife 11/34 (4 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 7/16, low 4/16, mid 9/18
- fork_y: high 4/15, low 11/16, mid 5/19
- knife_x: high 6/15, low 5/18, mid 9/17
- knife_y: high 6/19, low 6/13, mid 8/18
- intensity: high 8/17, low 9/14, mid 3/19
- temperature: high 9/20, low 6/20, mid 5/10
- wording: color 7/21, name 13/29

## T3_120k

Failure patterns:

- fork not_reached / knife placed: 12
- fork not_reached / knife not_reached: 12
- fork reached / knife placed: 4

Gripper: 73 closes lifted nothing (in 34 episodes); re-grasp after a miss in 6 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/0 (0 of them failed); knife 4/38 (0 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 9/16, low 9/16, mid 10/18
- fork_y: high 6/15, low 12/16, mid 10/19
- knife_x: high 12/15, low 7/18, mid 9/17
- knife_y: high 13/19, low 6/13, mid 9/18
- intensity: high 10/17, low 5/14, mid 13/19
- temperature: high 8/20, low 14/20, mid 6/10
- wording: color 13/21, name 15/29

## Across checkpoints

50 shared episodes; failed by every checkpoint: 8; solved by at least one: 42.

- fork not_reached / knife not_reached: 11
- fork not_reached / knife placed: 3
- fork reached / knife placed: 3
- fork placed / knife lifted: 3
- fork not_reached / knife reached: 2
- fork reached / knife not_reached: 1
- fork placed / knife not_reached: 1
