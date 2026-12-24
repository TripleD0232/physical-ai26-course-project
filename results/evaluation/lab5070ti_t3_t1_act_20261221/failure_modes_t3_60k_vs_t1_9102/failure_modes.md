# Failure modes

Stages come from scripts/team/diagnose_rollout.py (not_reached: hand never within 5 cm; reached: never lifted 3 cm; lifted: carried but ended outside its 10 cm square; placed; off_table).

| Checkpoint | Success | Failed | Fork stage in failures | Knife stage in failures | Swapped | Plate pushed >2 cm | First move (median s) |
|---|---|---|---|---|---|---|---|
| T3_60k | 8/50 | 42 | not_reached 41, lifted 1 | not_reached 19, reached 16, lifted 5, placed 2 | 0 | 0 | 6.38 |
| T1_240k | 30/50 | 20 | not_reached 6, reached 7, placed 7 | not_reached 6, reached 5, lifted 5, placed 4 | 0 | 2 | 5.82 |

Funnel (lead metric, #4): episodes reaching each step; each step is inside the previous one.

| Checkpoint | Knife lifted | Knife placed | Fork reached | Success |
|---|---|---|---|---|
| T3_60k | 15/50 | 10 | 8 | 8 |
| T1_240k | 39/50 | 34 | 34 | 30 |

## T3_60k

Failure patterns:

- fork not_reached / knife not_reached: 19
- fork not_reached / knife reached: 16
- fork not_reached / knife lifted: 4
- fork not_reached / knife placed: 2
- fork lifted / knife lifted: 1

Gripper: 125 closes lifted nothing (in 38 episodes); re-grasp after a miss in 0 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/0 (0 of them failed); knife 3/12 (2 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 13/16, low 14/16, mid 15/18
- fork_y: high 11/15, low 15/16, mid 16/19
- knife_x: high 15/15, low 11/18, mid 16/17
- knife_y: high 14/19, low 13/13, mid 15/18
- intensity: high 15/17, low 11/14, mid 16/19
- temperature: high 17/20, low 17/20, mid 8/10
- wording: color 18/21, name 24/29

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

## Across checkpoints

50 shared episodes; failed by every checkpoint: 16; solved by at least one: 34.

- fork not_reached / knife reached: 11
- fork not_reached / knife not_reached: 8
- fork placed / knife lifted: 4
- fork reached / knife not_reached: 3
- fork reached / knife placed: 3
- fork placed / knife not_reached: 2
- fork not_reached / knife placed: 1
