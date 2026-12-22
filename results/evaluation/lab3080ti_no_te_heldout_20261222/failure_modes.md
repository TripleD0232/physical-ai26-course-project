# Failure modes

Stages come from scripts/team/diagnose_rollout.py (not_reached: hand never within 5 cm; reached: never lifted 3 cm; lifted: carried but ended outside its 10 cm square; placed; off_table).

| Checkpoint | Success | Failed | Fork stage in failures | Knife stage in failures | Swapped | Plate pushed >2 cm | First move (median s) |
|---|---|---|---|---|---|---|---|
| act_v3wt_120k_default_9101 | 38/50 | 12 | reached 2, lifted 1, placed 9 | not_reached 1, reached 10, lifted 1 | 0 | 1 | 6.98 |
| act_v3wt_120k_default_9102 | 42/50 | 8 | reached 1, lifted 1, placed 6 | reached 5, lifted 1, placed 2 | 0 | 0 | 7.22 |
| act_v3_120k_default_9101 | 32/50 | 18 | not_reached 1, reached 10, lifted 1, placed 6 | not_reached 4, reached 5, lifted 1, placed 6, off_table 2 | 0 | 3 | 6.12 |
| act_v3_120k_default_9102 | 34/50 | 16 | reached 12, placed 4 | not_reached 3, reached 5, placed 8 | 0 | 0 | 6.23 |

Funnel (lead metric, #4): episodes reaching each step; each step is inside the previous one.

| Checkpoint | Knife lifted | Knife placed | Fork reached | Success |
|---|---|---|---|---|
| act_v3wt_120k_default_9101 | 39/50 | 38 | 38 | 38 |
| act_v3wt_120k_default_9102 | 45/50 | 44 | 44 | 42 |
| act_v3_120k_default_9101 | 41/50 | 40 | 39 | 32 |
| act_v3_120k_default_9102 | 42/50 | 42 | 42 | 34 |

## act_v3wt_120k_default_9101

Failure patterns:

- fork placed / knife reached: 9
- fork reached / knife not_reached: 1
- fork reached / knife reached: 1
- fork lifted / knife lifted: 1

Gripper: 9 closes lifted nothing (in 7 episodes); re-grasp after a miss in 4 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 5/34 (1 of them failed); knife 1/13 (0 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 3/18, low 3/14, mid 6/18
- fork_y: high 6/20, low 4/18, mid 2/12
- knife_x: high 4/12, low 6/24, mid 2/14
- knife_y: high 7/17, low 1/19, mid 4/14
- intensity: high 2/13, low 5/16, mid 5/21
- temperature: high 8/16, low 2/18, mid 2/16
- wording: color 7/27, name 5/23

## act_v3wt_120k_default_9102

Failure patterns:

- fork placed / knife reached: 5
- fork reached / knife placed: 1
- fork lifted / knife placed: 1
- fork placed / knife lifted: 1

Gripper: 11 closes lifted nothing (in 9 episodes); re-grasp after a miss in 6 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 4/33 (2 of them failed); knife 0/18 (0 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 3/16, low 3/16, mid 2/18
- fork_y: high 2/15, low 2/16, mid 4/19
- knife_x: high 1/15, low 2/18, mid 5/17
- knife_y: high 4/19, low 1/13, mid 3/18
- intensity: high 3/17, low 2/14, mid 3/19
- temperature: high 1/20, low 3/20, mid 4/10
- wording: color 5/21, name 3/29

## act_v3_120k_default_9101

Failure patterns:

- fork placed / knife reached: 5
- fork reached / knife not_reached: 4
- fork reached / knife placed: 4
- fork reached / knife off_table: 2
- fork placed / knife lifted: 1
- fork lifted / knife placed: 1
- fork not_reached / knife placed: 1

Gripper: 42 closes lifted nothing (in 13 episodes); re-grasp after a miss in 10 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 11/32 (3 of them failed); knife 1/14 (1 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 6/18, low 5/14, mid 7/18
- fork_y: high 5/20, low 7/18, mid 6/12
- knife_x: high 6/12, low 9/24, mid 3/14
- knife_y: high 3/17, low 7/19, mid 8/14
- intensity: high 5/13, low 7/16, mid 6/21
- temperature: high 7/16, low 7/18, mid 4/16
- wording: color 9/27, name 9/23

## act_v3_120k_default_9102

Failure patterns:

- fork reached / knife placed: 8
- fork placed / knife reached: 4
- fork reached / knife not_reached: 3
- fork reached / knife reached: 1

Gripper: 23 closes lifted nothing (in 14 episodes); re-grasp after a miss in 8 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 4/34 (0 of them failed); knife 0/12 (0 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 5/16, low 6/16, mid 5/18
- fork_y: high 4/15, low 2/16, mid 10/19
- knife_x: high 4/15, low 8/18, mid 4/17
- knife_y: high 4/19, low 5/13, mid 7/18
- intensity: high 5/17, low 5/14, mid 6/19
- temperature: high 6/20, low 6/20, mid 4/10
- wording: color 10/21, name 6/29

## Across checkpoints

0 shared episodes; failed by every checkpoint: 0; solved by at least one: 0.

