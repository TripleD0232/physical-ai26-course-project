# Failure modes

Stages come from scripts/team/diagnose_rollout.py (not_reached: hand never within 5 cm; reached: never lifted 3 cm; lifted: carried but ended outside its 10 cm square; placed; off_table).

| Checkpoint | Success | Failed | Fork stage in failures | Knife stage in failures | Swapped | Plate pushed >2 cm | First move (median s) |
|---|---|---|---|---|---|---|---|
| act_v2_te001 | 47/50 | 3 | reached 2, placed 1 | lifted 1, placed 2 | 0 | 1 | 5.63 |
| act_v2_default | 25/50 | 25 | reached 21, lifted 3, placed 1 | lifted 1, placed 22, off_table 2 | 0 | 1 | 6.17 |
| t3_120k | 22/50 | 28 | not_reached 26, reached 2 | not_reached 15, reached 3, placed 10 | 0 | 2 | 5.3 |
| p1_diffusion | 8/50 | 42 | not_reached 37, reached 2, lifted 3 | not_reached 23, reached 11, lifted 4, placed 4 | 1 | 1 | 5.48 |

Funnel (lead metric, #4): episodes reaching each step; each step is inside the previous one.

| Checkpoint | Knife lifted | Knife placed | Fork reached | Success |
|---|---|---|---|---|
| act_v2_te001 | 50/50 | 49 | 49 | 47 |
| act_v2_default | 48/50 | 47 | 47 | 25 |
| t3_120k | 32/50 | 32 | 24 | 22 |
| p1_diffusion | 16/50 | 12 | 12 | 8 |

## act_v2_te001

Failure patterns:

- fork reached / knife placed: 2
- fork placed / knife lifted: 1

Gripper: 1 closes lifted nothing (in 1 episodes); re-grasp after a miss in 0 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/1 (0 of them failed); knife 14/50 (1 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 1/20, low 1/13, mid 1/17
- fork_y: high 1/17, low 2/13, mid 0/20
- knife_x: high 2/17, low 0/12, mid 1/21
- knife_y: high 1/17, low 0/17, mid 2/16
- intensity: high 2/21, low 1/15, mid 0/14
- temperature: high 1/12, low 2/20, mid 0/18
- wording: color 3/26, name 0/24

## act_v2_default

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

## Across checkpoints

50 shared episodes; failed by every checkpoint: 1; solved by at least one: 49.

- fork not_reached / knife not_reached: 2
- fork placed / knife lifted: 1
- fork reached / knife placed: 1
