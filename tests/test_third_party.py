"""The built site makes no third-party requests on its own."""
from __future__ import annotations

import unittest
from urllib.parse import urlsplit

from tests.site_helpers import (
    expected_url,
    parse_html,
    parse_xml,
    posts,
    site_dir,
    site_file,
)

DOGECOIN_SOURCE = "content/operations/dogecoin-mining-pool-dopeys-pool.md"
VIDEO_URL = "https://www.youtube.com/watch?v=7SkMT3WqzLM"
VIDEO_TEXT = "Watch the Dogecoin video on YouTube"
PROSE_BEFORE = "Here is a youtube video from the founder explaining Dogecoin."
PROSE_AFTER = "A getting started article from dogecoin.com"
EMBED_TAGS = ("iframe", "embed", "object")


def normalise(text):
    return " ".join(text.split())


def dogecoin_url():
    """Return the post's URL path, derived from its source file."""
    for post in posts():
        if post["source_path"] == DOGECOIN_SOURCE:
            return expected_url(post)
    raise AssertionError(f"{DOGECOIN_SOURCE} is missing")


def atom_entry_html(url_path):
    """Return the parsed HTML content of the feed entry for a URL path."""
    feed = parse_xml((site_dir() / "atom.xml").read_text(encoding="utf-8"))
    for entry in feed.findall("entry"):
        paths = [urlsplit(link.attrs["href"]).path for link in entry.findall("link")]
        if url_path in paths:
            return parse_html(entry.find("content").text)
    raise AssertionError(f"atom.xml has no entry for {url_path}")


class ThirdPartyTest(unittest.TestCase):
    def assert_video_is_plain_link(self, document):
        self.assertEqual(document.find_all(EMBED_TAGS), [])
        links = document.find_all("a", href=VIDEO_URL)
        self.assertEqual(len(links), 1)
        self.assertEqual(normalise(links[0].text), VIDEO_TEXT)

    def test_dogecoin_video_is_user_initiated_link(self):
        url = dogecoin_url()
        with self.subTest(source="page"):
            page = parse_html(site_file(url).read_text(encoding="utf-8"))
            self.assert_video_is_plain_link(page)
            self.assertIn(
                f"{PROSE_BEFORE} {VIDEO_TEXT} {PROSE_AFTER}", normalise(page.text)
            )
        with self.subTest(source="atom"):
            self.assert_video_is_plain_link(atom_entry_html(url))


if __name__ == "__main__":
    unittest.main()
