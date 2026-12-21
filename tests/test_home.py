"""Acceptance tests for the Night home page.

The tests read the built home page from SITE_NEXT_OUT (falling back to
SITE_OUT) and derive posts, topics, year groups and projects from the source
content and data. Every test parses a fresh document and reads fresh data.
"""
from __future__ import annotations

import re
import unittest
from urllib.parse import urlsplit

from tests import site_helpers as helpers


def _path(href):
    """Return the path part of a local or absolute link."""
    return urlsplit(href or "").path or "/"


def _expected_post_path(post):
    """Published post path, matching Zola's hyphenated underscore slugs."""
    return helpers.expected_url(post).replace("_", "-")


def _published_topic_counts():
    """Return (title, folder, count) for non-empty topics."""
    sections = helpers.sections()
    counts = []
    for folder in helpers.topic_sections():
        count = len(helpers.posts_for_topic(folder))
        if count:
            counts.append((sections[folder].get("title", ""), folder, count))
    return counts


class HomePageTests(unittest.TestCase):
    def setUp(self):
        self.document = helpers.parse_html(
            helpers.site_file("/").read_text(encoding="utf-8")
        )
        self.published = helpers.order_posts(helpers.published_posts())
        self.topic_titles = {
            entry["name"]: entry.get("title", "") for entry in helpers.topics()
        }

    def test_heading_and_topic_chips(self):
        headings = self.document.find_all("h1")
        self.assertEqual(len(headings), 1)
        self.assertEqual(headings[0].text.strip(), "Everything I've written down.")

        expected_topics = sorted(
            _published_topic_counts(), key=lambda item: (-item[2], item[0])
        )
        chips = self.document.find_all_by_class("topic-chip")
        self.assertEqual(len(chips), 1 + len(expected_topics))

        all_chip = chips[0]
        self.assertIn("All", all_chip.text)
        self.assertEqual(
            all_chip.find_by_class("topic-count").text, str(len(self.published))
        )
        self.assertEqual(_path(all_chip.attr("href")), "/")
        self.assertIn("is-current", all_chip.classes)
        self.assertEqual(all_chip.attr("aria-current"), "page")

        seen_topics = []
        for chip, (title, folder, count) in zip(chips[1:], expected_topics):
            seen_topics.append(folder)
            self.assertEqual(chip.find_by_class("topic-name").text, title)
            self.assertEqual(chip.find_by_class("topic-count").text, str(count))
            self.assertEqual(_path(chip.attr("href")), f"/{folder}/")
            self.assertNotIn("is-current", chip.classes)
            self.assertIsNone(chip.attr("aria-current"))
            dot = chip.find_by_class("topic-dot")
            self.assertIsNotNone(dot)
            self.assertEqual(dot.attr("aria-hidden"), "true")

        self.assertNotIn("reef-tank", seen_topics)
        self.assertTrue(all(count > 0 for _, _, count in expected_topics))

    def test_all_published_rows_once_in_order(self):
        rows = self.document.find_all_by_class("post-row")
        self.assertEqual(len(rows), len(self.published))

        titles = [row.find_by_class("post-title").text for row in rows]
        self.assertEqual(titles, [post["title"] for post in self.published])

        paths = [
            _path(row.find_by_class("post-title").attr("href")) for row in rows
        ]
        expected_paths = [
            _expected_post_path(post) for post in self.published
        ]
        self.assertEqual(len(paths), len(set(paths)))
        self.assertEqual(paths, expected_paths)

        # The expectations are derived from source on every run. A normal post
        # with only title and date is included without editing a fixture list.
        linked_post_paths = [
            _path(anchor.attr("href"))
            for anchor in self.document.find_all("a")
            if _path(anchor.attr("href")) in expected_paths
        ]
        self.assertEqual(len(linked_post_paths), len(expected_paths))
        self.assertEqual(set(linked_post_paths), set(expected_paths))

        draft_paths = {
            _expected_post_path(post)
            for post in helpers.posts()
            if post["draft"]
        }
        self.assertTrue(draft_paths.isdisjoint(paths))

        duplicate_title_rows = [
            row
            for row in rows
            if row.find_by_class("post-title").text == "RabbitMQ and Logstash"
        ]
        self.assertEqual(len(duplicate_title_rows), 1)
        self.assertEqual(
            _path(duplicate_title_rows[0].find_by_class("post-title").attr("href")),
            "/operations/logstash-rabbitmq-tuning/",
        )
        self.assertEqual(
            len(
                [
                    row
                    for row in rows
                    if row.find_by_class("post-title").text == "Tuba Trainer"
                ]
            ),
            1,
        )

    def test_year_groups_order_and_counts(self):
        groups = helpers.year_groups(self.published)
        year_nodes = self.document.find_all_by_class("year-group")
        self.assertEqual(
            [node.find_by_class("year-number").text for node in year_nodes],
            [str(year) for year in groups],
        )

        for node in year_nodes:
            year = int(node.find_by_class("year-number").text)
            rows = node.find_all_by_class("post-row")
            expected_count = len(groups[year])
            self.assertEqual(len(rows), expected_count)
            label = "1 post" if expected_count == 1 else f"{expected_count} posts"
            self.assertEqual(node.find_by_class("year-count").text, label)

    def test_row_date_title_and_topic(self):
        rows = self.document.find_all_by_class("post-row")
        self.assertEqual(len(rows), len(self.published))

        for row, post in zip(rows, self.published):
            date_node = row.find_by_class("post-date")
            self.assertIsNotNone(date_node)
            self.assertEqual(date_node.tag, "time")
            self.assertEqual(
                date_node.attr("datetime"), post["date"].isoformat()
            )
            self.assertEqual(date_node.text, post["date"].strftime("%m-%d"))

            title = row.find_by_class("post-title")
            self.assertEqual(title.tag, "a")
            self.assertEqual(title.text, post["title"])
            self.assertEqual(_path(title.attr("href")), _expected_post_path(post))

            topic = row.find_by_class("post-topic")
            self.assertIsNotNone(topic)
            self.assertEqual(
                topic.find_by_class("topic-name").text,
                self.topic_titles[post["topic"]],
            )
            dot = topic.find_by_class("topic-dot")
            self.assertIsNotNone(dot)
            self.assertEqual(dot.attr("aria-hidden"), "true")

    def test_year_fold_and_unfolded_boundary(self):
        groups = helpers.year_groups(self.published)

        for node in self.document.find_all_by_class("year-group"):
            year = int(node.find_by_class("year-number").text)
            expected = groups[year]
            year_rows = node.find_by_class("year-rows")
            self.assertIsNotNone(year_rows)

            direct_rows = [
                child
                for child in year_rows.children
                if child.tag is not None and "post-row" in child.classes
            ]
            folds = [
                child
                for child in year_rows.children
                if child.tag == "details" and "year-fold" in child.classes
            ]

            if len(expected) > 8:
                self.assertEqual(len(direct_rows), 4)
                self.assertEqual(len(folds), 1)
                fold = folds[0]
                summary = fold.find("summary")
                self.assertIsNotNone(summary)
                self.assertEqual(
                    summary.text.strip(),
                    f"Show {len(expected) - 4} more from {year}",
                )
                fold_rows = fold.find_by_class("fold-rows")
                self.assertIsNotNone(fold_rows)
                folded_rows = fold_rows.find_all_by_class("post-row")
                self.assertEqual(len(folded_rows), len(expected) - 4)
                shown = direct_rows + folded_rows
            else:
                self.assertEqual(folds, [])
                self.assertEqual(len(direct_rows), len(expected))
                shown = direct_rows

            self.assertEqual(
                [row.find_by_class("post-title").text for row in shown],
                [post["title"] for post in expected],
            )

    def test_projects_follow_data_presence_and_optional_fields(self):
        projects = helpers.load_projects()
        section = self.document.find_by_id("projects")

        if not projects:
            self.assertIsNone(section)
            return

        self.assertIsNotNone(section)
        self.assertEqual(section.find("h2").text, "Projects")
        github = section.find_by_class("projects-github")
        self.assertIsNotNone(github)
        self.assertEqual(github.text.strip(), "Everything on GitHub →")
        self.assertEqual(_path(github.attr("href")), "/devclef")

        rows = section.find_all_by_class("project-row")
        self.assertEqual(len(rows), len(projects))
        self.assertNotIn("[ONE-LINE DESCRIPTION]", section.text)

        for row, project in zip(rows, projects):
            name = row.find_by_class("project-name")
            self.assertIsNotNone(name)
            self.assertEqual(name.text, project["name"])
            self.assertEqual(name.attr("href"), project["url"])

            description = row.find_by_class("project-description")
            if str(project.get("description", "")).strip():
                self.assertIsNotNone(description)
                self.assertEqual(description.text, project["description"])
            else:
                self.assertIsNone(description)

            language = row.find_by_class("project-language")
            if str(project.get("language", "")).strip():
                self.assertIsNotNone(language)
                self.assertEqual(language.text, project["language"])
            else:
                self.assertIsNone(language)

    def test_no_pagination_controls_or_links(self):
        self.assertEqual(
            len(self.document.find_all_by_class("post-row")), len(self.published)
        )
        self.assertFalse(
            [
                node
                for node in self.document.find_all()
                if any("pagination" in name for name in node.classes)
            ],
            "unexpected pagination control",
        )
        for anchor in self.document.find_all("a"):
            path = _path(anchor.attr("href"))
            self.assertIsNone(
                re.fullmatch(r"/page/\d+/?", path),
                f"unexpected pagination link: {path}",
            )


if __name__ == "__main__":
    unittest.main()
