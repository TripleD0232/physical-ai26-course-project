# Evaluation summary: p1_diffusion_and_act

Config `configs/experiments/p1_diffusion_development.yaml` (phase **development**, status approved), seeds [7101]. Specs: `my_specs/object_pose.ttl`, `my_specs/image_augmentation.ttl`, `my_specs/object_property.ttl`. Generated 2026-12-17T21:31:21+00:00 by `scripts/team/analyze.py` at code `1c3ade4b116cd9030e5abda59dd6026c5a989285`.

Rates are successes / finished trials with 95% Wilson intervals in brackets. Aborted episodes are counted separately and excluded from every denominator. Failed = timed out at 40 s (the task has no other termination). `unavailable` = no finished run in that bin; `*` = fewer than 5 finished runs.

## Logs

| label | seed | log | sha256 | episodes | succeeded | failed | aborted | notes |
|---|---|---|---|---|---|---|---|---|
| p1_diffusion | 7101 | `outputs/evaluation_remote/p1_diffusion_development/20261217T184443Z/rollout_seed7101.jsonl` | `e9799966dd25` | 50 | 8 | 42 | 0 | consistent |
| p1_act | 7101 | `outputs/evaluation_remote/p1_act_development/20261217T203605Z/rollout_seed7101.jsonl` | `a147dc733d95` | 50 | 2 | 48 | 0 | consistent |

## Success rate

| label | overall | aborted | seed 7101 |
|---|---|---|---|
| p1_diffusion | 8/50 = 16% [8, 29] | 0 | 8/50 = 16% [8, 29] |
| p1_act | 2/50 = 4% [1, 13] | 0 | 2/50 = 4% [1, 13] |

## p1_diffusion: by start condition

### object `fork` start cell

| row (y) | i=0 [7, 7.03333] | i=1 [7.03333, 7.06667] | i=2 [7.06667, 7.1] | row total |
|---|---|---|---|---|
| j=2 [3.06667, 3.1] (top: largest y) | 0/7 = 0% [0, 35] | 2/5 = 40% [12, 77] | 1/5 = 20% [4, 62] | 3/17 = 18% [6, 41] |
| j=1 [3.03333, 3.06667] | 0/4 = 0% [0, 49] * | 2/8 = 25% [7, 59] | 2/8 = 25% [7, 59] | 4/20 = 20% [8, 42] |
| j=0 [3, 3.03333] | 0/2 = 0% [0, 66] * | 1/4 = 25% [5, 70] * | 0/7 = 0% [0, 35] | 1/13 = 8% [1, 33] |

### object `knife` start cell

| row (y) | i=0 [6.9, 6.93333] | i=1 [6.93333, 6.96667] | i=2 [6.96667, 7] | row total |
|---|---|---|---|---|
| j=2 [3.16667, 3.2] (top: largest y) | 0/5 = 0% [0, 43] | 2/6 = 33% [10, 70] | 0/6 = 0% [0, 39] | 2/17 = 12% [3, 34] |
| j=1 [3.13333, 3.16667] | 1/2 = 50% [9, 91] * | 3/8 = 38% [14, 69] | 0/6 = 0% [0, 39] | 4/16 = 25% [10, 49] |
| j=0 [3.1, 3.13333] | 0/5 = 0% [0, 43] | 1/7 = 14% [3, 51] | 1/5 = 20% [4, 62] | 2/17 = 12% [3, 34] |

### light `rect_light` bin (intensity across, color temperature (K) down)

| row (y) | i=0 [2500, 4333.33] | i=1 [4333.33, 6166.67] | i=2 [6166.67, 8000] | row total |
|---|---|---|---|---|
| j=2 [5333.33, 6500] (top: largest y) | 1/6 = 17% [3, 56] | 1/1 = 100% [21, 100] * | 1/5 = 20% [4, 62] | 3/12 = 25% [9, 53] |
| j=1 [4166.67, 5333.33] | 0/3 = 0% [0, 56] * | 1/7 = 14% [3, 51] | 2/8 = 25% [7, 59] | 3/18 = 17% [6, 39] |
| j=0 [3000, 4166.67] | 0/6 = 0% [0, 39] | 0/6 = 0% [0, 39] | 2/8 = 25% [7, 59] | 2/20 = 10% [3, 30] |

### Wording (Object Properties)

| episode wording | success |
|---|---|
| color | 1/26 = 4% [1, 19] |
| name | 7/24 = 29% [15, 49] |

| object | by color | by name |
|---|---|---|
| fork | 1/26 = 4% [1, 19] | 7/24 = 29% [15, 49] |
| knife | 1/26 = 4% [1, 19] | 7/24 = 29% [15, 49] |


## p1_act: by start condition

### object `fork` start cell

| row (y) | i=0 [7, 7.03333] | i=1 [7.03333, 7.06667] | i=2 [7.06667, 7.1] | row total |
|---|---|---|---|---|
| j=2 [3.06667, 3.1] (top: largest y) | 0/7 = 0% [0, 35] | 0/5 = 0% [0, 43] | 0/5 = 0% [0, 43] | 0/17 = 0% [0, 18] |
| j=1 [3.03333, 3.06667] | 0/4 = 0% [0, 49] * | 0/8 = 0% [0, 32] | 0/8 = 0% [0, 32] | 0/20 = 0% [0, 16] |
| j=0 [3, 3.03333] | 0/2 = 0% [0, 66] * | 1/4 = 25% [5, 70] * | 1/7 = 14% [3, 51] | 2/13 = 15% [4, 42] |

### object `knife` start cell

| row (y) | i=0 [6.9, 6.93333] | i=1 [6.93333, 6.96667] | i=2 [6.96667, 7] | row total |
|---|---|---|---|---|
| j=2 [3.16667, 3.2] (top: largest y) | 0/5 = 0% [0, 43] | 0/6 = 0% [0, 39] | 1/6 = 17% [3, 56] | 1/17 = 6% [1, 27] |
| j=1 [3.13333, 3.16667] | 0/2 = 0% [0, 66] * | 1/8 = 12% [2, 47] | 0/6 = 0% [0, 39] | 1/16 = 6% [1, 28] |
| j=0 [3.1, 3.13333] | 0/5 = 0% [0, 43] | 0/7 = 0% [0, 35] | 0/5 = 0% [0, 43] | 0/17 = 0% [0, 18] |

### light `rect_light` bin (intensity across, color temperature (K) down)

| row (y) | i=0 [2500, 4333.33] | i=1 [4333.33, 6166.67] | i=2 [6166.67, 8000] | row total |
|---|---|---|---|---|
| j=2 [5333.33, 6500] (top: largest y) | 0/6 = 0% [0, 39] | 0/1 = 0% [0, 79] * | 0/5 = 0% [0, 43] | 0/12 = 0% [0, 24] |
| j=1 [4166.67, 5333.33] | 0/3 = 0% [0, 56] * | 1/7 = 14% [3, 51] | 1/8 = 12% [2, 47] | 2/18 = 11% [3, 33] |
| j=0 [3000, 4166.67] | 0/6 = 0% [0, 39] | 0/6 = 0% [0, 39] | 0/8 = 0% [0, 32] | 0/20 = 0% [0, 16] |

### Wording (Object Properties)

| episode wording | success |
|---|---|
| color | 1/26 = 4% [1, 19] |
| name | 1/24 = 4% [1, 20] |

| object | by color | by name |
|---|---|---|
| fork | 1/26 = 4% [1, 19] | 1/24 = 4% [1, 20] |
| knife | 1/26 = 4% [1, 19] | 1/24 = 4% [1, 20] |

## Comparisons

Differences are other minus reference, in percentage points.

### p1_act vs p1_diffusion

- p1_diffusion: 8/50 = 16% [8, 29]; p1_act: 2/50 = 4% [1, 13].
- Difference -12.0 pp (Newcombe 95% interval for independent samples [-24.8, +0.2]).
- **Paired**: all 50 shared (seed, episode) start with the same positions, lighting and instruction. 50 pairs with both finished (0 dropped for an abort): both succeeded 0, only p1_diffusion 8, only p1_act 2, both failed 40. Paired difference -12.0 pp; exact McNemar p = 0.1094.

## Training-data coverage (`store.py compare`)

Store `stores/cutlery_baseline_std_20261216_p1`; report [`store_compare.txt`](store_compare.txt), per-cell outcomes [`run_outcomes_by_cell.csv`](run_outcomes_by_cell.csv) (compare exit 0).

## Failure stage

**Failure stage not derivable from the log.** `outputs/rollout/<timestamp>.jsonl` records, per episode, only the status and the start factors (object start positions, lighting, instruction). It has no final object poses, no per-step states, no gripper events and no termination time, and a failure is always the 40 s time-out. Telling missed grasp, drop and misplacement apart needs, per failed episode, at least one of: a video or GUI review; the final fork and knife positions relative to the plate (which square check failed); or per-step object heights and gripper commands (lifted, released, where).

Review templates (fill `stage` with one of `missed_grasp`, `dropped`, `misplaced`, `other`):

- p1_diffusion: [`failure_review_p1_diffusion.csv`](failure_review_p1_diffusion.csv), 42 failed episode(s)
- p1_act: [`failure_review_p1_act.csv`](failure_review_p1_act.csv), 48 failed episode(s)

## Figures

- [`cells_p1_diffusion.png`](cells_p1_diffusion.png)
- [`cells_p1_act.png`](cells_p1_act.png)
- [`success_by_label.png`](success_by_label.png)
