# Failure modes

Stages come from scripts/team/diagnose_rollout.py (not_reached: hand never within 5 cm; reached: never lifted 3 cm; lifted: carried but ended outside its 10 cm square; placed; off_table).

| Checkpoint | Success | Failed | Fork stage in failures | Knife stage in failures | Swapped | Plate pushed >2 cm | First move (median s) |
|---|---|---|---|---|---|---|---|
| t3_120k | 22/50 | 28 | not_reached 26, reached 2 | not_reached 15, reached 3, placed 10 | 0 | 2 | 5.3 |
| v2_200k | 4/50 | 46 | not_reached 44, placed 2 | not_reached 29, reached 5, lifted 7, placed 4, off_table 1 | 5 | 0 | 5.7 |
| v2_100k | 0/50 | 50 | not_reached 48, lifted 2 | not_reached 38, reached 5, lifted 3, placed 4 | 1 | 0 | 5.37 |
| p1_diffusion | 8/50 | 42 | not_reached 37, reached 2, lifted 3 | not_reached 23, reached 11, lifted 4, placed 4 | 1 | 1 | 5.48 |
| act_v2_120k | 25/50 | 25 | reached 21, lifted 3, placed 1 | lifted 1, placed 22, off_table 2 | 0 | 1 | 6.17 |

Funnel (lead metric, #4): episodes reaching each step; each step is inside the previous one.

| Checkpoint | Knife lifted | Knife placed | Fork reached | Success |
|---|---|---|---|---|
| t3_120k | 32/50 | 32 | 24 | 22 |
| v2_200k | 15/50 | 8 | 4 | 4 |
| v2_100k | 7/50 | 4 | 0 | 0 |
| p1_diffusion | 16/50 | 12 | 12 | 8 |
| act_v2_120k | 48/50 | 47 | 47 | 25 |

## t3_120k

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

## v2_100k

Failure patterns:

- fork not_reached / knife not_reached: 37
- fork not_reached / knife reached: 5
- fork not_reached / knife placed: 4
- fork not_reached / knife lifted: 2
- fork lifted / knife not_reached: 1
- fork lifted / knife lifted: 1

Failures by start factor (failed / episodes):

- fork_x: high 20/20, low 13/13, mid 17/17
- fork_y: high 17/17, low 13/13, mid 20/20
- knife_x: high 17/17, low 12/12, mid 21/21
- knife_y: high 17/17, low 17/17, mid 16/16
- intensity: high 21/21, low 15/15, mid 14/14
- temperature: high 12/12, low 20/20, mid 18/18
- wording: color 26/26, name 24/24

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

## Across checkpoints

50 shared episodes; failed by every checkpoint: 14; solved by at least one: 36.

- fork not_reached / knife not_reached: 41
- fork reached / knife placed: 13
- fork not_reached / knife reached: 6
- fork not_reached / knife placed: 6
- fork lifted / knife placed: 1
- fork not_reached / knife lifted: 1
- fork placed / knife lifted: 1
- fork lifted / knife off_table: 1
