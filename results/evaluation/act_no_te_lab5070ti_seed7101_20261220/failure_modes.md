# Failure modes

Stages come from scripts/team/diagnose_rollout.py (not_reached: hand never within 5 cm; reached: never lifted 3 cm; lifted: carried but ended outside its 10 cm square; placed; off_table).

| Checkpoint | Success | Failed | Fork stage in failures | Knife stage in failures | Swapped | Plate pushed >2 cm | First move (median s) |
|---|---|---|---|---|---|---|---|
| act_v2_120k_no_te | 19/50 | 31 | reached 30, placed 1 | reached 1, lifted 1, placed 26, off_table 3 | 0 | 1 | 6.2 |
| act_v3_400k_no_te | 13/50 | 37 | not_reached 6, reached 22, lifted 1, placed 8 | not_reached 12, reached 11, lifted 1, placed 12, off_table 1 | 1 | 0 | 6.3 |

Funnel (lead metric, #4): episodes reaching each step; each step is inside the previous one.

| Checkpoint | Knife lifted | Knife placed | Fork reached | Success |
|---|---|---|---|---|
| act_v2_120k_no_te | 48/50 | 47 | 47 | 19 |
| act_v3_400k_no_te | 27/50 | 26 | 25 | 13 |

## act_v2_120k_no_te

Failure patterns:

- fork reached / knife placed: 26
- fork reached / knife off_table: 3
- fork placed / knife lifted: 1
- fork reached / knife reached: 1

Gripper: 10 closes lifted nothing (in 4 episodes); re-grasp after a miss in 2 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/1 (0 of them failed); knife 6/49 (3 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 17/20, low 6/13, mid 8/17
- fork_y: high 10/17, low 11/13, mid 10/20
- knife_x: high 13/17, low 5/12, mid 13/21
- knife_y: high 10/17, low 9/17, mid 12/16
- intensity: high 12/21, low 10/15, mid 9/14
- temperature: high 9/12, low 13/20, mid 9/18
- wording: color 16/26, name 15/24

## act_v3_400k_no_te

Failure patterns:

- fork reached / knife placed: 11
- fork reached / knife not_reached: 9
- fork not_reached / knife reached: 5
- fork placed / knife reached: 5
- fork placed / knife not_reached: 2
- fork lifted / knife not_reached: 1
- fork placed / knife lifted: 1
- fork not_reached / knife placed: 1
- fork reached / knife reached: 1
- fork reached / knife off_table: 1

Gripper: 16 closes lifted nothing (in 5 episodes); re-grasp after a miss in 2 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 5/16 (3 of them failed); knife 2/15 (1 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 13/20, low 10/13, mid 14/17
- fork_y: high 11/17, low 10/13, mid 16/20
- knife_x: high 13/17, low 9/12, mid 15/21
- knife_y: high 11/17, low 15/17, mid 11/16
- intensity: high 15/21, low 13/15, mid 9/14
- temperature: high 10/12, low 14/20, mid 13/18
- wording: color 20/26, name 17/24

## Across checkpoints

50 shared episodes; failed by every checkpoint: 22; solved by at least one: 28.

- fork reached / knife placed: 25
- fork reached / knife not_reached: 7
- fork reached / knife off_table: 4
- fork not_reached / knife reached: 2
- fork placed / knife reached: 2
- fork reached / knife reached: 2
- fork lifted / knife not_reached: 1
- fork not_reached / knife placed: 1
