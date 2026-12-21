# Failure modes

Stages come from scripts/team/diagnose_rollout.py (not_reached: hand never within 5 cm; reached: never lifted 3 cm; lifted: carried but ended outside its 10 cm square; placed; off_table).

| Checkpoint | Success | Failed | Fork stage in failures | Knife stage in failures | Swapped | Plate pushed >2 cm | First move (median s) |
|---|---|---|---|---|---|---|---|
| T3_60k | 3/50 | 47 | not_reached 42, reached 1, lifted 2, placed 2 | not_reached 12, reached 24, lifted 3, placed 8 | 0 | 0 | 6.82 |
| T1_240k | 25/50 | 25 | not_reached 13, reached 10, placed 2 | not_reached 8, reached 11, lifted 3, placed 3 | 0 | 0 | 5.73 |

Funnel (lead metric, #4): episodes reaching each step; each step is inside the previous one.

| Checkpoint | Knife lifted | Knife placed | Fork reached | Success |
|---|---|---|---|---|
| T3_60k | 14/50 | 11 | 6 | 3 |
| T1_240k | 31/50 | 28 | 28 | 25 |

## T3_60k

Failure patterns:

- fork not_reached / knife reached: 24
- fork not_reached / knife not_reached: 12
- fork not_reached / knife placed: 5
- fork placed / knife lifted: 2
- fork lifted / knife placed: 2
- fork not_reached / knife lifted: 1
- fork reached / knife placed: 1

Gripper: 140 closes lifted nothing (in 45 episodes); re-grasp after a miss in 2 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/2 (0 of them failed); knife 3/13 (2 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 17/18, low 14/14, mid 16/18
- fork_y: high 19/20, low 18/18, mid 10/12
- knife_x: high 12/12, low 23/24, mid 12/14
- knife_y: high 15/17, low 19/19, mid 13/14
- intensity: high 12/13, low 16/16, mid 19/21
- temperature: high 15/16, low 16/18, mid 16/16
- wording: color 26/27, name 21/23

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

## Across checkpoints

50 shared episodes; failed by every checkpoint: 24; solved by at least one: 26.

- fork not_reached / knife reached: 16
- fork not_reached / knife not_reached: 13
- fork reached / knife placed: 4
- fork reached / knife reached: 4
- fork not_reached / knife placed: 4
- fork placed / knife lifted: 3
- fork reached / knife not_reached: 3
- fork not_reached / knife lifted: 1
