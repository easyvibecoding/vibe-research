"""Black-box CLI fixtures. The paper compiler and all external evidence are local mocks."""

import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from vibe import resume
from vibe.registry import Registry, digest


SOURCE = Path(__file__).resolve().parents[1]
TOPIC = "fifo-lru-shortest"
CLAIM = TOPIC + ":C001"
ORIGINAL = "reviews/v04/fifo-lru-shortest-C001.json"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


class CLIFixture(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="vibe-paper-resume-test-")
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.repo = self.tmp / "repo"
        shutil.copytree(SOURCE / "vibe", self.repo / "vibe", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copyfile(SOURCE / "research.py", self.repo / "research.py")
        shutil.copytree(SOURCE / "research" / TOPIC, self.repo / "research" / TOPIC)
        self.receipt = self.repo / ORIGINAL
        self.receipt.parent.mkdir(parents=True)
        shutil.copyfile(SOURCE / ORIGINAL, self.receipt)
        self.approved = self.approve(self.receipt)
        self.env = dict(os.environ)

    def cli(self, *args, code=0, contains=None):
        p = subprocess.run([sys.executable, "-B", "research.py", "--lang", "en", *map(str, args)],
                           cwd=self.repo, env=self.env, capture_output=True, text=True, encoding="utf-8", timeout=35)
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        if contains:
            self.assertIn(contains, p.stdout + p.stderr)
        return p.stdout

    def info(self, *args, code=0):
        return json.loads(self.cli(*args, code=code))

    @staticmethod
    def approve(path):
        return ["--accept-review", digest(read(path))]


@unittest.skipUnless(os.name == "posix", "mock compiler uses a POSIX shebang")
class PaperReviewCLI(CLIFixture):
    def setUp(self):
        super().setUp()
        binary = self.tmp / "pdflatex"
        binary.write_text(f"#!{sys.executable}\n"
                          "from pathlib import Path\nimport sys\n"
                          "tex=Path(sys.argv[-1])\n"
                          "tex.with_suffix('.pdf').write_bytes(b'%PDF-1.4\\nfixture not a real PDF\\n'+tex.read_bytes())\n")
        binary.chmod(0o755)
        self.env["PATH"] = str(self.tmp) + os.pathsep + self.env.get("PATH", "")
        self.supplement = self.repo / "supplement.pdf"
        self.supplement.write_bytes(b"%PDF-1.4\nfixture supplement\n")

        def git(*args):
            return subprocess.check_output(["git", *args], cwd=self.repo, text=True, stderr=subprocess.PIPE).strip()
        git("init", "-b", "main")
        git("remote", "add", "origin", "https://github.com/example/offline-fifo-fixture.git")
        git("add", ".")
        git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "-c", "commit.gpgsign=false", "commit", "-m", "frozen synthetic fixture")
        self.commit = git("rev-parse", "HEAD")
        self.base = ["draft", TOPIC, "--claim", CLAIM, "--kind", "paper", "--commit", self.commit,
                     "--receipt", self.receipt, *self.approved]
        self.outline = self.tmp / "outline"
        self.cli(*self.base, "--output", self.outline)
        self.early = read(self.outline / "review-request.json")
        self.early.update(
            reviewer={"id": "independent-early-fixture", "provenance": "mock independent-review record"},
            verdict="pass",
            review={"main_result": "Restricted to the pinned finite domain, not a theorem for arbitrary k.",
                    "fragile_step": "Order-of-first-appearance canonicalization must exhaust the bounded traces.",
                    "boundary_case": "Capacity one has no winner through nine; this does not cover longer traces."},
        )
        self.early_path = write(self.tmp / "early.json", self.early)

    def paper(self, stage, output, *args, **kwargs):
        return self.cli(*self.base, "--paper-stage", stage, "--output", self.tmp / output, *args, **kwargs)

    def accept_early(self):
        return ["--early-review", self.early_path, *self.approve(self.early_path)]

    def reviewed_candidate(self, *extra):
        self.paper("candidate", "candidate", *self.accept_early(), "--supplement-pdf", self.supplement, *extra)
        folder = self.tmp / "candidate"
        latest = read(folder / "review-request.json")
        latest.update(reviewer={"id": "independent-pdf-fixture", "provenance": "mock PDF-only review"}, verdict="pass")
        for rows in latest["review"].values():
            for row in rows:
                row.update(pages=[1], claims=[CLAIM], decision="pass", note="Fixture fits the finite claim.")
        return folder, latest

    def package_args(self, candidate, final_path=None, *, supplement=True):
        optional = ["--supplement-pdf", self.supplement] if supplement else []
        review = ["--final-review", final_path, *self.approve(final_path)] if final_path else []
        return ["--candidate-pdf", candidate / "paper.pdf", *optional, *self.accept_early(), *review]

    def test_outline_and_short_note_do_not_package_or_require_manuscript_receipts(self):
        self.assertIn("ABSTRACT NOT SET", (self.outline / "paper.tex").read_text())
        self.assertNotIn(r"\begin{abstract}", (self.outline / "paper.tex").read_text())
        self.assertNotIn("zenodo", {p.name for p in self.outline.iterdir()})
        self.assertEqual(self.early["subject"]["main_claim"]["id"], CLAIM)
        src = (self.outline / "paper.tex").read_bytes()
        self.assertEqual(self.early["subject"]["outline_tex_sha256"], hashlib.sha256(src).hexdigest())
        out = self.tmp / "note"
        self.cli("draft", TOPIC, "--kind", "note", "--tex-only", "--output", out)
        self.assertNotIn("paper_review", read(out / "readiness.json"))
        self.assertFalse((out / "review-request.json").exists())

    def test_candidate_requires_fresh_independent_early_review(self):
        self.paper("candidate", "missing", code=1, contains="outline manuscript review is required")
        self.paper("candidate", "unaccepted", "--early-review", self.early_path,
                   code=1, contains="not explicitly accepted")
        doc = copy.deepcopy(self.early)
        doc["review"]["boundary_case"] = ""
        write(self.early_path, doc)
        self.paper("candidate", "empty", *self.accept_early(), code=1, contains="boundary_case")
        doc = copy.deepcopy(self.early)
        doc["subject"]["outline_tex_sha256"] = "0" * 64
        write(self.early_path, doc)
        self.paper("candidate", "stale", *self.accept_early(), code=1, contains="stale outline review")
        doc = copy.deepcopy(self.early)
        doc["reviewer"]["id"] = read(self.receipt)["plan"]["author"]
        write(self.early_path, doc)
        self.paper("candidate", "author", *self.accept_early(), code=1, contains="own independent reviewer")
        doc = copy.deepcopy(self.early)
        doc["verdict"] = "block"
        write(self.early_path, doc)
        self.paper("candidate", "blocked", *self.accept_early(), code=1, contains="outline review blocked")
        self.assertFalse((self.tmp / "blocked").exists())

    def test_packet_requires_exact_pdf_bytes_and_every_supplement(self):
        candidate, latest = self.reviewed_candidate()
        self.assertFalse((candidate / "zenodo").exists())
        self.assertEqual((candidate / self.supplement.name).read_bytes(), self.supplement.read_bytes())
        final_path = write(self.tmp / "final.json", latest)
        self.paper("package", "no-final", *self.package_args(candidate), code=1,
                   contains="final manuscript review is required")
        self.paper("package", "omit", *self.package_args(candidate, final_path, supplement=False), code=1,
                   contains="stale final review")
        bad = copy.deepcopy(latest)
        bad["review"]["supplement.pdf"][0]["pages"] = []
        bad_path = write(self.tmp / "incomplete.json", bad)
        self.paper("package", "no-pages", *self.package_args(candidate, bad_path), code=1,
                   contains="explicit 1-based page numbers")
        self.paper("package", "package", *self.package_args(candidate, final_path))
        files = self.tmp / "package/zenodo/files"
        self.assertEqual({p.name for p in files.iterdir()}, {"paper.pdf", "supplement.pdf"})
        self.assertEqual((files / "paper.pdf").read_bytes(), (candidate / "paper.pdf").read_bytes())
        self.assertEqual((files / "supplement.pdf").read_bytes(), self.supplement.read_bytes())
        self.assertEqual(read(self.tmp / "package/final-review.json"), latest)
        with (candidate / "paper.pdf").open("ab") as out:
            out.write(b"bytes changed after review\n")
        self.paper("package", "tampered", *self.package_args(candidate, final_path), code=1,
                   contains="stale final review")
        self.assertFalse((self.tmp / "tampered").exists())

    def test_independent_abstract_scope_block_overrides_exact_hash_and_pass(self):
        abstract = self.tmp / "overclaim.txt"
        abstract.write_text("FIFO has strictly fewer misses on every trace at every capacity.\n")
        candidate, latest = self.reviewed_candidate("--abstract-file", abstract)
        self.assertIn(b"strictly fewer misses on every trace", (candidate / "paper.pdf").read_bytes())
        latest["review"]["paper.pdf"][0].update(
            decision="block", note="Abstract asserts every trace but result covers only the pinned finite search.")
        path = write(self.tmp / "overclaim.json", latest)
        self.paper("package", "bad-abstract", *self.package_args(candidate, path),
                   "--abstract-file", abstract, code=1, contains="paper.pdf abstract pp. 1")
        self.assertFalse((self.tmp / "bad-abstract").exists())


class ResumeCLI(CLIFixture):
    def lock(self, stem, payload):
        path = self.repo / f"{stem}.txt"
        path.write_text(payload)
        lock = self.repo / f"{stem}.json"
        write(lock, {"schema_version": 1, "dependencies": {path.name: hashlib.sha256(path.read_bytes()).hexdigest()}})
        return lock.name

    def capture(self, cid, lock, receipt, name):
        output = self.tmp / name
        result = self.info("resume", cid, "--dependency-lock", lock, "--record", output,
                           "--receipt", receipt, *self.approve(receipt))
        self.assertEqual(result["state"], "recorded")
        self.assertEqual(result["checkpoint_sha256"], digest(read(output)))
        return output

    def context(self, cid, lock, receipt, checkpoint):
        return ["resume", cid, "--dependency-lock", lock, "--checkpoint", checkpoint, "--receipt", receipt,
                *self.approve(receipt), *self.approve(checkpoint)]

    def test_legacy_pass_is_read_but_fresh_reuse_does_not_rerun(self):
        lock = self.lock("runtime-lock", "declared dependency v1\n")
        old = write(self.tmp / "old.json", {"status": "pass"})
        legacy = self.info(*self.context(CLAIM, lock, self.receipt, old), code=1)
        self.assertEqual(legacy["reason"], "legacy-or-unbound")
        new = self.capture(CLAIM, lock, self.receipt, "new.json")
        args = self.context(CLAIM, lock, self.receipt, new)
        self.assertEqual(self.info(*args)["state"], "reusable")
        self.assertEqual(self.info(*args[:-2], code=1)["reason"], "checkpoint-not-accepted")
        bound = read(new)["binding"]
        self.assertEqual(bound["replay"]["runner"], "paging-data-v1")
        self.assertIn("vibe/paging.py", bound["replay"]["implementation"])
        self.assertIn("python", bound["tools"])
        self.assertIn("architecture", bound["environment"])
        accepted = [digest(read(self.receipt)), digest(read(new))]
        with patch("vibe.runners.run_safe", side_effect=AssertionError("must not execute during inspect")), \
             patch("vibe.verify.result_for", side_effect=AssertionError("must not reverify during inspect")):
            self.assertEqual(resume.inspect(Registry(self.repo), CLAIM, lock, [self.receipt], accepted, new)["state"],
                             "reusable")
        with (self.repo / "research" / TOPIC / "README.md").open("a", encoding="utf-8") as out:
            out.write("\nAn unrelated note, not a claim or replay input.\n")
        self.assertEqual(self.info(*args)["state"], "reusable")
        with (self.repo / "vibe/paging.py").open("a", encoding="utf-8") as out:
            out.write("\n# This represents a different checked-out evaluator snapshot.\n")
        self.assertIn("stale verification receipt", self.info(*args, code=1)["detail"])

    def test_single_relocked_dependency_only_invalidates_its_checkpoint(self):
        neighbor_slug = "neighbor"
        neighbor = neighbor_slug + ":C001"
        path = self.repo / "research" / neighbor_slug
        shutil.copytree(self.repo / "research" / TOPIC, path)
        m = read(path / "claims.json")
        m["topic"] = neighbor_slug
        m["claims"] = [{**m["claims"][0], "id": neighbor}]
        write(path / "claims.json", m)
        v = read(path / "verification.json")
        v["claims"] = {neighbor: v["claims"][CLAIM]}
        write(path / "verification.json", v)
        plan = self.info("verify", neighbor)
        review = self.tmp / "neighbor-receipt.json"
        self.cli("verify", neighbor, "--run-reviewed", plan["review_sha256"], "--by", "fixture-checker",
                 "--provenance", "separate fixture verification process", "--out", review)
        lock = self.lock("dep-a", "depends on version A\n")
        lock_b = self.lock("dep-b", "depends on version B\n")
        first = self.capture(CLAIM, lock, self.receipt, "first.json")
        second = self.capture(neighbor, lock_b, review, "second.json")
        (self.repo / "dep-a.txt").write_text("dependency drift\n")
        stale = self.info(*self.context(CLAIM, lock, self.receipt, first), code=1)
        self.assertIn("dependency lock mismatch", stale["detail"])
        self.lock("dep-a", "depends on version A2\n")
        stale = self.info(*self.context(CLAIM, lock, self.receipt, first), code=1)
        self.assertEqual(stale["changed"], ["lock"])
        self.assertEqual(self.info(*self.context(neighbor, lock_b, review, second))["state"], "reusable")

    def test_only_accepted_original_mock_receipt_can_confirm_an_effect(self):
        lock = self.lock("runtime", "unchanged\n")
        bound = self.capture(CLAIM, lock, self.receipt, "checkpoint.json")
        intent = {"schema_version": 1, "receiver": "local-mock", "operation_id": "old-A",
                  "intent_sha256": "a" * 64}
        original = {"schema_version": 1, "operation": intent, "outcome": "applied", "receipt_id": "mock-original"}
        operation = write(self.tmp / "operation.json", intent)
        receipt = write(self.tmp / "receipt.json", original)
        other = write(self.tmp / "newer.json", {**original, "operation": {**intent, "operation_id": "new-B"}})
        negative = write(self.tmp / "not-found.json", {**original, "outcome": "not-found"})
        args = [*self.context(CLAIM, lock, self.receipt, bound), "--operation", operation]
        self.assertEqual(self.info(*args)["external"]["state"], "unknown")
        self.assertEqual(self.info(*args, "--original-receipt", receipt)["external"]["state"], "unknown")
        self.assertEqual(self.info(*args, "--original-receipt", other, *self.approve(other))["external"]["state"], "unknown")
        self.assertEqual(self.info(*args, "--original-receipt", negative, *self.approve(negative))["external"]["state"],
                         "unknown")
        self.assertEqual(self.info(*args, "--original-receipt", self.tmp / "lost.json")["external"]["state"], "unknown")
        self.lock("runtime", "now different\n")
        effect = self.info(*args, "--original-receipt", receipt, *self.approve(receipt), code=1)["external"]
        self.assertEqual(effect, {"state": "confirmed", "operation_id": "old-A", "receipt_id": "mock-original"})


if __name__ == "__main__":
    unittest.main()
