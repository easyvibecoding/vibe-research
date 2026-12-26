import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from vibe.progress import Progress


class ProgressTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "run.json"
        self.args = {"inputs": {"seed": 23, "revision": "fixture-1"}, "unit": "batch", "total": 4}

    def test_timeout_resume_matches_uninterrupted(self):
        with patch("vibe.progress.time.monotonic", return_value=10) as clock:
            run = Progress(self.path, **self.args, timeout_s=5)
            run.save(1, [0])
            clock.return_value = 16
            self.assertEqual(run.status()["remaining_s"], 0)
            run.save(2, [0, 1], exit_code=124)
        row = json.loads(self.path.read_bytes())
        self.assertEqual((row["exit_code"], row["result"], row["completed"]), (124, "unknown", 2))
        restored = Progress(self.path, **self.args)
        self.assertIsNone(restored.status()["remaining_s"])
        for i in range(restored.done, 4):
            restored.save(i + 1, restored.state + [i * i])
        self.assertEqual(restored.state, [i * i for i in range(4)])
        self.assertEqual(restored.status()["result"], "unknown")

    def test_resume_refuses_stale_or_damaged_state(self):
        run = Progress(self.path, **self.args)
        other = Progress(self.path, **self.args)
        run.save(1, {"offset": 100})
        with self.assertRaises(ValueError):
            other.save(2, {})
        with self.assertRaises(ValueError):
            run.save(0, {})
        with self.assertRaises(ValueError):
            Progress(self.path, **{**self.args, "inputs": {"seed": 22}})
        with (
            patch("vibe.progress.os.replace", side_effect=OSError("interrupted")),
            self.assertRaises(OSError),
        ):
            run.save(2, {})
        self.assertEqual(Progress(self.path, **self.args).done, 1)
        self.path.write_bytes(self.path.read_bytes().replace(b'"offset":100', b'"offset":999'))
        with self.assertRaises(ValueError):
            Progress(self.path, **self.args)
