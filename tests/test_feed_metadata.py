"""Document titles, page metadata and Atom feed discovery.

Page metadata is the meta description, the canonical link and Open Graph.

Reads built HTML from SITE_NEXT_OUT (falling back to SITE_OUT). Standard
library only.
"""
from __future__ import annotations

import re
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


def built_heads():
    """Return {url: head node} for every built HTML page.

    Zola's redirect stubs have no head and are left out.
    """
    root = h.site_dir()
    heads = {}
    for path in sorted(root.rglob("*.html")):
        text = path.read_text(encoding="utf-8")
        url = "/" + path.relative_to(root).as_posix()
        if path.name == "index.html":
            url = url[: -len("index.html")]
        head = h.parse_html(text).find("head")
        if head is None:
            if "refresh" not in text.lower():
                raise AssertionError(f"{url}: no head and not a redirect stub")
            continue
        heads[url] = head
    return heads


def own_descriptions():
    """Return {url: description} for content that sets its own description."""
    found = {f"/{topic['name']}/": topic.get("description") for topic in h.topics()}
    for post in h.published_posts():
        found[h.expected_url(post)] = post["description"]
    about, _ = h.front_matter("content/about.md")
    found["/about/"] = about.get("description")
    return {url: text for url, text in found.items() if text}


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


class PageMetadata(unittest.TestCase):
    def only(self, head, tag, attr, **filters):
        """The value of attr on the one matching element in the head."""
        nodes = head.find_all(tag, attrs=filters)
        self.assertEqual(len(nodes), 1, f"{tag} {filters}")
        return nodes[0].attr(attr)

    def test_meta_descriptions(self):
        default = h.load_toml()["description"]
        own = own_descriptions()
        varnish = [
            h.expected_url(post)
            for post in h.published_posts()
            if post["title"] == "Varnish and Pelican Migration"
        ]
        self.assertEqual(len(varnish), 1)
        self.assertEqual(own[varnish[0]], "Varnish and Pelican migration fun!")

        heads = built_heads()
        self.assertLessEqual(set(own), set(heads))
        for url, head in heads.items():
            with self.subTest(url=url):
                # Later pages of a paginated list describe the same list.
                source = re.sub(r"page/\d+/$", "", url)
                self.assertEqual(
                    self.only(head, "meta", "content", name="description"),
                    own.get(source, default),
                )

    def test_canonical_and_open_graph(self):
        suffix = " | DevClef"
        articles = {h.expected_url(post) for post in h.published_posts()}
        heads = built_heads()
        self.assertIn("/404.html", heads)
        self.assertTrue(articles)
        self.assertLessEqual(articles, set(heads))
        for url, head in heads.items():
            with self.subTest(url=url):
                canonical = self.only(head, "link", "href", rel="canonical")
                self.assertEqual(canonical, "https://devclef.com" + url)
                self.assertEqual(
                    self.only(head, "meta", "content", property="og:url"), canonical
                )
                self.assertEqual(
                    self.only(head, "meta", "content", property="og:title"),
                    document_title(url).removesuffix(suffix),
                )
                self.assertEqual(
                    self.only(head, "meta", "content", property="og:type"),
                    "article" if url in articles else "website",
                )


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
