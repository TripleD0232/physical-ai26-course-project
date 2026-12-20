# Failure modes

Stages come from scripts/team/diagnose_rollout.py (not_reached: hand never within 5 cm; reached: never lifted 3 cm; lifted: carried but ended outside its 10 cm square; placed; off_table).

| Checkpoint | Success | Failed | Fork stage in failures | Knife stage in failures | Swapped | Plate pushed >2 cm | First move (median s) |
|---|---|---|---|---|---|---|---|
| t3_60k_7101 | 4/50 | 46 | not_reached 44, lifted 2 | not_reached 20, reached 22, lifted 1, placed 2, off_table 1 | 0 | 0 | 6.98 |
| t3_120k_7101 | 22/50 | 28 | not_reached 26, reached 2 | not_reached 15, reached 3, placed 10 | 0 | 2 | 5.3 |
| t3_60k_9101 | 3/50 | 47 | not_reached 42, reached 2, lifted 2, placed 1 | not_reached 12, reached 24, lifted 3, placed 8 | 1 | 0 | 6.82 |
| t3_120k_9101 | 24/50 | 26 | not_reached 24, reached 2 | not_reached 10, reached 3, lifted 1, placed 12 | 0 | 0 | 5.37 |
| t3_60k_9102 | 8/50 | 42 | not_reached 40, reached 1, lifted 1 | not_reached 19, reached 16, lifted 2, placed 5 | 0 | 0 | 6.23 |
| t3_120k_9102 | 23/50 | 27 | not_reached 22, reached 5 | not_reached 12, reached 1, placed 14 | 0 | 0 | 5.3 |

Funnel (lead metric, #4): episodes reaching each step; each step is inside the previous one.

| Checkpoint | Knife lifted | Knife placed | Fork reached | Success |
|---|---|---|---|---|
| t3_60k_7101 | 7/50 | 6 | 6 | 4 |
| t3_120k_7101 | 32/50 | 32 | 24 | 22 |
| t3_60k_9101 | 14/50 | 11 | 7 | 3 |
| t3_120k_9101 | 37/50 | 36 | 25 | 24 |
| t3_60k_9102 | 15/50 | 13 | 9 | 8 |
| t3_120k_9102 | 37/50 | 37 | 28 | 23 |

## t3_60k_7101

Failure patterns:

- fork not_reached / knife reached: 22
- fork not_reached / knife not_reached: 20
- fork lifted / knife placed: 2
- fork not_reached / knife off_table: 1
- fork not_reached / knife lifted: 1

Gripper: 146 closes lifted nothing (in 47 episodes); re-grasp after a miss in 4 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/0 (0 of them failed); knife 1/6 (0 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 18/20, low 12/13, mid 16/17
- fork_y: high 15/17, low 13/13, mid 18/20
- knife_x: high 17/17, low 10/12, mid 19/21
- knife_y: high 14/17, low 16/17, mid 16/16
- intensity: high 20/21, low 14/15, mid 12/14
- temperature: high 11/12, low 19/20, mid 16/18
- wording: color 25/26, name 21/24

## t3_120k_7101

Failure patterns:

- fork not_reached / knife not_reached: 15
- fork not_reached / knife placed: 8
- fork not_reached / knife reached: 3
- fork reached / knife placed: 2

Gripper: 74 closes lifted nothing (in 36 episodes); re-grasp after a miss in 8 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/0 (0 of them failed); knife 8/32 (0 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 14/20, low 3/13, mid 11/17
- fork_y: high 7/17, low 10/13, mid 11/20
- knife_x: high 15/17, low 4/12, mid 9/21
- knife_y: high 11/17, low 10/17, mid 7/16
- intensity: high 15/21, low 8/15, mid 5/14
- temperature: high 7/12, low 14/20, mid 7/18
- wording: color 13/26, name 15/24

## t3_60k_9101

Failure patterns:

- fork not_reached / knife reached: 24
- fork not_reached / knife not_reached: 12
- fork not_reached / knife placed: 4
- fork not_reached / knife lifted: 2
- fork reached / knife placed: 2
- fork lifted / knife placed: 2
- fork placed / knife lifted: 1

Gripper: 135 closes lifted nothing (in 44 episodes); re-grasp after a miss in 2 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/1 (0 of them failed); knife 2/11 (1 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 17/18, low 14/14, mid 16/18
- fork_y: high 19/20, low 18/18, mid 10/12
- knife_x: high 12/12, low 23/24, mid 12/14
- knife_y: high 15/17, low 19/19, mid 13/14
- intensity: high 12/13, low 16/16, mid 19/21
- temperature: high 15/16, low 16/18, mid 16/16
- wording: color 26/27, name 21/23

## t3_120k_9101

Failure patterns:

- fork not_reached / knife placed: 11
- fork not_reached / knife not_reached: 10
- fork not_reached / knife reached: 2
- fork reached / knife reached: 1
- fork not_reached / knife lifted: 1
- fork reached / knife placed: 1

Gripper: 71 closes lifted nothing (in 32 episodes); re-grasp after a miss in 6 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/0 (0 of them failed); knife 4/37 (1 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 11/18, low 5/14, mid 10/18
- fork_y: high 9/20, low 13/18, mid 4/12
- knife_x: high 11/12, low 9/24, mid 6/14
- knife_y: high 11/17, low 5/19, mid 10/14
- intensity: high 6/13, low 8/16, mid 12/21
- temperature: high 9/16, low 10/18, mid 7/16
- wording: color 18/27, name 8/23

## t3_60k_9102

Failure patterns:

- fork not_reached / knife not_reached: 19
- fork not_reached / knife reached: 16
- fork not_reached / knife placed: 4
- fork reached / knife placed: 1
- fork not_reached / knife lifted: 1
- fork lifted / knife lifted: 1

Gripper: 130 closes lifted nothing (in 40 episodes); re-grasp after a miss in 2 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/0 (0 of them failed); knife 3/14 (1 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 13/16, low 14/16, mid 15/18
- fork_y: high 11/15, low 15/16, mid 16/19
- knife_x: high 15/15, low 10/18, mid 17/17
- knife_y: high 14/19, low 13/13, mid 15/18
- intensity: high 14/17, low 12/14, mid 16/19
- temperature: high 17/20, low 18/20, mid 7/10
- wording: color 19/21, name 23/29

## t3_120k_9102

Failure patterns:

- fork not_reached / knife not_reached: 12
- fork not_reached / knife placed: 9
- fork reached / knife placed: 5
- fork not_reached / knife reached: 1

Gripper: 60 closes lifted nothing (in 30 episodes); re-grasp after a miss in 3 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/0 (0 of them failed); knife 3/37 (0 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 9/16, low 9/16, mid 9/18
- fork_y: high 6/15, low 11/16, mid 10/19
- knife_x: high 13/15, low 5/18, mid 9/17
- knife_y: high 13/19, low 5/13, mid 9/18
- intensity: high 9/17, low 5/14, mid 13/19
- temperature: high 8/20, low 13/20, mid 6/10
- wording: color 14/21, name 13/29

## Across checkpoints

0 shared episodes; failed by every checkpoint: 0; solved by at least one: 0.

