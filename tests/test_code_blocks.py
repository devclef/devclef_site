"""Code blocks converted from the legacy `:::lang` markers, and the Copy control.

Standard library only. Reads the built HTML from SITE_NEXT_OUT, falling back to
SITE_OUT. Each test builds its own data and keeps no module-level state.
"""
from __future__ import annotations

import hashlib
import pathlib
import re
import unittest
from html.parser import HTMLParser

from tests.site_helpers import site_dir

ROOT = pathlib.Path(__file__).resolve().parent.parent

# Fixed manifest of converted files. Later conversion tasks add their files here.
# "page" is the built path under the output folder, or None for a draft (checked
# in the source). Each block, in page order: language, line count, first line,
# last line, and a SHA-256 (first 16 hex) of the original code. Code is
# normalised the same way everywhere: lines stripped, blank lines dropped,
# joined with "\n". Values come from the original `:::lang` blocks.
MIGRATION = (
    {
        "source": "content/code/clientserver-python-scripts.md",
        "page": "code/clientserver-python-scripts/index.html",
        "blocks": (
            ("python", 20, "[jmorgan@arch-dopey ~]$ cat server.py", "c.close()", "757f6a7df5cffeac"),
            ("python", 27, "[jmorgan@arch-dopey ~]$ cat tcpSend.py", "[jmorgan@arch-dopey ~]$", "e21100352d627266"),
            ("bash", 16, "#One terminal", "[jmorgan@arch-dopey ~]$", "0bd3b67dfb138f6a"),
        ),
    },
    {
        "source": "content/code/gopro-ffmpeg-conversion.md",
        "page": None,
        "blocks": (
            ("bash", 62, "ffmpeg version n5.0 Copyright (c) 2000-2022 the FFmpeg developers", "[dopey@dopey-desktop raw_360_footage]$", "02f2807e48c78c93"),
        ),
    },
    {
        "source": "content/code/onconnect-monitoradjust-system-configuration-based-on-network.md",
        "page": "code/onconnect-monitoradjust-system-configuration-based-on-network/index.html",
        "blocks": (
            ("bash", 73, "#no network, no macs found, default config", "[jpyth@arch-jpyth ~]$", "75666b3d3c90835a"),
        ),
    },
    {
        "source": "content/code/onconnect-updated-to-handle-additional-trigger.md",
        "page": "code/onconnect-updated-to-handle-additional-trigger/index.html",
        "blocks": (
            ("bash", 29, "#Unplugging the power cable", "with the configuration. I'd normally only have one.", "5054506bd3095ac8"),
        ),
    },
)

LEGACY_MARKER = re.compile(r"^\s*:::\w+", re.MULTILINE)
SHORTCODE_OPEN = re.compile(r'\{%\s*code\(language="([^"]*)"\)\s*%\}')
SHORTCODE_END = re.compile(r"\{%\s*end\s*%\}")


def normalise(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if line.strip()]


def digest(lines: list[str]) -> str:
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()[:16]


class Blocks(HTMLParser):
    """Collects figure.code-block (label, code, pre > code), scripts, buttons."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocks: list[dict] = []
        self.scripts: list[dict] = []
        self.buttons = 0
        self.copy_text = False
        self._cur = None
        self._in = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        classes = (a.get("class") or "").split()
        if tag == "figure" and "code-block" in classes:
            self._cur = {"lang": "", "code": "", "pre_code": False, "_pre": False}
            self.blocks.append(self._cur)
        elif self._cur is not None:
            if tag == "figcaption" and "code-lang" in classes:
                self._in = "lang"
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
        if tag in ("figcaption", "code"):
            self._in = None
        elif tag == "figure":
            self._cur = None

    def handle_data(self, data):
        if self._cur is not None and self._in:
            self._cur[self._in] += data
        if data.strip() == "Copy":
            self.copy_text = True


def parse(path: pathlib.Path) -> Blocks:
    parser = Blocks()
    parser.feed(path.read_text(encoding="utf-8"))
    return parser


class CodeBlockMigration(unittest.TestCase):
    def check_code(self, lines, block):
        _, count, first, last, sha = block
        self.assertEqual(len(lines), count)
        self.assertEqual(lines[0], first)
        self.assertEqual(lines[-1], last)
        self.assertEqual(digest(lines), sha)

    def test_converted_blocks_preserve_code_and_position(self):
        for entry in MIGRATION:
            source = (ROOT / entry["source"]).read_text(encoding="utf-8")
            expected = entry["blocks"]
            with self.subTest(source=entry["source"], check="no legacy marker"):
                self.assertIsNone(LEGACY_MARKER.search(source))
            if entry["page"] is None:
                # A draft is not built: check the shortcodes in the source.
                with self.subTest(source=entry["source"], check="draft source"):
                    self.assertEqual(SHORTCODE_OPEN.findall(source), [b[0] for b in expected])
                    parts = SHORTCODE_END.split(source)[:-1]
                    self.assertEqual(len(parts), len(expected))
                    for index, block in enumerate(expected):
                        opening = list(SHORTCODE_OPEN.finditer(parts[index]))[-1]
                        self.check_code(normalise(parts[index][opening.end():]), block)
                continue
            page = parse(site_dir() / entry["page"])
            with self.subTest(source=entry["source"], check="count"):
                self.assertEqual(len(page.blocks), len(expected))
            for index, block in enumerate(expected):
                if index >= len(page.blocks):
                    break
                found = page.blocks[index]
                with self.subTest(source=entry["source"], block=index):
                    self.assertEqual(found["lang"].strip(), block[0])
                    self.assertTrue(found["pre_code"], "needs pre > code")
                    self.check_code(normalise(found["code"]), block)

    def test_copy_control_is_added_by_local_script(self):
        page_path = site_dir() / MIGRATION[0]["page"]
        page = parse(page_path)
        scripts = [s for s in page.scripts if (s.get("src") or "").endswith("/js/night.js")]
        self.assertEqual(len(scripts), 1)
        self.assertIn("defer", scripts[0])
        src = scripts[0]["src"]
        config = (ROOT / "config.toml").read_text(encoding="utf-8")
        base = re.search(r'^base_url\s*=\s*"([^"]*)"', config, re.MULTILINE).group(1).rstrip("/")
        local = (src.startswith("/") and not src.startswith("//")) or src.startswith(base + "/")
        self.assertTrue(local, f"night.js must be local, got {src}")
        # The static HTML has no Copy control.
        self.assertEqual(page.buttons, 0)
        self.assertFalse(page.copy_text)
        self.assertNotIn("code-copy", page_path.read_text(encoding="utf-8"))
        # The local script creates it.
        js = ROOT / "themes/night/static/js/night.js"
        self.assertTrue(js.is_file())
        text = js.read_text(encoding="utf-8")
        self.assertIn('createElement("button")', text)
        self.assertIn("code-copy", text)
        self.assertIn('"Copy"', text)


if __name__ == "__main__":
    unittest.main()
