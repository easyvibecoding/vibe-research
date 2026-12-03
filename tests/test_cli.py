"""Black-box tests of the public research.py commands."""

import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
MEDIAN = "median-of-medians"
SEARCH = "early-exit-search"
RECIPES = {
    MEDIAN: "8e2d3d959ad0c77a537a9ab421e8bb08131dba7584ef46fa25c777b9d9772b79",
    SEARCH: "ec181c3e455c5c9bf824ba99fbe754e002630fa32d70867b5ec55e49440109ae",
}


class ResearchCLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copyfile(ROOT / "research.py", self.root / "research.py")
        shutil.copytree(ROOT / "vibe", self.root / "vibe", ignore=shutil.ignore_patterns("__pycache__"))
        for slug in RECIPES:
            shutil.copytree(ROOT / "research" / slug, self.root / "research" / slug)

    def cli(self, *args, code=0, contains=None):
        result = subprocess.run(
            [sys.executable, "-B", str(self.root / "research.py"), *args],
            cwd=self.root, capture_output=True, text=True, encoding="utf-8", timeout=10,
        )
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, code, output)
        if contains is not None:
            self.assertIn(contains, output)
        return output

    def topic(self, slug):
        return self.root / "research" / slug

    def read(self, slug):
        return json.loads((self.topic(slug) / "claims.json").read_text(encoding="utf-8"))

    def save(self, slug, data):
        (self.topic(slug) / "claims.json").write_text(json.dumps(data), encoding="utf-8")

    def pin(self, slug, key, content):
        data = self.read(slug)
        artifact = data["artifacts"][key]
        (self.topic(slug) / artifact["path"]).write_bytes(content)
        artifact["sha256"] = hashlib.sha256(content).hexdigest()
        self.save(slug, data)

    def test_scaffold_no_overwrite_and_draft_is_not_a_result(self):
        question = "這個結果成立嗎？"
        self.cli("scaffold", "new-topic", question)
        self.assertEqual(self.read("new-topic")["question"], question)
        self.cli("scaffold", "new-topic", "Different", code=1, contains="already exists")
        self.assertEqual(self.read("new-topic")["question"], question)
        self.cli("scaffold", "../outside", question, code=1, contains="slug")
        self.cli("scaffold", "multiline", "a\nb", code=1, contains="one line")
        self.cli("check", "new-topic", code=1, contains="draft")
        self.cli("check", MEDIAN, contains="Check PASS")

    def test_examples_replay(self):
        self.cli("check", contains="Check PASS: 2 topic(s), 3 claim(s)")
        for slug, digest in RECIPES.items():
            with self.subTest(slug=slug):
                self.cli("replay", slug, contains=f"review SHA-256: {digest}")
                self.cli("replay", slug, "--trusted-host", "--run-reviewed", digest, contains="Replay PASS")

    def test_check_and_plan_never_run_a_program(self):
        sentinel = self.root / "test-marker"
        program = f"from pathlib import Path\nPath({str(sentinel)!r}).touch()\nprint('checked')\n"
        self.pin(MEDIAN, "program", program.encode("utf-8"))
        self.pin(MEDIAN, "output", b"checked\n")
        self.cli("check", MEDIAN)
        plan = self.cli("replay", MEDIAN, contains="nothing executed")
        self.cli("replay", MEDIAN, "--trusted-host", "--run-reviewed", RECIPES[MEDIAN], code=1, contains="does not match")
        accepted = re.search(r"review SHA-256: ([a-f0-9]{64})", plan)[1]
        self.cli("replay", MEDIAN, "--run-reviewed", accepted, code=1, contains="--trusted-host")
        self.cli("replay", MEDIAN, "--safe", code=1, contains="--trusted-host")
        self.assertFalse(sentinel.exists())
        self.cli("replay", MEDIAN, "--trusted-host", "--run-reviewed", accepted, contains="Replay PASS")
        self.assertTrue(sentinel.is_file())

    def test_tampered_evidence_and_changed_expected_output(self):
        path = self.topic(MEDIAN) / "evidence/replay.txt"
        path.write_bytes(b"changed\n")
        self.cli("check", MEDIAN, code=1, contains="SHA-256 mismatch")
        self.pin(MEDIAN, "output", b"changed\n")
        self.cli("replay", MEDIAN, "--trusted-host", "--run-reviewed", RECIPES[MEDIAN], code=1, contains="does not match")
        plan = self.cli("replay", MEDIAN)
        digest = re.search(r"review SHA-256: ([a-f0-9]{64})", plan)[1]
        self.cli("replay", MEDIAN, "--trusted-host", "--run-reviewed", digest, code=1, contains="stdout mismatch")

    def test_invalid_or_symlink_paths_rejected(self):
        data = self.read(MEDIAN)
        original = data["artifacts"]["witness"]["path"]
        for value in ("../claims.json", "/etc/passwd"):
            with self.subTest(value=value):
                data["artifacts"]["witness"]["path"] = value
                self.save(MEDIAN, data)
                self.cli("check", MEDIAN, code=1, contains="topic-relative")
        path = self.topic(MEDIAN) / original
        duplicate = self.root / "identical-test-input.json"
        duplicate.write_bytes(path.read_bytes())
        path.unlink()
        path.symlink_to(duplicate)
        data["artifacts"]["witness"]["path"] = original
        self.save(MEDIAN, data)
        self.cli("check", MEDIAN, code=1, contains="not a regular file")

    def test_direct_dependencies_reach_other_topics_and_reject_cycles(self):
        median = self.read(MEDIAN)
        claim = median["claims"][0]
        claim["depends_on"] = [f"{SEARCH}:C999"]
        self.save(MEDIAN, median)
        self.cli("check", MEDIAN, code=1, contains="unknown dependency")
        claim["depends_on"] = [f"{SEARCH}:C001"]
        self.save(MEDIAN, median)
        self.cli("check", MEDIAN, contains="2 reachable claim ID(s)")
        search = self.read(SEARCH)
        search["claims"][0]["depends_on"] = [f"{MEDIAN}:C001"]
        self.save(SEARCH, search)
        self.cli("check", MEDIAN, code=1, contains="cyclic dependency")

    def test_manual_conjecture_never_implies_replay_or_backed_claim(self):
        data = self.read(MEDIAN)
        data["replay"] = None
        claim = data["claims"][0]
        claim["kind"], claim["evidence"] = "conjecture", []
        self.save(MEDIAN, data)
        self.cli("check", MEDIAN, contains="0 citing evidence")
        self.cli("replay", MEDIAN, code=1, contains="no machine replay")
        claim["kind"] = "formal"
        self.save(MEDIAN, data)
        self.cli("check", MEDIAN, code=1, contains="formal needs evidence")


if __name__ == "__main__":
    unittest.main()
