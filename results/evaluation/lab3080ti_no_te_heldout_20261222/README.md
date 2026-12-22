# Teleop without ensembling, held out (lab 3080 Ti server, 22–23 Dec)

The confirmatory test declared on #4 (comment 7952930335) and in `team/PROJECT.md` before these runs finished: ACT v3 + teleop 120k against ACT v3 120k, default inference (no temporal ensembling, the checkpoints' 8-action chunks), held-out seeds 9101 and 9102, 50 episodes each, one job at a time on one GPU. Same checkpoints as `lab3080ti_no_te_seed7101_20261222` (PR #63); configs differ only in name, phase and seed.

| Seed | ACT v3 + teleop 120k | ACT v3 120k | Only teleop / only ACT v3 | Exact McNemar p |
|---|---|---|---|---|
| 9101 | 38/50 | 32/50 | 17 / 11 | 0.35 |
| 9102 | 42/50 | 34/50 | 13 / 5 | 0.10 |
| **Held out (n = 100)** | **80/100** | **66/100** | **30 / 16** | **0.054** |
| 7101 (development, PR #63) | 36/50 | 25/50 | 17 / 6 | 0.035 |

**Declared reading that applies:** same direction, not clear → "suggestive, consistent across seeds". The gap is in the same direction on all three seeds, but the held-out test does not reach p < 0.05.

Behaviour, held out (teleop vs ACT v3):

- Funnel, knife lifted → placed → fork reached → success: 84 → 82 → 82 → 80 against 83 → 82 → 81 → 66. Both find and place the knife equally often; ACT v3 loses its episodes after the knife is placed, mostly on the fork (fork only reached in 22 of its 34 failures).
- Episodes with an empty close: 16 vs 27 (closes on nothing: 20 vs 65). Re-grasp after a miss: 10 vs 18.
- On 7101 the gain was in finding the knife (knife lifted 42 vs 32), so where the gain comes from differs by seed.

With ensembling the same pair is within noise (147 vs 145 of 150, lab 5070 Ti). `failure_modes.md` / `.json` come from `scripts/team/failure_modes.py` over the four manifests; manifests and console tails have scratch paths removed.
