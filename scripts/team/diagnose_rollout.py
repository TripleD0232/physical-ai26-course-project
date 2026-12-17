"""scripts/rollout.py, unchanged, plus a per-episode diagnostics file that says where a failed episode stopped.

    python scripts/team/diagnose_rollout.py <the exact scripts/rollout.py arguments>
    python scripts/team/evaluate.py <config> --diagnose      # same, through the evaluation manifest

rollout.py runs as is (same policy, same steps, same official outputs/rollout/<timestamp>.jsonl). This wrapper only
reads simulator state after each env.step and writes outputs/rollout/<timestamp>.diag.jsonl, one record per counted
episode, keyed by the same global episode index:

- per object (fork, knife): closest gripper-TCP distance (ee_frame end_effector: panda_hand + 10.34 cm), highest lift above its start height, first step it moved,
  its last position before the episode ended (relative to the plate) and whether that was inside its target square;
- the plate's drift, the end step, and a ``stage`` per object:
  ``not_reached`` (TCP never within REACH_M and the object never moved MOVE_M), ``reached`` (never lifted LIFT_M), ``lifted`` (ended outside its target),
  ``placed`` (ended inside it), ``off_table`` (ended below the table top).

IsaacLab resets an env inside the step that ends it, so the "last position" is the one after the previous step
(1/60 s earlier). The success square comes from eval/cutlery_arrangement_eval.py's success term.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROLLOUT = ROOT / "scripts" / "rollout.py"
OBJECTS = ("fork", "knife")
REACH_M = 0.05  # gripper TCP within 5 cm of the object origin
LIFT_M = 0.03  # object raised 3 cm above its start height
MOVE_M = 0.01  # object displaced 1 cm in the plane
TABLE_TOP_Z = 0.70  # table top is ~0.71 m (eval file); below this the object fell off


class Tracker:
    """Per-env state of the current round, updated after every env.step."""

    def __init__(self, env):
        self.env = env
        term = env.cfg.terminations.success.params
        self.side, self.half = float(term["side_offset"]), float(term["half_size"])
        self.hand = 0 if "ee_frame" in env.scene.keys() else None  # target frame 0 is end_effector (the TCP)
        self.episode_start = 0

    def _state(self):
        s = self.env.scene
        st = {name: s[name].data.root_pos_w.clone() for name in (*OBJECTS, "plate")}
        st["hand"] = None if self.hand is None else s["ee_frame"].data.target_pos_w[:, self.hand].clone()
        return st

    def start(self, episode_start: int):
        import torch

        self.episode_start = episode_start
        n = self.env.num_envs
        self.start_state = self._state()
        self.last = self.start_state
        self.steps = 0
        self.ended = [None] * n
        self.min_hand = {o: torch.full((n,), float("inf"), device=self.env.device) for o in OBJECTS}
        self.max_lift = {o: torch.zeros(n, device=self.env.device) for o in OBJECTS}
        self.first_move = {o: [None] * n for o in OBJECTS}

    def after_step(self, terminated, truncated):
        import torch

        now = self._state()
        self.steps += 1
        done = (terminated | truncated).tolist()
        live = torch.tensor([e is None and not d for e, d in zip(self.ended, done)], device=self.env.device)
        for o in OBJECTS:
            if now["hand"] is not None:
                d = torch.linalg.norm(now["hand"] - now[o], dim=1)
                self.min_hand[o] = torch.where(live, torch.minimum(self.min_hand[o], d), self.min_hand[o])
            lift = now[o][:, 2] - self.start_state[o][:, 2]
            self.max_lift[o] = torch.where(live, torch.maximum(self.max_lift[o], lift), self.max_lift[o])
            moved = torch.linalg.norm(now[o][:, :2] - self.start_state[o][:, :2], dim=1) > MOVE_M
            for e in range(self.env.num_envs):
                if bool(live[e]) and bool(moved[e]) and self.first_move[o][e] is None:
                    self.first_move[o][e] = self.steps
        for e, d in enumerate(done):
            if d and self.ended[e] is None:
                self.ended[e] = (self.steps, {k: (None if v is None else v[e].tolist()) for k, v in self.last.items()},
                                 bool(terminated[e]))
        self.last = now

    def record(self, slot: int) -> dict:
        if self.ended[slot] is None:  # still running when the round stopped (aborted)
            self.ended[slot] = (self.steps, {k: (None if v is None else v[slot].tolist()) for k, v in self.last.items()},
                                False)
        step, last, terminated = self.ended[slot]
        plate, start_plate = last["plate"], self.start_state["plate"][slot].tolist()
        out = {"end_step": step, "end_s": round(step * self.env.step_dt, 2), "terminated": terminated,
               "plate_drift_m": round(_dist2(plate, start_plate), 4), "objects": {}}
        for o, sign in (("fork", -1.0), ("knife", 1.0)):
            p = last[o]
            off = [p[0] - plate[0] - sign * self.side, p[1] - plate[1]]
            inside = abs(off[0]) <= self.half and abs(off[1]) <= self.half
            min_hand = float(self.min_hand[o][slot])
            lift = float(self.max_lift[o][slot])
            if p[2] < TABLE_TOP_Z:
                stage = "off_table"
            elif inside:
                stage = "placed"
            elif lift >= LIFT_M:
                stage = "lifted"
            elif min_hand <= REACH_M or _dist2(p, self.start_state[o][slot].tolist()) >= MOVE_M:
                stage = "reached"
            else:
                stage = "not_reached"
            out["objects"][o] = {
                "stage": stage, "in_target": inside, "target_offset_m": [round(v, 4) for v in off],
                "min_hand_dist_m": None if self.hand is None else round(min_hand, 4), "max_lift_m": round(lift, 4),
                "first_move_s": None if self.first_move[o][slot] is None
                else round(self.first_move[o][slot] * self.env.step_dt, 2),
                "moved_m": round(_dist2(p, self.start_state[o][slot].tolist()), 4),
            }
        return out


def _dist2(a, b) -> float:
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5


def main() -> None:
    sys.argv[0] = str(ROLLOUT)
    spec = importlib.util.spec_from_file_location("rollout", ROLLOUT)
    rollout = importlib.util.module_from_spec(spec)
    sys.modules["rollout"] = rollout
    spec.loader.exec_module(rollout)  # parses the arguments and starts Isaac Sim, as rollout.py does

    box: dict = {}
    reset_round, open_log = rollout.reset_rollout_round, rollout.open_rollout_log

    def reset_rollout_round(env, episode_start):
        out = reset_round(env, episode_start)
        if "tracker" not in box:
            box["tracker"] = Tracker(env)
            step = env.step

            def tracked_step(actions):
                result = step(actions)
                box["tracker"].after_step(result[2], result[3])
                return result

            env.step = tracked_step
        box["tracker"].start(episode_start)
        return out

    def open_rollout_log(env_cfg, task_id, env):
        writer = open_log(env_cfg, task_id, env)
        path = writer.path.with_suffix(".diag.jsonl")
        diag = path.open("w")
        diag.write(json.dumps({"type": "header", "rollout_log": writer.path.name, "reach_m": REACH_M, "lift_m": LIFT_M,
                               "move_m": MOVE_M, "table_top_z": TABLE_TOP_Z, "hand_point": "tcp",
                               "side_offset_m": box["tracker"].side, "half_size_m": box["tracker"].half}) + "\n")
        print(f"[diagnose] per-episode diagnostics: {path}", flush=True)
        write_episode, flush, close = writer.write_episode, writer.flush, writer.close

        def write(episode, status, factors, instruction=None):
            write_episode(episode, status, factors, instruction)
            t = box["tracker"]
            diag.write(json.dumps({"type": "episode", "episode": episode, "status": status,
                                   **t.record(episode - t.episode_start)}) + "\n")

        writer.write_episode = write
        writer.flush = lambda: (flush(), diag.flush())
        writer.close = lambda: (close(), diag.close())
        return writer

    rollout.reset_rollout_round = reset_rollout_round
    rollout.open_rollout_log = open_rollout_log
    rollout.__name__ = "__main__"
    try:
        rollout.main()
    except Exception:
        import os
        import traceback

        traceback.print_exc()
        os._exit(1)


if __name__ == "__main__":
    main()
