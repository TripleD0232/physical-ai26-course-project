"""Recording with LeRobot's asynchronous image writer: discarded frames never reach the next episode."""

from __future__ import annotations

import ast
import importlib.util
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "episode_buffers_async", ROOT / "packages/simulator/src/simulator/utils/episode_buffers.py")
eb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(eb)
lerobot_dataset = pytest.importorskip("lerobot.datasets.lerobot_dataset")

FEATURES = {
    "observation.state": {"dtype": "float32", "shape": (2,), "names": None},
    "observation.images.front": {"dtype": "video", "shape": (32, 32, 3), "names": ["height", "width", "channels"]},
}


def _frame(value: int) -> dict:
    return {"observation.state": np.array([value, 0], dtype=np.float32),
            "observation.images.front": np.full((32, 32, 3), value, dtype=np.uint8), "task": "t"}


def test_discard_then_reuse_with_background_writer(tmp_path):
    ds = lerobot_dataset.LeRobotDataset.create(repo_id="test/async", fps=10, features=FEATURES,
                                               root=tmp_path / "ds", use_videos=True)
    ds.start_image_writer(num_processes=0, num_threads=4)
    waits = []
    real_wait = ds._wait_image_writer
    ds._wait_image_writer = lambda: (waits.append(1), real_wait())[1]
    buffers = eb.EpisodeBuffers(ds)
    for i in range(40):  # a failed episode: many frames still queued when it is discarded
        buffers.add_frame(0, _frame(200))
    buffers.discard(0)
    assert waits, "discard must wait for queued frames before removing them"
    for i in range(5):  # the next episode reuses env 0's temporary directory
        buffers.add_frame(0, _frame(i * 10))
    assert buffers.save(0)
    ds.stop_image_writer()
    ds.finalize()
    loaded = lerobot_dataset.LeRobotDataset("test/async", root=tmp_path / "ds", video_backend="pyav")
    assert loaded.meta.total_episodes == 1 and loaded.meta.total_frames == 5
    first = loaded[0]["observation.images.front"]
    assert float(first.max()) < 100 / 255  # not a frame of the discarded episode (value 200)
    assert not list((tmp_path / "ds").rglob("*.png"))


def test_recorder_starts_the_writer_and_stops_it_at_finalize():
    src = (ROOT / "packages/simulator/src/simulator/utils/lerobot_recorder.py").read_text()
    consts = {n.targets[0].id: ast.literal_eval(n.value) for n in ast.parse(src).body
              if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and isinstance(n.value, ast.Constant)}
    assert consts["IMAGE_WRITER_THREADS"] == 8
    assert "dataset.start_image_writer(num_processes=0, num_threads=IMAGE_WRITER_THREADS)" in src
    fin = src[src.index("def finalize(self):"):]
    assert fin.index("discard_all()") < fin.index("stop_image_writer()") < fin.index("super().finalize()")
