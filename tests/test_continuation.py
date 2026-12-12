"""Fresh processes share only local rounds, explicitly provided reviews and the lock."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from vibe.registry import digest


ROOT = Path(__file__).resolve().parents[1]
TOPIC = "median-of-medians"
TARGET = TOPIC + ":C001"
SIDE = "controlled-search:C001"
FIRST = TOPIC + ":R001"
SECOND = TOPIC + ":R002"


class ContinuationCLI(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.repo = Path(temporary.name)
        shutil.copyfile(ROOT / "research.py", self.repo / "research.py")
        shutil.copytree(ROOT / "vibe", self.repo / "vibe", ignore=shutil.ignore_patterns("__pycache__"))
        for slug in (TOPIC, "controlled-search"):
            shutil.copytree(ROOT / "research" / slug, self.repo / "research" / slug)
        self.topic = self.repo / "research" / TOPIC
        self.lock = self.repo / "lock.json"
        self.pin = self.cli("round", "context", TOPIC, "--pin", TARGET, "--budget-seconds", 60,
                            "--out", self.lock, "--json")
        self.goal = {"question": "Do the medians agree?", "scope": "Three distinct triples",
                     "stop_condition": "Check one exact witness"}
        self.row = {"schema_version": 1, "id": FIRST, "previous": None, "goal": self.goal,
                    "attempts": [{"method": "sorted blocks", "scope": "one sorted partition",
                                  "finding": "No difference here", "stop_reason": "interrupted"}],
                    "outcome": {"status": "unresolved", "summary": "Open", "claim": None},
                    "claims": [], "next": {**self.goal, "question": "Check an interleaving?"}}

    def cli(self, *args, error=None, expired=False):
        # Inject only the boundary instant for deterministic deadline tests.
        cmd = [sys.executable, "-B", "research.py"]
        if expired:
            deadline = self.pin["lock"]["deadline_ns"]
            cmd = [sys.executable, "-B", "-c",
                   f"import research,vibe.continuation as c; c.time_ns=lambda:{deadline}; "
                   "raise SystemExit(research.main())"]
        result = subprocess.run([*cmd, "--lang", "en", *map(str, args)], cwd=self.repo, timeout=12,
                                capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, int(error is not None), result.stdout + result.stderr)
        if error is not None:
            self.assertIn(error, result.stderr)
        else:
            return json.loads(result.stdout)

    def save(self, *args, **options):
        source = self.repo / "row.json"
        source.write_text(json.dumps(self.row), encoding="utf-8")
        return self.cli("round", "record", TOPIC, "--from", source, "--continuation", self.lock,
                        "--by", "agent-A", "--untouched", "general bounds", "--json", *args, **options)

    def load(self, *args, tip=FIRST, **options):
        return self.cli("round", "context", TOPIC, "--continuation", self.lock, "--after", tip,
                        "--receiver", "agent-B", "--json", *args, **options)

    def verify(self, cid):
        plan = self.cli("verify", cid)
        receipt = self.repo / (cid.split(":")[0] + ".json")
        token = self.cli("verify", cid, "--run-reviewed", plan["review_sha256"], "--by", "fixture-check",
                         "--provenance", "Offline CLI regression", "--out", receipt)["receipt_sha256"]
        return ["--receipt", receipt, "--accept-review", token]

    def test_interrupted_dispatch_and_idempotent_local_retry(self):
        operation = {"schema_version": 1, "receiver": "offline", "operation_id": "one",
                     "intent_sha256": digest({"task": "one"})}
        (self.repo / "intent.json").write_text(json.dumps(operation))
        args = ["--operation", "intent.json", "--stopped"]
        self.assertEqual(self.save(*args)["status"], "recorded")
        self.assertEqual(self.save(*args)["status"], "already-recorded")
        self.save(error="already exists")
        (self.repo / "row.json").unlink()
        data = self.load()
        self.assertEqual((data["sender"], data["receiver"]), ("agent-A", "agent-B"))
        self.assertEqual(data["next_check"], self.row["next"])
        self.assertEqual(data["reported_attempts"][0]["from_round"], FIRST)
        self.assertEqual(data["untouched"], ["general bounds"])
        self.assertFalse(data["original_accepted"])
        dispatch = data["dispatches"][0]
        self.assertTrue(dispatch["stopped"])
        self.assertEqual(dispatch["operation"], operation)
        self.assertFalse(dispatch["auto_retry"])
        self.assertEqual(dispatch["effect"]["state"], "unknown")

        self.row.update(id=SECOND, previous=FIRST)
        self.save()
        self.load(error="superseded")
        receipt = {"schema_version": 1, "operation": operation, "outcome": "applied", "receipt_id": "r1"}
        (self.repo / "original.json").write_text(json.dumps(receipt))
        args = ["--original-receipt", "original.json"]
        self.assertEqual(self.load(*args, tip=SECOND)["dispatches"][0]["effect"]["state"], "unknown")
        confirmed = self.load(*args, "--accept-review", digest(receipt), tip=SECOND)
        self.assertEqual(confirmed["dispatches"][0]["effect"]["state"], "confirmed")
        self.assertFalse(confirmed["original_accepted"])

    def test_side_receipt_does_not_accept_original_or_extend_budget(self):
        self.row.update(claims=[SIDE])
        self.save()
        side = self.verify(SIDE)
        target = self.verify(TARGET)
        report = self.load(*side, *target)
        self.assertEqual(list(report["verified"]), [SIDE])
        self.assertIn("raw", report["verified"][SIDE]["evidence"])
        self.assertFalse(report["original_accepted"])
        self.assertEqual(self.save(expired=True)["status"], "already-recorded")
        self.row.update(id=SECOND, previous=FIRST, claims=[TARGET])
        self.save(expired=True, error="budget exhausted")
        self.assertFalse((self.topic / "rounds/R002.json").exists())
        stopped = self.load(*side, *target, expired=True)
        self.assertEqual(stopped["budget"], "exhausted")
        self.assertIsNone(stopped["next_check"])
        self.assertFalse(stopped["original_accepted"])

    def test_verified_background_citation_is_not_an_answer(self):
        self.row.update(claims=[TARGET])
        self.save()
        report = self.load(*self.verify(TARGET))
        self.assertIn(TARGET, report["verified"])
        self.assertFalse(report["original_answered"])
        self.assertFalse(report["original_accepted"])
        self.assertEqual(report["next_check"], self.row["next"])

    def test_late_verification_only_of_on_time_snapshot(self):
        self.row.update(claims=[TARGET], outcome={"status": "refuted", "summary": "A witness", "claim": TARGET})
        self.save("--stopped")
        self.assertFalse(self.load(expired=True)["original_accepted"])
        args = self.verify(TARGET)
        report = self.load(*args, expired=True)
        self.assertTrue(report["original_accepted"])
        self.assertEqual(report["budget"], "exhausted")
        self.assertEqual(report["checks"][0]["result"]["pooled_median"], 4)
        self.assertIsNone(report["next_check"])
        receipt = json.loads(args[1].read_text())
        receipt["result"]["pooled_median"] = 3
        args[1].write_text(json.dumps(receipt))
        args[-1] = digest(receipt)
        self.assertFalse(self.load(*args)["original_accepted"])
        args[1].write_text("{}")
        self.load(*args, error="receipt must have exactly")

    def test_lock_and_event_integrity(self):
        self.row.update(claims=[SIDE])
        self.save()
        for slug in ("controlled-search", TOPIC):
            path = self.repo / "research" / slug / "claims.json"
            original = path.read_bytes()
            value = json.loads(original)
            value["claims"][0]["scope"] += " Different scope."
            path.write_text(json.dumps(value))
            self.load(error="stale")
            path.write_bytes(original)
        verifier = self.repo / "vibe/verify.py"
        original = verifier.read_bytes()
        verifier.write_bytes(original + b"\n# New verifier version\n")
        self.load(error="stale original")
        verifier.write_bytes(original)
        event = self.topic / "rounds/R001.json"
        changed = json.loads(event.read_bytes())
        changed["claims"] = [TARGET]
        event.write_text(json.dumps(changed))
        self.load(error="checkpoint content changed")
