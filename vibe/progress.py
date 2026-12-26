"""One passive restart point for a deterministic experiment. Never executes work."""

import fcntl
import json
import math
import os
import tempfile
import time
from pathlib import Path

from research import bytes_at, folder, nonblank, require, sha, unique_object

from .registry import canonical


class Progress:
    """One local writer per run. State must suffice to start at the next whole unit."""

    def __init__(self, path, *, inputs, unit, total, timeout_s=None):
        self.started = time.monotonic()
        self.path = Path(path)
        nonblank(unit, "unit")
        require(isinstance(inputs, dict) and inputs, "supply input, code and settings fingerprints")
        require(type(total) is int and total > 0, "positive unit count required")
        require(
            timeout_s is None
            or (type(timeout_s) in (int, float) and math.isfinite(timeout_s) and timeout_s > 0),
            "invalid timeout",
        )
        self.timeout_s = timeout_s
        self.binding = {"inputs_sha256": sha(canonical(inputs)), "unit": unit, "total": total}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        folder(self.path.parent)
        self.done, self.state, self.previous = self._read()

    def _read(self):
        if not self.path.exists() and not self.path.is_symlink():
            return 0, None, None
        raw = bytes_at(self.path.parent, self.path.name, 1024 * 1024)
        row = json.loads(raw, object_pairs_hook=unique_object)
        require(isinstance(row, dict) and row.get("binding") == self.binding, "checkpoint inputs changed")
        digest = row.pop("sha256", None)
        require(sha(canonical(row)) == digest, "damaged checkpoint")
        done = row.get("completed")
        require(type(done) is int and 0 <= done <= self.binding["total"], "bad progress")
        return done, row["state"], digest

    def status(self):
        elapsed = time.monotonic() - self.started
        return {
            **self.binding,
            "completed": self.done,
            "elapsed_s": round(elapsed, 3),
            "timeout_s": self.timeout_s,
            "remaining_s": None if self.timeout_s is None else round(max(0, self.timeout_s - elapsed), 3),
            "result": "unknown",
        }

    def save(self, completed, state, *, exit_code=None):
        require(
            type(completed) is int and self.done <= completed <= self.binding["total"], "invalid progress"
        )
        require(exit_code is None or type(exit_code) is int, "invalid exit code")
        lock = self.path.with_name(self.path.name + ".lock")
        require(not lock.is_symlink(), "invalid checkpoint lock")
        with lock.open("a") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            require(self._read()[2] == self.previous, "checkpoint advanced elsewhere")
            row = {
                "binding": self.binding,
                "completed": completed,
                "state": state,
                "exit_code": exit_code,
                "elapsed_s": self.status()["elapsed_s"],
                "timeout_s": self.timeout_s,
                "result": "unknown",
            }
            digest = sha(canonical(row))
            payload = canonical({**row, "sha256": digest}) + b"\n"
            require(len(payload) <= 1024 * 1024, "store large outputs separately by hash")
            with tempfile.TemporaryDirectory(dir=self.path.parent) as tmp:
                target = Path(tmp) / "next"
                with target.open("wb") as output:
                    output.write(payload)
                    output.flush()
                    os.fsync(output.fileno())
                os.replace(target, self.path)
            self.done, self.state, self.previous = completed, state, digest
