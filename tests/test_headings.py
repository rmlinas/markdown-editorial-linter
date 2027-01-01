from __future__ import annotations

import unittest

from markdown_editorial_linter.config import EditorialConfig
from markdown_editorial_linter.headings import lint_headings
from markdown_editorial_linter.prose import extract_headings


class HeadingRuleTests(unittest.TestCase):
    def test_skip_is_reported_only_when_level_increases_by_more_than_one(self) -> None:
        config = EditorialConfig(no_heading_skips=True)
        skipped = lint_headings("# Title\n\n### Nested\n", config)
        self.assertEqual([(item.code, item.line) for item in skipped], [("HEADING_SKIP", 3)])
        descent = lint_headings("### Nested\n\n# Title\n", config)
        self.assertEqual(descent, [])

    def test_setext_headings_are_checked(self) -> None:
        source = "Title\n=====\n\nSection\n-------\n"
        self.assertEqual(
            [(item.level, item.line) for item in extract_headings(source)],
            [(1, 1), (2, 4)],
        )
        findings = lint_headings(
            "Title\n=====\n\n### Nested\n",
            EditorialConfig(no_heading_skips=True),
        )
        self.assertEqual([(item.code, item.line) for item in findings], [("HEADING_SKIP", 4)])

    def test_empty_file_and_two_h1_headings(self) -> None:
        config = EditorialConfig(require_single_h1=True)
        empty = lint_headings("", config)
        self.assertEqual([(item.code, item.line) for item in empty], [("MISSING_H1", 1)])
        extra = lint_headings("# One\n\n# Two\n", config)
        self.assertEqual([(item.code, item.line) for item in extra], [("EXTRA_H1", 3)])

    def test_disabled_heading_rules_produce_no_findings(self) -> None:
        source = "### Nested\n\n# Extra\n\n# Another\n"
        self.assertEqual(lint_headings(source, EditorialConfig()), [])
        self.assertEqual(
            lint_headings(source, EditorialConfig(require_single_h1=False, no_heading_skips=False)),
            [],
        )


if __name__ == "__main__":
    unittest.main()
