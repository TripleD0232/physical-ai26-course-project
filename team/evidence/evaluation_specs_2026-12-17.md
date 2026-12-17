# Evaluation specs and seed sets · 2026-12-17

Owner: evaluation (Issue #4). Branch `feat/evaluation-specs` from `main` at `4ced514`. General environment only; no simulator, no team data (see "Not yet run").

## Specs in `my_specs/`

| Axis | Spec | Area or range (from `eval/cutlery_arrangement_eval.py`) | Grid | Minimum |
|---|---|---|---|---|
| Object Poses | `object_pose.ttl` | fork x 7.00–7.10, y 3.00–3.10; knife x 6.90–7.00, y 3.10–3.20 (init ± 0.05 m) | 3 × 3 (3.3 cm cells) | 3 per cell |
| Image Augmentations | `image_augmentation.ttl` | intensity 2500–8000, color temperature 3000–6500 K | 3 × 3 bins | 3 per cell |
| Object Properties | `object_property.ttl` | by name or by color, 50/50 | – | 20 per reference |

Object Poses is the primary axis (EXPERIMENT_PROTOCOL.md §2); the other two are checked because the evaluation randomizes them too.

## Why 3 × 3 and not 4 × 4 for object position

The task resets each utensil uniformly in its box and redraws both when their roots are closer than 8 cm (`reset_objects_apart`, `min_distance=0.08`). The boxes touch at (7.00, 3.10), so cells near that corner are sampled less: with a 4 × 4 grid the corner cells expect about 4.6 of 104 episodes, the others about 6.9.

Monte Carlo of that sampler (2,000 datasets per row, `numpy` seed 1), probability that both objects meet the spec:

| Grid, minimum | 104 episodes | 150 episodes |
|---|---|---|
| 4 × 4, 3 | 0.21 | 0.84 |
| 4 × 4, 2 | 0.68 | 0.96 |
| 4 × 4, 1 | 0.96 | 1.00 |
| **3 × 3, 3** | **0.98** | **1.00** |
| 3 × 3, 5 | 0.80 | 0.99 |
| 2 × 2, 10 | 1.00 | 1.00 |

With 4 × 4 and 3 per cell, the 104-episode baseline would usually fail by chance, which would make "covered vs not covered" comparisons noise. 3 × 3 with 3 per cell fails by chance about 2% of the time, so a violation points at a real gap. The knife's top row (y 3.167–3.20) separates the far-knife starts (y > ~3.16) that PROJECT.md names as the course policy's failure region.

```python
import numpy as np
rng = np.random.default_rng(1)
FORK = ((7.00, 7.10), (3.00, 3.10)); KNIFE = ((6.90, 7.00), (3.10, 3.20))
def draw(n):
    out = []
    while len(out) < n:
        f = [rng.uniform(*FORK[0]), rng.uniform(*FORK[1])]; k = [rng.uniform(*KNIFE[0]), rng.uniform(*KNIFE[1])]
        if np.hypot(f[0]-k[0], f[1]-k[1]) >= 0.08: out.append((f, k))
    return np.array(out)
def minc(p, box, g):
    w = 0.1/g; i = np.minimum(((p[:, 0]-box[0][0])/w).astype(int), g-1); j = np.minimum(((p[:, 1]-box[1][0])/w).astype(int), g-1)
    return np.bincount(j*g+i, minlength=g*g).min()
for n in (104, 150):
    sets = [draw(n) for _ in range(2000)]
    for g, m in ((4, 3), (4, 2), (4, 1), (3, 3), (3, 5), (2, 10)):
        print(n, g, m, np.mean([minc(d[:, 0], FORK, g) >= m and minc(d[:, 1], KNIFE, g) >= m for d in sets]))
```

Not modelled: `max_retries` (the last sample is kept when retries run out; rare), and that only successful episodes are saved, which can thin regions where the collecting policy fails. The real baseline check (below) measures the latter.

## End-to-end check on synthetic data

A synthetic 104-episode dataset with all factor columns (starts drawn as above, uniform lighting, 50/50 wording) and a synthetic 30-run rollout log, through the real tools:

- `store.py ingest`, then `verify` with all three specs: no ERROR, every spec met (9/9, 9/9 cells; 9/9 lighting cells; 2/2 references per object).
- `store.py compare` with all three specs: runs placed in cells, every run covered.
- The synthetic log failed every run whose knife started at y > 3.167. `compare` still reported "the dataset covers every rollout run", because coverage only asks whether the data has episodes there. `query --query-file queries/run_outcomes_by_cell.rq` showed the failures by cell: knife row j = 2 had 0/6 and 0/5 successes, every other cell succeeded. **Failure clusters therefore come from the per-cell outcomes, not from the covered/uncovered summary.** This is the input for the targeted request.

## Seed sets (rollout `--seed`)

| Phase | Seeds | Trials | Use |
|---|---|---|---|
| Development | 7101 | 50 | failure inspection, targeting, checkpoint choice |
| Final (held out) | 9101, 9102 | 50 each | final comparison only |

None of 7101, 9101, 9102 appears on any branch of the fork (checked with `git grep` over all remote branches). Used elsewhere: 42 (rollout default, eval import), 1001, 2001, 3001, 4001, 5001, 6000–6002, 16001, 26001, 61001–66001. Rollout assigns factors by the global episode index, so the same seed gives the same starts for every policy (docs/rollout.md); paired conditions are verified from the logs before being claimed.

Evaluation copies: `configs/experiments/baseline_standard_{development,final}.yaml`, `status: template` until the checkpoint exists.

## Not yet run

- Verify on `pai26NTUteam1/cutlery_baseline_train_v1` @ `7b6c877`: the evaluation owner's Hugging Face login cannot read the private organization repositories yet (browser login; a Write token is needed).
- Rollouts: the simulator crashes on the evaluation owner's machine (driver 615.71, Issue #4); a lab machine with a 580.x driver is being arranged. No checkpoint is on the Hub yet.
