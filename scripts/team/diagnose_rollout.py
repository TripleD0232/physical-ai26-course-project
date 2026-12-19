"""scripts/rollout.py, unchanged, plus a per-episode diagnostics file that says where a failed episode stopped.

    python scripts/team/diagnose_rollout.py <the exact scripts/rollout.py arguments>
    python scripts/team/evaluate.py <config> --diagnose      # same, through the evaluation manifest

rollout.py runs as is (same policy, same steps, same official outputs/rollout/<timestamp>.jsonl). This wrapper only
reads simulator state after each env.step and writes outputs/rollout/<timestamp>.diag.jsonl, one record per counted
episode, keyed by the same global episode index:

- per object (fork, knife): closest gripper-TCP distance (ee_frame end_effector: panda_hand + 10.34 cm), highest lift above its start height, first step it moved,
  its last position before the episode ended (relative to the plate) and whether that was inside its target square;
- the gripper TCP path every PATH_EVERY steps (0.5 s), relative to the plate, and the arm joints at start and end;
- the front camera's first and last frame of every episode, ``<timestamp>_frames/ep<NNN>_{start,end}.png``;
- per object, when it was first set down inside its target square (below LIFT_M above its start height, gripper
  commanded open) and how far it moved in the plane after that (``moved_after_placed_m``, the rollout counterpart of QA's
  ``flagged_moved_after_placed``, e.g. the knife levered up by the fork lift);
- gripper: closes commanded by the policy, misses (a close after which neither utensil is lifted within MISS_S) and
  whether a miss was followed by a lift (a re-grasp), as in scripts/team/data_coverage.py for the training data;
- the plate's drift, the end step, and a ``stage`` per object:
  ``not_reached`` (TCP never within REACH_M and the object never moved MOVE_M), ``reached`` (never lifted LIFT_M), ``lifted`` (ended outside its target),
  ``placed`` (ended inside it), ``off_table`` (ended below the table top).

One inference setting rollout.py has no flag for: ``--temporal_ensemble_coeff=<c>`` (ACT only) is taken off the
argument list before rollout.py parses it, and the loaded ACT policy is switched to LeRobot's temporal ensembling
(a new chunk every step, overlapping chunks averaged with weights exp(-c * i), oldest first; 0.01 in the ACT paper).
Without the flag nothing changes.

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
PATH_EVERY = 30  # steps between TCP path samples (0.5 s at 60 Hz)
TABLE_TOP_Z = 0.70  # table top is ~0.71 m (eval file); below this the object fell off
MISS_S = 2.5  # a gripper close with no utensil lifted within this many seconds is a miss


class Tracker:
    """Per-env state of the current round, updated after every env.step."""

    def __init__(self, env):
        self.env = env
        term = env.cfg.terminations.success.params
        self.side, self.half = float(term["side_offset"]), float(term["half_size"])
        self.hand = 0 if "ee_frame" in env.scene.keys() else None  # target frame 0 is end_effector (the TCP)
        self.episode_start = 0
        self.frame_dir: Path | None = None

    def _state(self):
        """Positions and joints of every env as numpy arrays: one device-to-host copy per step."""
        import torch

        s = self.env.scene
        parts = [s[name].data.root_pos_w for name in (*OBJECTS, "plate")]
        if self.hand is not None:
            parts.append(s["ee_frame"].data.target_pos_w[:, self.hand])
        joints = s["robot"].data.joint_pos
        flat = torch.cat([*parts, joints], dim=1).detach().cpu().numpy()
        st = {name: flat[:, 3 * k:3 * k + 3] for k, name in enumerate((*OBJECTS, "plate"))}
        st["hand"] = flat[:, 9:12] if self.hand is not None else None
        st["joints"] = flat[:, -joints.shape[1]:]
        return st

    @staticmethod
    def _front(obs):
        img = (obs or {}).get("policy", {}).get("front") if isinstance(obs, dict) else None
        return None if img is None else img.clone()

    def start(self, episode_start: int, obs=None):
        import numpy as np

        self.episode_start = episode_start
        self.start_img = self._front(obs)
        self.last_img = self.start_img
        self.end_img = [None] * self.env.num_envs
        n = self.env.num_envs
        self.start_state = self._state()
        self.last = self.start_state
        self.steps = 0
        self.ended = [None] * n
        self.min_hand = {o: np.full(n, np.inf) for o in OBJECTS}
        self.max_lift = {o: np.zeros(n) for o in OBJECTS}
        self.first_move = {o: [None] * n for o in OBJECTS}
        self.placed_at = {o: [None] * n for o in OBJECTS}
        self.rest_xy = {o: np.full((n, 2), np.nan) for o in OBJECTS}
        self.after_placed = {o: np.zeros(n) for o in OBJECTS}
        self.path = [[] for _ in range(n)]
        self.closed_hist: list = []  # per step: gripper commanded closed, per env
        self.lifted_hist: list = []  # per step: either utensil above LIFT_M, per env

    def after_step(self, terminated, truncated, obs=None, actions=None):
        import numpy as np

        now = self._state()
        self.steps += 1
        term = terminated.detach().cpu().numpy()
        done = term | truncated.detach().cpu().numpy()
        live = np.array([e is None and not d for e, d in zip(self.ended, done)])
        closed = None if actions is None else (actions[:, -1] < 0).detach().cpu().numpy()
        any_lift = np.zeros(len(live), dtype=bool)
        for o in OBJECTS:
            if now["hand"] is not None:
                d = np.linalg.norm(now["hand"] - now[o], axis=1)
                self.min_hand[o] = np.where(live, np.minimum(self.min_hand[o], d), self.min_hand[o])
            lift = now[o][:, 2] - self.start_state[o][:, 2]
            self.max_lift[o] = np.where(live, np.maximum(self.max_lift[o], lift), self.max_lift[o])
            moved = np.linalg.norm(now[o][:, :2] - self.start_state[o][:, :2], axis=1) > MOVE_M
            for e in np.flatnonzero(live & moved):
                if self.first_move[o][e] is None:
                    self.first_move[o][e] = self.steps
            off = now[o][:, :2] - now["plate"][:, :2] - np.array([self.side if o == "knife" else -self.side, 0.0])
            any_lift |= lift > LIFT_M
            resting = (np.abs(off) <= self.half).all(axis=1) & (lift < LIFT_M)
            if closed is not None:
                resting &= ~closed  # still held is not set down
            for e in np.flatnonzero(live & resting & np.isnan(self.rest_xy[o][:, 0])):
                self.placed_at[o][e] = self.steps
                self.rest_xy[o][e] = now[o][e, :2]
            d = np.linalg.norm(now[o][:, :2] - self.rest_xy[o], axis=1)
            upd = live & ~np.isnan(d)
            self.after_placed[o][upd] = np.maximum(self.after_placed[o][upd], d[upd])
        self.closed_hist.append(np.zeros(len(live), dtype=bool) if closed is None else closed)
        self.lifted_hist.append(any_lift)
        if now["hand"] is not None and self.steps % PATH_EVERY == 0:
            rel = (now["hand"] - now["plate"]).round(3).tolist()
            for e in np.flatnonzero(live):
                self.path[e].append(rel[e])
        for e in np.flatnonzero(done):
            if self.ended[e] is None:
                self.ended[e] = (self.steps, {k: (None if v is None else v[e].tolist()) for k, v in self.last.items()},
                                 bool(term[e]))
                self.end_img[e] = None if self.last_img is None else self.last_img[e].clone()
        self.last = now
        self.last_img = self._front(obs)

    def record(self, slot: int) -> dict:
        if self.ended[slot] is None:  # still running when the round stopped (aborted)
            self.ended[slot] = (self.steps, {k: (None if v is None else v[slot].tolist()) for k, v in self.last.items()},
                                False)
        step, last, terminated = self.ended[slot]
        self._save_frames(slot)
        plate, start_plate = last["plate"], self.start_state["plate"][slot].tolist()
        out = {"end_step": step, "end_s": round(step * self.env.step_dt, 2), "terminated": terminated,
               "plate_drift_m": round(_dist2(plate, start_plate), 4), "objects": {},
               "tcp_path_rel_plate": self.path[slot],
               "joints_start": [round(v, 3) for v in self.start_state["joints"][slot].tolist()],
               "joints_end": [round(v, 3) for v in last["joints"]], "gripper": self._gripper(slot, step)}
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
                "start_rel_plate": [round(a - b, 4) for a, b in zip(self.start_state[o][slot].tolist(), start_plate)],
                "stage": stage, "in_target": inside, "target_offset_m": [round(v, 4) for v in off],
                "min_hand_dist_m": None if self.hand is None else round(min_hand, 4), "max_lift_m": round(lift, 4),
                "first_move_s": None if self.first_move[o][slot] is None
                else round(self.first_move[o][slot] * self.env.step_dt, 2),
                "moved_m": round(_dist2(p, self.start_state[o][slot].tolist()), 4),
                "placed_s": None if self.placed_at[o][slot] is None
                else round(self.placed_at[o][slot] * self.env.step_dt, 2),
                "moved_after_placed_m": None if self.placed_at[o][slot] is None
                else round(float(self.after_placed[o][slot]), 4),
            }
        return out


    def _gripper(self, slot: int, step: int) -> dict:
        import numpy as np

        if not self.closed_hist:
            return {"closes": 0, "misses": 0, "regrasp": False}
        closed = np.array([c[slot] for c in self.closed_hist[:step]], dtype=bool)
        lifted = np.array([v[slot] for v in self.lifted_hist[:step]], dtype=bool)
        closes = ([0] if closed[:1].any() else []) + [int(i) + 1 for i in np.flatnonzero(~closed[:-1] & closed[1:])]
        w = int(round(MISS_S / self.env.step_dt))
        misses = [c for c in closes if not lifted[c:c + w].any()]
        return {"closes": len(closes), "misses": len(misses),
                "regrasp": any(lifted[m + w:].any() for m in misses)}

    def _save_frames(self, slot: int) -> None:
        if self.frame_dir is None:
            return
        try:
            import numpy as np
            from PIL import Image

            end = self.end_img[slot] if self.end_img[slot] is not None else (
                None if self.last_img is None else self.last_img[slot])
            for tag, img in (("start", None if self.start_img is None else self.start_img[slot]), ("end", end)):
                if img is None:
                    continue
                a = img.detach().float().cpu().numpy()
                a = (a * 255.0 if a.max() <= 1.0 else a).clip(0, 255).astype(np.uint8)
                Image.fromarray(a[..., :3]).save(self.frame_dir / f"ep{self.episode_start + slot:03d}_{tag}.png")
        except Exception as exc:  # frames are a convenience; never stop the rollout for them
            print(f"[diagnose] frame not saved: {exc}", flush=True)


def _dist2(a, b) -> float:
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5


TE_FLAG = "--temporal_ensemble_coeff="


def pop_temporal_ensemble_coeff(argv: list[str]) -> float | None:
    """Remove ``--temporal_ensemble_coeff=<c>`` from argv (rollout.py would reject it) and return c."""
    found = [a for a in argv if a.startswith(TE_FLAG)]
    if not found:
        return None
    if len(found) > 1:
        raise SystemExit(f"{TE_FLAG[:-1]} given more than once")
    argv.remove(found[0])
    coeff = float(found[0][len(TE_FLAG):])
    if not coeff >= 0:
        raise SystemExit(f"{TE_FLAG[:-1]} must be >= 0, got {coeff}")
    return coeff


def enable_temporal_ensembling(policy, coeff: float) -> None:
    """Switch a loaded LeRobot ACT policy to temporal ensembling, as if its config had set the coefficient."""
    from lerobot.policies.act.modeling_act import ACTTemporalEnsembler

    cfg = policy.config
    if getattr(cfg, "type", None) != "act":
        raise SystemExit(f"{TE_FLAG[:-1]} is for ACT only, the checkpoint is {getattr(cfg, 'type', None)!r}")
    cfg.temporal_ensemble_coeff = coeff
    cfg.n_action_steps = 1  # what LeRobot's ACTConfig requires with ensembling
    policy.temporal_ensembler = ACTTemporalEnsembler(coeff, cfg.chunk_size)
    policy.reset()
    print(f"[diagnose] ACT temporal ensembling on: coeff {coeff}, chunk {cfg.chunk_size}, one action per query",
          flush=True)


def main() -> None:
    sys.argv[0] = str(ROLLOUT)
    te_coeff = pop_temporal_ensemble_coeff(sys.argv)
    spec = importlib.util.spec_from_file_location("rollout", ROLLOUT)
    rollout = importlib.util.module_from_spec(spec)
    sys.modules["rollout"] = rollout
    spec.loader.exec_module(rollout)  # parses the arguments and starts Isaac Sim, as rollout.py does

    if te_coeff is not None:
        if rollout.args_cli.policy_action_horizon not in (None, 1):
            raise SystemExit(f"{TE_FLAG[:-1]} needs --policy_action_horizon unset or 1")
        sync_init = rollout.LeRobotSyncPolicy.__init__

        def init_with_ensembling(self, *a, **kw):
            sync_init(self, *a, **kw)
            enable_temporal_ensembling(self.policy, te_coeff)

        rollout.LeRobotSyncPolicy.__init__ = init_with_ensembling

    box: dict = {}
    reset_round, open_log = rollout.reset_rollout_round, rollout.open_rollout_log

    def reset_rollout_round(env, episode_start):
        out = reset_round(env, episode_start)
        if "tracker" not in box:
            box["tracker"] = Tracker(env)
            step = env.step

            def tracked_step(actions):
                result = step(actions)
                try:
                    box["tracker"].after_step(result[2], result[3], result[0], actions)
                except Exception as exc:  # diagnostics must never change the official rollout
                    if not box.get("warned"):
                        print(f"[diagnose] tracking failed, diagnostics incomplete: {exc!r}", flush=True)
                        box["warned"] = True
                return result

            env.step = tracked_step
        box["tracker"].start(episode_start, out[0] if isinstance(out, tuple) else None)
        return out

    def open_rollout_log(env_cfg, task_id, env):
        writer = open_log(env_cfg, task_id, env)
        path = writer.path.with_suffix(".diag.jsonl")
        box["tracker"].frame_dir = writer.path.parent / f"{writer.path.stem}_frames"
        box["tracker"].frame_dir.mkdir(exist_ok=True)
        diag = path.open("w")
        diag.write(json.dumps({"type": "header", "rollout_log": writer.path.name, "reach_m": REACH_M, "lift_m": LIFT_M,
                               "move_m": MOVE_M, "table_top_z": TABLE_TOP_Z, "hand_point": "tcp", "miss_s": MISS_S,
                               "side_offset_m": box["tracker"].side, "half_size_m": box["tracker"].half}) + "\n")
        print(f"[diagnose] per-episode diagnostics: {path}", flush=True)
        write_episode, flush, close = writer.write_episode, writer.flush, writer.close

        def write(episode, status, factors, instruction=None):
            write_episode(episode, status, factors, instruction)
            t = box["tracker"]
            try:
                rec = t.record(episode - t.episode_start)
            except Exception as exc:  # noqa: BLE001 - keep the official log going
                rec = {"error": repr(exc)}
            diag.write(json.dumps({"type": "episode", "episode": episode, "status": status, **rec}) + "\n")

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
