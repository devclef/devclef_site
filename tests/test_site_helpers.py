"""Self-tests for tests/site_helpers.py on synthetic data and the repository.

Standard library only. Each test owns its temporary files and environment, so
the suite passes in any order and on any calendar date.
"""
from __future__ import annotations

import datetime
import os
import pathlib
import tempfile
import unittest
from unittest import mock

from tests import site_helpers as helpers


class SiteDirFallbackTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = pathlib.Path(self._tmp.name)
        self.next_dir = self.root / "next"
        self.out_dir = self.root / "out"
        self.next_dir.mkdir()
        self.out_dir.mkdir()
        self._saved = {
            name: os.environ.get(name)
            for name in ("SITE_NEXT_OUT", "SITE_OUT")
        }
        for name in self._saved:
            os.environ.pop(name, None)

    def tearDown(self):
        for name, value in self._saved.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value

    def test_next_out_when_non_empty(self):
        os.environ["SITE_NEXT_OUT"] = str(self.next_dir)
        os.environ["SITE_OUT"] = str(self.out_dir)
        self.assertEqual(helpers.site_dir(), self.next_dir)

    def test_empty_next_out_falls_back_to_out(self):
        os.environ["SITE_NEXT_OUT"] = ""
        os.environ["SITE_OUT"] = str(self.out_dir)
        self.assertEqual(helpers.site_dir(), self.out_dir)

    def test_unset_next_out_falls_back_to_out(self):
        os.environ.pop("SITE_NEXT_OUT", None)
        os.environ["SITE_OUT"] = str(self.out_dir)
        self.assertEqual(helpers.site_dir(), self.out_dir)

    def test_neither_set_raises(self):
        os.environ.pop("SITE_NEXT_OUT", None)
        os.environ.pop("SITE_OUT", None)
        with self.assertRaises(RuntimeError):
            helpers.site_dir()

    def test_site_dir_is_callable_without_arguments(self):
        os.environ["SITE_OUT"] = str(self.out_dir)
        with mock.patch.dict(os.environ, {"SITE_NEXT_OUT": str(self.next_dir)}):
            self.assertEqual(helpers.site_dir(), self.next_dir)
        os.environ.pop("SITE_NEXT_OUT", None)
        self.assertEqual(helpers.site_dir(), self.out_dir)


class SiteFileTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = pathlib.Path(self._tmp.name)
        (self.root / "code").mkdir()
        (self.root / "index.html").write_text("<html></html>", encoding="utf-8")
        (self.root / "code" / "index.html").write_text("<html></html>", encoding="utf-8")
        (self.root / "404.html").write_text("<html></html>", encoding="utf-8")
        (self.root / "atom.xml").write_text("<feed></feed>", encoding="utf-8")
        self._saved = {
            name: os.environ.get(name)
            for name in ("SITE_NEXT_OUT", "SITE_OUT")
        }
        os.environ["SITE_OUT"] = str(self.root)
        os.environ.pop("SITE_NEXT_OUT", None)

    def tearDown(self):
        for name, value in self._saved.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value

    def test_root_resolves_to_index(self):
        self.assertEqual(helpers.site_file("/"), self.root / "index.html")
        self.assertEqual(helpers.site_file(""), self.root / "index.html")

    def test_section_path_resolves_to_index(self):
        self.assertEqual(helpers.site_file("/code/"), self.root / "code" / "index.html")
        self.assertTrue(helpers.site_file("/code/").is_file())

    def test_direct_files_resolve(self):
        self.assertEqual(helpers.site_file("/404.html"), self.root / "404.html")
        self.assertEqual(helpers.site_file("/atom.xml"), self.root / "atom.xml")
        self.assertTrue(helpers.site_file("/404.html").is_file())
        self.assertTrue(helpers.site_file("/atom.xml").is_file())


HTML = """<!doctype html>
<html><head><title>Sample</title></head>
<body>
<!-- a comment -->
<div id="main" class="wrap wide" data-k="v">
  <h1>Title One</h1>
  <p class="note lead">First <em>bit</em> here</p>
  <a href="/a/" rel="next">A</a>
  <a href="/b/" rel="prev">B</a>
  <img src="/i.png" alt="x">
  <br>
</div>
<div class="wrap"><p>second wrap</p></div>
</body></html>
"""


class DomTests(unittest.TestCase):
    def setUp(self):
        self.root = helpers.parse_html(HTML)

    def test_fresh_parse_is_a_new_document(self):
        other = helpers.parse_html(HTML)
        self.assertIsNot(self.root, other)
        self.assertIsNot(self.root.find("h1"), other.find("h1"))
        self.assertEqual(self.root.find("h1").text, "Title One")

    def test_find_all_and_first_find(self):
        wraps = self.root.find_all("div", class_="wrap")
        self.assertEqual(len(wraps), 2)
        self.assertIsNone(self.root.find("table"))
        h1 = self.root.find("h1")
        self.assertEqual(h1.tag, "h1")

    def test_text_concatenates_descendants(self):
        note = self.root.find("p", class_="note")
        self.assertEqual(note.text, "First bit here")
        self.assertEqual(note.find("em").text, "bit")

    def test_class_and_id_and_attribute_queries(self):
        main = self.root.find_by_id("main")
        self.assertIsNotNone(main)
        self.assertTrue(main.has_class("wrap"))
        self.assertTrue(main.has_class("wide"))
        self.assertFalse(main.has_class("tall"))
        self.assertIn("wrap", main.classes)
        self.assertEqual(main.attr("data-k"), "v")
        self.assertEqual(main.attr("missing", "fallback"), "fallback")

    def test_class_list_and_multiple_classes(self):
        found = self.root.find_all(class_=["wrap", "wide"])
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].attr("id"), "main")
        self.assertEqual(len(self.root.find_all_by_class("wrap")), 2)
        self.assertIsNotNone(self.root.find_by_class("note"))

    def test_attribute_filter_queries(self):
        links = self.root.find_all("a", href="/a/")
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0].text, "A")
        links = self.root.find_all("a", attrs={"rel": "prev"})
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0].text, "B")
        self.assertEqual(len(self.root.find_all("a")), 2)

    def test_void_and_stray_tags_do_not_break_parse(self):
        doc = helpers.parse_html("<div><img src='x'><br></img></div><p>after</p>")
        self.assertEqual(doc.find("p").text, "after")
        self.assertIsNotNone(doc.find("div"))

    def test_children_and_parent_linkage(self):
        main = self.root.find_by_id("main")
        h1 = main.find("h1")
        self.assertIs(h1.parent, main)
        self.assertIn(h1, main.children)


ATOM = """<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>DevClef</title>
  <link href="/atom.xml" rel="self" type="application/atom+xml"/>
  <entry>
    <title>One</title>
    <id>/one/</id>
    <updated>2024-01-02T03:04:05Z</updated>
  </entry>
  <entry>
    <title>Two</title>
    <id>/two/</id>
    <updated>2024-02-03T00:00:00Z</updated>
  </entry>
</feed>
"""


class AtomTests(unittest.TestCase):
    def setUp(self):
        self.feed = helpers.parse_xml(ATOM)

    def test_local_name_and_find(self):
        self.assertEqual(self.feed.local_name, "feed")
        self.assertEqual(self.feed.find("title").text, "DevClef")
        self.assertEqual(self.feed.find("missing"), None)

    def test_entries_and_nested_lookup(self):
        entries = self.feed.findall("entry")
        self.assertEqual(len(entries), 2)
        self.assertEqual([e.find("title").text for e in entries], ["One", "Two"])
        self.assertEqual(entries[0].find("id").text, "/one/")
        self.assertIsNot(entries[0], entries[1])

    def test_link_attributes(self):
        link = self.feed.find("link")
        self.assertEqual(link.attrs["rel"], "self")
        self.assertEqual(link.attrs["href"], "/atom.xml")

    def test_nested_lookup_by_local_name(self):
        self.assertEqual(len(self.feed.findall("updated")), 2)
        self.assertEqual(self.feed.find("updated").text, "2024-01-02T03:04:05Z")

    def test_malformed_xml_raises_value_error(self):
        with self.assertRaises(ValueError):
            helpers.parse_xml("<feed><entry></feed>")

    def test_fresh_parse_returns_new_object(self):
        self.assertIsNot(self.feed, helpers.parse_xml(ATOM))


class LoadTomlTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = pathlib.Path(self._tmp.name)
        self._patch = mock.patch.object(helpers, "ROOT", self.root)
        self._patch.start()
        self.addCleanup(self._patch.stop)

    def test_next_config_used_when_present(self):
        (self.root / "config.toml").write_text('theme = "live-theme"\n', encoding="utf-8")
        (self.root / "config.next.toml").write_text('theme = "night"\n', encoding="utf-8")
        config = helpers.load_toml()
        self.assertEqual(config["theme"], "night")
        self.assertEqual(helpers.config_file().name, "config.next.toml")

    def test_live_config_used_when_next_absent(self):
        (self.root / "config.toml").write_text('theme = "live-theme"\n', encoding="utf-8")
        config = helpers.load_toml()
        self.assertEqual(config["theme"], "live-theme")
        self.assertEqual(helpers.config_file().name, "config.toml")

    def test_each_call_returns_a_fresh_dict(self):
        (self.root / "config.toml").write_text('[extra]\nvalue = 1\n', encoding="utf-8")
        first = helpers.load_toml()
        second = helpers.load_toml()
        self.assertIsNot(first, second)
        self.assertIsNot(first["extra"], second["extra"])
        first["extra"]["value"] = 99
        self.assertEqual(helpers.load_toml()["extra"]["value"], 1)

    def test_named_relative_file(self):
        (self.root / "data.toml").write_text('answer = 42\n', encoding="utf-8")
        self.assertEqual(helpers.load_toml("data.toml")["answer"], 42)


class FrontMatterTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = pathlib.Path(self._tmp.name)

    def write(self, name, text):
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_plain_date_is_a_date_object(self):
        path = self.write(
            "a.md",
            '+++\ntitle = "A"\ndate = 2013-07-22\n+++\nBody text\n',
        )
        data, body = helpers.front_matter(path)
        self.assertEqual(data["date"], datetime.date(2013, 7, 22))
        self.assertIsInstance(data["date"], datetime.date)
        self.assertEqual(body.strip(), "Body text")

    def test_datetime_date_value_is_normalised(self):
        path = self.write(
            "b.md",
            '+++\ntitle = "B"\ndate = 2022-03-18T10:11:12Z\n+++\n',
        )
        data, _ = helpers.front_matter(path)
        self.assertEqual(data["date"], datetime.date(2022, 3, 18))
        self.assertNotIsInstance(data["date"], datetime.datetime)

    def test_string_date_is_normalised(self):
        path = self.write(
            "c.md",
            '+++\ntitle = "C"\ndate = "2014-06-29"\n+++\n',
        )
        data, _ = helpers.front_matter(path)
        self.assertEqual(data["date"], datetime.date(2014, 6, 29))
        self.assertIsInstance(data["date"], datetime.date)

    def test_string_datetime_is_normalised(self):
        path = self.write(
            "d.md",
            '+++\ntitle = "D"\ndate = "2014-06-29 08:00:00"\n+++\n',
        )
        data, _ = helpers.front_matter(path)
        self.assertEqual(data["date"], datetime.date(2014, 6, 29))

    def test_missing_draft_defaults_false(self):
        path = self.write("e.md", '+++\ntitle = "E"\ndate = 2020-01-01\n+++\n')
        data, _ = helpers.front_matter(path)
        self.assertIs(data["draft"], False)

    def test_explicit_draft_is_kept(self):
        path = self.write(
            "f.md", '+++\ntitle = "F"\ndate = 2020-01-01\ndraft = true\n+++\n'
        )
        data, _ = helpers.front_matter(path)
        self.assertIs(data["draft"], True)

    def test_post_updated_date_is_normalised(self):
        path = self.write(
            "g.md",
            '+++\ntitle = "G"\ndate = 2020-01-01\nupdated = "2021-05-06T07:08:09Z"\n+++\n',
        )
        data, _ = helpers.front_matter(path)
        self.assertEqual(data["updated"], datetime.date(2021, 5, 6))

    def test_extra_evergreen_is_read(self):
        path = self.write(
            "h.md",
            '+++\ntitle = "H"\ndate = 2020-01-01\n[extra]\nevergreen = true\n+++\n',
        )
        data, _ = helpers.front_matter(path)
        self.assertTrue(data["extra"]["evergreen"])


class OrderingTests(unittest.TestCase):
    def make(self, date, source, **extra):
        point = {"date": date, "relative_path": source}
        point.update(extra)
        return point

    def test_order_posts_date_descending(self):
        points = [
            self.make("2020-01-01", "code/a.md"),
            self.make("2022-03-04", "code/b.md"),
            self.make("2021-06-07", "tuba/c.md"),
        ]
        ordered = helpers.order_posts(points)
        self.assertEqual(
            [p["relative_path"] for p in ordered],
            ["code/b.md", "tuba/c.md", "code/a.md"],
        )

    def test_order_posts_tie_break_source_ascending(self):
        points = [
            self.make("2020-01-01", "tuba/z.md"),
            self.make("2020-01-01", "code/m.md"),
            self.make("2020-01-01", "code/a.md"),
        ]
        ordered = helpers.order_posts(points)
        self.assertEqual(
            [p["relative_path"] for p in ordered],
            ["code/a.md", "code/m.md", "tuba/z.md"],
        )

    def test_order_posts_returns_new_list_without_mutating_input(self):
        points = [
            self.make("2019-01-01", "code/old.md"),
            self.make("2021-01-01", "code/new.md"),
        ]
        snapshot = list(points)
        ordered = helpers.order_posts(points)
        self.assertIsNot(ordered, points)
        self.assertEqual(points, snapshot)
        self.assertIs(ordered[0], points[1])

    def test_order_posts_accepts_string_dates(self):
        points = [
            self.make("2019-01-01", "code/old.md"),
            self.make("2021-01-01", "code/new.md"),
        ]
        self.assertEqual(
            [p["relative_path"] for p in helpers.order_posts(points)],
            ["code/new.md", "code/old.md"],
        )

    def test_year_groups_descending_years(self):
        points = [
            self.make("2019-05-05", "code/a.md"),
            self.make("2021-01-01", "code/b.md"),
            self.make("2020-03-03", "code/c.md"),
            self.make("2021-09-09", "code/d.md"),
        ]
        groups = helpers.year_groups(points)
        self.assertEqual(list(groups.keys()), [2021, 2020, 2019])
        self.assertEqual(
            [p["relative_path"] for p in groups[2021]], ["code/d.md", "code/b.md"]
        )
        self.assertEqual(
            [p["relative_path"] for p in groups[2019]], ["code/a.md"]
        )

    def test_year_counts_singular_and_plural(self):
        points = [
            self.make("2021-01-01", "code/b.md"),
            self.make("2021-02-02", "code/c.md"),
            self.make("2019-01-01", "code/a.md"),
        ]
        counts = helpers.year_counts(points)
        self.assertEqual(counts, {2021: "2 posts", 2019: "1 post"})
        self.assertEqual(list(counts.keys()), [2021, 2019])


class ArchivePredicateTests(unittest.TestCase):
    TODAY = datetime.date(2024, 6, 15)

    def test_cutoff_is_calendar_year_shift(self):
        self.assertEqual(
            helpers.archive_cutoff(today=self.TODAY, years=5),
            datetime.date(2019, 6, 15),
        )

    def test_inside_threshold_is_not_archived(self):
        self.assertFalse(
            helpers.archive_predicate(
                datetime.date(2020, 1, 1), today=self.TODAY, years=5
            )
        )

    def test_exactly_on_cutoff_is_not_archived(self):
        self.assertFalse(
            helpers.archive_predicate(
                datetime.date(2019, 6, 15), today=self.TODAY, years=5
            )
        )

    def test_archived_post_before_cutoff(self):
        self.assertTrue(
            helpers.archive_predicate(
                datetime.date(2019, 6, 14), today=self.TODAY, years=5
            )
        )

    def test_evergreen_post_is_never_archived(self):
        self.assertFalse(
            helpers.archive_predicate(
                datetime.date(2001, 1, 1),
                evergreen=True,
                today=self.TODAY,
                years=5,
            )
        )

    def test_leap_day_boundary_clamps_to_month_end(self):
        self.assertEqual(
            helpers.archive_cutoff(today=datetime.date(2024, 2, 29), years=1),
            datetime.date(2023, 2, 28),
        )
        self.assertTrue(
            helpers.archive_predicate(
                datetime.date(2023, 2, 27),
                today=datetime.date(2024, 2, 29),
                years=1,
            )
        )
        self.assertFalse(
            helpers.archive_predicate(
                datetime.date(2023, 2, 28),
                today=datetime.date(2024, 2, 29),
                years=1,
            )
        )

    def test_string_dates_are_accepted(self):
        self.assertTrue(
            helpers.archive_predicate("2018-01-01", today="2024-06-15", years=5)
        )
        self.assertFalse(
            helpers.archive_predicate("2023-01-01", today="2024-06-15", years=5)
        )

    def test_years_default_comes_from_config(self):
        config = helpers.load_toml()
        extra = config.get("extra") if isinstance(config.get("extra"), dict) else {}
        configured = extra.get("archive_after_years", 5)
        self.assertEqual(
            helpers.archive_cutoff(today=self.TODAY),
            helpers.archive_cutoff(today=self.TODAY, years=configured),
        )

    def test_missing_date_is_not_archived(self):
        self.assertFalse(
            helpers.archive_predicate(None, today=self.TODAY, years=5)
        )


class RepositoryDerivationTests(unittest.TestCase):
    CONTENT = helpers.repo_path("content")

    def source_markdown(self):
        return [
            path
            for path in sorted(self.CONTENT.glob("*/*.md"))
            if path.name != "_index.md"
        ]

    def test_topic_sections_match_content_folders(self):
        expected = sorted(
            folder.name
            for folder in self.CONTENT.iterdir()
            if folder.is_dir() and (folder / "_index.md").is_file()
        )
        self.assertEqual(helpers.topic_sections(), expected)
        self.assertEqual([topic["name"] for topic in helpers.topics()], expected)
        self.assertIn("code", expected)
        self.assertIn("operations", expected)

    def test_posts_come_from_content_and_match_source_count(self):
        sources = self.source_markdown()
        derived = helpers.posts()
        self.assertGreater(len(sources), 0)
        self.assertEqual(len(derived), len(sources))
        self.assertEqual(
            sorted(post["source_path"] for post in derived),
            sorted(str(path.relative_to(helpers.ROOT)) for path in sources),
        )
        self.assertTrue(all(not post["relative_path"].endswith("_index.md") for post in derived))

    def test_published_count_and_no_draft_leaks(self):
        published = helpers.published_posts()
        drafts = [post for post in helpers.posts() if post["draft"]]
        self.assertEqual(len(published), len(helpers.posts()) - len(drafts))
        self.assertTrue(all(not post["draft"] for post in published))
        published_sources = {post["source_path"] for post in published}
        for post in drafts:
            self.assertNotIn(post["source_path"], published_sources)
        self.assertEqual(
            len(published),
            len([post for post in helpers.posts() if not post["draft"]]),
        )

    def test_published_tags_exclude_draft_only_tags(self):
        tags = helpers.published_tags()
        published_only = {}
        for post in helpers.published_posts():
            for tag in post["tags"]:
                published_only[tag] = published_only.get(tag, 0) + 1
        self.assertEqual(tags, dict(sorted(published_only.items())))
        self.assertEqual(list(tags.keys()), sorted(tags.keys()))
        for post in helpers.posts():
            if post["draft"]:
                for tag in post["tags"]:
                    if tag not in published_only:
                        self.assertNotIn(tag, tags)

    def test_posts_for_topic_and_tag_match_filtered_published(self):
        for topic in helpers.topic_sections():
            expected = [
                post
                for post in helpers.published_posts()
                if post["topic"] == topic
            ]
            self.assertEqual(helpers.posts_for_topic(topic), expected)
        for tag in helpers.published_tags():
            expected = [
                post
                for post in helpers.published_posts()
                if tag in post["tags"]
            ]
            self.assertEqual(helpers.posts_for_tag(tag), expected)

    def test_expected_url_uses_each_posts_slug(self):
        for post in helpers.published_posts():
            url = helpers.expected_url(post)
            self.assertEqual(url, f"/{post['topic']}/{post['slug']}/")
            self.assertTrue(url.endswith("/"))
        by_source = {post["source_path"]: post for post in helpers.posts()}
        garmin = by_source.get("content/operations/garmin-elk.md")
        if garmin is not None:
            self.assertEqual(helpers.expected_url(garmin), "/operations/garmin-elk/")
        snapshot = {
            post["relative_path"]: helpers.expected_url(post)
            for post in helpers.published_posts()
        }
        self.assertIn("/operations/elasticsearch-snapshot/", snapshot.values())

    def test_data_helpers_return_fresh_objects(self):
        first = helpers.load_projects()
        second = helpers.load_projects()
        self.assertIsNot(first, second)
        now_a = helpers.load_now()
        now_b = helpers.load_now()
        self.assertIsNot(now_a, now_b)
        now_a["text"] = "changed"
        self.assertNotEqual(helpers.load_now()["text"], "changed")


if __name__ == "__main__":
    unittest.main()
