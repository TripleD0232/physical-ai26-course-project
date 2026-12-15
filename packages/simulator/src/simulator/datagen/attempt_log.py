"""One JSON line per collection attempt, for QA and provenance (``generate.py --attempt_log``).

The course generator prints "success"/"fail" per attempt; this writes the same facts to a file together with
what the data review needs: which policy and parameters ran, the seed, the state machine's own success
check, the task's success term (the criterion the evaluation file uses), whether the attempt was saved and
the dataset's episode count afterwards. Standard library only.

Line types: one ``header``, one ``attempt`` per env per round, one ``summary`` at exit.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 1


def code_revision(repo_root: str | os.PathLike[str]) -> dict[str, Any]:
    """Git commit of the checkout and whether tracked files differ from it (``None`` when git is unavailable)."""

    def run(*args: str) -> str | None:
        try:
            out = subprocess.run(["git", "-C", str(repo_root), *args], capture_output=True, text=True, timeout=10)
        except (OSError, subprocess.SubprocessError):
            return None
        return out.stdout.strip() if out.returncode == 0 else None

    sha = run("rev-parse", "HEAD")
    status = run("status", "--porcelain", "--untracked-files=no")
    return {"commit": sha, "dirty": None if status is None else bool(status)}


class AttemptLog:
    """Append-only JSONL writer; every line is flushed so an interrupted run keeps what it wrote."""

    def __init__(self, path: str | os.PathLike[str], header: dict[str, Any]):
        self.path = Path(path)
        if self.path.exists():
            raise FileExistsError(f"attempt log {self.path} already exists; use a fresh name per batch")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._fh = self.path.open("w", encoding="utf-8")
        self._t0 = time.time()
        self.attempts = 0
        self.accepted = 0
        self._write(
            {
                "type": "header",
                "schema": SCHEMA_VERSION,
                "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "argv": sys.argv,
                **header,
            }
        )

    def _write(self, record: dict[str, Any]) -> None:
        self._fh.write(json.dumps(record, sort_keys=False, default=str) + "\n")
        self._fh.flush()

    def attempt(self, **fields: Any) -> None:
        self.attempts += 1
        if fields.get("accepted"):
            self.accepted += 1
        self._write({"type": "attempt", "t_s": round(time.time() - self._t0, 3), **fields})

    def close(self, **summary: Any) -> None:
        if self._fh.closed:
            return
        self._write(
            {
                "type": "summary",
                "attempts": self.attempts,
                "accepted": self.accepted,
                "elapsed_s": round(time.time() - self._t0, 3),
                **summary,
            }
        )
        self._fh.close()


def read_attempt_log(path: str | os.PathLike[str]) -> list[dict[str, Any]]:
    """All records of an attempt log, in order."""
    with Path(path).open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]
