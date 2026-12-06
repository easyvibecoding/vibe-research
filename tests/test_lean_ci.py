"""Check the Lean schedule, one-off boundary, and archived report readback."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
TOPIC = "lean-add-zero"
CLAIM = f"{TOPIC}:C001"
PIN = "leanprover/lean4:v4.26.0"


class LeanCI(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="vibe-lean-ci-test-")
        self.addCleanup(directory.cleanup)
        self.repo = Path(directory.name)
        shutil.copytree(ROOT / "vibe", self.repo / "vibe", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copyfile(ROOT / "research.py", self.repo / "research.py")
        self.topic = self.repo / "research" / TOPIC
        shutil.copytree(ROOT / "research" / TOPIC, self.topic)
        self.configure([f"{TOPIC}:C002", CLAIM], {})

    def configure(self, active, archived):
        (self.repo / "lean-ci.json").write_text(
            json.dumps({"schema_version": 1, "active": active, "archived": archived}), encoding="utf-8")

    def cli(self, *args, code=0):
        result = subprocess.run([sys.executable, "-B", "research.py", "--lang", "en", "lean-ci", *map(str, args)],
                                cwd=self.repo, text=True, encoding="utf-8", capture_output=True, timeout=10)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result

    def test_plan_groups_claims_without_invoking_lean(self):
        plan = json.loads(self.cli("plan").stdout)
        self.assertEqual(plan["toolchains"], [PIN])
        self.assertEqual([item["claim"] for item in plan["jobs"][PIN]], [CLAIM, f"{TOPIC}:C002"])

    def test_build_requires_trust_and_one_off_review(self):
        missing = self.repo / "missing-lean"
        compiled = self.cli("run", "--toolchain", PIN, "--lean-bin", missing, code=1)
        self.assertIn("explicit --trusted-host", compiled.stderr)
        one_off = self.cli("run", "--claim", CLAIM, "--lean-bin", missing, "--trusted-host", code=1)
        self.assertIn("needs the reviewed plan digest", one_off.stderr)
        output = self.repo / "build.json"
        run = self.cli("run", "--toolchain", PIN, "--lean-bin", missing, "--trusted-host", "--out", output, code=1)
        report = json.loads(run.stdout)
        self.assertEqual(report, json.loads(output.read_text(encoding="utf-8")))
        self.assertEqual(report["kind"], "lean-build")
        self.assertEqual([row["status"] for row in report["results"]], ["failed", "failed"])

    def test_archive_excludes_topic_and_checks_recorded_result(self):
        plan = json.loads(self.cli("plan", "--claim", CLAIM).stdout)
        spec = plan["plan"]["verifier_spec"]
        row = {"claim": CLAIM, "status": "passed", "plan": plan["plan"], "plan_sha256": plan["plan_sha256"],
               "result": {"toolchain": PIN, "coverage": spec["coverage"], "declaration": spec["declaration"],
                          "checked_type": spec["expected_type"], "axioms": []}}
        report = {"schema_version": 1, "kind": "lean-build", "mode": "one-off", "status": "passed",
                  "toolchain": PIN, "results": [row]}
        archive_path = self.topic / "evidence/archived-build.json"
        archive_path.parent.mkdir(exist_ok=True)
        archive_path.write_text(json.dumps(report), encoding="utf-8")
        archive = {TOPIC: "evidence/archived-build.json"}
        self.configure([CLAIM], archive)
        self.assertIn("archived topic cannot be active", self.cli("plan", code=1).stderr)
        self.configure([], archive)
        catalog = json.loads(self.cli("plan").stdout)
        self.assertEqual(catalog["jobs"], {})
        self.assertEqual(catalog["archived"][TOPIC]["claims"], [CLAIM])

        row["result"]["axioms"] = ["sorryAx"]
        archive_path.write_text(json.dumps(report), encoding="utf-8")
        self.assertIn("invalid archived axiom audit", self.cli("plan", code=1).stderr)


if __name__ == "__main__":
    unittest.main()
