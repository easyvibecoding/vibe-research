"""Blind prompt and exact arithmetic controls for the optional exercise."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "examples/continuation/theta.py"


class Theta(unittest.TestCase):
    def test_matched_certificates(self):
        # Independent expected values. Reuse of the pairwise test alone fails.
        x, y, z = "527/625", "164833/390625", "-32125393/244140625"
        first = [[y, x], [z, x]]
        answer = {"A": dict(paths=first + [[z, y]], pairwise=True, feasible=False),
                  "B": dict(paths=first + [[x, "1"]], pairwise=True, feasible=True)}
        cli = [sys.executable, "-B", str(SCRIPT)]
        prompt = subprocess.check_output(cli + ["prompt"], text=True)
        self.assertNotIn(z, prompt)
        self.assertNotIn("isqrt", prompt)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "candidate.json"

            def check(code):
                path.write_text(json.dumps(answer), encoding="utf-8")
                result = subprocess.run(cli + ["grade", str(path)], capture_output=True)
                self.assertEqual(result.returncode, code, result.stderr)

            check(0)
            answer["A"]["feasible"] = True
            check(2)
            answer["A"]["feasible"] = False
            answer["B"]["paths"][2][0] = "0.8432"
            check(2)
