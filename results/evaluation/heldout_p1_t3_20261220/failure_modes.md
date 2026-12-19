# Failure modes

Stages come from scripts/team/diagnose_rollout.py (not_reached: hand never within 5 cm; reached: never lifted 3 cm; lifted: carried but ended outside its 10 cm square; placed; off_table).

| Checkpoint | Success | Failed | Fork stage in failures | Knife stage in failures | Swapped | Plate pushed >2 cm | First move (median s) |
|---|---|---|---|---|---|---|---|
| p1_diffusion_9101 | 4/50 | 46 | not_reached 36, reached 5, lifted 5 | not_reached 19, reached 14, lifted 3, placed 9, off_table 1 | 1 | 1 | 5.67 |
| p1_diffusion_9102 | 6/50 | 44 | not_reached 36, reached 6, lifted 1, placed 1 | not_reached 21, reached 10, lifted 8, placed 5 | 0 | 0 | 5.63 |
| t3_r2_120k_9101 | 24/50 | 26 | not_reached 24, reached 2 | not_reached 10, reached 3, lifted 1, placed 12 | 0 | 0 | 5.37 |
| t3_r2_120k_9102 | 23/50 | 27 | not_reached 22, reached 5 | not_reached 12, reached 1, placed 14 | 0 | 0 | 5.3 |
| act_v2_te_9101 | 48/50 | 2 | reached 1, placed 1 | reached 1, lifted 1 | 0 | 0 | 5.65 |
| act_v2_te_9102 | 44/50 | 6 | reached 3, placed 3 | lifted 3, placed 3 | 0 | 2 | 5.65 |

Funnel (lead metric, #4): episodes reaching each step; each step is inside the previous one.

| Checkpoint | Knife lifted | Knife placed | Fork reached | Success |
|---|---|---|---|---|
| p1_diffusion_9101 | 17/50 | 14 | 13 | 4 |
| p1_diffusion_9102 | 19/50 | 11 | 10 | 6 |
| t3_r2_120k_9101 | 37/50 | 36 | 25 | 24 |
| t3_r2_120k_9102 | 37/50 | 37 | 28 | 23 |
| act_v2_te_9101 | 49/50 | 48 | 48 | 48 |
| act_v2_te_9102 | 50/50 | 47 | 47 | 44 |

## p1_diffusion_9101

Failure patterns:

- fork not_reached / knife not_reached: 18
- fork not_reached / knife reached: 14
- fork lifted / knife placed: 5
- fork reached / knife placed: 4
- fork not_reached / knife lifted: 3
- fork not_reached / knife off_table: 1
- fork reached / knife not_reached: 1

Gripper: 167 closes lifted nothing (in 48 episodes); re-grasp after a miss in 7 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/0 (0 of them failed); knife 0/14 (0 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 17/18, low 13/14, mid 16/18
- fork_y: high 19/20, low 16/18, mid 11/12
- knife_x: high 12/12, low 22/24, mid 12/14
- knife_y: high 16/17, low 17/19, mid 13/14
- intensity: high 13/13, low 16/16, mid 17/21
- temperature: high 15/16, low 16/18, mid 15/16
- wording: color 27/27, name 19/23

## p1_diffusion_9102

Failure patterns:

- fork not_reached / knife not_reached: 20
- fork not_reached / knife reached: 10
- fork not_reached / knife lifted: 5
- fork reached / knife placed: 3
- fork reached / knife lifted: 2
- fork placed / knife lifted: 1
- fork reached / knife not_reached: 1
- fork not_reached / knife placed: 1
- fork lifted / knife placed: 1

Gripper: 136 closes lifted nothing (in 47 episodes); re-grasp after a miss in 4 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/1 (0 of them failed); knife 1/11 (1 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 15/16, low 13/16, mid 16/18
- fork_y: high 14/15, low 15/16, mid 15/19
- knife_x: high 15/15, low 16/18, mid 13/17
- knife_y: high 18/19, low 12/13, mid 14/18
- intensity: high 14/17, low 12/14, mid 18/19
- temperature: high 18/20, low 17/20, mid 9/10
- wording: color 18/21, name 26/29

## t3_r2_120k_9101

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

## t3_r2_120k_9102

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

## act_v2_te_9101

Failure patterns:

- fork placed / knife lifted: 1
- fork reached / knife reached: 1

Gripper: 1 closes lifted nothing (in 1 episodes); re-grasp after a miss in 0 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/1 (0 of them failed); knife 13/49 (1 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 1/18, low 1/14, mid 0/18
- fork_y: high 1/20, low 1/18, mid 0/12
- knife_x: high 0/12, low 1/24, mid 1/14
- knife_y: high 1/17, low 0/19, mid 1/14
- intensity: high 0/13, low 2/16, mid 0/21
- temperature: high 1/16, low 1/18, mid 0/16
- wording: color 1/27, name 1/23

## act_v2_te_9102

Failure patterns:

- fork reached / knife placed: 3
- fork placed / knife lifted: 3

Gripper: 2 closes lifted nothing (in 2 episodes); re-grasp after a miss in 0 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/3 (0 of them failed); knife 12/50 (3 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 3/16, low 2/16, mid 1/18
- fork_y: high 0/15, low 5/16, mid 1/19
- knife_x: high 4/15, low 1/18, mid 1/17
- knife_y: high 2/19, low 2/13, mid 2/18
- intensity: high 1/17, low 3/14, mid 2/19
- temperature: high 3/20, low 3/20, mid 0/10
- wording: color 3/21, name 3/29

## Across checkpoints

0 shared episodes; failed by every checkpoint: 0; solved by at least one: 0.

