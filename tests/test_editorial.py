from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from markdown_editorial_linter.config import EditorialConfig
from markdown_editorial_linter.rules import ReadError, lint_file, lint_source


class EditorialRuleTests(unittest.TestCase):
    def test_sentence_limit_boundary(self) -> None:
        at_limit = "one two three four five six seven eight."
        over_limit = "one two three four five six seven eight nine."
        config = EditorialConfig(max_sentence_words=8)
        clean = lint_source(f"# Title\n\n{at_limit}\n", config)
        self.assertEqual(clean, [])
        findings = lint_source(f"# Title\n\n{over_limit}\n", config)
        self.assertEqual([(item.code, item.line) for item in findings], [("MAX_SENTENCE_WORDS", 3)])
        serialized = json.dumps([{"code": item.code, "line": item.line} for item in findings])
        self.assertNotIn(over_limit, serialized)
        self.assertNotIn("nine", serialized)

    def test_forbidden_phrase_is_case_insensitive_and_ignores_hidden_text(self) -> None:
        source = (
            "---\n"
            "title: Example\n"
            "---\n"
            "# Example\n"
            "\n"
            "<!-- hidden Very Unique phrase -->\n"
            "\n"
            "A Very Unique wording appears here.\n"
        )
        config = EditorialConfig(forbidden_phrases=("very unique",))
        findings = lint_source(source, config)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].code, "FORBIDDEN_PHRASE")
        self.assertEqual(findings[0].line, 8)
        self.assertNotIn("Very Unique wording", json.dumps(findings[0].__dict__))

        upper = lint_source(source, EditorialConfig(forbidden_phrases=("VERY UNIQUE",)))
        self.assertEqual([(item.code, item.line) for item in upper], [("FORBIDDEN_PHRASE", 8)])

    def test_unicode_casefold_expansion_keeps_source_lines(self) -> None:
        for text, phrase in (("Straße", "STRASSE"), ("STRASSE", "Straße")):
            with self.subTest(text=text, phrase=phrase):
                result = lint_source(f"# Header\n\n{text}\n", EditorialConfig(forbidden_phrases=(phrase,)))
                self.assertEqual([(item.code, item.line) for item in result], [("FORBIDDEN_PHRASE", 3)])

    def test_without_rules_there_are_no_findings(self) -> None:
        findings = lint_source("# Title\n\nShort sentence.\n", EditorialConfig())
        self.assertEqual(findings, [])

    def test_failed_file_read_is_not_success(self) -> None:
        config = EditorialConfig(forbidden_phrases=("very unique",), max_sentence_words=8)
        missing = Path("/tmp/markdown-editorial-linter-missing-file.md")
        with self.assertRaises(ReadError):
            lint_file(missing, config)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "broken.md"
            path.write_bytes(b"\xff\xfe not utf-8")
            with self.assertRaises(ReadError):
                lint_file(path, config)


if __name__ == "__main__":
    unittest.main()
