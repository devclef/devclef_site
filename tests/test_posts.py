"""Acceptance tests for the Night post page (meta line, body, prose styles).

Read the built pages from SITE_NEXT_OUT (falling back to SITE_OUT). Nothing
here depends on today's date.
"""
from __future__ import annotations

import re
import unittest

from tests import site_helpers as helpers

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
READING_RE = re.compile(r"^(\d+) min read$")


def _load(post):
    return helpers.parse_html(
        helpers.site_file(helpers.expected_url(post)).read_text(encoding="utf-8")
    )


def _article(post):
    doc = _load(post)
    article = doc.find("article", class_="post")
    assert article is not None, f"no article.post in {post['relative_path']}"
    return doc, article


class PostPageTests(unittest.TestCase):
    def test_post_anatomy_and_meta(self):
        posts = helpers.published_posts()
        self.assertTrue(posts)
        topics = helpers.sections()
        for post in posts:
            with self.subTest(post=post["relative_path"]):
                doc, article = _article(post)
                back = article.find("a", class_="back-link")
                self.assertIsNotNone(back)
                self.assertEqual(back.attr("href"), "/")
                self.assertEqual(back.text.strip(), "← All writing")

                meta = article.find(class_="post-meta")
                self.assertIsNotNone(meta)
                time = meta.find("time")
                self.assertIsNotNone(time)
                self.assertRegex(time.text.strip(), DATE_RE)
                self.assertEqual(time.text.strip(), time.attr("datetime"))
                topic = meta.find("a", class_="post-topic")
                self.assertIsNotNone(topic)
                self.assertEqual(
                    topic.text.strip(), topics[post["topic"]]["title"]
                )
                self.assertTrue(
                    topic.attr("href", "").rstrip("/").endswith(post["topic"])
                )

                h1s = article.find_all("h1")
                self.assertEqual(len(h1s), 1)
                self.assertEqual(h1s[0].text.strip(), post["title"])

                body = article.find(class_=["post-body", "prose"])
                self.assertIsNotNone(body)

                main = doc.find("main")
                self.assertIsNotNone(main)
                self.assertEqual(main.find_all(class_="topic-chip"), [])
                self.assertIsNone(main.find(class_="projects"))
                self.assertIsNone(main.find(id="projects"))

    def test_reading_time_is_positive(self):
        for post in helpers.published_posts():
            with self.subTest(post=post["relative_path"]):
                _, article = _article(post)
                meta = article.find(class_="post-meta")
                values = [
                    READING_RE.match(span.text.strip())
                    for span in meta.find_all("span")
                ]
                values = [m for m in values if m]
                self.assertEqual(len(values), 1)
                self.assertGreater(int(values[0].group(1)), 0)

    def test_prose_media_and_css_support(self):
        css = helpers.repo_path("themes/night/static/css/night.css").read_text(
            encoding="utf-8"
        )

        def block(selector):
            pattern = (
                r"(?:^|[},\s])" + re.escape(selector) + r"\s*(?:,[^{}]*)?\{([^}]*)\}"
            )
            return "\n".join(re.findall(pattern, css))

        for selector in (".prose ul", ".prose ol", ".prose blockquote"):
            with self.subTest(selector=selector):
                self.assertIn(selector, css)
        self.assertIn("border-left", block(".prose blockquote"))
        table = block(".prose table")
        self.assertIn("overflow-x: auto", table)
        img = block(".prose img")
        self.assertIn("max-width: 100%", img)
        self.assertIn("height: auto", img)
        self.assertIn(".prose :not(pre) > code", css)
        self.assertIn("font-family", block(".prose :not(pre) > code"))
        self.assertIn("text-decoration: underline", block(".prose a"))


if __name__ == "__main__":
    unittest.main()
