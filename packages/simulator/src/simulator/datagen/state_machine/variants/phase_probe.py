"""Phase probe (data, development only): the original cutlery state machine plus a record of every phase end.

Never registered and never counted. Run it in dev mode to see where the original policy goes wrong:

    PAI_ALLOW_DEV_POLICY=1 python scripts/datagen/generate.py --task HCIS-CutleryArrangement-SingleArm-v0 \\
        --scripted_policy dev:simulator.datagen.state_machine.variants.phase_probe:PhaseProbeStateMachine \\
        --attempt_log <new file> --num_demos 4 --seed <seed> --headless --enable_cameras [--record ...]

Behaviour is the original's: every hook delegates, and the probe only reads simulator state (no random draws).
At the end of each phase it stores, per env, the gripper (end-effector) position, the finger opening, and the
fork, knife and plate positions in the env frame. ``episode_info()`` returns them, so each attempt line of the
attempt log carries the whole sequence under ``policy_info.phases``.
"""

from __future__ import annotations

from simulator.datagen.state_machine.cutlery_arrangement import (
    _PHASES_PER_OBJECT,
    _PICK_ORDER,
    CutleryArrangementStateMachine,
)

PHASE_NAMES = ("move_above_object", "approach", "grasp", "lift", "move_above_place", "lower_to_release", "retreat")
_OBJECTS = ("fork", "knife", "plate")


def _r(values) -> list[float]:
    return [round(float(v), 4) for v in values]


class PhaseProbeStateMachine(CutleryArrangementStateMachine):
    POLICY_NAME = "dev_phase_probe"

    def __init__(self) -> None:
        super().__init__()
        self._probe_env = None
        self._phases: list[dict] = []

    def reset(self) -> None:
        super().reset()
        self._phases = []

    def get_action(self, env):
        self._probe_env = env
        return super().get_action(env)

    def advance(self) -> None:
        event_before = self._event
        done_before = self._episode_done
        super().advance()
        if self._probe_env is not None and not done_before and (self._event != event_before or self._episode_done):
            self._phases.append(self._snapshot(event_before))

    def _snapshot(self, event: int) -> dict:
        env = self._probe_env
        scene = env.scene
        origins = scene.env_origins
        robot = scene["robot"]
        ee = (self._ee_pos_w(robot) - origins).tolist()
        names = robot.data.joint_names
        fingers = [i for i, n in enumerate(names) if "finger" in n]
        opening = robot.data.joint_pos[:, fingers].sum(dim=1).tolist() if fingers else [None] * env.num_envs
        objects = {n: (scene[n].data.root_pos_w - origins).tolist() for n in _OBJECTS if n in scene.keys()}
        return {
            "object": _PICK_ORDER[event // _PHASES_PER_OBJECT],
            "phase": PHASE_NAMES[event % _PHASES_PER_OBJECT],
            "ee": [_r(v) for v in ee],
            "finger_opening_m": [None if v is None else round(float(v), 4) for v in opening],
            **{n: [_r(v) for v in vals] for n, vals in objects.items()},
        }

    def episode_info(self) -> dict:
        return {"policy": self.POLICY_NAME, "phases": list(self._phases)}
