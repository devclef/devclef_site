"""Tests for the shared Night shell: landmarks, sidebar, footer and theme CSS.

Reads built HTML from SITE_NEXT_OUT (falling back to SITE_OUT). Standard
library only. Every test parses its own data; no module-level mutable state.
"""
from __future__ import annotations

import re
import tomllib
import unittest

from tests import site_helpers as h

NAV_LABELS = ["Writing", "Projects", "About", "GitHub", "RSS"]
TOKENS = [
    "ground", "surface", "surface-active", "line", "line-strong", "text",
    "text-soft", "muted", "accent", "accent-hover", "on-accent", "note-bg",
    "note-line", "note-text", "topic-operations", "topic-code", "topic-tuba",
    "topic-reef-tank",
]


def page(url):
    return h.parse_html(h.site_file(url).read_text(encoding="utf-8"))


def css():
    return h.site_file("/css/night.css").read_text(encoding="utf-8")


def token_values():
    block = re.search(r":root\s*\{(.*?)\}", css(), re.S).group(1)
    return dict(re.findall(r"--([\w-]+)\s*:\s*([^;]+);", block))


def luminance(hex_colour):
    channels = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def sample_urls():
    published = h.published_posts()
    post = next(p for p in published if p["topic"] != "reef-tank")
    tag = next(iter(h.published_tags()))
    return {
        "home": "/",
        "topic": f"/{post['topic']}/",
        "tag": f"/tags/{tag}/",
        "post": f"/{post['topic']}/{post['slug']}/",
        "about": "/about/",
    }


def current_items(doc):
    nav = doc.find("nav", class_="site-nav")
    return [a.text.strip() for a in nav.find_all("a") if a.attr("aria-current")]


class ShellStructure(unittest.TestCase):
    def test_skip_link_first_and_targets_main(self):
        doc = page("/")
        body = doc.find("body")
        first = next(c for c in body.children if c.tag)
        self.assertEqual(first.tag, "a")
        self.assertEqual(first.attr("href"), "#main")
        self.assertIsNotNone(doc.find_by_id("main"))

    def test_landmarks_are_page_level(self):
        doc = page("/")
        for tag in ("header", "main", "footer"):
            nodes = doc.find_all(tag)
            self.assertEqual(len(nodes), 1, tag)
            parent = nodes[0].parent
            while parent is not None:
                self.assertNotIn(
                    parent.tag,
                    ("main", "aside", "article", "section", "header", "footer"),
                    tag,
                )
                parent = parent.parent
        self.assertEqual(doc.find("main").attr("id"), "main")
        self.assertIsNotNone(doc.find("nav"))

    def test_sidebar_has_bio_nav(self):
        doc = page("/")
        side = doc.find("aside")
        self.assertIsNotNone(side.find("nav"))
        bio = h.load_toml()["extra"].get("bio")
        if bio:
            self.assertIn(bio, side.text)

    def test_footer_year_comes_from_build(self):
        # The year is whatever the build wrote; it must be consistent on
        # every page and never hard-coded in the theme CSS.
        years = set()
        for url in sample_urls().values():
            text = page(url).find("footer").text
            year = re.search(r"©\s*(\d{4})", text)
            self.assertIsNotNone(year, url)
            years.add(year.group(1))
            self.assertIn(h.load_toml()["extra"].get("author", ""), text)
        self.assertEqual(len(years), 1)

    def test_baseline_head_metadata(self):
        for url in sample_urls().values():
            doc = page(url)
            self.assertEqual(doc.find("html").attr("lang"), "en")
            head = doc.find("head")
            self.assertIsNotNone(head.find("meta", charset="utf-8"))
            self.assertIn(
                "width=device-width",
                head.find("meta", name="viewport").attr("content"),
            )
            self.assertTrue(head.find("title").text.strip())
            self.assertTrue(head.find("meta", name="description").attr("content").strip())
            self.assertIsNotNone(head.find("link", rel="stylesheet"))

    def test_favicon_file_and_link(self):
        self.assertTrue(h.site_file("/favicon.svg").is_file())
        link = page("/").find("head").find("link", rel="icon")
        self.assertIsNotNone(link)
        self.assertTrue(link.attr("href").endswith("/favicon.svg"))


class Navigation(unittest.TestCase):
    def test_exact_labels(self):
        for name, url in sample_urls().items():
            nav = page(url).find("nav", class_="site-nav")
            labels = [a.text.strip() for a in nav.find_all("a")]
            self.assertEqual(labels, NAV_LABELS, name)

    def test_current_item_per_page(self):
        expected = {"home": "Writing", "topic": "Writing", "tag": "Writing",
                    "post": "Writing", "about": "About"}
        for name, url in sample_urls().items():
            self.assertEqual(current_items(page(url)), [expected[name]], name)

    def test_rss_points_at_atom(self):
        nav = page("/").find("nav", class_="site-nav")
        self.assertEqual(nav.find_all("a")[-1].attr("href"), "/atom.xml")


class NowBlock(unittest.TestCase):
    def test_now_block_follows_data_file(self):
        with h.repo_path("data/now.toml").open("rb") as f:
            text = tomllib.load(f).get("text", "").strip()
        for url in ("/", sample_urls()["post"]):
            now = page(url).find(class_="now")
            if text:
                self.assertIsNotNone(now, url)
                self.assertIn(text, now.text)
            else:
                self.assertIsNone(now, url)


class ThemeCss(unittest.TestCase):
    def test_tokens_defined(self):
        values = token_values()
        for name in TOKENS:
            self.assertRegex(values.get(name, ""), r"^#[0-9A-Fa-f]{6}$", name)

    def test_six_font_faces_local_with_swap(self):
        text = css()
        faces = re.findall(r"@font-face\s*\{(.*?)\}", text, re.S)
        self.assertEqual(len(faces), 6)
        families = set()
        for face in faces:
            self.assertRegex(face, r"font-display:\s*swap")
            url = re.search(r"url\(\s*[\"']?([^\"')]+)", face).group(1)
            self.assertNotRegex(url, r"^(https?:)?//")
            families.add(re.search(r"font-family:\s*\"([^\"]+)\"", face).group(1))
        self.assertEqual(families, {"Inter", "Space Grotesk", "JetBrains Mono"})
        self.assertNotRegex(text, r"https?://")

    def test_font_files_exist_in_build(self):
        for name in re.findall(r"\.\./fonts/([\w.-]+\.woff2)", css()):
            self.assertTrue(h.site_file(f"/fonts/{name}").is_file(), name)

    def test_focus_reduced_motion_and_hit_area(self):
        text = css()
        self.assertRegex(text, r":focus-visible\s*\{[^}]*outline:\s*2px solid var\(--accent\)")
        self.assertRegex(text, r"@media \(prefers-reduced-motion: reduce\)")
        self.assertRegex(text, r"min-height:\s*44px")
        nav_rule = re.search(r"\.site-nav a\s*\{([^}]*)\}", text)
        self.assertIsNotNone(nav_rule)
        self.assertIn("44px", nav_rule.group(1))

    def test_860_stack_order_and_720_measure(self):
        text = css()
        media = re.search(r"@media \(max-width: 860px\)\s*\{(.*?)\n\}", text, re.S).group(1)
        areas = re.findall(
            r'"(\w+)"', re.search(r"grid-template-areas:(.*?);", media, re.S).group(1)
        )
        self.assertEqual(areas, ["brand", "nav", "main", "bio", "now", "footer"])
        self.assertRegex(text, r"\.post-body\s*\{[^}]*max-width:\s*720px")

    def test_text_contrast_at_least_4_5(self):
        v = token_values()
        pairs = []
        for fg in ("text", "text-soft", "muted", "accent", "accent-hover",
                   "topic-operations", "topic-code", "topic-tuba", "topic-reef-tank"):
            for bg in ("ground", "surface"):
                pairs.append((fg, bg))
        pairs += [("on-accent", "accent"), ("note-text", "note-bg"), ("text", "surface-active")]
        for fg, bg in pairs:
            self.assertGreaterEqual(contrast(v[fg], v[bg]), 4.5, f"{fg} on {bg}")


if __name__ == "__main__":
    unittest.main()
