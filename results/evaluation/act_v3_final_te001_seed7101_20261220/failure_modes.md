# Failure modes

Stages come from scripts/team/diagnose_rollout.py (not_reached: hand never within 5 cm; reached: never lifted 3 cm; lifted: carried but ended outside its 10 cm square; placed; off_table).

| Checkpoint | Success | Failed | Fork stage in failures | Knife stage in failures | Swapped | Plate pushed >2 cm | First move (median s) |
|---|---|---|---|---|---|---|---|
| act_v3_final_400k | 47/50 | 3 | reached 1, placed 2 | lifted 2, placed 1 | 0 | 2 | 5.55 |
| act_v3_120k | 47/50 | 3 | reached 2, placed 1 | lifted 1, placed 2 | 0 | 1 | 5.58 |
| act_v2_120k | 47/50 | 3 | reached 2, placed 1 | lifted 1, placed 2 | 0 | 1 | 5.63 |

Funnel (lead metric, #4): episodes reaching each step; each step is inside the previous one.

| Checkpoint | Knife lifted | Knife placed | Fork reached | Success |
|---|---|---|---|---|
| act_v3_final_400k | 50/50 | 48 | 48 | 47 |
| act_v3_120k | 50/50 | 49 | 49 | 47 |
| act_v2_120k | 50/50 | 49 | 49 | 47 |

## act_v3_final_400k

Failure patterns:

- fork placed / knife lifted: 2
- fork reached / knife placed: 1

Gripper: 8 closes lifted nothing (in 7 episodes); re-grasp after a miss in 4 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 5/27 (0 of them failed); knife 6/25 (2 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 1/20, low 1/13, mid 1/17
- fork_y: high 1/17, low 2/13, mid 0/20
- knife_x: high 2/17, low 0/12, mid 1/21
- knife_y: high 1/17, low 0/17, mid 2/16
- intensity: high 1/21, low 2/15, mid 0/14
- temperature: high 1/12, low 1/20, mid 1/18
- wording: color 1/26, name 2/24

## act_v3_120k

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

## act_v2_120k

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

## Across checkpoints

50 shared episodes; failed by every checkpoint: 1; solved by at least one: 49.

- fork reached / knife placed: 3
