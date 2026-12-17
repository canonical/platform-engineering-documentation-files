"""Unit tests for scripts/conf_section_map.json.

The map's ``line_anchor`` values are copied verbatim into the analysis report and
used by the ``update-conf-py`` agent to locate the edit target in the template.
A stale anchor sends the agent to the wrong place (or nowhere), so the anchors are
validated here rather than trusted.

An anchor is allowed to match several lines: an ``{% if %}``/``{% else %}``
fallback pair legitimately defines the same key twice. Uniqueness is therefore
*per line*, not per anchor -- every matching line must belong to that one key and
no line may be claimed by another key's anchor.

Run with: python3 -m unittest discover -s tests -v
"""

import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import analyze_conf_diff as acd  # noqa: E402

SECTION_MAP_PATH = REPO_ROOT / "scripts" / "conf_section_map.json"


class ConfSectionMapTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.map_data = json.loads(SECTION_MAP_PATH.read_text(encoding="utf-8"))
        cls.sections = cls.map_data["sections"]
        cls.template_text = (REPO_ROOT / cls.map_data["template_path"]).read_text(
            encoding="utf-8"
        )
        cls.template_lines = cls.template_text.splitlines()

    def matching_lines(self, anchor: str) -> list[int]:
        return [
            index for index, line in enumerate(self.template_lines, start=1) if anchor in line
        ]

    def test_map_entries_are_well_formed(self):
        self.assertTrue(self.sections, "section map has no entries")
        for key, section in self.sections.items():
            with self.subTest(key=key):
                for field in ("jinja_section", "line_anchor", "type"):
                    self.assertIn(field, section)
                self.assertTrue(section["line_anchor"].strip(), "empty line_anchor")

    def test_every_anchor_matches_at_least_one_line(self):
        for key, section in self.sections.items():
            with self.subTest(key=key, anchor=section["line_anchor"]):
                self.assertTrue(
                    self.matching_lines(section["line_anchor"]),
                    f"{key}: anchor {section['line_anchor']!r} matches no line in "
                    f"{self.map_data['template_path']}",
                )

    def test_no_line_is_claimed_by_two_keys(self):
        claims: dict[int, list[str]] = {}
        for key, section in self.sections.items():
            for index in self.matching_lines(section["line_anchor"]):
                claims.setdefault(index, []).append(key)

        contested = {index: sorted(keys) for index, keys in claims.items() if len(keys) > 1}
        self.assertEqual(
            contested,
            {},
            "template lines matched by more than one key's anchor: "
            + "; ".join(f"line {index}: {keys}" for index, keys in contested.items()),
        )

    def test_anchor_match_counts_agree_with_analyzer(self):
        # enrich() reports how many lines each anchor hits so the agent need not
        # infer it; that count must come from the template, not a constant.
        for key, section in self.sections.items():
            with self.subTest(key=key):
                self.assertEqual(
                    acd._count_anchor_matches(self.template_text, section["line_anchor"]),
                    len(self.matching_lines(section["line_anchor"])),
                )


if __name__ == "__main__":
    unittest.main()
