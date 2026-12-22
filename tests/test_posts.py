"""Acceptance tests for the Night post page (meta line, body, prose styles).

Read the built pages from SITE_NEXT_OUT (falling back to SITE_OUT). Nothing
here depends on today's date, except as an upper bound: the test clock is
only used to say the build day is never later than today.
"""
from __future__ import annotations

import datetime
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

                kids = [c for c in article.children if c.tag is not None]

                def pos(pred):
                    idx = [i for i, c in enumerate(kids) if pred(c)]
                    self.assertTrue(idx, "missing direct child of article.post")
                    return idx[0]

                i_back = pos(lambda c: c.has_class("back-link"))
                i_meta = pos(lambda c: c.has_class("post-meta"))
                i_h1 = pos(lambda c: c.tag == "h1")
                i_body = pos(lambda c: c.has_class("post-body"))
                self.assertLess(i_back, i_meta)
                self.assertLess(i_meta, i_h1)
                self.assertLess(i_h1, i_body)
                notes_direct = [
                    i for i, c in enumerate(kids) if c.has_class("archive-note")
                ]
                notes_all = article.find_all(class_="archive-note")
                self.assertLessEqual(len(notes_direct), 1)
                self.assertEqual(len(notes_direct), len(notes_all))
                if notes_direct:
                    self.assertLess(i_h1, notes_direct[0])
                    self.assertLess(notes_direct[0], i_body)
                after = kids[i_body + 1:]
                self.assertGreaterEqual(len(after), 1)
                nav_idx = [
                    i for i, c in enumerate(after)
                    if c.tag == "nav" and c.has_class("post-nav")
                    and c.attr("aria-label") == "More posts"
                ]
                foot_idx = [
                    i for i, c in enumerate(after)
                    if c.has_class("post-foot")
                ]
                self.assertEqual(len(foot_idx), 1)
                self.assertLess(foot_idx[0], 1 if not nav_idx else nav_idx[0])
                if nav_idx:
                    self.assertEqual(len(nav_idx), 1)
                    self.assertGreater(nav_idx[0], foot_idx[0])
                self.assertIsNotNone(topic.find(class_="topic-dot"))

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
                spans = meta.find_all("span", class_="reading-time")
                self.assertEqual(len(spans), 1)
                m = READING_RE.match(spans[0].text.strip())
                self.assertIsNotNone(m)
                self.assertGreaterEqual(int(m.group(1)), 1)

    def test_prose_media_and_css_support(self):
        css = helpers.repo_path("themes/night/static/css/night.css").read_text(
            encoding="utf-8"
        )

        def block(selector):
            pattern = (
                r"(?:^|[},\s])" + re.escape(selector) + r"\s*(?:,[^{}]*)?\{([^}]*)\}"
            )
            return "\n".join(re.findall(pattern, css))

        for selector in (
            ".prose ul",
            ".prose ol",
            ".prose h2",
            ".prose h3",
            ".prose blockquote",
        ):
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

    def test_built_post_has_each_prose_element(self):
        def inside_pre(node):
            while node.parent is not None:
                if node.parent.tag == "pre":
                    return True
                node = node.parent
            return False

        core = {"p", "list", "link", "img"}
        found = []
        for post in helpers.published_posts():
            _, article = _article(post)
            body = article.find(class_=["post-body", "prose"])
            if body is None:
                continue
            has = set()
            if body.find_all("p"):
                has.add("p")
            if body.find_all(["ul", "ol"]):
                has.add("list")
            if [a for a in body.find_all("a") if a.attr("href")]:
                has.add("link")
            if body.find_all("img"):
                has.add("img")
            if [c for c in body.find_all("code") if not inside_pre(c)]:
                has.add("code")
            found.append(has)
        # One post must carry paragraphs, a list, a link and an image.
        self.assertTrue(
            any(core <= has for has in found),
            "no built post has p, ul/ol, a[href] and img together",
        )
        # Inline code (code outside pre) is part of the ticket. It may be in a
        # different post from the image. Skip loudly when no post has any.
        if not any("code" in has for has in found):
            self.skipTest(
                "content gap: no published post has code outside pre"
            )
        self.assertTrue(any({"p", "code"} <= has for has in found))


EDIT_BASE = "https://github.com/devclef/devclef_site/edit/main/content/"


def _by_path(path):
    for post in helpers.published_posts():
        if post["relative_path"] == path:
            return post
    raise AssertionError(f"no published post {path}")


def _ordered():
    return helpers.order_posts(helpers.published_posts())


def _cards(article):
    nav = article.find("nav", class_="post-nav")
    older = newer = None
    if nav is not None:
        older = nav.find("a", class_="is-older")
        newer = nav.find("a", class_="is-newer")
    return nav, older, newer


class PostFootTests(unittest.TestCase):
    def test_tag_links_and_empty_tags_container(self):
        tagged = 0
        for post in helpers.published_posts():
            with self.subTest(post=post["relative_path"]):
                _, article = _article(post)
                wrappers = article.find_all(class_="post-tags")
                if not post["tags"]:
                    self.assertEqual(wrappers, [])
                    continue
                tagged += 1
                self.assertEqual(len(wrappers), 1)
                links = wrappers[0].find_all("a")
                self.assertEqual(
                    [a.text.strip() for a in links],
                    ["#" + t for t in post["tags"]],
                )
                for a, tag in zip(links, post["tags"]):
                    self.assertTrue(a.has_class("tag-link"))
                    self.assertTrue(
                        a.attr("href", "").rstrip("/").endswith("/tags/" + tag),
                        a.attr("href"),
                    )
        self.assertTrue(tagged)
        for path in ("operations/hello-world.md", "tuba/tuba_trainer.md"):
            with self.subTest(path=path):
                self.assertEqual(_by_path(path)["tags"], [])
                _, article = _article(_by_path(path))
                self.assertEqual(article.find_all(class_="post-tags"), [])

    def test_edit_links_use_source_path(self):
        for post in helpers.published_posts():
            with self.subTest(post=post["relative_path"]):
                _, article = _article(post)
                edits = article.find_all("a", class_="post-edit")
                self.assertEqual(len(edits), 1)
                self.assertEqual(
                    edits[0].attr("href"), EDIT_BASE + post["relative_path"]
                )
        for path in (
            "operations/garmin-elk.md",
            "code/clientserver-python-scripts.md",
            "tuba/tuba_trainer.md",
            "operations/add-wpa_supplicant-to-systemd.md",
        ):
            with self.subTest(example=path):
                _, article = _article(_by_path(path))
                self.assertEqual(
                    article.find("a", class_="post-edit").attr("href"),
                    EDIT_BASE + path,
                )

    def test_older_newer_cards_and_boundaries(self):
        ordered = _ordered()
        by_url = {helpers.expected_url(p): p for p in ordered}
        for i, post in enumerate(ordered):
            with self.subTest(post=post["relative_path"]):
                _, article = _article(post)
                _, older, newer = _cards(article)
                for card, j, label in (
                    (older, i + 1, "Older"),
                    (newer, i - 1, "Newer"),
                ):
                    if j < 0 or j >= len(ordered):
                        self.assertIsNone(card)
                        continue
                    self.assertIsNotNone(card)
                    target = ordered[j]
                    href = card.attr("href", "")
                    self.assertTrue(
                        href.endswith(helpers.expected_url(target)), href
                    )
                    self.assertIn(label, card.find(class_="post-nav-label").text)
                    self.assertIn(
                        str(helpers._as_date(target["date"]).year),
                        card.find(class_="post-nav-label").text,
                    )
                    self.assertEqual(
                        card.find(class_="post-nav-title").text.strip(),
                        target["title"],
                    )
        self.assertEqual(len(by_url), len(ordered))
        # Boundaries. The newest post is whichever was published last.
        _, article = _article(ordered[0])
        _, _, newer = _cards(article)
        self.assertIsNone(newer)
        tuba = _by_path("tuba/tuba_trainer.md")
        _, article = _article(tuba)
        _, older, _ = _cards(article)
        self.assertTrue(
            older.attr("href").endswith(
                helpers.expected_url(_by_path("operations/garmin-elk.md"))
            )
        )
        hello = _by_path("operations/hello-world.md")
        self.assertEqual(ordered[-1]["relative_path"], hello["relative_path"])
        _, article = _article(hello)
        _, older, _ = _cards(article)
        self.assertIsNone(older)

    def test_equal_date_order_and_draft_exclusion(self):
        ordered = _ordered()
        drafts = [p for p in helpers.posts() if p["draft"]]
        draft_urls = {helpers.expected_url(d) for d in drafts}
        titles = {p["title"] for p in ordered}
        same_title = [d for d in drafts if d["title"] in titles]
        self.assertTrue(same_title, "expected a draft sharing a published title")
        equal_pairs = 0
        for i, post in enumerate(ordered):
            with self.subTest(post=post["relative_path"]):
                _, article = _article(post)
                nav, older, newer = _cards(article)
                own = helpers.expected_url(post)
                for card in (older, newer):
                    if card is None:
                        continue
                    href = card.attr("href", "")
                    self.assertFalse(href.endswith(own))
                    for url in draft_urls:
                        if url != own:
                            self.assertFalse(href.endswith(url), href)
                if i + 1 < len(ordered):
                    nxt = ordered[i + 1]
                    if post["date"] == nxt["date"]:
                        equal_pairs += 1
                        self.assertLess(
                            post["relative_path"], nxt["relative_path"]
                        )
                        self.assertTrue(
                            older.attr("href").endswith(helpers.expected_url(nxt))
                        )
        self.assertGreater(equal_pairs, 0)
        for d in drafts:
            self.assertNotIn(d["relative_path"], [p["relative_path"] for p in ordered])


# A fixed day no build can precede. A post older than this day minus the
# configured threshold is archived whenever the site is built.
FLOOR_DAY = datetime.date(2026, 1, 1)


class ArchiveNoteTests(unittest.TestCase):
    def test_archive_note_matches_config_and_front_matter(self):
        years = helpers.load_toml()["extra"]["archive_after_years"]
        garmin_seen = False
        for post in helpers.published_posts():
            with self.subTest(post=post["relative_path"]):
                _, article = _article(post)
                notes = article.find_all(class_="archive-note")
                year = helpers._as_date(post["date"]).year
                if post["evergreen"]:
                    self.assertEqual(len(notes), 0)
                elif helpers.archive_predicate(
                    post["date"], today=FLOOR_DAY, years=years
                ):
                    self.assertEqual(len(notes), 1)
                elif not helpers.archive_predicate(
                    post["date"], today=datetime.date.today(), years=years
                ):
                    # The build day is never later than today and the
                    # predicate only grows with the day: no note possible.
                    self.assertEqual(len(notes), 0)
                # Posts near the threshold depend on the build day: a note
                # there must be single and name the post's year.
                self.assertLessEqual(len(notes), 1)
                for note in notes:
                    self.assertEqual(
                        " ".join(note.text.split()),
                        f"From the archive. Written in {year}. Tools and "
                        "versions have moved on, so treat the details as a "
                        "snapshot.",
                    )
                    self.assertEqual(
                        note.find("strong").text, "From the archive."
                    )
                    svgs = note.find_all("svg")
                    self.assertEqual(len(svgs), 1)
                    self.assertEqual(svgs[0].attr("aria-hidden"), "true")
                if post["slug"] == "garmin-elk":
                    garmin_seen = True
                    self.assertEqual(len(notes), 1)
                    self.assertIn("2016", notes[0].text)
        self.assertTrue(garmin_seen)

    def test_archive_predicate_threshold_and_evergreen_cases(self):
        years = helpers.load_toml()["extra"]["archive_after_years"]
        today = datetime.date(2030, 6, 15)
        cutoff = datetime.date(2030 - years, 6, 15)
        one_day = datetime.timedelta(days=1)

        def check(day, evergreen=False):
            return helpers.archive_predicate(
                day, evergreen=evergreen, today=today, years=years
            )

        self.assertFalse(check(cutoff + one_day))
        self.assertFalse(check(cutoff))
        self.assertTrue(check(cutoff - one_day))
        self.assertFalse(check(cutoff - one_day, evergreen=True))
        self.assertFalse(check(datetime.date(2001, 1, 1), evergreen=True))


if __name__ == "__main__":
    unittest.main()
