# Failure modes

Stages come from scripts/team/diagnose_rollout.py (not_reached: hand never within 5 cm; reached: never lifted 3 cm; lifted: carried but ended outside its 10 cm square; placed; off_table).

| Checkpoint | Success | Failed | Fork stage in failures | Knife stage in failures | Swapped | Plate pushed >2 cm | First move (median s) |
|---|---|---|---|---|---|---|---|
| teleop_diff_40k | 0/50 | 50 | not_reached 50 | not_reached 47, reached 3 | 0 | 0 | 9.73 |
| t3_120k | 22/50 | 28 | not_reached 26, reached 2 | not_reached 15, reached 3, placed 10 | 0 | 2 | 5.3 |

Funnel (lead metric, #4): episodes reaching each step; each step is inside the previous one.

| Checkpoint | Knife lifted | Knife placed | Fork reached | Success |
|---|---|---|---|---|
| teleop_diff_40k | 0/50 | 0 | 0 | 0 |
| t3_120k | 32/50 | 32 | 24 | 22 |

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

## Across checkpoints

50 shared episodes; failed by every checkpoint: 28; solved by at least one: 22.

- fork not_reached / knife not_reached: 43
- fork not_reached / knife placed: 8
- fork not_reached / knife reached: 3
- fork reached / knife placed: 2
