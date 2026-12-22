# ACT without ensembling, lab 3080 Ti server, seed 7101 (22 Dec)

Default ACT inference (no temporal ensembling; the checkpoint's 8-action chunks), 50 episodes on seed 7101, one job at a time on one GPU. Requested by Oscar on 22 Dec. Configs are copies of the matching `*_te001_*` configs with `temporal_ensemble_coeff` removed; the evaluation code is unchanged (`--diagnose`).

| Run | Checkpoint | Data | Success | Knife lifted → placed → fork reached → success |
|---|---|---|---|---|
| `act_v3wt_120k_default` | `cutlery-act-v3-withteleop@3f243fe1` (step-120000) | v3 scripted + teleop (419) | **36/50** | 42 → 38 → 38 → 36 |
| `act_v3_120k_default` | `cutlery-act-v3noteleop@3491a376` (step-120000) | v3 scripted (370) | **25/50** | 32 → 31 → 31 → 25 |
| `act_teleop_only_40k_default` | `cutlery-act-v3-teleop@70caab59` (step-040000) | v3 teleop (49) | **0/50** | 8 → 4 → 3 → 0 |

## Readings

- **Teleop added, equal steps, same machine:** 36 vs 25, paired 17 / 6 (exact McNemar p = 0.035). Most of the gain is in finding the knife (knife lifted 42 vs 32). Empty closes: 12 in 11 episodes with teleop, 59 in 22 without. One seed (n = 50), and with ensembling the same pair is within noise (147 vs 145 of 150).
- **Teleop-only:** 0/50 without ensembling against 34/50 with it (L40S). Human data alone works only with ensembling.
- Not comparable with the lab 5070 Ti numbers without ensembling (ACT v2 19/50, ACT v3 400k 13/50): other machine, and ACT v3 there is at 400k.

`failure_modes.md` / `.json` come from `scripts/team/failure_modes.py` over the three manifests. Manifests and console tails have scratch paths removed.
