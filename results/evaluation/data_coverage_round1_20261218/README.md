# Does the round-1 data cover what the policies fail at? · 2026-12-18 (evaluation, Issue #4)

The rollouts on seed 7101 ([first report](../development_seed7101_20261218/README.md), [200k v2](../v2_200k_seed7101_20261218/README.md)) showed which capabilities are missing. This folder measures, from the recorded data itself, how much of each capability the v3 sources demonstrate. v3 itself is built on 19 Dec at 18:00. Everything that passed QA by 18 Dec 22:40 is counted here, with the catalog's exclusions applied.

Method: `scripts/team/data_coverage.py` reads the per-frame fork and knife positions and the gripper action of every episode. It reads no video and makes no judgment calls by eye. Definitions are in the script's docstring; [`coverage.md`](coverage.md) has the per-batch table and [`coverage.json`](coverage.json) the per-episode values.

![Capability coverage](capability_coverage.png)

## Failure by failure

| What fails in the rollouts | What v3 adds | Verdict |
|---|---|---|
| **Second subtask.** Fork never reached in 44/46 failures (v2 200k). ACT stops above the knife target. 4 of 9 knife placements (v2 200k) never went for the fork | Fork picked after the knife is placed: 101 → **267** episodes. **52** of them start from ACT's stall state (`knife_placed`: knife in its square, arm at the retreat pose). Plus 94 with the order reversed | **Covered**, but only on scripted timing (below) |
| **No recovery.** Diffusion misses the knife (29/50 never touch it) and plays out the motion empty-handed; no rollout ever re-grasped | Re-grasp after a miss: 0 → **5** episodes (1.4%), all teleop (collectors 01 and 03) | **Not covered.** Still the largest gap |
| **Knife grasp tied to one x region.** High-x column 1/17 for both v2 200k and p1 | High-x knife starts 23 → **98** (x-edge p2 alone adds 31). The middle column is now the least covered (80, vs 131 low) | **Covered** |
| **Timed replay.** All 101 v2 demos are one 24.08 s timeline, knife lift at 6.0 s | Human timing: 0 → **40** episodes (11%). The other 321 still follow one of two fixed timelines (24.1 s scripted, 15.7 s `knife_placed`) | **Partly.** 89% is still scripted timing |
| **Carry height** (requested to break the single motion) | Carry-height batch: knife height halfway 18.0–22.0 cm (p10–p90) vs v2 18.8–21.4. Fork 13.9–17.4 vs 15.6–17.2. Only teleop carries low: **37** episodes below 12 cm | **Weaker than intended** (question below) |
| **Knife knocked after placing** (v2 200k: 3/9 placements, one failure by 3 mm) | Knife pushed > 2 cm after release: v2 23/101 (23%), x-edge p2 8/31, x-edge p1 4/30, carry 3/52, fork first 1/55, `knife_placed` 0/52, teleop 0/40. v3 total **39/361 (11%)** | **Halved in share.** Kept and flagged per #26 |
| **Knife carried to the fork's side** (new in v2 200k: 5/50) | No batch targets it. Fork-first scripted (55) and teleop (39 fork-first) now also carry the *first* utensil to the left | **Watch:** it could help (order no longer fixed) or confuse. The diagnostics now report it |

Teleop "moves after placing" were checked one by one. With the gripper still closed, the human lowers the knife into the square and slides it toward the centre: a correction, not a knock. Counting a utensil as placed only once the gripper opens gives 0/40 knocks for teleop, and 23/101 for v2, in line with QA's 22 flagged episodes.

## What would close the remaining gaps (before the 19 Dec 18:00 build)

1. **Recovery is still the main hole: 5 re-grasp episodes in 361.**
   - The scripted re-grasp batch (#7, due 19 Dec 12:00) is the only source that can add volume.
   - Collectors 05/06 deliberately missing a third of the time adds about 7.
   - If #7 can deliver even 30–50 QA-passed episodes, it is worth more to v3 than anything else outstanding.
2. **Add collector 04's teleop to the catalog.**
   - `cutlery_teleop_collector04_20261217@0462ce8` passed QA 10/10 (#5, 18 Dec), but `team/DATASETS.md` still lists collector 04 as "assigned".
   - It holds the only human demo with the knife first, and 9 knife-after-fork demos.
3. **Carry height (@yrzheng0419):**
   - The batch's measured carry height spreads by about ±1 cm more than v2's, not by the −5…+3 cm offset.
   - Possibly the offset moves a waypoint other than the mid-carry point.
   - Worth one look at the variant before more of it is recorded. The batch is still valid data either way.
4. **Timing variation** stays deferred (#26). Collectors 05/06 teleop is the only addition possible before the freeze.

## What to check in the v3 evaluations (T1, T2)

The rollout diagnostics (`scripts/team/diagnose_rollout.py`) now record each of these, so each data claim above gets a direct test:

| Data change | Rollout measure | v2 200k reference |
|---|---|---|
| Fork after knife (267, 52 from the stall state) | Of the episodes with the knife placed, how many reach the fork | 5/9 |
| Re-grasp (5) | Gripper closes that lift nothing; re-grasp after a miss | (new counter; not recorded for v2) |
| High-x knife (98) | Knife lifted in the high column | 1/17 |
| Knocked knife (11% of v3) | Knife moved > 2 cm after release | 3/9 placements |
| Order mix | Knife set down on the fork's side | 5/50 |

T1 − T2 (v3 with and without the 40 teleop episodes) is the only test of the teleop data. With 40 of 361 episodes it will be small. A null result there would not mean teleop is useless.

## Limitations

- Counts come from object positions and the gripper command. "Miss" means a close after which neither utensil rises 3 cm within 2.5 s, so a deliberate close for another purpose would count too.
- The 19 Dec deliveries (re-grasp #7, collectors 05/06) are not in these numbers.
- Episode counts measure presence, not weight. 40 teleop episodes are 11% of episodes but a smaller share of frames, because teleop episodes are shorter.

## Reproduce

```bash
O=pai26NTUteam1
uv run python scripts/team/data_coverage.py --out results/evaluation/data_coverage_round1_20261218 \
  --dataset v2_baseline=$O/cutlery_baseline_train_v2@dd9894794ee991da07b33cc9d3772563d466d18d \
  --dataset knife_placed=$O/cutlery_knife_placed_20261218@1180d414df904f627c9dcf8a310d771b5d9e4111 \
  --dataset knife_xedge_p1=$O/cutlery_knife_xedge_20261218_p1@f9d748ffef36612c7bf29b0601e5a08d0c7077bb \
  --dataset knife_xedge_p2=$O/cutlery_knife_xedge_20261218_p2@8880f7db9c250498efa8bacbe22288ea92a07451 \
  --dataset fork_first=$O/cutlery_sequence_variation_20261218@c551177d3d0af1f6d45500e10e66ee4f90dbeda1 \
  --dataset carry_height=$O/cutlery_trajectory_variation_20261218@73aa219eace51af4b71447674d88b8f226453bbd \
  --dataset teleop01=$O/cutlery_teleop_collector01_20261216@b717d61200e2ff22d44c98e82f9bfb3d7fc158ab \
  --dataset teleop02=$O/cutlery_teleop_collector02_20261218@f3a4f04740e85e16653dd8786a903b21f24aba52 \
  --dataset teleop03=$O/cutlery_teleop_collector03_20261218@271025d90983beabcb39c6ddec8fd9ba028fb8dd \
  --dataset teleop04=$O/cutlery_teleop_collector04_20261217@0462ce85a79d4306a7a2c75d4866b47273d42d69 \
  --exclude teleop01=0,3,4,5,6,8,11,12,13,16 --exclude carry_height=18,47 --exclude knife_xedge_p2=18
```

`capability_counts.json` holds the numbers behind the figure (v2 vs all sources above).
