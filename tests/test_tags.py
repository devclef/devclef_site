"""Post tags live in `[taxonomies] tags` front matter.

Standard library only. Reads the content files; no build is needed.
"""
from __future__ import annotations

import pathlib
import tomllib
import unittest
from urllib.parse import unquote, urlsplit

from tests import site_helpers as helpers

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


def _load(url):
    return helpers.parse_html(
        helpers.site_file(url).read_text(encoding="utf-8")
    )


def _tag_from_href(href):
    path = unquote(urlsplit(href or "").path).strip("/")
    parts = path.split("/")
    return parts[1] if len(parts) == 2 and parts[0] == "tags" else None


def _all_tags():
    return {t for post in helpers.posts() for t in post["tags"]}


# The tags the site had when the tag pages were built. New posts may add tags
# and raise counts; none of these may disappear or shrink.
R7_2 = {
    "automation": 4, "configuration": 6, "dogecoin": 1, "elasticsearch": 5,
    "fat32": 1, "fdisk": 1, "fedora": 1, "gaming": 1, "garmin": 1,
    "logrotate": 1, "logstash": 6, "network": 1, "pelican": 1, "python": 4,
    "rabbitmq": 1, "rpi": 1, "ruby": 2, "scripting": 1, "systemd": 1,
    "tools": 1, "triage": 2, "unetbootin": 1, "varnish": 1,
}


class TagPages(unittest.TestCase):
    def test_tag_index_exact_set_and_counts(self):
        expected = helpers.published_tags()
        self.assertTrue(expected)
        doc = _load("/tags/")
        h1s = doc.find_all("h1")
        self.assertEqual([h.text.strip() for h in h1s], ["Tags"])
        found = []
        for link in doc.find_all_by_class("tag-term"):
            tag = _tag_from_href(link.attr("href"))
            self.assertIsNotNone(tag, link.attr("href"))
            count = int(link.find_by_class("tag-count").text.strip())
            self.assertEqual(link.text.strip(), f"#{tag} {count}")
            found.append((tag, count))
        self.assertEqual(found, list(expected.items()))
        self.assertEqual(len(R7_2), 23)
        counts = dict(found)
        for tag, minimum in R7_2.items():
            with self.subTest(tag=tag):
                self.assertGreaterEqual(counts.get(tag, 0), minimum)

    def test_tag_pages_rows_and_structure(self):
        for tag in helpers.published_tags():
            with self.subTest(tag=tag):
                doc = _load(f"/tags/{tag}/")
                self.assertEqual(
                    [h.text.strip() for h in doc.find_all("h1")], [f"#{tag}"]
                )
                posts = helpers.posts_for_tag(tag)
                rows = doc.find_all_by_class("post-row")
                self.assertEqual(len(rows), len(posts))
                found = {
                    unquote(urlsplit(
                        r.find_by_class("post-title").attr("href")
                    ).path)
                    for r in rows
                }
                expected = {helpers.expected_url(p) for p in posts}
                self.assertEqual(found, expected)
                groups = doc.find_all_by_class("year-group")
                self.assertEqual(
                    [g.find_by_class("year-number").text.strip() for g in groups],
                    [str(y) for y in helpers.year_groups(posts)],
                )
                for group in groups:
                    self.assertIsNotNone(group.find_by_class("year-count"))
                    self.assertTrue(group.find_all_by_class("post-row"))
                for row in rows:
                    for cls in ("post-date", "post-title", "post-topic"):
                        self.assertIsNotNone(row.find_by_class(cls), cls)
                nav = doc.find("nav")
                current = [
                    a for a in nav.find_all("a")
                    if a.attr("aria-current") == "page"
                ]
                self.assertEqual(
                    [a.text.strip().lower() for a in current], ["writing"]
                )

    def test_draft_only_tags_absent_and_no_topic_ui(self):
        draft_only = _all_tags() - set(helpers.published_tags())
        self.assertTrue(draft_only)
        index = _load("/tags/")
        index_hrefs = [
            a.attr("href") for a in index.find_all("a") if a.attr("href")
        ]
        index_text = index.text
        for tag in draft_only:
            with self.subTest(tag=tag):
                self.assertFalse(helpers.site_file(f"/tags/{tag}/").exists())
                self.assertFalse(
                    any(_tag_from_href(h) == tag for h in index_hrefs)
                )
                self.assertNotIn(f"#{tag}", index_text)
        for tag in helpers.published_tags():
            with self.subTest(page=tag):
                doc = _load(f"/tags/{tag}/")
                self.assertEqual(doc.find_all_by_class("topic-chip"), [])
                self.assertEqual(doc.find_all_by_class("topic-chips"), [])
                self.assertIsNone(doc.find_by_class("projects"))
                self.assertIsNone(doc.find_by_id("projects"))


if __name__ == "__main__":
    unittest.main()
