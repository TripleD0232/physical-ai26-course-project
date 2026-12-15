"""Private, reproducible random stream for a variant's own choices.

During collection the object-position reset samples from torch's global generator (see
``reset_objects_apart`` in ``simulator/utils/domain_randomization.py``), and so does the original state
machine's grasp-yaw jitter. Any extra draw a variant makes from the global generator therefore shifts every
later start position. ``EpisodeRng`` draws from a separate ``torch.Generator`` seeded from
``(run seed, stream name, episode index)`` and never touches the global generator.

Usage inside a variant::

    def setup(self, env):
        super().setup(env)
        self._rng = EpisodeRng(env.cfg.seed, "trajectory_variation")

    def reset(self):
        super().reset()
        self._rng.next_episode()          # generate.py calls reset() before every episode

    def get_action(self, env):
        if self._offset is None:
            self._offset = self._rng.uniform(0.0, self._max_offset, (env.num_envs,), env.device)
"""

from __future__ import annotations

import hashlib


def episode_seed(base_seed: int | None, stream: str, episode: int) -> int:
    """63-bit seed for one episode of one named stream."""
    payload = f"{0 if base_seed is None else int(base_seed)}:{stream}:{int(episode)}".encode()
    return int.from_bytes(hashlib.blake2b(payload, digest_size=8).digest(), "little") & ((1 << 63) - 1)


class EpisodeRng:
    def __init__(self, base_seed: int | None, stream: str):
        if not stream:
            raise ValueError("EpisodeRng needs a stream name, e.g. the policy name")
        self.base_seed = base_seed
        self.stream = stream
        self.episode = -1  # becomes 0 at the first reset()
        self._generators: dict[str, object] = {}

    def next_episode(self) -> int:
        self.episode += 1
        self._generators.clear()
        return self.episode

    @property
    def seed(self) -> int:
        if self.episode < 0:
            raise RuntimeError("call next_episode() (from reset()) before drawing")
        return episode_seed(self.base_seed, self.stream, self.episode)

    def generator(self, device="cpu"):
        import torch

        key = str(device)
        gen = self._generators.get(key)
        if gen is None:
            gen = torch.Generator(device=device)
            gen.manual_seed(self.seed)
            self._generators[key] = gen
        return gen

    def uniform(self, low: float, high: float, size, device="cpu"):
        import torch

        if high < low:
            raise ValueError(f"uniform bounds reversed: {low} > {high}")
        gen = self.generator(device)
        return low + (high - low) * torch.rand(size, generator=gen, device=device)
