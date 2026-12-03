"""Human messages adapt without changing the machine interface."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from vibe.i18n import LANGUAGES, MESSAGES, choose


ROOT = Path(__file__).resolve().parents[1]
TOPIC = "median-of-medians"


class LocaleTests(unittest.TestCase):
    def cli(self, *args, code=0, extra=None, root=ROOT):
        env = {k: v for k, v in os.environ.items()
               if k not in {"VIBE_RESEARCH_LANG", "LC_ALL", "LC_MESSAGES", "LANG"}}
        env.update(PYTHONUTF8="1")
        env.update(extra or {})
        p = subprocess.run([sys.executable, "-B", "research.py", *args], cwd=root, env=env,
                           text=True, encoding="utf-8", capture_output=True, timeout=12, check=False)
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        return p.stdout, p.stderr

    def test_message_catalog_and_precedence(self):
        from string import Formatter
        for key, labels in MESSAGES.items():
            with self.subTest(key=key):
                self.assertEqual(len(labels), len(LANGUAGES))
                names = [{field for _, field, _, _ in Formatter().parse(label) if field} for label in labels]
                self.assertTrue(all(value == names[0] for value in names))
        env = {"VIBE_RESEARCH_LANG": "es-MX", "LC_ALL": "zh_TW.UTF-8", "LANG": "en_US.UTF-8"}
        self.assertEqual(choose("en", env).language, "en")
        self.assertEqual(choose("auto", env).language, "es")
        self.assertEqual(choose(None, {"LC_MESSAGES": "zh-Hant-HK"}).language, "zh-TW")
        self.assertEqual(choose(None, {"LANG": "es_419.UTF-8"}).language, "es")
        self.assertEqual(choose("zh-Hans", env).language, "en")
        self.assertEqual(choose("xx-YY", env).source, "fallback")
        self.assertEqual(choose(None, {"LC_ALL": "C.UTF-8", "LANG": "es-ES"}).language, "en")

    def test_human_summary_and_fallback_in_fresh_processes(self):
        self.assertIn("結構檢查通過", self.cli("check", extra={"VIBE_RESEARCH_LANG": "zh-Hant-TW"})[0])
        self.assertIn("Comprobación correcta", self.cli("check", extra={"LC_MESSAGES": "es-MX.UTF-8"})[0])
        unknown = self.cli("--lang", "fr-FR", "locale", "--json", extra={"VIBE_RESEARCH_LANG": "es"})[0]
        self.assertEqual(json.loads(unknown), {"language": "en", "source": "fallback"})
        self.assertIn("Check PASS", self.cli("--lang", "fr-FR", "check")[0])
        self.assertIn("no se ejecutó nada", self.cli("--lang", "es", "replay", TOPIC)[0])

    def test_json_and_failure_are_language_neutral(self):
        for args, code in [(("check", TOPIC, "--json"), 0), (("replay", TOPIC, "--json"), 0),
                           (("verify", f"{TOPIC}:C001"), 0), (("gate", f"{TOPIC}:C001", "--json"), 1)]:
            with self.subTest(args=args):
                baseline = self.cli("--lang", "en", *args, code=code)[0]
                for lang in ("es", "zh-TW"):
                    self.assertEqual(self.cli("--lang", lang, *args, code=code)[0], baseline)
        plan = json.loads(self.cli("--lang", "zh-TW", "replay", TOPIC, "--json")[0])
        result = json.loads(self.cli("--lang", "es", "replay", TOPIC, "--json",
                                     "--trusted-host", "--run-reviewed", plan["review_sha256"])[0])
        self.assertEqual(result["stdout_sha256"], plan["expected_stdout"]["sha256"])
        out, err = self.cli("--lang", "zh-TW", "replay", TOPIC, "--json",
                            "--trusted-host", "--run-reviewed", "0" * 64, code=1)
        self.assertEqual(out, "")
        self.assertIn("錯誤：", err)

    def test_scaffold_translates_summary_not_written_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copyfile(ROOT / "research.py", root / "research.py")
            shutil.copytree(ROOT / "vibe", root / "vibe", ignore=shutil.ignore_patterns("__pycache__"))
            question = "¿Esto se puede repetir?"
            result, _ = self.cli("--lang", "es", "scaffold", "nueva", question, root=root)
            self.assertIn("Creado", result)
            topic = root / "research" / "nueva"
            self.assertEqual(json.loads((topic / "claims.json").read_text(encoding="utf-8"))["question"], question)
            self.assertIn("## Question", (topic / "README.md").read_text(encoding="utf-8"))

    def test_environment_record_has_no_private_environment(self):
        sample = "do-not-include-this-local-test-value"
        record, _ = self.cli("environment", extra={"VIBE_TEST_UNRELATED_VARIABLE": sample, "VIBE_RESEARCH_LANG": "es"})
        self.assertNotIn(sample, record)
        self.assertEqual(set(json.loads(record)), {"schema_version", "vibe_research", "os",
                                                   "architecture", "python", "implementation"})


if __name__ == "__main__":
    unittest.main()
