# Reach geometry

Two questions the stage table cannot answer:
- Knife: does the hand's closest approach track the knife's start position? Least-squares slope of hand x (y) on
  knife x (y) over all episodes: 1 = tracks it, 0 = goes to the same place every time.
- Fork, after the knife is set down: does the hand get over the fork (xy within XY_M) and how low does it go there?
  Grasp height is about 0.01 m in the TCP frame; a failure with the hand over the fork but z > HOVER_M is a missed
  descent, not a missed approach.

| checkpoint | episodes | knife_slope_x | knife_slope_y | knife_misses | knife_misses_hand_over_knife | knife_miss_median_dx | knife_placed | fork_fail_after_knife | fork_fail_over_fork | fork_fail_hovering | fork_success_min_z_median |
|---|---|---|---|---|---|---|---|---|---|---|---|
| r2_120k | 28 | 0.09 | 0.92 | 11 | 2 | -0.049 | 17 | 9 | 8 | 8 | 0.009 |
| r2_60k | 28 | -0.02 | 0.77 | 24 | 10 | -0.029 | 4 | 0 | 0 | 0 | 0.01 |
| v2_200k | 50 | -0.61 | 0.66 | 35 | 4 | -0.057 | 9 | 5 | 2 | 2 | 0.009 |
| pi05_p1 | 50 | 0.31 | 0.2 | 50 | 0 | 0.043 | 0 | 0 | 0 | 0 | None |
