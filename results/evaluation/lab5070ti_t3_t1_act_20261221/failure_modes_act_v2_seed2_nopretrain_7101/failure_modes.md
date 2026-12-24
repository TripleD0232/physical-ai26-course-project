# Failure modes

Stages come from scripts/team/diagnose_rollout.py (not_reached: hand never within 5 cm; reached: never lifted 3 cm; lifted: carried but ended outside its 10 cm square; placed; off_table).

| Checkpoint | Success | Failed | Fork stage in failures | Knife stage in failures | Swapped | Plate pushed >2 cm | First move (median s) |
|---|---|---|---|---|---|---|---|
| act_v2_seed2 | 47/50 | 3 | reached 1, lifted 1, placed 1 | lifted 2, placed 1 | 0 | 1 | 5.67 |
| act_v2_nopretrain | 14/50 | 36 | not_reached 26, reached 9, placed 1 | not_reached 15, reached 15, lifted 1, placed 4, off_table 1 | 0 | 0 | 5.18 |

Funnel (lead metric, #4): episodes reaching each step; each step is inside the previous one.

| Checkpoint | Knife lifted | Knife placed | Fork reached | Success |
|---|---|---|---|---|
| act_v2_seed2 | 50/50 | 48 | 48 | 47 |
| act_v2_nopretrain | 19/50 | 18 | 16 | 14 |

## act_v2_seed2

Failure patterns:

- fork placed / knife lifted: 1
- fork reached / knife placed: 1
- fork lifted / knife lifted: 1

Gripper: 1 closes lifted nothing (in 1 episodes); re-grasp after a miss in 0 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/1 (0 of them failed); knife 16/50 (1 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 1/20, low 2/13, mid 0/17
- fork_y: high 2/17, low 1/13, mid 0/20
- knife_x: high 3/17, low 0/12, mid 0/21
- knife_y: high 2/17, low 0/17, mid 1/16
- intensity: high 2/21, low 1/15, mid 0/14
- temperature: high 1/12, low 2/20, mid 0/18
- wording: color 2/26, name 1/24

## act_v2_nopretrain

Failure patterns:

- fork not_reached / knife not_reached: 12
- fork not_reached / knife reached: 11
- fork reached / knife reached: 4
- fork reached / knife not_reached: 3
- fork not_reached / knife placed: 2
- fork reached / knife placed: 2
- fork not_reached / knife lifted: 1
- fork placed / knife off_table: 1

Gripper: 33 closes lifted nothing (in 33 episodes); re-grasp after a miss in 0 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/1 (0 of them failed); knife 6/19 (1 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 13/20, low 10/13, mid 13/17
- fork_y: high 12/17, low 8/13, mid 16/20
- knife_x: high 5/17, low 12/12, mid 19/21
- knife_y: high 13/17, low 14/17, mid 9/16
- intensity: high 14/21, low 9/15, mid 13/14
- temperature: high 5/12, low 16/20, mid 15/18
- wording: color 20/26, name 16/24

## Across checkpoints

50 shared episodes; failed by every checkpoint: 1; solved by at least one: 49.

- fork placed / knife lifted: 1
- fork not_reached / knife placed: 1
