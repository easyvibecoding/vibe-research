"""Regression for the diagonal trace and the exact small-state search."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

from vibe.paging_review import odometer, timestamp_misses


ROOT = Path(__file__).resolve().parents[1]
SLUG = "fifo-lru-gap-diagonal"
RESULT = ROOT / "research" / SLUG / "evidence/result.json"


class DiagonalGap(unittest.TestCase):
    def cli(self, *args, code=0):
        res = subprocess.run([sys.executable, "-B", "research.py", "--lang", "en", *args],
                             cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=15)
        self.assertEqual(res.returncode, code, res.stdout + res.stderr)
        return res

    def test_bound_and_witnesses_against_timestamp_simulator(self):
        raw = json.loads(RESULT.read_text())
        self.assertEqual([row["capacity"] for row in raw["exact_search"]], list(range(2, 7)))
        for row in raw["exact_search"]:
            k = row["capacity"]
            self.assertEqual(row["first_length"], 2 * k + 3)
            self.assertEqual([depth["length"] for depth in row["depths"]], list(range(2 * k + 4)))
            self.assertTrue(all(depth["max_gap"] < k for depth in row["depths"][:-1]))
            self.assertEqual(row["depths"][-1]["max_gap"], k)
            if k in (2, 3):
                # Exhaust words independently, without using the resident-state quotient.
                for depth in row["depths"]:
                    best = -depth["length"]
                    for word in odometer(depth["length"]):
                        fifo, lru = timestamp_misses(word, k)
                        best = max(best, lru - fifo)
                    self.assertEqual(depth["max_gap"], best)
        self.assertEqual([row["capacity"] for row in raw["witnesses"]], list(range(2, 21)))
        for row in raw["witnesses"]:
            k = row["capacity"]
            self.assertEqual(len(row["trace"]), row["length"])
            self.assertEqual((row["length"], row["fifo"], row["lru"]), (2 * k + 3, k + 2, 2 * k + 2))
            self.assertEqual(timestamp_misses(row["trace"], k), (row["fifo"], row["lru"]))

    @unittest.skipUnless(os.name == "posix", "explicit trusted-host replay is currently POSIX only")
    def test_cli_replay_keeps_the_existing_review_boundary(self):
        check = json.loads(self.cli("check", SLUG, "--json").stdout)
        self.assertEqual(check["claims"], 2)
        plan = json.loads(self.cli("replay", SLUG, "--json").stdout)
        self.assertEqual(plan["status"], "plan-only")
        for opts in (("--safe",), ("--run-reviewed", plan["review_sha256"])):
            self.assertIn("Trusted program replay requires", self.cli("replay", SLUG, *opts, code=1).stderr)
        result = json.loads(self.cli("replay", SLUG, "--trusted-host", "--run-reviewed",
                                     plan["review_sha256"], "--json").stdout)
        self.assertEqual(result["stdout_sha256"], hashlib.sha256(RESULT.read_bytes()).hexdigest())
        self.assertIn("no verification.json", self.cli("gate", SLUG + ":C002", code=1).stdout)


if __name__ == "__main__":
    unittest.main()
