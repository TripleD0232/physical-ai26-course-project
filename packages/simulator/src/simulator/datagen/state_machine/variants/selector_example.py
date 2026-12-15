"""Selector example: behaves exactly like the original cutlery state machine.

Registered as ``selector_example`` (never counted as a collection method). It exists to prove that
``generate.py --scripted_policy`` constructs and drives a non-default class, and to show variant owners
every hook the generator calls. Each override only delegates to the original, so with the same seed it
produces the same actions as ``original_scripted``.

Copy this file to start a variant: keep the hooks you do not change as plain delegation, change one thing,
and give the class a ``POLICY_NAME``. Accept your parameters as keyword arguments in ``__init__``.
"""

from __future__ import annotations

import torch

from simulator.datagen.state_machine.cutlery_arrangement import CutleryArrangementStateMachine


class SelectorExampleStateMachine(CutleryArrangementStateMachine):
    POLICY_NAME = "selector_example"

    def __init__(self) -> None:  # a variant takes its validated parameters here, e.g. lift_offset_m: float
        super().__init__()

    # Called once after the env exists (arm to rest pose, one physics step).
    def setup(self, env) -> None:
        super().setup(env)

    # Called after every env.reset(): clear per-episode state; draw this episode's own random choices here.
    def reset(self) -> None:
        super().reset()

    # Called before get_action on every step.
    def pre_step(self, env) -> None:
        super().pre_step(env)

    # (num_envs, 8) float: 7 absolute arm joint targets (rad), gripper +1 open / -1 close.
    def get_action(self, env) -> torch.Tensor:
        return super().get_action(env)

    # Called after env.step(); advances the phase clock and ends the episode after the last phase.
    def advance(self) -> None:
        super().advance()

    # (num_envs,) bool, read once when the episode is done; decides which envs are saved by default.
    def success_mask(self, env) -> torch.Tensor:
        return super().success_mask(env)

    # Extra per-attempt facts for the attempt log (e.g. a sampled offset). Must be JSON-serialisable.
    def episode_info(self) -> dict:
        return {"policy": self.POLICY_NAME}
