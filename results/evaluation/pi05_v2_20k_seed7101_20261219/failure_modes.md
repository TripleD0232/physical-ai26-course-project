# Failure modes

Stages come from scripts/team/diagnose_rollout.py (not_reached: hand never within 5 cm; reached: never lifted 3 cm; lifted: carried but ended outside its 10 cm square; placed; off_table).

| Checkpoint | Success | Failed | Fork stage in failures | Knife stage in failures | Swapped | Plate pushed >2 cm | First move (median s) |
|---|---|---|---|---|---|---|---|
| pi05_v2_20k | 1/50 | 49 | not_reached 36, reached 6, lifted 7 | not_reached 20, reached 27, lifted 1, placed 1 | 0 | 0 | 23.8 |
| pi05_p1 | 0/50 | 50 | not_reached 47, reached 3 | not_reached 49, reached 1 | 0 | 1 | 1.72 |
| act_v2_120k | 25/50 | 25 | reached 21, lifted 3, placed 1 | lifted 1, placed 22, off_table 2 | 0 | 1 | 6.17 |

Funnel (lead metric, #4): episodes reaching each step; each step is inside the previous one.

| Checkpoint | Knife lifted | Knife placed | Fork reached | Success |
|---|---|---|---|---|
| pi05_v2_20k | 3/50 | 2 | 2 | 1 |
| pi05_p1 | 0/50 | 0 | 0 | 0 |
| act_v2_120k | 48/50 | 47 | 47 | 25 |

## pi05_v2_20k

Failure patterns:

- fork not_reached / knife reached: 21
- fork not_reached / knife not_reached: 14
- fork lifted / knife not_reached: 3
- fork lifted / knife reached: 3
- fork reached / knife not_reached: 3
- fork reached / knife reached: 3
- fork lifted / knife placed: 1
- fork not_reached / knife lifted: 1

Gripper: 68 closes lifted nothing (in 46 episodes); re-grasp after a miss in 7 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/0 (0 of them failed); knife 0/2 (0 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 19/20, low 13/13, mid 17/17
- fork_y: high 17/17, low 12/13, mid 20/20
- knife_x: high 17/17, low 12/12, mid 20/21
- knife_y: high 17/17, low 17/17, mid 15/16
- intensity: high 21/21, low 14/15, mid 14/14
- temperature: high 12/12, low 20/20, mid 17/18
- wording: color 25/26, name 24/24

## pi05_p1

Failure patterns:

- fork not_reached / knife not_reached: 47
- fork reached / knife not_reached: 2
- fork reached / knife reached: 1

Gripper: 11879 closes lifted nothing (in 50 episodes); re-grasp after a miss in 0 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/0 (0 of them failed); knife 0/0 (0 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 20/20, low 13/13, mid 17/17
- fork_y: high 17/17, low 13/13, mid 20/20
- knife_x: high 17/17, low 12/12, mid 21/21
- knife_y: high 17/17, low 17/17, mid 16/16
- intensity: high 21/21, low 15/15, mid 14/14
- temperature: high 12/12, low 20/20, mid 18/18
- wording: color 26/26, name 24/24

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

50 shared episodes; failed by every checkpoint: 24; solved by at least one: 26.

- fork not_reached / knife not_reached: 29
- fork reached / knife placed: 19
- fork not_reached / knife reached: 9
- fork lifted / knife placed: 3
- fork reached / knife not_reached: 3
- fork lifted / knife reached: 2
- fork reached / knife reached: 2
- fork reached / knife off_table: 1
- fork placed / knife lifted: 1
- fork lifted / knife not_reached: 1
- fork lifted / knife off_table: 1
- fork not_reached / knife lifted: 1
