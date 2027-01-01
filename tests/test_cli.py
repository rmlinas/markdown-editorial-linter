from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _run(args: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    return subprocess.run(
        [sys.executable, "-m", "markdown_editorial_linter.cli", *args],
        cwd=cwd or ROOT,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )


class CliTests(unittest.TestCase):
    def test_example_json_is_deterministic_and_file_is_unchanged(self) -> None:
        article = ROOT / "examples" / "article.md"
        rules = ROOT / "examples" / "rules.yml"
        before = hashlib.sha256(article.read_bytes()).hexdigest()
        first = _run([str(article), "--config", str(rules), "--format", "json"])
        second = _run([str(article), "--config", str(rules), "--format", "json"])
        after = hashlib.sha256(article.read_bytes()).hexdigest()
        self.assertEqual(first.returncode, 1)
        self.assertEqual(second.returncode, 1)
        self.assertEqual(first.stdout, second.stdout)
        self.assertEqual(before, after)
        payload = json.loads(first.stdout)
        codes = [item["code"] for item in payload["findings"]]
        self.assertIn("FORBIDDEN_PHRASE", codes)
        self.assertIn("MAX_SENTENCE_WORDS", codes)
        self.assertIn("HEADING_SKIP", codes)
        self.assertNotIn("very unique reminder", first.stdout)
        self.assertEqual(
            payload["findings"],
            sorted(payload["findings"], key=lambda item: (item["line"], item["code"])),
        )

    def test_clean_file_without_config_exits_zero(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "clean.md"
            path.write_text("# Title\n\nShort sentence.\n", encoding="utf-8")
            result = _run([str(path), "--format", "json"])
            self.assertEqual(result.returncode, 0)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["findings"], [])

    def test_missing_file_and_invalid_config_exit_two(self) -> None:
        missing = _run(["/tmp/markdown-editorial-linter-missing.md", "--format", "text"])
        self.assertEqual(missing.returncode, 2)
        with tempfile.TemporaryDirectory() as directory:
            article = Path(directory) / "article.md"
            article.write_text("# Title\n", encoding="utf-8")
            config = Path(directory) / "rules.yml"
            config.write_text("editorial:\n  max_sentence_words: true\n", encoding="utf-8")
            result = _run([str(article), "--config", str(config), "--format", "json"])
            self.assertEqual(result.returncode, 2)
            self.assertEqual(article.read_text(encoding="utf-8"), "# Title\n")

    def test_non_string_yaml_keys_exit_two_without_traceback(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            article = Path(directory) / "article.md"
            article.write_text("# Title\n", encoding="utf-8")
            config = Path(directory) / "rules.yml"
            for rules in ("1: true\nfoo: false\n", "editorial:\n  true: false\n  foo: 1\n"):
                with self.subTest(rules=rules):
                    config.write_text(rules, encoding="utf-8")
                    result = _run([str(article), "--config", str(config), "--format", "json"])
                    self.assertEqual(result.returncode, 2)
                    self.assertNotIn("Traceback", result.stderr)
                    self.assertEqual(result.stdout, "")

    def test_text_format_lists_code_and_line(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            article = Path(directory) / "article.md"
            article.write_text("# Title\n\nA very unique line.\n", encoding="utf-8")
            config = Path(directory) / "rules.yml"
            config.write_text(
                "editorial:\n  forbidden_phrases:\n    - very unique\n",
                encoding="utf-8",
            )
            result = _run([str(article), "--config", str(config), "--format", "text"])
            self.assertEqual(result.returncode, 1)
            self.assertIn("FORBIDDEN_PHRASE", result.stdout)
            self.assertIn(":3:", result.stdout)
            self.assertNotIn("very unique line", result.stdout)


if __name__ == "__main__":
    unittest.main()
