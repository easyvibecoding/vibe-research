"""Exercise recording a result and resuming from its checked local context."""

from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
TOPIC = "fifo-vs-lru"
CLAIM = f"{TOPIC}:C001"


class RoundsCLI(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="vibe-round-tests-")
        self.addCleanup(temporary.cleanup)
        scratch = Path(temporary.name)
        self.repo = scratch / "repo"
        shutil.copytree(ROOT / "vibe", self.repo / "vibe", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copyfile(ROOT / "research.py", self.repo / "research.py")
        shutil.copytree(ROOT / "research" / TOPIC, self.repo / "research" / TOPIC)
        self.log = self.repo / "research" / TOPIC / "rounds"
        self.source = scratch / "input.json"
        self.goal = {"question": "Does FIFO never win?", "scope": "Initially empty two-slot caches.",
                     "stop_condition": "Complete the chosen search or find a witness."}
        self.first = {"schema_version": 1, "id": f"{TOPIC}:R001", "previous": None, "goal": self.goal,
                      "attempts": [{"method": "enumeration", "scope": "lengths 0 to 4",
                                    "finding": "no witness in that range", "stop_reason": "budget exhausted"}],
                      "outcome": {"status": "unresolved", "summary": "No witness yet.", "claim": None},
                      "claims": [], "next": {**self.goal, "scope": "Length 5 and three page labels."}}

    def cli(self, *args, code=0, lang="en"):
        result = subprocess.run([sys.executable, "-B", "research.py", "--lang", lang, *map(str, args)],
                                cwd=self.repo, capture_output=True, text=True, encoding="utf-8", timeout=10)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stdout if code == 0 else result.stderr

    def record(self, value, *, code=0):
        self.source.write_text(json.dumps(value), encoding="utf-8")
        output = self.cli("round", "record", TOPIC, "--from", self.source, "--json", code=code)
        return json.loads(output) if code == 0 else output

    def context(self):
        return json.loads(self.cli("round", "context", TOPIC, "--json"))

    def test_existing_topic_context_is_read_only(self):
        report = self.context()
        self.assertEqual(report["rounds"], [])
        self.assertEqual(report["next"], [])
        self.assertEqual(report["claims"][CLAIM]["kind"], "counterexample")
        self.assertFalse(self.log.exists())

    def test_completed_followup_replaces_the_prior_suggestion(self):
        self.assertEqual(self.record(self.first)["status"], "recorded")
        before = self.context()
        self.assertEqual(before["rounds"], [self.first])
        self.assertEqual(before["next"][0]["scope"], "Length 5 and three page labels.")

        second = {**self.first, "id": f"{TOPIC}:R002", "previous": self.first["id"],
                  "goal": self.first["next"], "claims": [CLAIM], "next": None,
                  "attempts": [{"method": "simulation", "scope": "ABACB", "finding": "FIFO misses one fewer time",
                                "stop_reason": "witness found"}],
                  "outcome": {"status": "refuted", "summary": "ABACB refutes the assertion.", "claim": CLAIM}}
        self.record(second)
        after = self.context()
        self.assertEqual(after["rounds"], [self.first, second])
        self.assertEqual(after["next"], [])
        self.assertIn("ABACB", after["claims"][CLAIM]["statement"])
        self.assertEqual(self.cli("round", "context", TOPIC, "--json", lang="zh-TW"),
                         self.cli("round", "context", TOPIC, "--json", lang="es"))
        self.assertIn("證偽", self.cli("round", "context", TOPIC, lang="zh-TW"))

    def test_retry_preserves_existing_record(self):
        self.record(self.first)
        destination = self.log / "R001.json"
        original = destination.read_bytes()
        self.assertEqual(self.record(self.first)["status"], "already-recorded")
        changed = deepcopy(self.first)
        changed["outcome"]["summary"] = "Changed result."
        self.assertIn("already exists with different content", self.record(changed, code=1))
        self.assertEqual(destination.read_bytes(), original)
        self.assertEqual(list(self.log.iterdir()), [destination])

    def test_invalid_lineage_and_result_claim_are_rejected(self):
        dangling = {**self.first, "id": f"{TOPIC}:R002", "previous": self.first["id"]}
        self.assertIn("existing earlier round", self.record(dangling, code=1))
        wrong_kind = {**self.first, "claims": [CLAIM],
                      "outcome": {"status": "proved", "summary": "Unsupported success.", "claim": CLAIM}}
        self.assertIn("needs a cited result claim", self.record(wrong_kind, code=1))
        self.assertFalse(self.log.exists())


if __name__ == "__main__":
    unittest.main()
