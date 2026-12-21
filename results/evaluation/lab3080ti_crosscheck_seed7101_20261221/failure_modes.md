# Failure modes

Stages come from scripts/team/diagnose_rollout.py (not_reached: hand never within 5 cm; reached: never lifted 3 cm; lifted: carried but ended outside its 10 cm square; placed; off_table).

| Checkpoint | Success | Failed | Fork stage in failures | Knife stage in failures | Swapped | Plate pushed >2 cm | First move (median s) |
|---|---|---|---|---|---|---|---|
| ACT v2 120k (lab 3080 Ti) | 47/50 | 3 | reached 2, placed 1 | lifted 1, placed 2 | 0 | 1 | 5.63 |
| ACT v3 400k seed 1 (lab 3080 Ti) | 46/50 | 4 | reached 1, lifted 2, placed 1 | lifted 2, placed 2 | 1 | 1 | 5.53 |
| ACT v3 400k seed 2 (lab 3080 Ti) | 48/50 | 2 | lifted 2 | lifted 1, placed 1 | 0 | 1 | 5.55 |

Funnel (lead metric, #4): episodes reaching each step; each step is inside the previous one.

| Checkpoint | Knife lifted | Knife placed | Fork reached | Success |
|---|---|---|---|---|
| ACT v2 120k (lab 3080 Ti) | 50/50 | 49 | 49 | 47 |
| ACT v3 400k seed 1 (lab 3080 Ti) | 50/50 | 48 | 48 | 46 |
| ACT v3 400k seed 2 (lab 3080 Ti) | 50/50 | 49 | 49 | 48 |

## ACT v2 120k (lab 3080 Ti)

Failure patterns:

- fork reached / knife placed: 2
- fork placed / knife lifted: 1

Gripper: 2 closes lifted nothing (in 2 episodes); re-grasp after a miss in 0 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/1 (0 of them failed); knife 15/50 (1 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 1/20, low 2/13, mid 0/17
- fork_y: high 2/17, low 1/13, mid 0/20
- knife_x: high 3/17, low 0/12, mid 0/21
- knife_y: high 2/17, low 0/17, mid 1/16
- intensity: high 2/21, low 1/15, mid 0/14
- temperature: high 1/12, low 2/20, mid 0/18
- wording: color 2/26, name 1/24

## ACT v3 400k seed 1 (lab 3080 Ti)

Failure patterns:

- fork placed / knife lifted: 1
- fork lifted / knife lifted: 1
- fork reached / knife placed: 1
- fork lifted / knife placed: 1

Gripper: 9 closes lifted nothing (in 4 episodes); re-grasp after a miss in 3 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 5/29 (0 of them failed); knife 3/21 (1 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 0/20, low 3/13, mid 1/17
- fork_y: high 2/17, low 2/13, mid 0/20
- knife_x: high 2/17, low 0/12, mid 2/21
- knife_y: high 1/17, low 1/17, mid 2/16
- intensity: high 1/21, low 2/15, mid 1/14
- temperature: high 1/12, low 1/20, mid 2/18
- wording: color 2/26, name 2/24

## ACT v3 400k seed 2 (lab 3080 Ti)

Failure patterns:

- fork lifted / knife placed: 1
- fork lifted / knife lifted: 1

Gripper: 0 closes lifted nothing (in 0 episodes); re-grasp after a miss in 0 episodes.

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 6/35 (1 of them failed); knife 4/15 (0 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 0/20, low 1/13, mid 1/17
- fork_y: high 0/17, low 1/13, mid 1/20
- knife_x: high 0/17, low 1/12, mid 1/21
- knife_y: high 0/17, low 2/17, mid 0/16
- intensity: high 1/21, low 1/15, mid 0/14
- temperature: high 0/12, low 2/20, mid 0/18
- wording: color 2/26, name 0/24

## Across checkpoints

50 shared episodes; failed by every checkpoint: 0; solved by at least one: 50.

