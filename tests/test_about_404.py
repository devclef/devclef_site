"""Tests for the About page and the Not found page of the Night theme.

Read the built pages from SITE_NEXT_OUT (falling back to SITE_OUT).
"""
from __future__ import annotations

import unittest

from tests import site_helpers as helpers


def _load(url_path):
    return helpers.parse_html(
        helpers.site_file(url_path).read_text(encoding="utf-8")
    )


def _current_items(doc):
    nav = doc.find("nav")
    if nav is None:
        return []
    return [
        a
        for a in nav.find_all("a")
        if a.attr("aria-current") or "current" in a.classes
    ]


class AboutAndNotFoundTests(unittest.TestCase):
    def test_about_uses_source_and_plain_column(self):
        doc = _load("/about/")
        h1s = doc.find_all("h1")
        self.assertEqual([h.text.strip() for h in h1s], ["About"])

        nav = doc.find("nav")
        self.assertIsNotNone(nav)
        for item in _current_items(doc):
            self.assertIn("about", item.attr("href", "").lower())
        for link in nav.find_all("a"):
            if link.attr("href", "").rstrip("/").endswith("/about"):
                self.assertIn(link, _current_items(doc))

        _, body = helpers.front_matter("content/about.md")
        self.assertEqual(body.strip(), "")
        main = doc.find_by_id("main")
        self.assertIsNotNone(main)
        self.assertEqual(main.text.strip(), "About")
        self.assertIsNone(main.find_by_class("about-body"))

        for name in (
            "post-meta",
            "archive-note",
            "tags",
            "edit",
            "post-nav",
            "chip",
            "chips",
            "projects",
        ):
            self.assertIsNone(main.find_by_class(name), name)
        self.assertEqual(main.find_all("time"), [])
        self.assertEqual(main.find_all("ul"), [])
        for word in ("Older", "Newer", "Edit", "Projects"):
            self.assertNotIn(word, main.text)

    def test_404_shell_and_recovery_link(self):
        doc = _load("/404.html")
        self.assertIsNotNone(doc.find("nav"))
        main = doc.find("main")
        self.assertIsNotNone(main)
        self.assertIsNotNone(doc.find("header") or doc.find("aside"))
        skip = doc.find_by_class("skip-link")
        self.assertIsNotNone(skip)
        self.assertEqual(skip.attr("href"), "#" + main.attr("id"))
        self.assertEqual(_current_items(doc), [])

        h1s = doc.find_all("h1")
        self.assertEqual([h.text.strip() for h in h1s], ["Nothing here."])
        self.assertEqual(len(main.find_all("p")), 1)
        links = [a for a in main.find_all("a") if a.attr("href") == "/"]
        self.assertEqual(len(links), 1)


if __name__ == "__main__":
    unittest.main()
