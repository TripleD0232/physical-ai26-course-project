# Failure modes

Stages come from scripts/team/diagnose_rollout.py (not_reached: hand never within 5 cm; reached: never lifted 3 cm; lifted: carried but ended outside its 10 cm square; placed; off_table).

| Checkpoint | Success | Failed | Fork stage in failures | Knife stage in failures | Swapped | Plate pushed >2 cm | First move (median s) |
|---|---|---|---|---|---|---|---|
| act_v3wt_120k_default | 36/50 | 14 | reached 5, lifted 1, placed 8 | not_reached 2, reached 6, lifted 4, placed 2 | 2 | 3 | 7.2 |
| act_teleop_only_40k_default | 0/50 | 50 | not_reached 33, reached 11, lifted 3, placed 3 | not_reached 24, reached 18, lifted 4, placed 4 | 0 | 1 | 11.85 |
| act_v3_120k_default | 25/50 | 25 | reached 9, lifted 1, placed 15 | not_reached 3, reached 14, lifted 1, placed 6, off_table 1 | 0 | 4 | 6.28 |

Funnel (lead metric, #4): episodes reaching each step; each step is inside the previous one.

| Checkpoint | Knife lifted | Knife placed | Fork reached | Success |
|---|---|---|---|---|
| act_v3wt_120k_default | 42/50 | 38 | 38 | 36 |
| act_teleop_only_40k_default | 8/50 | 4 | 3 | 0 |
| act_v3_120k_default | 32/50 | 31 | 31 | 25 |

## act_v3wt_120k_default

Failure patterns:

- fork placed / knife reached: 6
- fork placed / knife lifted: 2
- fork reached / knife lifted: 2
- fork reached / knife not_reached: 2
- fork lifted / knife placed: 1
- fork reached / knife placed: 1

Gripper: 12 closes lifted nothing (in 11 episodes); re-grasp after a miss in 7 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 5/34 (1 of them failed); knife 0/14 (0 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 5/20, low 4/13, mid 5/17
- fork_y: high 6/17, low 6/13, mid 2/20
- knife_x: high 5/17, low 2/12, mid 7/21
- knife_y: high 4/17, low 2/17, mid 8/16
- intensity: high 5/21, low 5/15, mid 4/14
- temperature: high 2/12, low 7/20, mid 5/18
- wording: color 10/26, name 4/24

## act_teleop_only_40k_default

Failure patterns:

- fork not_reached / knife not_reached: 19
- fork not_reached / knife reached: 12
- fork reached / knife reached: 3
- fork reached / knife lifted: 3
- fork reached / knife placed: 3
- fork reached / knife not_reached: 2
- fork placed / knife reached: 2
- fork lifted / knife not_reached: 2
- fork lifted / knife reached: 1
- fork not_reached / knife lifted: 1
- fork placed / knife not_reached: 1
- fork not_reached / knife placed: 1

Gripper: 21 closes lifted nothing (in 12 episodes); re-grasp after a miss in 3 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/2 (0 of them failed); knife 0/0 (0 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 20/20, low 13/13, mid 17/17
- fork_y: high 17/17, low 13/13, mid 20/20
- knife_x: high 17/17, low 12/12, mid 21/21
- knife_y: high 17/17, low 17/17, mid 16/16
- intensity: high 21/21, low 15/15, mid 14/14
- temperature: high 12/12, low 20/20, mid 18/18
- wording: color 26/26, name 24/24

## act_v3_120k_default

Failure patterns:

- fork placed / knife reached: 13
- fork reached / knife placed: 6
- fork reached / knife not_reached: 3
- fork placed / knife lifted: 1
- fork lifted / knife reached: 1
- fork placed / knife off_table: 1

Gripper: 59 closes lifted nothing (in 22 episodes); re-grasp after a miss in 6 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 10/37 (5 of them failed); knife 2/11 (1 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 9/20, low 10/13, mid 6/17
- fork_y: high 9/17, low 8/13, mid 8/20
- knife_x: high 10/17, low 4/12, mid 11/21
- knife_y: high 7/17, low 11/17, mid 7/16
- intensity: high 8/21, low 11/15, mid 6/14
- temperature: high 8/12, low 8/20, mid 9/18
- wording: color 14/26, name 11/24

## Across checkpoints

50 shared episodes; failed by every checkpoint: 8; solved by at least one: 42.

- fork placed / knife reached: 6
- fork not_reached / knife reached: 4
- fork reached / knife not_reached: 4
- fork placed / knife lifted: 2
- fork not_reached / knife not_reached: 2
- fork reached / knife lifted: 2
- fork lifted / knife placed: 1
- fork placed / knife not_reached: 1
- fork lifted / knife reached: 1
- fork reached / knife placed: 1
