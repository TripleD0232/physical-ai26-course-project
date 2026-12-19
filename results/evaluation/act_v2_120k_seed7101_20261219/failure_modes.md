# Failure modes

Stages come from scripts/team/diagnose_rollout.py (not_reached: hand never within 5 cm; reached: never lifted 3 cm; lifted: carried but ended outside its 10 cm square; placed; off_table).

| Checkpoint | Success | Failed | Fork stage in failures | Knife stage in failures | Swapped | Plate pushed >2 cm | First move (median s) |
|---|---|---|---|---|---|---|---|
| act_v2_120k | 25/50 | 25 | reached 21, lifted 3, placed 1 | lifted 1, placed 22, off_table 2 | 0 | 1 | 6.17 |
| p1_act | 2/50 | 48 | not_reached 45, reached 3 | not_reached 11, reached 13, lifted 3, placed 20, off_table 1 | 0 | 0 | 13.23 |
| p1_diffusion | 8/50 | 42 | not_reached 37, reached 2, lifted 3 | not_reached 23, reached 11, lifted 4, placed 4 | 1 | 1 | 5.48 |
| v2_200k | 4/50 | 46 | not_reached 44, placed 2 | not_reached 29, reached 5, lifted 7, placed 4, off_table 1 | 5 | 0 | 5.7 |
| t3_120k_partial | 8/28 | 20 | not_reached 18, reached 2 | not_reached 8, reached 3, placed 9 | 0 | 1 | 5.3 |

Funnel (lead metric, #4): episodes reaching each step; each step is inside the previous one.

| Checkpoint | Knife lifted | Knife placed | Fork reached | Success |
|---|---|---|---|---|
| act_v2_120k | 48/50 | 47 | 47 | 25 |
| p1_act | 25/50 | 22 | 3 | 2 |
| p1_diffusion | 16/50 | 12 | 12 | 8 |
| v2_200k | 15/50 | 8 | 4 | 4 |
| t3_120k_partial | 17/28 | 17 | 10 | 8 |

## act_v2_120k

Failure patterns:

- fork reached / knife placed: 20
- fork lifted / knife placed: 2
- fork reached / knife off_table: 1
- fork placed / knife lifted: 1
- fork lifted / knife off_table: 1

Gripper: 4 closes lifted nothing (in 3 episodes); re-grasp after a miss in 3 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 1/1 (1 of them failed); knife 6/50 (1 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 15/20, low 4/13, mid 6/17
- fork_y: high 9/17, low 9/13, mid 7/20
- knife_x: high 9/17, low 5/12, mid 11/21
- knife_y: high 9/17, low 8/17, mid 8/16
- intensity: high 10/21, low 9/15, mid 6/14
- temperature: high 7/12, low 11/20, mid 7/18
- wording: color 12/26, name 13/24

## p1_act

Failure patterns:

- fork not_reached / knife placed: 19
- fork not_reached / knife reached: 13
- fork not_reached / knife not_reached: 11
- fork reached / knife lifted: 2
- fork not_reached / knife off_table: 1
- fork reached / knife placed: 1
- fork not_reached / knife lifted: 1

Failures by start factor (failed / episodes):

- fork_x: high 19/20, low 13/13, mid 16/17
- fork_y: high 17/17, low 11/13, mid 20/20
- knife_x: high 16/17, low 12/12, mid 20/21
- knife_y: high 16/17, low 17/17, mid 15/16
- intensity: high 20/21, low 15/15, mid 13/14
- temperature: high 12/12, low 20/20, mid 16/18
- wording: color 25/26, name 23/24

## p1_diffusion

Failure patterns:

- fork not_reached / knife not_reached: 23
- fork not_reached / knife reached: 11
- fork not_reached / knife lifted: 3
- fork lifted / knife placed: 2
- fork reached / knife placed: 2
- fork lifted / knife lifted: 1

Failures by start factor (failed / episodes):

- fork_x: high 17/20, low 13/13, mid 12/17
- fork_y: high 14/17, low 12/13, mid 16/20
- knife_x: high 16/17, low 11/12, mid 15/21
- knife_y: high 15/17, low 15/17, mid 12/16
- intensity: high 16/21, low 14/15, mid 12/14
- temperature: high 9/12, low 18/20, mid 15/18
- wording: color 25/26, name 17/24

## v2_200k

Failure patterns:

- fork not_reached / knife not_reached: 29
- fork not_reached / knife lifted: 5
- fork not_reached / knife reached: 5
- fork not_reached / knife placed: 4
- fork placed / knife lifted: 2
- fork not_reached / knife off_table: 1

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/1 (0 of them failed); knife 3/9 (1 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 17/20, low 12/13, mid 17/17
- fork_y: high 13/17, low 13/13, mid 20/20
- knife_x: high 17/17, low 10/12, mid 19/21
- knife_y: high 16/17, low 15/17, mid 15/16
- intensity: high 21/21, low 12/15, mid 13/14
- temperature: high 10/12, low 20/20, mid 16/18
- wording: color 24/26, name 22/24

## t3_120k_partial

Failure patterns:

- fork not_reached / knife not_reached: 8
- fork not_reached / knife placed: 7
- fork not_reached / knife reached: 3
- fork reached / knife placed: 2

Gripper: 52 closes lifted nothing (in 24 episodes); re-grasp after a miss in 4 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/0 (0 of them failed); knife 2/17 (0 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 9/11, low 3/5, mid 8/12
- fork_y: high 5/8, low 7/8, mid 8/12
- knife_x: high 9/10, low 4/7, mid 7/11
- knife_y: high 6/8, low 9/12, mid 5/8
- intensity: high 10/12, low 6/9, mid 4/7
- temperature: high 6/9, low 7/7, mid 7/12
- wording: color 11/14, name 9/14

## Across checkpoints

28 shared episodes; failed by every checkpoint: 10; solved by at least one: 18.

- fork not_reached / knife not_reached: 23
- fork reached / knife placed: 9
- fork not_reached / knife placed: 8
- fork not_reached / knife reached: 8
- fork lifted / knife placed: 1
- fork placed / knife lifted: 1
