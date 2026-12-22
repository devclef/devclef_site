"""The built site makes no third-party requests on its own."""
from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path
from typing import NamedTuple
from urllib.parse import unquote, urlsplit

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

SITE_HOST = "devclef.com"
LOADING_RELS = frozenset(
    {
        "stylesheet",
        "icon",
        "apple-touch-icon",
        "mask-icon",
        "preload",
        "modulepreload",
        "prefetch",
        "preconnect",
        "dns-prefetch",
        "manifest",
    }
)
# The link relations that name a theme asset: a file the build must hold.
ASSET_RELS = frozenset(
    {
        "stylesheet",
        "icon",
        "apple-touch-icon",
        "mask-icon",
        "preload",
        "modulepreload",
    }
)
# Attributes that load a resource only on these elements.
ELEMENT_URL_ATTRS = {
    "video": ("poster",),
    "object": ("data",),
    "image": ("href", "xlink:href"),
    "use": ("href", "xlink:href"),
}

CSS_STRING = r'''"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*\''''
CSS_BARE_URL = r'''(?:\\.|[^\s"'()\\])+'''
# Strings and bare url() values are matched first: "/*" inside them is text.
CSS_COMMENT_RE = re.compile(
    rf"(?P<keep>{CSS_STRING}|url\(\s*{CSS_BARE_URL})|/\*.*?(?:\*/|\Z)",
    re.IGNORECASE | re.DOTALL,
)
CSS_URL_RE = re.compile(
    rf"(?P<kind>url\(|@import(?=\s*[\"']))\s*"
    rf"(?:(?P<string>{CSS_STRING})|(?P<bare>{CSS_BARE_URL}))",
    re.IGNORECASE | re.DOTALL,
)
CSS_ESCAPE_RE = re.compile(r"\\(?:([0-9a-f]{1,6})\s?|(\n)|(.))", re.IGNORECASE)
JS_URL_RE = re.compile(
    r"""https?://[^\s"'`<>;,)]*|(?<=["'`])\s*//[^\s"'`]+""", re.IGNORECASE
)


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


class Reference(NamedTuple):
    """A URL that the browser loads, and the element or rule that loads it."""

    element: str
    url: str


def clean_url(url):
    """Trim a URL, drop tabs and newlines, and read "\\" as "/", as browsers do."""
    return re.sub(r"[\t\r\n]", "", url.strip()).replace("\\", "/")


def is_external(url):
    """True unless a URL is relative, a data: URL or on https://devclef.com."""
    url = clean_url(url)
    if url.startswith("//"):
        return True
    try:
        parts = urlsplit(url)
        if parts.scheme in ("", "data"):
            return False
        origin = (parts.scheme, parts.hostname, parts.port or 443)
    except ValueError:
        return True
    return origin != ("https", SITE_HOST, 443)


def srcset_urls(value):
    """Return each candidate URL of a srcset; data: URLs may hold commas."""
    urls = []
    rest = re.sub(r"^[\s,]+", "", value)
    while rest:
        url = rest.split(maxsplit=1)[0]
        rest = rest[len(url):]
        if not url.endswith(","):
            rest = rest.partition(",")[2]
        urls.append(url.rstrip(","))
        rest = re.sub(r"^[\s,]+", "", rest)
    return urls


def unescape_css(value):
    def replace(match):
        code, newline, char = match.groups()
        if code:
            number = int(code, 16)
            return chr(number) if number <= 0x10FFFF else "\ufffd"
        return "" if newline else char

    return CSS_ESCAPE_RE.sub(replace, value)


def css_references(css):
    """Collect url() and @import references, ignoring CSS comments.

    The url() form of @import is reported as url().
    """
    css = CSS_COMMENT_RE.sub(lambda match: match["keep"] or " ", css)
    references = []
    for match in CSS_URL_RE.finditer(css):
        kind = "@import" if match["kind"].lower() == "@import" else "url()"
        value = match["bare"] or match["string"][1:-1]
        references.append(Reference(kind, unescape_css(value)))
    return references


def js_references(script):
    """Collect absolute URLs and quoted protocol-relative URLs in a script."""
    return [
        Reference("script URL", match[0].strip())
        for match in JS_URL_RE.finditer(script.replace("\\/", "/"))
    ]


def element_references(element):
    """Collect the URLs an element loads through its own attributes."""
    names = ["src", *ELEMENT_URL_ATTRS.get(element.tag, ())]
    rels = (element.attrs.get("rel") or "").lower().split()
    if element.tag == "link" and LOADING_RELS.intersection(rels):
        names.append("href")
    references = [
        Reference(f"<{element.tag} {name}>", element.attrs[name])
        for name in names
        if element.attrs.get(name)
    ]
    for name in ("srcset", "imagesrcset"):
        for url in srcset_urls(element.attrs.get(name) or ""):
            references.append(Reference(f"<{element.tag} {name}>", url))
    return references


def html_references(document):
    """Collect every resource reference in a parsed HTML document."""
    references = []
    for element in document.find_all():
        references.extend(element_references(element))
        nested = [
            (f"<{element.tag} style>", css_references(element.attrs.get("style") or ""))
        ]
        if element.tag == "style":
            nested.append(("<style>", css_references(element.text)))
        if element.tag == "script":
            nested.append(("<script>", js_references(element.text)))
        for owner, found in nested:
            references.extend(Reference(f"{owner} {ref.element}", ref.url) for ref in found)
    return references


def violations(source, references):
    """Return one message per external reference."""
    return [
        f"{source}: {ref.element} loads {ref.url!r}"
        for ref in references
        if is_external(ref.url)
    ]


def html_violations(source, html):
    """Return one message per external reference or embed element."""
    document = parse_html(html)
    embeds = [
        f"{source}: <{node.tag}> is not allowed: "
        f"{node.attrs.get('src') or node.attrs.get('data') or 'no URL'!r}"
        for node in document.find_all(EMBED_TAGS)
    ]
    return embeds + violations(source, html_references(document))


def built_files(suffix):
    """Return (path relative to the build, text) for each file with a suffix."""
    root = site_dir()
    return [
        (path.relative_to(root).as_posix(), path.read_text(encoding="utf-8"))
        for path in sorted(root.rglob(f"*{suffix}"))
    ]


def atom_contents():
    """Return (label, HTML) for each feed entry that has content."""
    feed = parse_xml((site_dir() / "atom.xml").read_text(encoding="utf-8"))
    result = []
    for entry in feed.findall("entry"):
        content = entry.find("content")
        if content is not None and content.text.strip():
            result.append((f"atom.xml entry {entry.find('id').text}", content.text))
    return result


def html_assets(document):
    """Return (kind, reference) for each theme asset an HTML document loads.

    Images are left out: those in post bodies are the owner's content.
    """
    assets = []
    for link in document.find_all("link"):
        rels = (link.attrs.get("rel") or "").lower().split()
        if "href" not in link.attrs or not ASSET_RELS.intersection(rels):
            continue
        kind = next((name for name in ("stylesheet", "icon") if name in rels), "link")
        assets.append((kind, Reference("<link href>", link.attrs["href"] or "")))
    for script in document.find_all("script"):
        if "src" in script.attrs:
            reference = Reference("<script src>", script.attrs["src"] or "")
            assets.append(("script", reference))
    return assets


def css_assets(css):
    """Return (kind, reference) for each file a stylesheet loads."""
    return [
        ("woff2" if urlsplit(ref.url).path.lower().endswith(".woff2") else "css", ref)
        for ref in css_references(css)
    ]


def asset_path(root, source, url):
    """Return the resolved build path of a URL held by the file `source`.

    Return None for a data: URL or a pure fragment, which load no file.
    """
    url = clean_url(url)
    if url.startswith("#") or url.lower().startswith("data:"):
        return None
    parts = urlsplit(url)
    path = unquote(parts.path)
    if parts.netloc or path.startswith("/"):
        return (root / path.lstrip("/")).resolve()
    return ((root / source).parent / path).resolve()


def asset_problem(root, source, url):
    """Return why a URL is not a usable file of the build, or None if it is."""
    if is_external(url):
        return "is not on this site"
    path = asset_path(root, source, url)
    if path is None:
        return None
    if not path.is_relative_to(root.resolve()):
        return "is outside the build"
    if not path.is_file():
        return "is not a file in the build"
    if path.stat().st_size == 0:
        return "is an empty file"
    return None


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

    def test_no_external_resource_requests(self):
        pages = built_files(".html")
        entries = atom_contents()
        styles = built_files(".css")
        self.assertTrue(pages, "no HTML page in the build")
        self.assertTrue(entries, "no Atom entry with content in the build")
        self.assertTrue(styles, "no CSS file in the build")

        found = []
        for source, html in pages + entries:
            found += html_violations(source, html)
        for source, css in styles:
            found += violations(source, css_references(css))
        for source, script in built_files(".js"):
            found += violations(source, js_references(script))
        self.assertEqual(found, [], "\n" + "\n".join(found))

    def test_all_theme_assets_resolve_inside_build(self):
        root = site_dir()
        assets = [
            (source, kind, ref)
            for source, html in built_files(".html")
            for kind, ref in html_assets(parse_html(html))
        ] + [
            (source, kind, ref)
            for source, css in built_files(".css")
            for kind, ref in css_assets(css)
        ]

        found = set()
        problems = []
        for source, kind, ref in assets:
            problem = asset_problem(root, source, ref.url)
            if problem:
                problems.append(f"{source}: {ref.element} {ref.url!r} {problem}")
            elif asset_path(root, source, ref.url) is not None:
                found.add(kind)
        self.assertEqual(problems, [], "\n" + "\n".join(problems))
        for kind in ("stylesheet", "icon", "script", "woff2"):
            with self.subTest(kind=kind):
                self.assertIn(kind, found, f"the build loads no {kind} file")


class AssetTest(unittest.TestCase):
    """The asset helpers, on made-up input."""

    def test_html_assets_are_theme_assets_only(self):
        html = """
            <link rel="stylesheet" href="/a.css">
            <link rel="Shortcut ICON" href="/a.svg">
            <link rel="preload" href="/a.woff2">
            <link rel="canonical" href="/page/">
            <link rel="alternate" href="/atom.xml">
            <script src="/a.js"></script>
            <script>inline()</script>
            <img src="/photo.png">
        """
        self.assertEqual(
            [(kind, ref.url) for kind, ref in html_assets(parse_html(html))],
            [
                ("stylesheet", "/a.css"),
                ("icon", "/a.svg"),
                ("link", "/a.woff2"),
                ("script", "/a.js"),
            ],
        )

    def test_asset_problem(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "site"
            (root / "css").mkdir(parents=True)
            (root / "css" / "a b.css").write_text("a { top: 0 }", encoding="utf-8")
            (root / "empty.js").touch()
            (Path(folder) / "outside.js").write_text("1", encoding="utf-8")
            cases = [
                ("https://devclef.com/css/a%20b.css?v=1#x", None),
                ("/css/a%20b.css", None),
                ("a%20b.css", None),
                ("../css/a%20b.css", None),
                ("data:image/png;base64,AA", None),
                ("#mark", None),
                ("https://cdn.example/a.css", "is not on this site"),
                ("../../outside.js", "is outside the build"),
                ("/%2e%2e/outside.js", "is outside the build"),
                ("/missing.css", "is not a file in the build"),
                ("css/a%20b.css", "is not a file in the build"),
                ("/css/", "is not a file in the build"),
                ("", "is not a file in the build"),
                ("/empty.js", "is an empty file"),
            ]
            for url, problem in cases:
                with self.subTest(url=url):
                    self.assertEqual(asset_problem(root, "css/night.css", url), problem)


class CollectorTest(unittest.TestCase):
    """The collectors catch each external form, on made-up input."""

    def assert_caught(self, messages, element, url="https://cdn.example/x"):
        self.assertTrue(
            any(
                message.startswith("fake: ") and element in message and url in message
                for message in messages
            ),
            f"{element} {url} not reported in {messages}",
        )

    def test_external_html_is_caught(self):
        url = "https://cdn.example/x"
        cases = [
            (f'<img src="{url}">', "<img src>"),
            (f'<script src="{url}"></script>', "<script src>"),
            (f'<audio><source src="{url}"></audio>', "<source src>"),
            (f'<img srcset="/a.png 1x, {url} 2x">', "<img srcset>"),
            (f'<img srcset="data:image/png;base64,AA 1x, {url}">', "<img srcset>"),
            (f'<link rel="preload" imagesrcset="{url} 2x">', "<link imagesrcset>"),
            (f'<video poster="{url}"></video>', "<video poster>"),
            (f'<object data="{url}"></object>', "<object data>"),
            (f'<svg><image href="{url}"/></svg>', "<image href>"),
            (f'<svg><image xlink:href="{url}"/></svg>', "<image xlink:href>"),
            (f'<svg><use href="{url}"/></svg>', "<use href>"),
            (f'<svg><use xlink:href="{url}"/></svg>', "<use xlink:href>"),
            (f"<style>p {{ background: url({url}) }}</style>", "<style> url()"),
            (f'<style>@import "{url}";</style>', "<style> @import"),
            (f"<p style=\"background: url('{url}')\">a</p>", "<p style> url()"),
            (f'<script>load("{url}")</script>', "<script> script URL"),
        ]
        for rel in sorted(LOADING_RELS) + ["Shortcut ICON", "alternate stylesheet"]:
            cases.append((f'<link rel="{rel}" href="{url}">', "<link href>"))
        for html, element in cases:
            with self.subTest(html=html):
                self.assert_caught(html_violations("fake", html), element)

    def test_embeds_are_caught_even_when_local(self):
        for tag, attr in (("iframe", "src"), ("embed", "src"), ("object", "data")):
            with self.subTest(tag=tag):
                messages = html_violations("fake", f'<{tag} {attr}="/x"></{tag}>')
                self.assert_caught(messages, f"<{tag}>", "/x")
                self.assertTrue(html_violations("fake", f"<{tag}></{tag}>"))

    def test_external_css_is_caught(self):
        url = "https://cdn.example/x"
        cases = [
            (f"a {{ background: url({url}) }}", "url()"),
            (f'a {{ background: URL( "{url}" ) }}', "url()"),
            (f"a {{ background: url('{url}') }}", "url()"),
            (f'@import "{url}";', "@import"),
            (f"@IMPORT '{url}' print;", "@import"),
            (f'@import/* note */"{url}";', "@import"),
            (f"@import url({url});", "url()"),
            (f'@import url("{url}");', "url()"),
            (f'a {{ content: "/*" }} b {{ background: url({url}) }}', "url()"),
            (r'a { background: url("https\3a //cdn.example/x") }', "url()"),
        ]
        for css, element in cases:
            with self.subTest(css=css):
                self.assert_caught(violations("fake", css_references(css)), element)

    def test_css_comments_are_ignored(self):
        css = '/* url(https://cdn.example/x)\n@import "//cdn.example/y"; */ a { top: 0 }'
        self.assertEqual(css_references(css), [])

    def test_external_js_is_caught(self):
        cases = [
            ('load("https://cdn.example/x")', "https://cdn.example/x"),
            ("load('HTTP://cdn.example/x')", "HTTP://cdn.example/x"),
            ('load("//cdn.example/x")', "//cdn.example/x"),
            ("load('//cdn.example/x')", "//cdn.example/x"),
            ("load(`//cdn.example/x`)", "//cdn.example/x"),
            (r'load("https:\/\/cdn.example\/x")', "https://cdn.example/x"),
        ]
        for script, url in cases:
            with self.subTest(script=script):
                messages = violations("fake", js_references(script))
                self.assert_caught(messages, "script URL", url)

    def test_local_js_is_allowed(self):
        script = 'var a = 1; // a note\nload("/x.js"); load("https://devclef.com/x.js");'
        self.assertEqual(violations("fake", js_references(script)), [])

    def test_origin_comparison(self):
        external = [
            "https://cdn.example/x",
            "  https://cdn.example/x  ",
            "HTTPS://CDN.EXAMPLE/x",
            "http://devclef.com/x",
            "//devclef.com/x",
            " //cdn.example/x",
            r"\\cdn.example\x",
            "https://devclef.com.example/x",
            "https://devclef.com@cdn.example/x",
            "https://devclef.com:8443/x",
            "https://www.devclef.com/x",
            "https://[broken/x",
        ]
        local = [
            "",
            "x.png",
            "../fonts/x.woff2",
            "/x.png",
            "#mark",
            "?page=2",
            "data:image/png;base64,AA",
            "https://devclef.com",
            "https://devclef.com/x",
            " HTTPS://DevClef.COM/x\n",
        ]
        for url in external:
            with self.subTest(url=url):
                self.assertTrue(is_external(url))
        for url in local:
            with self.subTest(url=url):
                self.assertFalse(is_external(url))

    def test_navigation_and_local_references_are_allowed(self):
        html = """
            <link rel="alternate" href="https://cdn.example/feed">
            <link rel="canonical" href="https://cdn.example/page">
            <link rel="stylesheet" href="https://devclef.com/x.css">
            <a href="https://cdn.example/page">a link</a>
            <svg><use href="#mark"/></svg>
            <img src="x.png" srcset="data:image/png;base64,AA 1x, /x.png 2x">
            <p style="background: url(/x.png)">text</p>
        """
        self.assertEqual(html_violations("fake", html), [])


if __name__ == "__main__":
    unittest.main()
