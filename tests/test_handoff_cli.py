"""Exercise the same optional handoff, replay, and draft commands used by researchers."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SOURCE = Path(__file__).resolve().parents[1]
BRANCH = "fifo-lru-gap"
ORIGINAL = "fifo-lru-shortest"
BRIDGE = BRANCH + ":C004"
BOUNDARY = BRANCH + ":C003"
REFUTATION = BRANCH + ":C005"
EXTRAPOLATION = BRANCH + ":C006"
MINIMUM = ORIGINAL + ":C004"
CLASSIFICATION = ORIGINAL + ":C005"
RECEIPT = SOURCE / "reviews/gap/fifo-lru-gap-C004.json"


class HandoffCLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="vibe-handoff-test-")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.repo = self.root / "repo"
        shutil.copytree(SOURCE / "vibe", self.repo / "vibe", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copyfile(SOURCE / "research.py", self.repo / "research.py")
        for slug in (ORIGINAL, BRANCH):
            shutil.copytree(SOURCE / "research" / slug, self.repo / "research" / slug)
        self.branch = self.repo / "research" / BRANCH

    def cli(self, *args, code=0, contains=None, lang="en"):
        result = subprocess.run([sys.executable, "-B", "research.py", "--lang", lang, *map(str, args)],
                                cwd=self.repo, capture_output=True, text=True, encoding="utf-8", timeout=35)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        if contains:
            self.assertIn(contains, result.stdout + result.stderr)
        return result.stdout

    def info(self, *args, code=0):
        return json.loads(self.cli(*args, code=code))

    def accepted(self):
        value = json.loads(RECEIPT.read_text())
        digest = hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode("ascii")).hexdigest()
        return ["--receipt", RECEIPT, "--accept-review", digest]

    def read_link(self):
        return json.loads((self.branch / "evidence/handoff-minimum.json").read_text())

    def write_link(self, doc):
        path = self.branch / "evidence/handoff-minimum.json"
        raw = (json.dumps(doc) + "\n").encode()
        path.write_bytes(raw)
        manifest = self.branch / "claims.json"
        m = json.loads(manifest.read_text())
        m["artifacts"]["handoff-minimum"]["sha256"] = hashlib.sha256(raw).hexdigest()
        manifest.write_text(json.dumps(m))

    def test_free_exploration_needs_no_link_or_verification(self):
        self.cli("scaffold", "loose-idea", "Maybe change the question?")
        self.cli("draft", "loose-idea", "--kind", "note", "--tex-only", "--output", self.root / "scratch")
        self.assertIn("No scoped claim", (self.root / "scratch/note.tex").read_text())
        self.cli("check", BRANCH, contains="structure and integrity only")
        self.cli("draft", BRANCH, "--claim", BOUNDARY, "--kind", "note", "--tex-only", "--output", self.root / "boundary")
        text = (self.root / "boundary/note.tex").read_text()
        self.assertIn("ABACBAC", text)
        self.assertIn("Not paper-ready", text)
        self.assertFalse((self.root / "boundary/zenodo").exists())

    def test_relation_labels_and_copied_artifacts_cannot_clear_a_target(self):
        doc = self.read_link()
        doc["argument"] = None
        self.write_link(doc)
        self.cli("handoff", BRIDGE, code=1, contains="requires its own argument")
        manifest = self.branch / "claims.json"
        m = json.loads(manifest.read_text())
        shutil.copyfile(self.branch / m["artifacts"]["proof"]["path"], self.branch / "evidence/copied-proof.md")
        m["artifacts"]["copy"] = {**m["artifacts"]["proof"], "path": "evidence/copied-proof.md"}
        next(row for row in m["claims"] if row["id"] == BRIDGE)["evidence"].append("copy")
        manifest.write_text(json.dumps(m))
        doc["argument"] = "copy"
        self.write_link(doc)
        self.cli("check", BRANCH)
        self.cli("handoff", BRIDGE, code=1, contains="copy of endpoint evidence")

    def test_handoff_targets_only_the_named_atom(self):
        report = self.info("handoff", BRIDGE, "--json")
        self.assertEqual((report["source"], report["target"], report["relation"]), (BRANCH + ":C002", MINIMUM, "partial"))
        self.assertFalse(report["supports_target"])
        for targets in ([CLASSIFICATION], [ORIGINAL + ":C002"], [MINIMUM, CLASSIFICATION]):
            self.cli("gate", *targets, "--via", BRIDGE, code=1, contains="handoff targets only " + MINIMUM)
        self.cli("draft", ORIGINAL, "--claim", CLASSIFICATION, "--via", BRIDGE, "--kind", "note",
                 "--tex-only", "--output", self.root / "overclaim", code=1, contains="handoff targets only")
        self.assertFalse((self.root / "overclaim").exists())

    def test_handoff_json_is_language_neutral(self):
        args = ("handoff", BRIDGE, "--json", *self.accepted())
        english = self.cli(*args)
        self.assertEqual(english, self.cli(*args, lang="zh-TW"))
        self.assertEqual(english, self.cli(*args, lang="es"))
        self.cli("handoff", REFUTATION, lang="zh-TW", contains="不證成目標主張")

    def test_only_reviewed_conditional_correspondence_is_deliverable(self):
        accepted = self.accepted()
        self.assertFalse(self.info("handoff", BRIDGE, "--json", *accepted[:2])["bridge_reviewed"])
        report = self.info("handoff", BRIDGE, "--json", *accepted)
        self.assertEqual(report["status"], "reviewed-conditional-only")
        self.assertTrue(report["bridge_reviewed"])
        self.assertFalse(report["source_ready"])
        self.assertFalse(report["supports_target"])
        self.assertFalse(self.info("gate", MINIMUM, "--via", BRIDGE, "--json", *accepted, code=1)["ready"])
        args = ["draft", ORIGINAL, "--claim", MINIMUM, "--via", BRIDGE]
        self.cli(*args, "--kind", "note", "--tex-only", "--output", self.root / "linked", *accepted)
        tex = (self.root / "linked/note.tex").read_text()
        self.assertIn("reviewed-conditional-only", tex)
        self.assertIn("does not prove its premise", tex)
        self.assertIn("Not paper-ready", tex)
        self.cli(*args, "--kind", "paper", "--tex-only", "--output", self.root / "no-paper",
                 *accepted, code=1, contains="paper gate blocked")
        self.assertFalse((self.root / "no-paper").exists())

    def test_changed_endpoint_is_stale_and_refresh_does_not_reuse_receipt(self):
        mpath = self.repo / "research" / ORIGINAL / "claims.json"
        manifest = json.loads(mpath.read_text())
        next(c for c in manifest["claims"] if c["id"] == MINIMUM)["scope"] += " Changed to a narrower model."
        mpath.write_text(json.dumps(manifest))
        self.cli("check")
        self.cli("handoff", BRIDGE, code=1, contains="stale handoff target")
        m = self.read_link()
        m["target"]["closure_sha256"] = self.info("registry", MINIMUM)["closure_sha256"]
        self.write_link(m)
        result = self.info("handoff", BRIDGE, "--json", *self.accepted())
        self.assertFalse(result["bridge_reviewed"])
        self.assertEqual(next(r for r in result["checks"] if r["claim"] == BRIDGE)["reason"].split(":")[0],
                         "stale receipt")

    def test_counterexample_and_special_case_do_not_verify_general_claim(self):
        refutation = self.info("handoff", REFUTATION, "--json")
        self.assertEqual((refutation["relation"], refutation["status"]), ("counterexample", "does-not-close-target"))
        self.cli("draft", BRANCH, "--claim", EXTRAPOLATION, "--via", REFUTATION, "--kind", "note",
                 "--tex-only", "--output", self.root / "refutation")
        tex = (self.root / "refutation/note.tex").read_text()
        self.assertIn("counterexample", tex)
        self.assertIn("does-not-close-target", tex)
        for kind in ("special-case", "independent", "unestablished"):
            doc = self.read_link()
            doc["relation"] = kind
            if kind != "special-case":
                doc["argument"] = None
            self.write_link(doc)
            report = self.info("handoff", BRIDGE, "--json")
            self.assertFalse(report["supports_target"])
            self.assertEqual(report["status"], "does-not-close-target")

    @unittest.skipUnless(os.name == "posix", "explicit trusted-host replay is currently POSIX only")
    def test_real_replay_keeps_safe_mode_separate_and_checks_boundary(self):
        self.cli("replay", ORIGINAL, "--safe", contains="4099 stdout bytes")
        plan = self.info("replay", BRANCH, "--json")
        self.cli("replay", BRANCH, "--safe", code=1, contains="Trusted program replay requires")
        self.cli("replay", BRANCH, "--run-reviewed", plan["review_sha256"], code=1, contains="Trusted program replay")
        self.cli("replay", BRANCH, "--trusted-host", "--run-reviewed", plan["review_sha256"], contains="Replay PASS")
        output = json.loads((self.branch / "evidence/result.json").read_text())
        maximum = {(r["capacity"], r["length"]): r["maximum_gap"] for r in output["cases"]}
        self.assertEqual((maximum[2, 6], maximum[2, 7]), (1, 2))
        self.assertEqual(output["boundary"], {"trace": "ABACBAC", "fifo": 4, "lru": 6})
        self.assertEqual(output["total"], 132215)


if __name__ == "__main__":
    unittest.main()
