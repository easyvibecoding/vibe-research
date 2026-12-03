"""Black-box v0.2 tests using only generated or checked-in examples."""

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
MEDIAN = "median-of-medians:C001"
BENCH = "controlled-search:C001"
HANDOFF = "search-handoff:C001"
LEAN = "lean-add-zero:C001"
LEMMA = "lean-add-zero:C002"
LEAN_BIN = os.environ.get("VIBE_TEST_LEAN")


class ReviewCLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="vibe-review-test-")
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.repo = self.tmp / "repo"
        for subdir in ("vibe", "docs"):
            shutil.copytree(SOURCE / subdir, self.repo / subdir, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copyfile(SOURCE / "research.py", self.repo / "research.py")
        for cid in (MEDIAN, BENCH, HANDOFF, LEAN):
            slug = cid.split(":")[0]
            shutil.copytree(SOURCE / "research" / slug, self.repo / "research" / slug)

    def cli(self, *args, code=0, contains=None):
        p = subprocess.run([sys.executable, "-B", "research.py", *args], cwd=self.repo,
                           capture_output=True, text=True, encoding="utf-8", timeout=32, check=False)
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        if contains:
            self.assertIn(contains, p.stdout + p.stderr)
        return p.stdout

    def info(self, *args):
        return json.loads(self.cli(*args))

    def receipt(self, cid, label=None, **kwargs):
        path = self.repo / ((label or cid.replace(":", "-")) + ".json")
        plan = self.info("verify", cid)
        args = ["verify", cid, "--run-reviewed", plan["review_sha256"],
                "--by", kwargs.pop("by", "separate-test-reviewer"),
                "--provenance", "Black-box fixture run by a separate test process",
                "--out", str(path)]
        if kwargs.pop("lean", False):
            args += ["--lean-bin", LEAN_BIN]
            if kwargs.pop("allow_host", True):
                args += ["--trusted-host"]
        out = self.cli(*args, **kwargs)
        if kwargs.get("code", 0):
            self.assertFalse(path.exists())
            return []
        result = json.loads(out)
        return ["--receipt", str(path), "--accept-review", result["receipt_sha256"]]

    def edit_artifact(self, cid, artifact, text):
        topic = self.repo / "research" / cid.split(":")[0]
        manifest = topic / "claims.json"
        doc = json.loads(manifest.read_text())
        item = doc["artifacts"][artifact]
        payload = text.encode()
        (topic / item["path"]).write_bytes(payload)
        item["sha256"] = hashlib.sha256(payload).hexdigest()
        manifest.write_text(json.dumps(doc))

    def test_structure_pass_is_not_gate_and_asserted_pass_is_not_receipt(self):
        self.cli("check", contains="Check PASS")
        self.cli("gate", MEDIAN, code=1, contains="no independent receipt")
        self.receipt(MEDIAN, by="Framework-Author", code=1, contains="cannot be its own")
        args = self.receipt(MEDIAN)
        self.cli("gate", MEDIAN, *args[:2], code=1, contains="not been explicitly accepted")
        self.cli("gate", MEDIAN, *args, contains="Paper gate READY")
        path = Path(args[1])
        receipt = json.loads(path.read_text())
        receipt["result"] = {"coverage": "exact-witness", "passed": True}
        path.write_text(json.dumps(receipt))
        self.cli("gate", MEDIAN, *args, code=1, contains="do not match the independent computation")

    def test_changed_upstream_invalidates_only_dependent_receipts(self):
        baseline = self.tmp / "snapshot.json"
        baseline.write_text(self.cli("registry", "--json"))
        upstream, downstream, unrelated = (self.receipt(cid) for cid in (BENCH, HANDOFF, MEDIAN))
        self.cli("gate", HANDOFF, *downstream, code=1, contains="prerequisites not ready")
        self.cli("gate", HANDOFF, *upstream, *downstream, contains="Paper gate READY")
        manifest = self.repo / "research/controlled-search/claims.json"
        data = json.loads(manifest.read_text())
        data["claims"][0]["scope"] += " Excludes texts longer than 32 characters."
        manifest.write_text(json.dumps(data))
        diff = self.info("impact", BENCH, "--baseline", str(baseline), "--json")
        self.assertEqual(diff["direct"], [HANDOFF])
        self.assertEqual(diff["changes"], {BENCH: "claim/evidence changed", HANDOFF: "dependency changed"})
        self.assertNotIn(MEDIAN, diff["changes"])
        self.cli("gate", HANDOFF, *self.receipt(BENCH, "fresh"), *downstream, code=1, contains="stale receipt")
        self.cli("gate", MEDIAN, *unrelated, contains="Paper gate READY")

    def test_exact_witness_checks_the_premises_and_the_violation(self):
        self.edit_artifact(MEDIAN, "witness", "[[0,1,2],[3,4,5],[6,7,8]]\n")
        self.cli("check", contains="Check PASS")
        self.receipt(MEDIAN, code=1, contains="does not violate equality")
        self.edit_artifact(MEDIAN, "witness", "[[0,0,2],[3,4,5],[6,7,8]]\n")
        self.receipt(MEDIAN, code=1, contains="premise needs nine distinct integers")

    def test_benchmark_rejects_changed_raw_counts_even_when_rehashed(self):
        raw = self.repo / "research/controlled-search/evidence/raw.json"
        rows = json.loads(raw.read_text())
        rows[0]["candidate"] -= 1
        self.edit_artifact(BENCH, "raw", json.dumps(rows))
        self.cli("check", contains="Check PASS")
        self.receipt(BENCH, code=1, contains="disagree with pinned raw")

    @unittest.skipUnless(LEAN_BIN, "set VIBE_TEST_LEAN to a real pinned Lean 4.26.0 binary")
    def test_lean_whole_theorem_can_gate_but_lemma_alone_cannot(self):
        self.receipt(LEAN, lean=True, allow_host=False, code=1, contains="--trusted-host")
        whole = self.receipt(LEAN, lean=True)
        lemma = self.receipt(LEMMA, lean=True)
        self.cli("gate", LEAN, *whole, contains="whole-theorem")
        self.cli("gate", LEMMA, *whole, *lemma, code=1, contains="only a supporting lemma")

    @unittest.skipUnless(LEAN_BIN, "set VIBE_TEST_LEAN to a real pinned Lean 4.26.0 binary")
    def test_lean_rejects_sorry_and_an_unapproved_axiom(self):
        sorry = "namespace VibeExample\ntheorem addition_zero (n : Nat) : n + 0 = n := by sorry\nend VibeExample\n"
        custom = ("namespace VibeExample\naxiom assumed (n : Nat) : n + 0 = n\n"
                  "theorem addition_zero (n : Nat) : n + 0 = n := assumed n\nend VibeExample\n")
        for proof, reason in [(sorry, "sorryAx"), (custom, "VibeExample.assumed")]:
            with self.subTest(reason=reason):
                self.edit_artifact(LEAN, "program", proof)
                self.receipt(LEAN, lean=True, code=1, contains=f"Lean rejected unapproved axioms: {reason}")

    @unittest.skipUnless(LEAN_BIN, "set VIBE_TEST_LEAN to a real pinned Lean 4.26.0 binary")
    def test_lean_same_name_without_axioms_still_needs_exact_type(self):
        for variant in (
            "theorem addition_zero (n : Nat) (_ : True) : n + 0 = n := Nat.add_zero n",
            "theorem addition_zero (n : Nat) : n ≤ n + 0 := Nat.le_refl n",
        ):
            with self.subTest(variant=variant):
                self.edit_artifact(LEAN, "program", f"namespace VibeExample\n{variant}\nend VibeExample\n")
                self.receipt(LEAN, lean=True, code=1, contains="theorem type mismatch")

    def test_paper_draft_requires_receipt_and_clean_fixed_commit(self):
        output = self.tmp / "out"
        cmd = ("draft", "median-of-medians", "--output", str(output), "--kind", "paper", "--tex-only")
        self.cli(*cmd, code=1, contains="paper gate blocked")
        self.assertFalse(output.exists())
        args = self.receipt(MEDIAN)
        self.cli(*cmd, *args, code=1, contains="full source commit")
        self.cli("draft", "median-of-medians", "--output", str(self.tmp / "note"), "--kind", "note", "--tex-only")
        note = (self.tmp / "note/note.tex").read_text()
        self.assertIn("NOT A PAPER", note)
        self.assertIn("no independent receipt", note)
        def git(*gitargs):
            return subprocess.check_output(["git", *gitargs], cwd=self.repo, text=True).strip()
        git("init", "-b", "main")
        git("remote", "add", "origin", "https://github.com/example/vibe-fixture.git")
        git("add", ".")
        git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-m", "fake test repo")
        commit = git("rev-parse", "HEAD")
        (self.repo / "untracked").touch()
        self.cli(*cmd, *args, "--commit", commit, code=1, contains="clean checkout")
        (self.repo / "untracked").unlink()
        self.cli(*cmd, *args, "--commit", commit)
        self.assertIn(commit, (output / "paper.tex").read_text())
        self.assertFalse((output / "zenodo").exists())

    def test_offline_doi_sandbox_rejects_unpublished_duplicates_and_wrong_bytes(self):
        index, evidence, published, md = [self.tmp / f for f in ("doi.json", "version.json", "published", "index.md")]
        index.write_text('{"schema_version":2,"records":[]}\n')
        published.mkdir()
        pdf = published / "main.pdf"
        fake_pdf = b"%PDF-1.4 fixture: not a real upload\n"
        pdf.write_bytes(fake_pdf)
        extra = published / "formal-appendix.pdf"
        extra.write_bytes(b"%PDF-1.4 second fixture\n")
        row = {
            "topic": "test-witness", "kind": "paper", "version": "v1", "version_doi": "10.5281/zenodo.10000001",
            "concept_doi": "10.5281/zenodo.10000002", "commit": "1" * 40,
            "files": self.info("doi", "manifest", "--kind", "paper", "--files-dir", str(published))["files"],
            "title": "Synthetic sandbox fixture",
            "record_url": "https://sandbox.zenodo.org/records/10000001", "record_state": "draft",
            "verified_on": "2026-12-03", "verified_by": "test fixture only",
        }
        evidence.write_text(json.dumps(row))
        args = ("doi", "record", "--index", str(index), "--fixture", "--evidence", str(evidence),
                "--files-dir", str(published), "--markdown", str(md))
        self.cli(*args, code=1, contains="after verifying the live published record")
        self.cli(*args, "--confirm-published", code=1, contains="unpublished")
        row["record_state"] = "published"
        evidence.write_text(json.dumps(row))
        extra.write_bytes(b"%PDF-bad supplementary fixture")
        self.cli(*args, "--confirm-published", code=1, contains="do not match the complete")
        extra.write_bytes(b"%PDF-1.4 second fixture\n")
        self.cli(*args, "--confirm-published", contains="Recorded")
        self.cli(*args, "--confirm-published", contains="Already recorded")
        self.assertIn(row["version_doi"], md.read_text())
        row.update(version="v2", version_doi="10.5281/zenodo.10000003",
                   record_url="https://sandbox.zenodo.org/records/10000003")
        evidence.write_text(json.dumps(row))
        self.cli(*args, "--confirm-published", code=1, contains="identical filename and checksum manifest")
        self.cli("doi", "record", "--fixture", "--evidence", str(evidence), "--files-dir", str(published),
                 "--confirm-published", code=1, contains="sandbox fixtures require a separate index")

    def test_doi_dry_run_same_pdf_removing_zip_requires_new_version(self):
        target = self.tmp / "paper"
        target.mkdir()
        (target / "main.pdf").write_bytes(b"%PDF-1.4 fixture, not a real record")
        args = ("doi", "manifest", "--kind", "paper", "--files-dir", str(target))
        previous, intended = self.tmp / "previous.json", self.tmp / "intended.json"
        now = self.info(*args)
        intended.write_text(json.dumps(now))
        previous.write_text(json.dumps({
            "kind": "paper", "files": [*now["files"], {
                "filename": "sources.zip", "sha256": hashlib.sha256(b"synthetic zip fixture").hexdigest(),
            }],
        }))
        compare = ("doi", "compare", "--previous", str(previous), "--intended", str(intended),
                   "--files-dir", str(target))
        report = self.info(*compare)
        self.assertEqual(report["decision"], "new-version-in-same-family")
        self.assertEqual(report["removed"], ["sources.zip"])
        self.assertEqual(report["unchanged"], ["main.pdf"])
        previous.write_text(json.dumps(now))
        self.assertEqual(self.info(*compare)["decision"], "reuse-existing-version")
        (target / "formal-supplement.pdf").write_bytes(b"%PDF-1.4 second fixture")
        self.cli(*compare, code=1, contains="full upload directory")
        intended.write_text(self.cli(*args))
        self.assertEqual(self.info(*compare)["added"], ["formal-supplement.pdf"])
        same_names = intended.read_text()
        (target / "formal-supplement.pdf").write_bytes(b"%PDF-1.4 edited second fixture")
        intended.write_text(self.cli(*args))
        previous.write_text(same_names)
        self.assertEqual(self.info(*compare)["modified"], ["formal-supplement.pdf"])
        (target / "sources.zip").write_bytes(b"synthetic zip fixture")
        self.cli(*args, code=1, contains="only PDFs")
        software = self.tmp / "software"
        software.mkdir()
        (software / "code.zip").write_bytes(b"synthetic software zip")
        intended.write_text(self.cli("doi", "manifest", "--kind", "software", "--files-dir", str(software)))
        self.assertEqual(self.info(*compare[:-1], str(software))["decision"], "separate-record")


if __name__ == "__main__":
    unittest.main()
