"""data_coverage.episode_features on synthetic per-frame tracks (no Hub access)."""

import numpy as np

from scripts.team import data_coverage as dc


def _track(n, start, moves):
    """moves: [(from_frame, xyz)] applied from that frame on."""
    p = np.tile(np.array(start, dtype=float), (n, 1))
    for f, xyz in moves:
        p[f:] = xyz
    return p


def test_knife_then_fork_with_a_miss_and_a_knock():
    n, fps = 700, 60
    knife = _track(n, [6.95, 3.15, 0.71], [(200, [6.95, 3.15, 0.90]), (300, [7.12, 2.90, 0.73]),
                                           (420, [7.12, 2.95, 0.80]), (440, [7.12, 2.94, 0.73])])  # knocked 5 cm
    fork = _track(n, [7.05, 3.05, 0.71], [(400, [7.05, 3.05, 0.90]), (550, [6.88, 2.90, 0.72])])
    grip = np.ones(n)
    grip[20:40] = -1  # close on air (nothing lifted within 2.5 s: a miss), then re-open
    grip[195:300] = -1  # knife grasp ... release at 300
    grip[395:550] = -1  # fork grasp
    f = dc.episode_features({"fork": fork, "knife": knife}, grip, fps)
    assert f["order"] == "knife-fork" and f["second_subtask"] == "fork after knife"
    assert f["phase_s"] == round((400 - 300) / fps, 2)
    assert (f["closes"], f["misses"], f["regrasp"]) == (3, 1, True)
    assert f["knife_col"] == "mid" and f["starts_placed"] == []
    assert abs(f["moved_after_placed_m"]["knife"] - 0.05) < 1e-6
    assert f["moved_after_placed_m"]["fork"] == 0.0 or f["moved_after_placed_m"]["fork"] < 0.02


def test_knife_placed_start_and_held_is_not_placed():
    n = 300
    knife = _track(n, [7.12, 2.91, 0.71], [])
    fork = _track(n, [7.05, 3.05, 0.71], [(100, [7.05, 3.05, 0.90]), (200, [6.90, 2.90, 0.72])])
    grip = np.ones(n)
    grip[90:300] = -1  # never released the fork
    f = dc.episode_features({"fork": fork, "knife": knife}, grip, 60)
    assert f["starts_placed"] == ["knife"] and f["order"] == "fork"
    assert f["moved_after_placed_m"]["fork"] is None  # in its square but still held
    assert dc.column(6.95, *dc.KNIFE_X) == "mid" and dc.column(7.0, *dc.KNIFE_X) == "high"
