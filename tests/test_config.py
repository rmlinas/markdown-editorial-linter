from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from markdown_editorial_linter.config import ConfigError, load_config, parse_config_mapping


class ConfigTests(unittest.TestCase):
    def test_missing_configuration_disables_all_rules(self) -> None:
        config = load_config(None)
        self.assertEqual(config.forbidden_phrases, ())
        self.assertIsNone(config.max_sentence_words)
        self.assertFalse(config.require_single_h1)
        self.assertFalse(config.no_heading_skips)

    def test_editorial_section_loads_supported_keys(self) -> None:
        config = parse_config_mapping(
            {
                "editorial": {
                    "forbidden_phrases": ["very unique"],
                    "max_sentence_words": 12,
                    "require_single_h1": True,
                    "no_heading_skips": True,
                }
            }
        )
        self.assertEqual(config.forbidden_phrases, ("very unique",))
        self.assertEqual(config.max_sentence_words, 12)
        self.assertTrue(config.require_single_h1)
        self.assertTrue(config.no_heading_skips)

    def test_unspecified_rules_stay_disabled(self) -> None:
        config = parse_config_mapping({"editorial": {}})
        self.assertEqual(config.forbidden_phrases, ())
        self.assertIsNone(config.max_sentence_words)
        self.assertFalse(config.require_single_h1)
        self.assertFalse(config.no_heading_skips)

    def test_invalid_values_are_rejected(self) -> None:
        cases = [
            {"editorial": {"max_sentence_words": 0}},
            {"editorial": {"max_sentence_words": True}},
            {"editorial": {"forbidden_phrases": [""]}},
            {"editorial": {"forbidden_phrases": ["   "]}},
            {"editorial": {"unknown": 1}},
            {"editorial": {"require_single_h1": "yes"}},
            {"editorial": {"no_heading_skips": 1}},
            {"other": {}},
        ]
        for data in cases:
            with self.subTest(data=data), self.assertRaises(ConfigError):
                parse_config_mapping(data)

    def test_yaml_file_is_loaded_safely(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rules.yml"
            path.write_text(
                "editorial:\n"
                "  forbidden_phrases:\n"
                "    - very unique\n"
                "  max_sentence_words: 8\n",
                encoding="utf-8",
            )
            config = load_config(path)
            self.assertEqual(config.forbidden_phrases, ("very unique",))
            self.assertEqual(config.max_sentence_words, 8)

    def test_unsafe_yaml_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rules.yml"
            path.write_text("!!python/object/apply:os.system ['true']\n", encoding="utf-8")
            with self.assertRaises(ConfigError):
                load_config(path)


if __name__ == "__main__":
    unittest.main()
