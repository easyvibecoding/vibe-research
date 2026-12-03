"""Defensive boundary tests; all executed programs are benign local fixtures."""

import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from vibe import paging, paging_review, runners


ROOT = Path(__file__).resolve().parents[1]
TOPIC = "fifo-lru-shortest"
REQUEST = b'{"schema_version":1,"max_capacity":3,"max_length":6}'


class RunnerTests(unittest.TestCase):
    def test_backend_unavailable_does_not_fall_back(self):
        with patch.dict(runners.SAFE_BACKENDS, {}, clear=True), patch.object(runners, "capture_host") as host:
            with self.assertRaisesRegex(ValueError, "unavailable.+fallback is disabled"):
                runners.run_safe(runners.PAGING, REQUEST)
            host.assert_not_called()

    def test_safe_computation_needs_no_files_subprocess_or_sockets(self):
        with patch("builtins.open", side_effect=AssertionError("unexpected file open")), \
                patch("pathlib.Path.open", side_effect=AssertionError("unexpected artifact open")), \
                patch("subprocess.Popen", side_effect=AssertionError("unexpected subprocess")), \
                patch("socket.socket", side_effect=AssertionError("unexpected socket")):
            stdout = runners.run_safe(runners.PAGING, REQUEST)
            summary = paging_review.check(REQUEST, stdout)
        self.assertEqual(summary["shortest"][-1], {"capacity": 3, "length": 6, "count": 2})

    def test_data_size_and_work_budgets_fail_closed(self):
        for request, reason in (
            (b" " * (paging.MAX_REQUEST_BYTES + 1), "byte limit"),
            (b'{"schema_version":1,"max_capacity":3,"max_length":100}', "max_length"),
            (b'{"schema_version":1,"max_capacity":true,"max_length":6}', "max_capacity"),
            (b'{"schema_version":1,"max_capacity":3,"max_length":6,"optional":"extra"}', "unexpected fields"),
            (b'{"schema_version":1,"max_capacity":2,"max_capacity":3,"max_length":6}', "duplicate"),
        ):
            with self.subTest(request=request[:85]), self.assertRaisesRegex(ValueError, reason):
                runners.run_safe(runners.PAGING, request)
        fake_clock = iter((0, paging.SECONDS + 1)).__next__
        with self.assertRaisesRegex(ValueError, "budget exhausted"):
            paging.enumerate_shortest(paging.read_request(REQUEST), clock=fake_clock)
        with patch.object(paging, "MAX_RESULT_BYTES", 12):
            with self.assertRaisesRegex(ValueError, "result exceeds"):
                runners.run_safe(runners.PAGING, REQUEST)

    @unittest.skipUnless(os.name == "posix", "trusted-host backend is POSIX only")
    def test_trusted_host_limits_benign_output_and_sleep(self):
        with self.assertRaisesRegex(ValueError, "output limit"):
            runners.capture_host([sys.executable, "-c", "print('x' * 8192)"], ROOT, {}, seconds=5, limit=128)
        with self.assertRaisesRegex(ValueError, "timed out"):
            runners.capture_host([sys.executable, "-c", "import time; time.sleep(3)"], ROOT, {}, seconds=.1)

    def test_safe_cli_plan_and_output_are_locale_stable(self):
        def cli(lang, *args):
            return subprocess.run([sys.executable, "-B", "research.py", "--lang", lang, "replay", TOPIC, *args, "--json"],
                                  cwd=ROOT, capture_output=True, timeout=10)

        plan = cli("en")
        self.assertEqual(plan.returncode, 0, plan.stderr)
        self.assertEqual(json.loads(plan.stdout)["runner"], runners.PAGING)
        es = cli("es", "--safe")
        zh = cli("zh-TW", "--safe")
        self.assertEqual(es.returncode, 0, es.stderr)
        self.assertEqual(zh.stdout, es.stdout)
        self.assertEqual(json.loads(zh.stdout)["status"], "pass")
        invalid = cli("en", "--trusted-host", "--run-reviewed", json.loads(plan.stdout)["review_sha256"])
        self.assertEqual(invalid.returncode, 1)
        self.assertIn(b"--safe", invalid.stderr)


if __name__ == "__main__":
    unittest.main()
