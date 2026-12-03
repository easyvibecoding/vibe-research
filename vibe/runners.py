"""Replay seam: fixed data handlers or explicitly authorized trusted-host tools."""

from pathlib import Path
import os
import selectors
import signal
import subprocess
import sys
import tempfile
import time

from . import paging


PAGING = "paging-data-v1"
HOST = "trusted-host"
SAFE_BACKENDS = {PAGING: paging.run}
HOST_LOG_BYTES = 256 * 1024


def run_safe(name, request):
    handler = SAFE_BACKENDS.get(name)
    if handler is None:
        raise ValueError(f"safe backend unavailable: {name}; host fallback is disabled")
    if len(request) > paging.MAX_REQUEST_BYTES:
        raise ValueError("safe request exceeds the byte limit")
    result = handler(request)
    if len(result) > paging.MAX_RESULT_BYTES:
        raise ValueError("safe result exceeds the byte limit")
    return result


def capture_host(argv, cwd, env, *, seconds, limit=HOST_LOG_BYTES):
    """Bound trusted POSIX subprocess logs and wall time, without claiming sandboxing."""
    if os.name != "posix":
        raise ValueError("trusted-host runner unavailable on this platform")
    p = subprocess.Popen(argv, cwd=cwd, env=env, start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    deadline = time.monotonic() + seconds
    streams = {"stdout": bytearray(), "stderr": bytearray()}
    size = 0
    finished = False
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(p.stdout, selectors.EVENT_READ, "stdout")
            selector.register(p.stderr, selectors.EVENT_READ, "stderr")
            while selector.get_map():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise ValueError("trusted-host execution timed out")
                ready = selector.select(remaining)
                for event, _ in ready:
                    part = os.read(event.fd, 4096)
                    if not part:
                        selector.unregister(event.fileobj)
                        continue
                    size += len(part)
                    if size > limit:
                        raise ValueError("trusted-host output limit exceeded")
                    streams[event.data].extend(part)
        try:
            p.wait(timeout=max(0, deadline - time.monotonic()))
        except subprocess.TimeoutExpired as exc:
            raise ValueError("trusted-host execution timed out") from exc
        finished = True
        return subprocess.CompletedProcess(argv, p.returncode, bytes(streams["stdout"]), bytes(streams["stderr"]))
    finally:
        if not finished:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            p.wait(timeout=3)
        p.stdout.close()
        p.stderr.close()


def run_trusted_python(entry, inputs):
    with tempfile.TemporaryDirectory(prefix="vibe-replay-") as work:
        for item in (entry, *inputs):
            path = Path(work) / item.path
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(item.data)
        return capture_host([sys.executable, "-I", "-S", "-B", entry.path], work,
                            {"LANG": "C", "LC_ALL": "C", "TZ": "UTC"}, seconds=30)
