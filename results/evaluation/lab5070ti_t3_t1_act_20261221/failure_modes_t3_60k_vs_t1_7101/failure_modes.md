# Failure modes

Stages come from scripts/team/diagnose_rollout.py (not_reached: hand never within 5 cm; reached: never lifted 3 cm; lifted: carried but ended outside its 10 cm square; placed; off_table).

| Checkpoint | Success | Failed | Fork stage in failures | Knife stage in failures | Swapped | Plate pushed >2 cm | First move (median s) |
|---|---|---|---|---|---|---|---|
| T3_60k | 4/50 | 46 | not_reached 43, lifted 3 | not_reached 18, reached 24, lifted 1, placed 3 | 0 | 0 | 7.08 |
| T1_240k | 30/50 | 20 | not_reached 4, reached 13, lifted 2, placed 1 | not_reached 6, reached 6, lifted 2, placed 5, off_table 1 | 0 | 4 | 5.6 |

Funnel (lead metric, #4): episodes reaching each step; each step is inside the previous one.

| Checkpoint | Knife lifted | Knife placed | Fork reached | Success |
|---|---|---|---|---|
| T3_60k | 8/50 | 7 | 7 | 4 |
| T1_240k | 38/50 | 36 | 36 | 30 |

## T3_60k

Failure patterns:

- fork not_reached / knife reached: 24
- fork not_reached / knife not_reached: 18
- fork lifted / knife placed: 3
- fork not_reached / knife lifted: 1

Gripper: 139 closes lifted nothing (in 45 episodes); re-grasp after a miss in 3 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/0 (0 of them failed); knife 1/7 (0 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 18/20, low 12/13, mid 16/17
- fork_y: high 15/17, low 13/13, mid 18/20
- knife_x: high 17/17, low 9/12, mid 20/21
- knife_y: high 14/17, low 16/17, mid 16/16
- intensity: high 20/21, low 13/15, mid 13/14
- temperature: high 11/12, low 18/20, mid 17/18
- wording: color 25/26, name 21/24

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

## Across checkpoints

50 shared episodes; failed by every checkpoint: 18; solved by at least one: 32.

- fork not_reached / knife reached: 12
- fork not_reached / knife not_reached: 9
- fork reached / knife placed: 5
- fork reached / knife not_reached: 4
- fork reached / knife reached: 2
- fork lifted / knife lifted: 1
- fork placed / knife reached: 1
- fork lifted / knife off_table: 1
- fork lifted / knife placed: 1
