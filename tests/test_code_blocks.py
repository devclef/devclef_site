"""Code blocks converted from the legacy `:::lang` markers, and the Copy control.

Standard library only. Reads the built HTML from SITE_NEXT_OUT, falling back to
SITE_OUT. Each test builds its own data and keeps no module-level state.
"""
from __future__ import annotations

import hashlib
import html
import pathlib
import re
import unittest
from html.parser import HTMLParser

from tests.site_helpers import site_dir

ROOT = pathlib.Path(__file__).resolve().parent.parent

# Fixed manifest. "page" is the built path, or None for a draft (checked in the
# source). Per block, in page order: language, line count, leading spaces of the
# first line, and the SHA-256 of the exact original code: the text of the old
# `:::lang` block (git history, before conversion) with only the four-space
# prefix removed and wrapper newlines trimmed. Leading spaces, trailing spaces
# and blank lines are kept, except trailing space after the very last character.
MIGRATION = (
    {
        "source": "content/code/clientserver-python-scripts.md",
        "page": "code/clientserver-python-scripts/index.html",
        "blocks": (
            ("python", 23, 0, "c8cfb26b18a7c533eddfd9ca5f766b4bdb10eecff9c9e96e70e5a0ccffa6cd24"),
            ("python", 27, 0, "cd84895f16a936d3eaaf6b34d92883a96fbc6d0710bcdd4371d12d21f8773818"),
            ("bash", 16, 0, "639b4c59b1343657c38cb1eb97c40292457e60b71b15ad9a1243dd4ae2689b9c"),
        ),
    },
    {
        "source": "content/code/gopro-ffmpeg-conversion.md",
        "page": None,
        "blocks": (
            ("bash", 62, 0, "2b056f7e5d626b405dcf94782a21f376013d4d5a6f2ea21db4fb5efe354b0158"),
        ),
    },
    {
        "source": "content/code/onconnect-monitoradjust-system-configuration-based-on-network.md",
        "page": "code/onconnect-monitoradjust-system-configuration-based-on-network/index.html",
        "blocks": (
            ("bash", 79, 0, "6203f398221641ebbbb23012014451203dd8c16fd467b85db637e48b5c3e0c2f"),
        ),
    },
    {
        "source": "content/code/onconnect-updated-to-handle-additional-trigger.md",
        "page": "code/onconnect-updated-to-handle-additional-trigger/index.html",
        "blocks": (
            ("bash", 29, 0, "08ce80b368336b277d18db5dc7557981316b7d29de18def1b8dadeba4cb27e47"),
        ),
    },
)

LEGACY_MARKER = re.compile(r"^\s*:::\w+", re.MULTILINE)
SHORTCODE_OPEN = re.compile(r'\{%\s*code\(\s*language\s*=\s*"([^"]*)"\s*\)\s*%\}')
SHORTCODE_END = re.compile(r"\{%\s*end\s*%\}")


def trim_wrapper(text: str) -> str:
    """Trim one leading and one trailing newline, and trailing space at the end."""
    if text.startswith("\n"):
        text = text[1:]
    if text.endswith("\n"):
        text = text[:-1]
    # Zola trims the shortcode body, so trailing spaces after the last code
    # character are not part of the block.
    return text.rstrip()


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class Blocks(HTMLParser):
    """Collects figure.code-block[data-language] parts, scripts and buttons."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.blocks: list[dict] = []
        self.scripts: list[dict] = []
        self.buttons = 0
        self._cur = None
        self._in = None
        self._stack: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        classes = (a.get("class") or "").split()
        if tag == "figure" and "code-block" in classes and "data-language" in a:
            self._cur = {"lang": a["data-language"], "label": "", "code": "",
                         "caption_span": False, "pre_code": False, "_pre": False,
                         "_cap": False}
            self.blocks.append(self._cur)
        elif self._cur is not None:
            if tag == "figcaption":
                self._cur["_cap"] = True
            elif tag == "span" and "code-language" in classes and self._cur["_cap"]:
                self._cur["caption_span"] = True
                self._in = "label"
            elif tag == "pre":
                self._cur["_pre"] = True
            elif tag == "code" and self._cur["_pre"]:
                self._cur["pre_code"] = True
                self._in = "code"
        if tag == "script":
            self.scripts.append(a)
        if tag == "button" or "code-copy" in classes:
            self.buttons += 1

    def handle_endtag(self, tag):
        if tag in ("span", "code"):
            self._in = None
        elif tag == "figcaption" and self._cur is not None:
            self._cur["_cap"] = False
        elif tag == "figure":
            self._cur = None

    def handle_data(self, data):
        if self._cur is not None and self._in:
            self._cur[self._in] += data

    def handle_entityref(self, name):
        self.handle_data(html.unescape(f"&{name};"))

    def handle_charref(self, name):
        self.handle_data(html.unescape(f"&#{name};"))


def parse(path: pathlib.Path) -> Blocks:
    parser = Blocks()
    parser.feed(path.read_text(encoding="utf-8"))
    return parser


class CodeBlockMigration(unittest.TestCase):
    def check_code(self, text, block):
        _, count, indent, digest = block
        lines = text.split("\n")
        self.assertEqual(sha(text), digest)
        self.assertEqual(len(lines), count)
        # No extra four spaces in front of the code.
        self.assertEqual(len(lines[0]) - len(lines[0].lstrip(" ")), indent)
        self.assertFalse(lines[0].startswith("    ") and indent < 4)

    def test_converted_blocks_preserve_code_and_position(self):
        for entry in MIGRATION:
            source = (ROOT / entry["source"]).read_text(encoding="utf-8")
            expected = entry["blocks"]
            with self.subTest(source=entry["source"], check="no legacy marker"):
                self.assertIsNone(LEGACY_MARKER.search(source))
            if entry["page"] is None:
                # A draft is not built: compare the shortcode body in the source.
                with self.subTest(source=entry["source"], check="draft source"):
                    self.assertEqual(SHORTCODE_OPEN.findall(source), [b[0] for b in expected])
                    parts = SHORTCODE_END.split(source)[:-1]
                    self.assertEqual(len(parts), len(expected))
                    for index, block in enumerate(expected):
                        opening = list(SHORTCODE_OPEN.finditer(parts[index]))[-1]
                        self.check_code(trim_wrapper(parts[index][opening.end():]), block)
                continue
            page = parse(site_dir() / entry["page"])
            with self.subTest(source=entry["source"], check="count"):
                self.assertEqual(len(page.blocks), len(expected))
            for index, block in enumerate(expected):
                if index >= len(page.blocks):
                    break
                found = page.blocks[index]
                with self.subTest(source=entry["source"], block=index):
                    self.assertEqual(found["lang"], block[0])
                    self.assertTrue(found["caption_span"], "needs figcaption > span.code-language")
                    self.assertEqual(found["label"].strip(), block[0])
                    self.assertTrue(found["pre_code"], "needs pre > code")
                    self.check_code(found["code"], block)

    def test_copy_control_is_added_by_local_script(self):
        template = (ROOT / "themes/night/templates/page.html").read_text(encoding="utf-8")
        tags = re.findall(r"<script\b[^>]*night\.js[^>]*>", template)
        self.assertEqual(len(tags), 1)
        self.assertRegex(tags[0], r"\bdefer\b")
        self.assertRegex(tags[0], r"get_url\(\s*path\s*=\s*['\"]js/night\.js['\"]")
        self.assertNotRegex(tags[0], r"https?://")
        js = ROOT / "themes/night/static/js/night.js"
        self.assertTrue(js.is_file())
        text = js.read_text(encoding="utf-8")
        self.assertNotRegex(text, r"https?://")
        self.assertIn('createElement("button")', text)
        self.assertIn('"Copy"', text)
        # The built page loads it from this site, and has no Copy control itself.
        page_path = site_dir() / MIGRATION[0]["page"]
        page = parse(page_path)
        scripts = [s for s in page.scripts if (s.get("src") or "").endswith("/js/night.js")]
        self.assertEqual(len(scripts), 1)
        self.assertIn("defer", scripts[0])
        self.assertFalse(re.match(r"(https?:)?//", scripts[0]["src"]) and
                         "devclef.com" not in scripts[0]["src"])
        self.assertEqual(page.buttons, 0)
        self.assertNotIn("code-copy", page_path.read_text(encoding="utf-8"))
        self.assertNotRegex(page_path.read_text(encoding="utf-8"), r">\s*Copy\s*<")


if __name__ == "__main__":
    unittest.main()
