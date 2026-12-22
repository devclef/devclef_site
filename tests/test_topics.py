"""Acceptance tests for the Night topic pages (/code/, /operations/, ...).

Read the built pages from SITE_NEXT_OUT (falling back to SITE_OUT) and derive
the expected rows and counts from the source content. Nothing here depends on
today's date.
"""
from __future__ import annotations

import unittest
from urllib.parse import unquote, urlsplit

from tests import site_helpers as helpers


def _load(topic):
    return helpers.parse_html(
        helpers.site_file(f"/{topic}/").read_text(encoding="utf-8")
    )


def _published_topics():
    return [t for t in helpers.topic_sections() if helpers.posts_for_topic(t)]


def _path(href):
    return unquote(urlsplit(href or "").path or "/")


class TopicPageTests(unittest.TestCase):
    def test_topic_title_description_and_rows(self):
        for topic in _published_topics():
            with self.subTest(topic=topic):
                meta = helpers.sections()[topic]
                doc = _load(topic)
                h1s = doc.find_all("h1")
                self.assertEqual(len(h1s), 1)
                self.assertEqual(h1s[0].text.strip(), meta["title"])
                description = doc.find_by_class("topic-description")
                self.assertIsNotNone(description)
                self.assertEqual(description.text.strip(), meta["description"])
                rows = doc.find_all_by_class("post-row")
                posts = helpers.posts_for_topic(topic)
                self.assertEqual(len(rows), len(posts))
                expected = {
                    helpers.expected_url(p).replace("_", "-") for p in posts
                }
                found = {
                    _path(row.find_by_class("post-title").attr("href"))
                    for row in rows
                }
                self.assertEqual(found, expected)

    def test_topic_chips_and_current_topic(self):
        published = _published_topics()
        sections = helpers.sections()
        for topic in published:
            with self.subTest(topic=topic):
                doc = _load(topic)
                chips = doc.find_all_by_class("topic-chip")
                names = [
                    (c.find_by_class("topic-name").text.strip()
                     if c.find_by_class("topic-name") else "All")
                    for c in chips
                ]
                self.assertEqual(names[0], "All")
                self.assertEqual(
                    sorted(names[1:]),
                    sorted(sections[t]["title"] for t in published),
                )
                current = [c for c in chips if c.attr("aria-current") == "page"]
                self.assertEqual(len(current), 1)
                self.assertTrue(current[0].has_class("is-current"))
                self.assertEqual(
                    current[0].find_by_class("topic-name").text.strip(),
                    sections[topic]["title"],
                )
                self.assertEqual(_path(current[0].attr("href")), f"/{topic}/")
                counts = {
                    c.find_by_class("topic-name").text.strip():
                        c.find_by_class("topic-count").text.strip()
                    for c in chips if c.find_by_class("topic-name")
                }
                for t in published:
                    self.assertEqual(
                        counts[sections[t]["title"]],
                        str(len(helpers.posts_for_topic(t))),
                    )

    def test_reef_tank_empty_and_unlisted(self):
        self.assertEqual(helpers.posts_for_topic("reef-tank"), [])
        doc = _load("reef-tank")
        self.assertEqual(doc.find_all_by_class("post-row"), [])
        self.assertEqual(doc.find_all_by_class("year-group"), [])
        title = helpers.sections()["reef-tank"]["title"]
        for topic in _published_topics():
            page = _load(topic)
            hrefs = [_path(c.attr("href")) for c in page.find_all_by_class("topic-chip")]
            self.assertNotIn("/reef-tank/", hrefs)
            self.assertNotIn(title, [
                c.find_by_class("topic-name").text.strip()
                for c in page.find_all_by_class("topic-chip")
                if c.find_by_class("topic-name")
            ])
        # The home page does not list it either.
        home = helpers.parse_html(
            helpers.site_file("/").read_text(encoding="utf-8")
        )
        hrefs = [_path(a.attr("href")) for a in home.find_all("a")]
        self.assertNotIn("/reef-tank/", hrefs)

    def test_topic_pages_have_no_projects_or_pagination(self):
        for topic in helpers.topic_sections():
            with self.subTest(topic=topic):
                doc = _load(topic)
                self.assertIsNone(doc.find_by_id("projects"))
                self.assertEqual(doc.find_all_by_class("project"), [])
                self.assertEqual(doc.find_all_by_class("project-list"), [])
                self.assertEqual(doc.find_all_by_class("pagination"), [])
                for link in doc.find_all("link"):
                    self.assertNotIn(link.attr("rel"), ("next", "prev"))
                for a in doc.find_all("a"):
                    self.assertNotIn(a.attr("rel"), ("next", "prev"))
                    self.assertNotIn("/page/", _path(a.attr("href")))

    def test_shared_section_front_matter_is_preserved(self):
        for topic in helpers.topic_sections():
            with self.subTest(topic=topic):
                data, _ = helpers.front_matter(
                    helpers.repo_path(f"content/{topic}/_index.md")
                )
                self.assertEqual(data.get("template"), "section.html")
                self.assertEqual(data.get("sort_by"), "date")
                self.assertIn("paginate_by", data)
                if topic in ("reef-tank", "tuba"):
                    self.assertIs(data.get("transparent"), True)
        # No draft post may show on any topic page.
        for post in helpers.posts():
            if not post["draft"]:
                continue
            with self.subTest(draft=post["relative_path"]):
                url = helpers.expected_url(post).replace("_", "-")
                for topic in helpers.topic_sections():
                    doc = _load(topic)
                    hrefs = [_path(a.attr("href")) for a in doc.find_all("a")]
                    self.assertNotIn(url, hrefs)


if __name__ == "__main__":
    unittest.main()
