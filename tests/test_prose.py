from __future__ import annotations

import unittest

from markdown_editorial_linter.prose import extract_headings, extract_prose


class ProseExtractionTests(unittest.TestCase):
    def test_frontmatter_comments_code_and_link_targets_keep_file_lines(self) -> None:
        source = (
            "---\n"
            "title: Hidden title phrase\n"
            "description: metadata only\n"
            "---\n"
            "\n"
            "<!--\n"
            "multi-line comment hidden-phrase\n"
            "-->\n"
            "\n"
            "```\n"
            "code block hidden-phrase\n"
            "# not a heading\n"
            "```\n"
            "\n"
            "Visible [kept link text](https://example.test/hidden-phrase) after them.\n"
        )
        view = extract_prose(source)
        self.assertNotIn("Hidden title phrase", view.text)
        self.assertNotIn("hidden-phrase", view.text)
        self.assertIn("kept link text", view.text)
        self.assertIn("after them", view.text)
        index = view.text.find("after them")
        self.assertGreaterEqual(index, 0)
        expected_line = (
            source.splitlines().index(
                "Visible [kept link text](https://example.test/hidden-phrase) after them."
            )
            + 1
        )
        self.assertEqual(view.line_at[index], expected_line)
        self.assertEqual(expected_line, 15)

    def test_utf8_bom_and_crlf_do_not_shift_lines(self) -> None:
        source = (
            "\ufeff---\r\n"
            "title: Hidden\r\n"
            "---\r\n"
            "# Visible title\r\n"
            "\r\n"
            "Body text stays mapped.\r\n"
        )
        view = extract_prose(source)
        self.assertIn("Visible title", view.text)
        self.assertIn("Body text stays mapped.", view.text)
        index = view.text.find("Body text stays mapped.")
        self.assertEqual(view.line_at[index], 6)
        headings = extract_headings(source)
        self.assertEqual([(item.level, item.line) for item in headings], [(1, 4)])

    def test_inline_code_and_hash_in_code_are_not_headings(self) -> None:
        source = (
            "Use `# not-a-heading` and this code:\n"
            "\n"
            "    # indented code heading lookalike\n"
            "\n"
            "# Real heading\n"
        )
        view = extract_prose(source)
        self.assertNotIn("# not-a-heading", view.text)
        self.assertNotIn("indented code heading lookalike", view.text)
        headings = extract_headings(source)
        self.assertEqual([(item.level, item.line) for item in headings], [(1, 5)])

    def test_setext_headings_come_from_the_parser(self) -> None:
        source = "Document title\n==============\n\nSection\n-------\n"
        headings = extract_headings(source)
        self.assertEqual([(item.level, item.line) for item in headings], [(1, 1), (2, 4)])
        view = extract_prose(source)
        self.assertIn("Document title", view.text)
        self.assertIn("Section", view.text)

    def test_visible_link_text_is_checked_and_destination_is_omitted(self) -> None:
        source = "See [visible wording](https://example.test/secret-path) please.\n"
        view = extract_prose(source)
        self.assertIn("visible wording", view.text)
        self.assertNotIn("secret-path", view.text)
        self.assertNotIn("https://example.test", view.text)
        index = view.text.find("visible wording")
        self.assertEqual(view.line_at[index], 1)


if __name__ == "__main__":
    unittest.main()
