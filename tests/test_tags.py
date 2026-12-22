"""Post tags live in `[taxonomies] tags` front matter.

Standard library only. Reads the content files; no build is needed.
"""
from __future__ import annotations

import pathlib
import tomllib
import unittest

CONTENT = pathlib.Path(__file__).resolve().parent.parent / "content"


def front_matter(path):
    text = path.read_text(encoding="utf-8")
    parts = text.split("+++", 2)
    if len(parts) < 3 or parts[0].strip():
        raise AssertionError(f"{path}: no TOML front matter")
    return tomllib.loads(parts[1])


class TaxonomyFrontMatter(unittest.TestCase):
    def test_taxonomies_front_matter_and_add_wpa_url(self):
        posts = sorted(
            p for p in CONTENT.rglob("*.md") if p.name != "_index.md"
        )
        self.assertTrue(posts)
        for path in posts:
            rel = path.relative_to(CONTENT)
            fm = front_matter(path)
            self.assertNotIn("tags", fm, f"{rel}: top-level tags")
            self.assertNotIn("Tags", fm, f"{rel}: top-level Tags")
            tax = fm.get("taxonomies")
            if tax is not None:
                self.assertIsInstance(tax, dict, rel)
                self.assertTrue(tax, f"{rel}: empty taxonomies table")
                tags = tax.get("tags")
                self.assertIsInstance(tags, list, f"{rel}: tags not a list")
                self.assertTrue(tags, f"{rel}: empty tags")
                for tag in tags:
                    self.assertIsInstance(tag, str, rel)
                    self.assertTrue(tag.strip(), rel)

        fm = front_matter(CONTENT / "operations" / "add-wpa_supplicant-to-systemd.md")
        self.assertEqual(
            fm["taxonomies"]["tags"], ["network", "systemd", "automation"]
        )
        self.assertEqual(fm["slug"], "add-wpa-supplicant-to-systemd")


if __name__ == "__main__":
    unittest.main()
