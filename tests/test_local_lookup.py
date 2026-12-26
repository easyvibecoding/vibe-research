"""Offline regressions for private discovery. No live HTTP or imported research code."""

import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from vibe import focus
from vibe import source_cache as sc


class Local(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.base = self.root / "research" / "a"
        self.index = self.root / "output" / "literature-cache" / "index.json"
        self.sources = {
            "one": {
                "version": "arXiv:2101.01234v1",
                "url": "https://arxiv.org/abs/2101.01234v1",
                "locator": "p. 3",
            }
        }
        self.manifest()

    def manifest(self, name="a"):
        base = self.root / "research" / name
        base.mkdir(parents=True, exist_ok=True)
        data = {
            "topic": name,
            "question": "繁體研究問題？" * 120,
            "sources": self.sources,
            "claims": [
                {
                    "id": name + ":" + i,
                    "statement": "有範圍限制" * 160,
                    "kind": "counterexample",
                    "scope": "例",
                    "evidence": ["one"],
                }
                for i in ("C045", "C0450")
            ],
        }
        (base / "claims.json").write_text(json.dumps(data))

    def cli(self, *args, code=0):
        repo = Path(__file__).resolve().parents[1]
        if not (self.root / "research.py").exists():
            shutil.copyfile(repo / "research.py", self.root / "research.py")
            shutil.copytree(repo / "vibe", self.root / "vibe", ignore=shutil.ignore_patterns("__pycache__"))
        r = subprocess.run(
            [sys.executable, "-B", "research.py", *args],
            check=False,
            cwd=self.root,
            capture_output=True,
            timeout=10,
        )
        self.assertEqual(r.returncode, code, r.stderr)
        self.assertNotIn(b"Traceback", r.stderr)
        return r.stdout

    def search(self, q, **kwargs):
        return focus.focus(self.root, "a", query=q, **kwargs)

    def test_byte_limit_and_exact_identifier(self):
        (self.base / "old.md").write_text("誤中XC045 C0459\n# G11320\n原文\n# G1132 測試\n舊C045例")
        for budget in (1000, 1001, 1700, 12000, 40000):
            raw = self.cli("focus", "a", "--bytes", str(budget), "--query", "c045")
            self.assertLessEqual(len(raw), budget)
            data = json.loads(raw)
            self.assertEqual(data["matches_total"], 2)
            self.assertEqual(data["matches"][0]["id_or_heading"], "a:C045")
            self.assertEqual(data["omitted_matches"] + len(data["matches"]), 2)
        self.assertEqual(self.search("G1132")["matches_total"], 1)
        self.cli("focus", "a", "--query", "x " * 13, code=1)
        self.cli("focus", "a", "--bytes", "999", code=1)

    def test_cjk_incremental_removal_related_and_rebuild(self):
        self.manifest("b")
        p = self.base / "notes.md"
        p.write_text("# 乙\n界限\n", encoding="utf-8")
        other = self.base.parent / "b" / "notes.md"
        other.write_text("界限 PR12", encoding="utf-8")
        self.assertEqual(self.search("界")["matches_total"], 1)
        result = self.search("界限", related=["b", "b"])
        self.assertEqual([r["lines"] for r in result["matches"]], [[1, 2], [1, 1]])
        self.assertEqual(self.search("界限", related=["b"])["changed_files"], 0)
        before = p.stat()
        p.write_text("# 乙\n替換\n", encoding="utf-8")
        os.utime(p, ns=(before.st_atime_ns, before.st_mtime_ns))
        self.assertEqual(self.search("界限")["matches_total"], 0)
        self.assertEqual(self.search("替換")["matches_total"], 1)
        p.unlink()
        self.assertEqual(self.search("替換")["matches_total"], 0)
        self.assertEqual(self.search("b:C045", related=["b"])["matches_total"], 1)
        next((self.root / "output" / "research-index").glob("*.sqlite3")).unlink()
        rebuilt = self.search("PR12", related=["b"])
        self.assertEqual(rebuilt["changed_files"], 3)
        self.assertEqual(rebuilt["matches_total"], 1)

    def test_frontier_and_attempts(self):
        d = self.base / "rounds"
        d.mkdir()
        for rid in ("R999", "R1000"):
            goal = {"question": "問" * 300, "scope": "限" * 300, "stop_condition": "停" * 300}
            row = {
                "id": "a:" + rid,
                "previous": None,
                "goal": goal,
                "next": goal,
                "claims": [],
                "attempts": [
                    {"method": "方法", "scope": "這裡", "finding": "沒完成", "stop_reason": "timeout 124"}
                ],
                "outcome": {"status": "unresolved", "summary": "未知" * 300},
            }
            (d / (rid + ".json")).write_text(json.dumps(row))
        b = self.cli("focus", "a", "--bytes", "1000")
        self.assertLessEqual(len(b), 1000)
        self.assertEqual(json.loads(b)["frontier"][0]["id"], "a:R1000")
        self.assertFalse((self.root / "output").exists())
        r = self.search("timeout 124", kind="attempt")
        self.assertEqual(r["matches_total"], 2)
        self.assertIn("timeout 124", r["matches"][0]["preview"])
        self.assertTrue(r["lookup_only"])
        (d / "R999.json").write_text("[]")
        bad = json.loads(self.cli("focus", "a", "--query", "timeout", code=1))
        self.assertGreater(bad["read_errors"], 0)
        self.assertEqual(bad["matches_total"], 1)
        self.assertIn("R999.json", bad["first_error"])

    def test_source_lookup_works_offline(self):
        row = self.search("2101.01234", kind="source")["matches"][0]
        self.assertEqual(row["id_or_heading"], "one")
        self.assertIn("p. 3", row["preview"])
        self.assertFalse(self.index.exists())

    def test_fts_fallback_then_restore(self):
        real = sqlite3.connect

        class NoFTS(sqlite3.Connection):
            def execute(self, sql, *args):
                if "temp.probe" in sql:
                    raise sqlite3.OperationalError("no trigram")
                return super().execute(sql, *args)

        self.search("C045")
        (self.base / "paper.md").write_text('正文混合 "quoted"')
        with patch.object(
            focus.sqlite3, "connect", side_effect=lambda *a, **kw: real(*a, factory=NoFTS, **kw)
        ):
            self.assertEqual(self.search("正文混")["retrieval"], "exact-scan")
        self.assertEqual(self.search('"quoted"')["matches_total"], 1)

    def test_missing_or_malformed(self):
        self.cli("focus", "a", "--query", "G1132", "--related", "../oops", code=1)
        (self.base / "claims.json").write_text("[]")
        for cmd in ("source-cache", "focus"):
            self.cli(cmd, "a", code=1)
        (self.base / "claims.json").unlink()
        self.cli("focus", "a", code=1)

    def test_no_implicit_network(self):
        self.sources["unversioned"] = {**self.sources["one"], "url": "https://arxiv.org/abs/2101.01234"}
        self.sources["other"] = {**self.sources["one"], "url": "https://example.org/file.pdf"}
        self.manifest()
        with patch.object(sc, "_download", side_effect=AssertionError):
            r = sc.cache(self.root, "a")
            self.assertEqual(r["stats"]["missing"], 1)
            self.assertEqual(r["stats"]["unsupported"], 2)
            self.assertFalse(r["network_allowed"])
            self.assertEqual(sc.cache(self.root, "a", "other", True)["stats"]["unsupported"], 1)
        self.cli("source-cache", "a", "--id", "one", code=1)
        self.cli("source-cache", "a", "--fe", code=2)
        self.cli("source-cache", "a", "--id", "absent", code=1)
        self.sources["one"]["version"] = "arXiv:2101.01234v2"
        self.manifest()
        self.cli("source-cache", "a", "--id", "one", code=1)
        del self.sources["one"]["locator"]
        self.manifest()
        self.cli("source-cache", "a", "--id", "one", code=1)

    def test_concurrent_processes_share_one_download(self):
        self.sources["alias"] = {
            **self.sources["one"],
            "locator": "p. 5",
            "url": "https://arxiv.org/pdf/2101.01234v1.pdf#page=5",
        }
        self.manifest()
        self.manifest("b")
        code = """
import sys,time
from pathlib import Path
from vibe import source_cache as s
root=Path(sys.argv[1])
def fetch(url,p):
    with (root/'calls').open('a') as f:f.write(url+'\\n')
    time.sleep(.04)
    p.write_bytes(b'%PDF-fixture')
s._download=fetch
s._extract=lambda p,t:t.write_bytes(b'hello')
r=s.cache(root,sys.argv[2],fetch=True)
assert r['sources'][0]['status']=='cached'
"""
        workers = [
            subprocess.Popen(
                [sys.executable, "-B", "-c", code, str(self.root), t], cwd=Path(__file__).resolve().parents[1]
            )
            for t in ("a", "b", "a", "b")
        ]
        self.assertEqual([p.wait(timeout=10) for p in workers], [0] * 4)
        self.assertEqual(
            (self.root / "calls").read_text().splitlines(), ["https://arxiv.org/pdf/2101.01234v1"]
        )
        row = json.loads(self.index.read_text())["papers"]["2101.01234v1"]
        self.assertEqual(len(row["references"]), 4)
        self.assertEqual(len(row["text_sha256"]), 64)
        with patch.object(sc, "_download", side_effect=AssertionError):
            before = self.index.stat().st_mtime_ns
            r = sc.cache(self.root, "b", fetch=True)
            self.assertEqual(self.index.stat().st_mtime_ns, before)
            self.assertEqual(r["stats"]["hits"], 1)
            self.assertEqual(r["sources"][0]["references"][1]["locator"], "p. 5")

    def test_drift_and_redownload_do_not_repin(self):
        with (
            patch.object(sc, "_download", side_effect=lambda url, p: p.write_bytes(b"original")),
            patch.object(sc, "_extract", side_effect=lambda p, t: t.write_bytes(b"text")),
        ):
            original = sc.cache(self.root, "a", fetch=True)["sources"][0]
        pdf = self.root / original["pdf"]
        txt = self.root / original["text"]
        txt.write_bytes(b"edited")
        self.assertEqual(sc.cache(self.root, "a", fetch=True)["sources"][0]["status"], "text_hash_mismatch")
        self.assertEqual(txt.read_bytes(), b"edited")
        txt.write_bytes(b"text")
        pdf.write_bytes(b"drift")
        self.assertEqual(sc.cache(self.root, "a", fetch=True)["sources"][0]["status"], "hash_mismatch")
        pdf.unlink()
        with patch.object(sc, "_download", side_effect=lambda url, p: p.write_bytes(b"replacement")):
            self.assertEqual(sc.cache(self.root, "a", fetch=True)["stats"]["invalid"], 1)
        self.assertFalse(pdf.exists())
        self.assertEqual(
            json.loads(self.index.read_text())["papers"]["2101.01234v1"]["sha256"], original["sha256"]
        )

    def test_explicit_errors_and_text_recovery(self):
        with patch.object(sc, "_download", side_effect=OSError("offline")):
            item = sc.cache(self.root, "a", fetch=True)["sources"][0]
            self.assertEqual(item["error"], "offline")
        with (
            patch.object(sc, "_download", side_effect=lambda url, p: p.write_bytes(b"one")),
            patch.object(sc, "_extract", return_value=False),
        ):
            self.assertEqual(sc.cache(self.root, "a", fetch=True)["sources"][0]["status"], "text_unavailable")
        with patch.object(sc, "_extract", side_effect=lambda p, t: t.write_bytes(b"two")):
            self.assertEqual(sc.cache(self.root, "a")["sources"][0]["status"], "cached")
        self.index.write_text("[]")
        self.cli("source-cache", "a", code=1)

    def test_symlinks_are_not_followed(self):
        (self.base / "leak.md").symlink_to(self.base / "claims.json")
        self.assertTrue(self.search("C045")["read_errors"])
        self.index.parent.mkdir()
        (self.index.parent / "arxiv").symlink_to(self.base)
        self.cli("source-cache", "a", code=1)
        self.assertFalse((self.base / "2101.01234v1").exists())
