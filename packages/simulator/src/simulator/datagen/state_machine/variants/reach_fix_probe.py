"""Reach-fix trial (data, development only): the phase probe with one change, a lift that pulls back.

Never registered and never counted. On the evaluation starts the original lifts a far knife (y > ~3.16) straight
up to 0.2 m, which puts the gripper at the Franka's reach limit; the arm then cannot follow the move to the
plate, sinks and drops the knife. Here the lift target is also pulled toward the robot, to y <= ``PULL_Y_MAX``,
so the transport starts from a less stretched arm. Everything else, including the record of every phase end,
is the phase probe's.
"""

from __future__ import annotations

from simulator.datagen.state_machine.variants.phase_probe import PhaseProbeStateMachine

PULL_Y_MAX = 3.06  # env-frame y the lift target is pulled back to (robot base at y 2.4)


class ReachFixProbeStateMachine(PhaseProbeStateMachine):
    POLICY_NAME = "dev_reach_fix_probe"

    def _phase_lift(self, obj_pos_w, num_envs, device):
        target, gripper = super()._phase_lift(obj_pos_w, num_envs, device)
        env = self._probe_env
        limit = env.scene.env_origins[:, 1] + PULL_Y_MAX
        target[:, 1] = target[:, 1].minimum(limit)
        return target, gripper
