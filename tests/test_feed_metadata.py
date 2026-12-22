"""Document titles and Atom feed discovery (head link, nav RSS item, file).

Reads built HTML from SITE_NEXT_OUT (falling back to SITE_OUT). Standard
library only.
"""
from __future__ import annotations

import unittest

from tests import site_helpers as h


def html_pages():
    root = h.site_dir()
    return sorted(
        p for p in root.rglob("index.html") if "404" not in p.relative_to(root).parts
    ) + [p for p in (root / "404.html",) if p.is_file()]


def path_of(href):
    """Reduce an absolute or site-relative href to its path."""
    if "://" in href:
        href = "/" + href.split("://", 1)[1].split("/", 1)[1] if "/" in href.split("://", 1)[1] else "/"
    return href


def document_title(url):
    """The exact text of the one <title> in a built page's head."""
    doc = h.parse_html(h.site_file(url).read_text(encoding="utf-8"))
    titles = doc.find("head").find_all("title")
    if len(titles) != 1:
        raise AssertionError(f"{url}: expected one <title>, found {len(titles)}")
    return titles[0].text


class DocumentTitles(unittest.TestCase):
    def test_document_titles(self):
        about, _ = h.front_matter("content/about.md")
        expected = {
            "/": "DevClef",
            "/about/": f"{about['title']} | DevClef",
            "/tags/": "Tags | DevClef",
            "/404.html": "Nothing here. | DevClef",
        }
        for topic in h.topics():
            expected[f"/{topic['name']}/"] = f"{topic['title']} | DevClef"
        for post in h.published_posts():
            expected[h.expected_url(post)] = f"{post['title']} | DevClef"
        for tag in h.published_tags():
            expected[f"/tags/{tag}/"] = f"#{tag} | DevClef"

        for example in (
            "Garmin + ELK Fun | DevClef",
            "Operations | DevClef",
            "#python | DevClef",
            "About | DevClef",
        ):
            self.assertIn(example, expected.values())
        for url, title in expected.items():
            with self.subTest(url=url):
                self.assertEqual(document_title(url), title)


class AtomDiscovery(unittest.TestCase):
    def test_atom_discovery_and_rss_link(self):
        pages = html_pages()
        self.assertTrue(pages)
        for path in pages:
            doc = h.parse_html(path.read_text(encoding="utf-8"))
            name = str(path.relative_to(h.site_dir()))
            if doc.find("head") is None:
                # Zola's pagination redirect stub (/page/1/): no head, no nav.
                self.assertIn("refresh", path.read_text(encoding="utf-8").lower(), name)
                continue
            links = [
                link
                for link in doc.find("head").find_all("link")
                if link.attr("rel") == "alternate"
                and link.attr("type") == "application/atom+xml"
            ]
            self.assertTrue(links, name)
            self.assertTrue(
                any(path_of(l.attr("href")) == "/atom.xml" for l in links), name
            )
            nav = doc.find("nav", class_="site-nav")
            rss = [a for a in nav.find_all("a") if a.text.strip() == "RSS"]
            self.assertEqual(len(rss), 1, name)
            self.assertEqual(path_of(rss[0].attr("href")), "/atom.xml", name)

    def test_atom_feed_exists_in_build(self):
        feed = h.site_file("/atom.xml")
        self.assertTrue(feed.is_file())
        root = h.parse_xml(feed.read_text(encoding="utf-8"))
        self.assertEqual(root.local_name, "feed")


if __name__ == "__main__":
    unittest.main()
