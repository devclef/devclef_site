"""Published URLs stay live and draft URLs stay absent and unlinked.

The checks run against both parallel builds while SITE_NEXT_OUT and SITE_OUT
are set, and keep the SITE_NEXT_OUT-then-SITE_OUT fallback for cut-over.
Only the Python standard library is used.
"""
from __future__ import annotations

import os
import re
import unicodedata
import unittest
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from tests import site_helpers as helpers

PUBLISHED_URL_COUNT = 27
DRAFT_URL_COUNT = 4
SITE_ORIGIN = "https://devclef.com"
SITE_HOSTS = frozenset({"devclef.com", "www.devclef.com"})


def published_paths():
    """Read the non-comment paths from scripts/urls.txt, in file order."""
    lines = helpers.repo_path("scripts/urls.txt").read_text(
        encoding="utf-8"
    ).splitlines()
    return [
        line.strip()
        for line in lines
        if line.strip() and not line.lstrip().startswith("#")
    ]


def build_roots():
    """Return each available build root, preferring SITE_NEXT_OUT."""
    roots = []
    for name in ("SITE_NEXT_OUT", "SITE_OUT"):
        value = os.environ.get(name, "")
        if not value:
            continue
        path = Path(value)
        if not path.is_dir():
            raise FileNotFoundError(
                f"{name} points at a missing directory: {value}"
            )
        if path not in roots:
            roots.append(path)
    if not roots:
        raise RuntimeError("Neither SITE_NEXT_OUT nor SITE_OUT is set")
    return roots


def url_file(root, url_path):
    """Resolve a URL path against one build root."""
    if url_path in ("", "/"):
        return root / "index.html"
    path = url_path if url_path.startswith("/") else "/" + url_path
    if path.endswith("/"):
        return root / path.lstrip("/") / "index.html"
    target = root / path.lstrip("/")
    if target.is_dir():
        return target / "index.html"
    return target


def tag_slug(tag):
    """Slugify a tag as Zola does by default: ASCII, lowercase, hyphenated.

    Accents are stripped. Zola's transliteration of other scripts is not
    reproduced; such a tag would fail the comparison with the build.
    """
    text = unicodedata.normalize("NFKD", tag)
    text = "".join(char for char in text if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def page_url(root, path):
    """Return the site URL at which a built file is served."""
    relative = path.relative_to(root).as_posix()
    if relative == "index.html":
        return "/"
    if relative.endswith("/index.html"):
        return "/" + relative[: -len("index.html")]
    return "/" + relative


def link_target(href, source_url):
    """Return the normalised site path an href targets, or None.

    External sites, non-HTTP schemes, queries and fragments are not links to
    a draft page on this site.
    """
    href = href.strip()
    if not href:
        return None
    joined = urljoin(urljoin(SITE_ORIGIN, source_url), href)
    parsed = urlsplit(joined)
    if parsed.scheme not in ("http", "https"):
        return None
    if parsed.hostname not in SITE_HOSTS:
        return None
    path = parsed.path or "/"
    if path.endswith("/index.html"):
        path = path[: -len("index.html")]
    if not path.startswith("/"):
        path = "/" + path
    return "/" + path.strip("/") + "/" if path.strip("/") else "/"


def _entry_url(entry):
    for link in entry.findall("link"):
        if link.attrs.get("rel", "alternate") != "alternate":
            continue
        target = link_target(link.attrs.get("href", ""), "/")
        if target is not None:
            return target
    identifier = entry.find("id")
    if identifier is not None:
        target = link_target(identifier.text, "/")
        if target is not None:
            return target
    return "/"


def feed_links(feed, feed_path):
    """Yield (file, source URL, href) for an Atom feed and its content."""
    for child in list(feed.element):
        href = child.attrib.get("href")
        if href:
            yield feed_path, "/", href
    for entry in feed.findall("entry"):
        source_url = _entry_url(entry)
        for element in entry.element.iter():
            href = element.attrib.get("href")
            if href:
                yield feed_path, source_url, href
        for name in ("content", "summary"):
            for block in entry.findall(name):
                fragment = helpers.parse_html(block.text)
                for node in fragment.find_all():
                    href = node.attr("href")
                    if href:
                        yield feed_path, source_url, href


def built_links(root):
    """Yield (file, source URL, href) for every built HTML page and feed."""
    for path in sorted(root.rglob("*.html")):
        document = helpers.parse_html(path.read_text(encoding="utf-8"))
        source_url = page_url(root, path)
        for node in document.find_all():
            href = node.attr("href")
            if href:
                yield path, source_url, href
    for path in sorted(root.rglob("atom.xml")):
        feed = helpers.parse_xml(path.read_text(encoding="utf-8"))
        if feed.local_name == "feed":
            yield from feed_links(feed, path)


class PublishedUrlTests(unittest.TestCase):
    def test_published_urls_resolve(self):
        paths = published_paths()
        self.assertEqual(len(paths), PUBLISHED_URL_COUNT)
        for root in build_roots():
            for url_path in paths:
                with self.subTest(build=str(root), url=url_path):
                    self.assertTrue(
                        url_file(root, url_path).is_file(),
                        f"{url_path} does not resolve in {root}",
                    )

    def test_add_wpa_public_url_is_stable(self):
        url_path = "/operations/add-wpa-supplicant-to-systemd/"
        self.assertIn(url_path, published_paths())
        for root in build_roots():
            with self.subTest(build=str(root)):
                self.assertTrue(
                    url_file(root, url_path).is_file(),
                    f"{url_path} does not resolve in {root}",
                )

    def test_new_urls_exist(self):
        """The About, tag and feed URLs are served and are purely additive.

        Tag pages are derived from the published posts (23 tags when this
        was written), so a post with a new tag needs no change here.
        """
        slugs = {tag_slug(tag) for tag in helpers.published_tags()}
        self.assertTrue(slugs)
        self.assertNotIn("", slugs)
        new_paths = ["/about/", "/tags/", "/atom.xml"]
        new_paths += [f"/tags/{slug}/" for slug in sorted(slugs)]
        published = published_paths()

        for root in build_roots():
            published_files = {
                url_file(root, path).resolve(): path for path in published
            }
            for url_path in new_paths:
                with self.subTest(build=str(root), url=url_path):
                    target = url_file(root, url_path)
                    self.assertTrue(
                        target.is_file(),
                        f"{url_path} does not resolve in {root}",
                    )
                    self.assertNotIn(url_path, published)
                    self.assertNotIn(
                        target.resolve(),
                        published_files,
                        f"{url_path} is served by a published URL's file",
                    )
            with self.subTest(build=str(root), check="tag directories"):
                built = {
                    path.name
                    for path in (root / "tags").iterdir()
                    if path.is_dir()
                }
                self.assertEqual(built, slugs)


class DraftUrlTests(unittest.TestCase):
    def test_draft_urls_absent_and_unlinked(self):
        drafts = sorted(
            helpers.expected_url(post)
            for post in helpers.posts()
            if post["draft"]
        )
        self.assertEqual(len(drafts), DRAFT_URL_COUNT)
        roots = build_roots()

        for root in roots:
            for url_path in drafts:
                with self.subTest(build=str(root), draft=url_path):
                    self.assertFalse(
                        url_file(root, url_path).is_file(),
                        f"{url_path} was built in {root}",
                    )

            for source_path, source_url, href in built_links(root):
                target = link_target(href, source_url)
                if target is None:
                    continue
                with self.subTest(
                    build=str(root), source=str(source_path), href=href
                ):
                    self.assertNotIn(
                        target,
                        drafts,
                        f"{source_path} links to draft URL {target}",
                    )


if __name__ == "__main__":
    unittest.main()
