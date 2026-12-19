# Failure modes

Stages come from scripts/team/diagnose_rollout.py (not_reached: hand never within 5 cm; reached: never lifted 3 cm; lifted: carried but ended outside its 10 cm square; placed; off_table).

| Checkpoint | Success | Failed | Fork stage in failures | Knife stage in failures | Swapped | Plate pushed >2 cm | First move (median s) |
|---|---|---|---|---|---|---|---|
| teleop_act_40k | 34/50 | 16 | not_reached 4, reached 7, lifted 2, placed 3 | not_reached 2, reached 6, lifted 1, placed 7 | 1 | 3 | 5.78 |
| teleop_diff_40k | 0/50 | 50 | not_reached 50 | not_reached 47, reached 3 | 0 | 0 | 9.73 |
| act_v2_120k_te | 47/50 | 3 | reached 2, placed 1 | lifted 1, placed 2 | 0 | 1 | 5.63 |
| act_v3_120k_te | 47/50 | 3 | reached 2, placed 1 | lifted 1, placed 2 | 0 | 1 | 5.58 |

Funnel (lead metric, #4): episodes reaching each step; each step is inside the previous one.

| Checkpoint | Knife lifted | Knife placed | Fork reached | Success |
|---|---|---|---|---|
| teleop_act_40k | 42/50 | 41 | 38 | 34 |
| teleop_diff_40k | 0/50 | 0 | 0 | 0 |
| act_v2_120k_te | 50/50 | 49 | 49 | 47 |
| act_v3_120k_te | 50/50 | 49 | 49 | 47 |

## teleop_act_40k

Failure patterns:

- fork reached / knife reached: 4
- fork not_reached / knife placed: 3
- fork lifted / knife placed: 2
- fork placed / knife reached: 2
- fork reached / knife placed: 2
- fork placed / knife lifted: 1
- fork reached / knife not_reached: 1
- fork not_reached / knife not_reached: 1

Gripper: 101 closes lifted nothing (in 36 episodes); re-grasp after a miss in 12 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/30 (0 of them failed); knife 0/14 (0 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 5/20, low 7/13, mid 4/17
- fork_y: high 8/17, low 2/13, mid 6/20
- knife_x: high 8/17, low 5/12, mid 3/21
- knife_y: high 4/17, low 7/17, mid 5/16
- intensity: high 8/21, low 4/15, mid 4/14
- temperature: high 4/12, low 8/20, mid 4/18
- wording: color 8/26, name 8/24

## teleop_diff_40k

Failure patterns:

- fork not_reached / knife not_reached: 47
- fork not_reached / knife reached: 3

Gripper: 6 closes lifted nothing (in 2 episodes); re-grasp after a miss in 0 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/0 (0 of them failed); knife 0/0 (0 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 20/20, low 13/13, mid 17/17
- fork_y: high 17/17, low 13/13, mid 20/20
- knife_x: high 17/17, low 12/12, mid 21/21
- knife_y: high 17/17, low 17/17, mid 16/16
- intensity: high 21/21, low 15/15, mid 14/14
- temperature: high 12/12, low 20/20, mid 18/18
- wording: color 26/26, name 24/24

## act_v2_120k_te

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

## act_v3_120k_te

Failure patterns:

- fork reached / knife placed: 2
- fork placed / knife lifted: 1

Gripper: 5 closes lifted nothing (in 4 episodes); re-grasp after a miss in 2 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 14/43 (0 of them failed); knife 3/8 (1 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 0/20, low 2/13, mid 1/17
- fork_y: high 2/17, low 1/13, mid 0/20
- knife_x: high 2/17, low 0/12, mid 1/21
- knife_y: high 2/17, low 0/17, mid 1/16
- intensity: high 2/21, low 1/15, mid 0/14
- temperature: high 1/12, low 1/20, mid 1/18
- wording: color 1/26, name 2/24

## Across checkpoints

50 shared episodes; failed by every checkpoint: 1; solved by at least one: 49.

- fork reached / knife placed: 2
- fork placed / knife reached: 1
- fork not_reached / knife not_reached: 1
