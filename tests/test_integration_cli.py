"""Run the round and replay entry points against isolated copies of the graph topic."""

import hashlib
from itertools import combinations
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest

from vibe.registry import digest


SOURCE = Path(__file__).resolve().parents[1]
TOPIC = "bipartite-odd-cycle"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False) + "\n", encoding="utf-8")


class IntegrationCLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="vibe-integration-tests-")
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.repo = self.tmp / "repo"
        self.graph = self.repo / "research" / TOPIC
        shutil.copytree(SOURCE / "vibe", self.repo / "vibe", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copyfile(SOURCE / "research.py", self.repo / "research.py")
        shutil.copytree(SOURCE / "research" / TOPIC, self.graph)

    def cli(self, *args, code=0, lang="en"):
        p = subprocess.run([sys.executable, "-B", "research.py", "--lang", lang, *map(str, args)],
                           cwd=self.repo, capture_output=True, text=True, encoding="utf-8", timeout=15)
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        return p.stdout if code == 0 else p.stdout + p.stderr

    def plan(self):
        return read(self.graph / "integration.json")

    def update_plan(self, value):
        write(self.graph / "integration.json", value)

    def artifact(self, key, replacement):
        manifest = self.graph / "claims.json"
        data = read(manifest)
        a = data["artifacts"][key]
        path = self.graph / a["path"]
        path.write_bytes(replacement)
        a["sha256"] = hashlib.sha256(replacement).hexdigest()
        write(manifest, data)

    def assemble(self, name):
        out = self.tmp / name
        result = json.loads(self.cli("round", "assemble", TOPIC, "--output", out, "--json"))
        return out, result

    def reviewer(self, out):
        item = read(out / "review-request.json")
        item.update(reviewer={"id": "synthetic-independent-fixture", "provenance": "explicit CLI test fixture"},
                    verdict="pass")
        item["checks"] = {key: {"verdict": "pass", "finding": "mock receipt for this stage only"}
                          for key in item["checks"]}
        path = self.tmp / "offline-review.json"
        write(path, item)
        return path

    def accept(self, assembled, receipt, *, code=0):
        return self.cli("round", "accept", TOPIC, "--manuscript", assembled / "manuscript.md", "--review", receipt,
                        "--accept-review", digest(read(receipt)), "--json", code=code)

    def test_round_assembly_review_and_scope_are_separate(self):
        self.assertIn("Check PASS", self.cli("check", TOPIC))
        history = json.loads(self.cli("round", "context", TOPIC, "--json"))
        self.assertEqual(history["rounds"][0]["outcome"]["claim"], TOPIC + ":C004")
        args = ("round", "assemble", TOPIC, "--json")
        self.assertEqual(self.cli(*args, lang="zh-TW"), self.cli(*args, lang="es"))
        self.assertEqual(json.loads(self.cli(*args))["status"], "plan-only")
        bundle, built = self.assemble("bundle")
        rendered = (bundle / "manuscript.md").read_bytes()
        self.assertIn(b"lowest common ancestor", rendered)
        self.assertIn(b"Bounded cross-check only", rendered)
        self.assertNotIn(b":C004", rendered)
        self.assertEqual(hashlib.sha256(rendered).hexdigest(), built["subject"]["manuscript_sha256"])
        review = self.reviewer(bundle)
        accepted = json.loads(self.accept(bundle, review))
        self.assertEqual(accepted["status"], "accepted-scoped-integration")
        self.assertEqual(accepted["paper_gate"], "not-run")
        self.assertIn("no verification.json", self.cli("gate", TOPIC + ":C001", code=1))

    def test_changed_main_statement_does_not_move_the_lock(self):
        path = self.graph / "claims.json"
        m = read(path)
        m["claims"][0]["statement"] = "Every directed graph is bipartite."
        write(path, m)
        self.assertIn("Check PASS", self.cli("check", TOPIC))
        self.assertIn("locked main claim changed", self.cli("round", "assemble", TOPIC, code=1))

    def test_missing_implicit_or_cyclic_dependencies_block_assembly(self):
        source = self.plan()
        for requires, diagnostic in [(["missing"], "missing stage dependency"),
                                     ([], "must match consumed outputs")]:
            p = self.plan()
            p["stages"]["finite-audit"]["requires"] = requires
            self.update_plan(p)
            self.assertIn(diagnostic, self.cli("round", "assemble", TOPIC, code=1))
        source["stages"]["certificates"]["requires"] = ["finite-audit"]
        self.update_plan(source)
        self.assertIn("stage dependency cycle", self.cli("round", "assemble", TOPIC, code=1))

    def test_cannot_substitute_a_branch_or_a_finite_stage_for_an_argument(self):
        p = self.plan()
        p["stages"]["argument"]["claim"] = TOPIC + ":C004"
        self.update_plan(p)
        self.assertIn("exact locked claim, not a branch", self.cli("round", "assemble", TOPIC, code=1))
        p["stages"]["argument"]["claim"] = TOPIC + ":C001"
        p["stages"]["argument"]["requires"] = ["finite-audit"]
        p["stages"]["argument"]["inputs"].append("census")
        self.update_plan(p)
        self.assertIn("cannot be a general argument prerequisite", self.cli("round", "assemble", TOPIC, code=1))

    def test_stale_stage_and_manuscript_bytes_invalidate_old_review(self):
        first, before = self.assemble("before")
        review = self.reviewer(first)
        with (first / "manuscript.md").open("ab") as out:
            out.write(b"changed\n")
        self.assertIn("stale manuscript", self.accept(first, review, code=1))
        report = self.graph / "evidence/finite-report.md"
        self.artifact("finite-report", report.read_bytes() + b"\nRevised annotation.\n")
        second, after = self.assemble("after")
        old, new = before["subject"]["stages"], after["subject"]["stages"]
        self.assertEqual(old["argument"], new["argument"])
        self.assertEqual(old["certificates"], new["certificates"])
        self.assertNotEqual(old["finite-audit"]["stage_sha256"], new["finite-audit"]["stage_sha256"])
        self.assertIn("stale integration review", self.accept(second, review, code=1))

    def test_independent_review_must_cover_and_pass_the_current_stages(self):
        out, _ = self.assemble("draft")
        path = self.reviewer(out)
        review = read(path)
        review["reviewer"]["id"] = review["subject"]["author"]
        write(path, review)
        self.assertIn("cannot be its own independent reviewer", self.accept(out, path, code=1))
        review = read(self.reviewer(out))
        review["checks"]["argument"]["verdict"] = "block"
        write(path, review)
        self.assertIn("integration review blocked", self.accept(out, path, code=1))
        del review["checks"]["argument"]
        write(path, review)
        self.assertIn("address each stage", self.accept(out, path, code=1))

    @unittest.skipUnless(os.name == "posix", "existing reviewed-host replay is POSIX only")
    def test_exact_replay_refuses_even_a_rehashed_invalid_certificate(self):
        def plan():
            return json.loads(self.cli("replay", TOPIC, "--json"))["review_sha256"]

        first = plan()
        self.assertIn("Replay PASS", self.cli("replay", TOPIC, "--trusted-host", "--run-reviewed", first))
        self.assertIn("Trusted program replay requires", self.cli("replay", TOPIC, "--safe", code=1))
        certs = read(self.graph / "evidence/certificates.json")
        certs["triangle"] = {"kind": "coloring", "data": [0, 1, 0]}
        self.artifact("certificates", json.dumps(certs).encode())
        self.assertIn("Check PASS", self.cli("check", TOPIC))
        revised = plan()
        self.assertNotEqual(first, revised)
        self.assertIn("replay exited 1",
                      self.cli("replay", TOPIC, "--trusted-host", "--run-reviewed", revised, code=1))
        # The existing host adapter truncates long traceback previews. Check
        # the same verifier's full diagnostic without changing that contract.
        result = subprocess.run([sys.executable, "-B", str(self.graph / "reproduce.py")],
                                cwd=self.repo, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 1)
        self.assertIn("invalid certificate for triangle", result.stderr)

    def test_every_small_bfs_certificate_matches_the_independent_oracle(self):
        source = runpy.run_path(str(self.graph / "generate.py"))["construct"]
        check = runpy.run_path(str(self.graph / "reproduce.py"))["valid"]
        rows = read(self.graph / "evidence/census.json")["finite_census"]
        self.assertEqual(sum(row["graphs"] for row in rows), 1100)
        for finite in rows:
            n = finite["n"]
            pairs = list(combinations(range(n), 2))
            bip = 0
            for mask in range(1 << len(pairs)):
                edges = {edge for i, edge in enumerate(pairs) if mask & (1 << i)}
                certificate = source(n, edges)
                self.assertTrue(check(n, edges, certificate), (n, mask, certificate))
                bip += certificate["kind"] == "coloring"
            self.assertEqual(bip, finite["bipartite"])

    def test_odd_closed_walk_with_a_repeated_vertex_is_not_a_certificate(self):
        verify = runpy.run_path(str(self.graph / "reproduce.py"))["valid"]
        triangle_and_leaf = {(0, 1), (1, 2), (0, 2), (0, 3)}
        self.assertTrue(verify(4, triangle_and_leaf, {"kind": "odd-cycle", "data": [0, 1, 2]}))
        # All edges, including 2–0, are present. Only the repeated vertex fails.
        self.assertFalse(verify(4, triangle_and_leaf, {"kind": "odd-cycle", "data": [0, 3, 0, 1, 2]}))


if __name__ == "__main__":
    unittest.main()
