"""Document titles, page metadata and Atom feed discovery.

Page metadata is the meta description, the canonical link and Open Graph.

Reads built HTML from SITE_NEXT_OUT (falling back to SITE_OUT). Standard
library only.
"""
from __future__ import annotations

import datetime
import re
import unittest

from tests import site_helpers as h
from tests import test_third_party as third_party

ATOM = "{http://www.w3.org/2005/Atom}"
RFC_3339 = re.compile(
    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})"
)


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


def outline(node):
    """A parsed node's children as nested (tag, attributes, children) and text.

    Whitespace at the outer edges is dropped: the page template indents the
    body, the feed does not.
    """

    def walk(parent):
        items = []
        for child in parent.children:
            if child.tag is None:
                items.append(child.text)
            else:
                items.append((child.tag, child.attrs, walk(child)))
        return items

    items = walk(node)
    if items and isinstance(items[0], str):
        items[0] = items[0].lstrip()
    if items and isinstance(items[-1], str):
        items[-1] = items[-1].rstrip()
    return [item for item in items if item != ""]


class AtomFeed(unittest.TestCase):
    def feed(self):
        """The feed's root element, parsed from the bytes as served."""
        data = h.site_file("/atom.xml").read_bytes()
        self.assertTrue(data.startswith(b"<?xml "), "XML declaration is not first")
        root = h.parse_xml(data).element
        self.assertEqual(root.tag, ATOM + "feed")
        return root

    def only(self, parent, name):
        """The one direct child of an Atom element with this name."""
        nodes = parent.findall(ATOM + name)
        self.assertEqual(len(nodes), 1, name)
        return nodes[0]

    def link(self, parent, rel):
        nodes = [n for n in parent.findall(ATOM + "link") if n.get("rel") == rel]
        self.assertEqual(len(nodes), 1, rel)
        return nodes[0].get("href")

    def timestamp(self, parent, name):
        text = self.only(parent, name).text
        self.assertRegex(text, rf"\A{RFC_3339.pattern}\Z")
        return datetime.datetime.fromisoformat(text)

    def test_atom_well_formed_complete_and_absolute(self):
        base = "https://devclef.com"
        feed = self.feed()
        site_title = h.load_toml()["title"]
        self.assertEqual(self.only(feed, "id").text, base + "/atom.xml")
        self.assertEqual(self.only(feed, "title").text, site_title)
        self.assertEqual(self.link(feed, "self"), base + "/atom.xml")
        self.assertEqual(self.link(feed, "alternate"), base + "/")
        author = self.only(feed, "author")
        self.assertEqual(self.only(author, "name").text, site_title)

        expected = h.order_posts(h.published_posts())
        self.assertTrue(expected)
        entries = feed.findall(ATOM + "entry")
        urls = [self.link(entry, "alternate") for entry in entries]
        # Equal lists: every post once, in order, and nothing else.
        self.assertEqual(urls, [base + h.expected_url(post) for post in expected])

        drafts = [post for post in h.posts() if post["draft"]]
        others = [h.expected_url(post) for post in drafts]
        others += ["/", "/about/", "/tags/"]
        others += [f"/{topic}/" for topic in h.topic_sections()]
        others += [f"/tags/{tag}/" for tag in h.published_tags()]
        self.assertTrue(drafts)
        self.assertEqual(set(urls) & {base + url for url in others}, set())

        for post, url, entry in zip(expected, urls, entries):
            with self.subTest(post=post["relative_path"]):
                self.assertEqual(self.only(entry, "id").text, url)
                self.assertEqual(self.only(entry, "title").text, post["title"])
                for name in ("published", "updated"):
                    self.assertEqual(self.timestamp(entry, name).date(), post["date"])

        newest = max(self.timestamp(entry, "updated") for entry in entries)
        self.assertEqual(self.timestamp(feed, "updated"), newest)

    def test_atom_content_matches_night_rendering(self):
        entries = {
            self.link(entry, "alternate"): entry
            for entry in self.feed().findall(ATOM + "entry")
        }
        converted = 0
        for post in h.published_posts():
            url = h.expected_url(post)
            with self.subTest(post=post["relative_path"]):
                content = self.only(entries["https://devclef.com" + url], "content")
                self.assertEqual(content.get("type"), "html")
                # Escaped once, so the HTML is text and not child elements.
                self.assertEqual(len(content), 0)
                document = h.parse_html(content.text)

                page = h.parse_html(h.site_file(url).read_text(encoding="utf-8"))
                bodies = page.find_all("div", class_="post-body")
                self.assertEqual(len(bodies), 1)
                self.assertEqual(outline(document), outline(bodies[0]))

                _, source = h.front_matter(post["source_path"])
                if "{% code(" in source:
                    converted += 1
                    figures = document.find_all("figure", class_="code-block")
                    self.assertEqual(len(figures), source.count("{% code("))
                    for figure in figures:
                        pre = figure.find("pre")
                        self.assertIsNotNone(pre)
                        self.assertIn("code", [child.tag for child in pre.children])

                self.assertNotIn(":::", document.text)
                self.assertEqual(document.find_all(third_party.EMBED_TAGS), [])
                self.assertEqual(third_party.html_violations(url, content.text), [])
        self.assertGreater(converted, 0)

        dogecoin = entries["https://devclef.com" + third_party.dogecoin_url()]
        document = h.parse_html(self.only(dogecoin, "content").text)
        links = document.find_all("a", href=third_party.VIDEO_URL)
        self.assertEqual([link.text for link in links], [third_party.VIDEO_TEXT])


if __name__ == "__main__":
    unittest.main()
