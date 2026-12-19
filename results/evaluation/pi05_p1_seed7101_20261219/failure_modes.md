# Failure modes

Stages come from scripts/team/diagnose_rollout.py (not_reached: hand never within 5 cm; reached: never lifted 3 cm; lifted: carried but ended outside its 10 cm square; placed; off_table).

| Checkpoint | Success | Failed | Fork stage in failures | Knife stage in failures | Swapped | Plate pushed >2 cm | First move (median s) |
|---|---|---|---|---|---|---|---|
| pi05_p1 | 0/50 | 50 | not_reached 47, reached 3 | not_reached 49, reached 1 | 0 | 1 | 1.72 |
| p1_diffusion | 8/50 | 42 | not_reached 37, reached 2, lifted 3 | not_reached 23, reached 11, lifted 4, placed 4 | 1 | 1 | 5.48 |
| p1_act | 2/50 | 48 | not_reached 45, reached 3 | not_reached 11, reached 13, lifted 3, placed 20, off_table 1 | 0 | 0 | 13.23 |
| v2_200k | 4/50 | 46 | not_reached 44, placed 2 | not_reached 29, reached 5, lifted 7, placed 4, off_table 1 | 5 | 0 | 5.7 |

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

## p1_act

Failure patterns:

- fork not_reached / knife placed: 19
- fork not_reached / knife reached: 13
- fork not_reached / knife not_reached: 11
- fork reached / knife lifted: 2
- fork not_reached / knife off_table: 1
- fork reached / knife placed: 1
- fork not_reached / knife lifted: 1

Failures by start factor (failed / episodes):

- fork_x: high 19/20, low 13/13, mid 16/17
- fork_y: high 17/17, low 11/13, mid 20/20
- knife_x: high 16/17, low 12/12, mid 20/21
- knife_y: high 16/17, low 17/17, mid 15/16
- intensity: high 20/21, low 15/15, mid 13/14
- temperature: high 12/12, low 20/20, mid 16/18
- wording: color 25/26, name 23/24

## v2_200k

Failure patterns:

- fork not_reached / knife not_reached: 29
- fork not_reached / knife lifted: 5
- fork not_reached / knife reached: 5
- fork not_reached / knife placed: 4
- fork placed / knife lifted: 2
- fork not_reached / knife off_table: 1

Moved more than 2 cm after being set down in its square (of episodes where it was set down): fork 0/1 (0 of them failed); knife 3/9 (1 of them failed)

Failures by start factor (failed / episodes):

- fork_x: high 17/20, low 12/13, mid 17/17
- fork_y: high 13/17, low 13/13, mid 20/20
- knife_x: high 17/17, low 10/12, mid 19/21
- knife_y: high 16/17, low 15/17, mid 15/16
- intensity: high 21/21, low 12/15, mid 13/14
- temperature: high 10/12, low 20/20, mid 16/18
- wording: color 24/26, name 22/24

## Across checkpoints

50 shared episodes; failed by every checkpoint: 37; solved by at least one: 13.

- fork not_reached / knife not_reached: 90
- fork not_reached / knife reached: 25
- fork not_reached / knife placed: 16
- fork not_reached / knife lifted: 4
- fork reached / knife placed: 3
- fork not_reached / knife off_table: 2
- fork lifted / knife placed: 2
- fork placed / knife lifted: 2
- fork reached / knife not_reached: 1
- fork reached / knife reached: 1
- fork reached / knife lifted: 1
- fork lifted / knife lifted: 1
