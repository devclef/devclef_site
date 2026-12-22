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

from tests.site_helpers import parse_html, parse_xml, site_dir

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
    {
        "source": "content/operations/add-wpa_supplicant-to-systemd.md",
        "page": "operations/add-wpa-supplicant-to-systemd/index.html",
        "blocks": (
            ("bash", 13, 0, "e3d664c8a7576b3166ed8861b2562a97ec1f341c5e30ce4ed4f06b26beba016f"),
            ("bash", 19, 0, "67ea3e083a2a057083ce197c116425b16d3b12458722a1128857b58c2679eabe"),
            ("bash", 7, 0, "62049aa2b67f32805262b74553d8119c29b12e3b042b5f64941e21577b5df461"),
            ("bash", 39, 0, "984e50a3a0536d02f44406dacdb7d967470b846ae50b7ff019502a696e28c227"),
            ("bash", 31, 0, "d7a512730a1bc4feb70a31d7b0e1e9251254a200916c98efb6c47a5e9c400b28"),
        ),
    },
    {
        "source": "content/operations/configuring-irssi.md",
        "page": "operations/configuring-irssi/index.html",
        "blocks": (
            ("bash", 10, 0, "caa3dd1b676b3332b71cff8f73a8142d3138123ee5b86f995dfde214e1a5ea3a"),
            ("bash", 5, 0, "ac23507899d5da2806574b30f8c0048efbe2729d2cf31ab517e164c6de6293a8"),
            ("bash", 4, 0, "30809eb2076fe47ae21881a6a8de251c6f5e2f3bba6201d49c14d2ee421ef528"),
            ("bash", 7, 0, "eecf1611bbe100d6d708734fcf07a44ef90806b0ed34b25a06e7a8cd793db7a0"),
            ("bash", 25, 0, "7af1f29c492f99d5613bb6bb53f8ae82a8c59e1f08cfc20dd8c0d0bcb9c47e5c"),
            ("bash", 20, 0, "eaebd24890bf06b8191b8484f8f11f2f1a4294ab5d99b4dfc7931ca1be6d1cae"),
        ),
    },
    {
        "source": "content/operations/elastic-search-snapshots.md",
        "page": "operations/elasticsearch-snapshot/index.html",
        "blocks": (
            ("bash", 7, 0, "585f34c43ba4a7facdc512b038dc2b64842059dbfdc1066fee95ad35675a78dc"),
            ("bash", 5, 0, "1e3411924716893ce4548579244c21f609fc974a67791b2e9f50ba55d745e85d"),
            ("bash", 7, 0, "e5095727576723d250fb670e67f2cc6610f3895818b751f8adca5ca0fd854e98"),
            ("bash", 25, 0, "c6c32b51a343b1a1aa949b23fc2a11091715c04c22f682f1a1302e0a6473ab22"),
            ("bash", 6, 0, "3f205395fb15f2dd784340234046b49ef5347477a6c12021d45c57b295f18b86"),
        ),
    },
    {
        "source": "content/operations/garmin-elk.md",
        "page": "operations/garmin-elk/index.html",
        "blocks": (
            ("bash", 8, 0, "1ce35170ab9692707a1947bb460cc43ea610faa6ea68298fed50d27ac7aa7f88"),
            ("bash", 16, 0, "7d04babbdd2cf35aa1d7c0221d37fd98495600ce870c8ac01fcc9d03f11d8a8b"),
            ("bash", 18, 0, "93122e88961bd2eea666ce3ce9e548f56e0422905b1cfdad9a53c309e7849cc2"),
        ),
    },
    {
        "source": "content/operations/logstash-filter-alert.md",
        "page": "operations/logstash-filter-alert/index.html",
        "blocks": (
            ("bash", 15, 0, "afe081f4608ca4fb57dedeb94b915a4e46b027b31a48354843f7cc1ea461eb64"),
            ("bash", 10, 0, "50338cb84c0f966b59351012728bd177419b3d5c19b5896315971f6e0da8fac8"),
            ("bash", 10, 0, "e873f80e32424b64bac57293a87375614b580c28b41fa5a60682ec1ce2d65d54"),
            # The original first line had two leading spaces. Zola trims the
            # shortcode body, so the built block starts without them: hash and
            # indent below are of that text, the other lines are unchanged.
            ("bash", 8, 0, "bda4f4e0c95555c9c4f013aef0c64f90d681074d0fffc527bc12294301030d45"),
            ("bash", 12, 0, "fbb18df658aeea1ec657741c1863e549e3b04051195a9748c4811faeb626792c"),
            ("ruby", 21, 0, "066ec7398e5ba98c891623254d1780088d003b32bd63675007f9403723a8628c"),
        ),
    },
    {
        "source": "content/operations/logstash-filter-merge.md",
        "page": "operations/logstash-filter-merge/index.html",
        "blocks": (
            ("code", 51, 0, "1e450d5b1d2baed54bec1bc06da6b4c86e78503ca3ebb6a4403b94c2d9da481c"),
            ("code", 7, 0, "46a734923ce75324deaedd82d9b3f8453806d37a68fb4aa28efeb267a0690bce"),
            ("code", 60, 0, "68e23ed88a141d37a4107ce68909991df48befe92521e1ed8f0158a50e392b1b"),
        ),
    },
    {
        "source": "content/operations/logstash-learnings.md",
        "page": "operations/logstash-learnings/index.html",
        "blocks": (
            ("bash", 18, 0, "685ed09806970839281d3802ad8ece5fe629951271bcf7810ad817b7bd876c7a"),
            ("bash", 1, 0, "b5ab9f11fe0e36466eed59e6144a411bea64336b107aff0abac21839584848ab"),
        ),
    },
    {
        "source": "content/operations/logstash-rabbitmq-integration.md",
        "page": None,
        "blocks": (
            ("code", 9, 0, "a694cd5b7d9f909b0965184adcc2b4049a34d7026415d671e0a3d5f1ea473fbf"),
            ("code", 12, 0, "4f611a149a1999170a3f21fb2bf50d4b93f80d720499adba05147daef49bc68a"),
            ("code", 2, 0, "106c9f2a4a1ded06589b24a2b1d5ce708aef5e3bbb2a6083e688b611480948fb"),
        ),
    },
    {
        "source": "content/operations/logstash-rabbitmq-tuning.md",
        "page": "operations/logstash-rabbitmq-tuning/index.html",
        "blocks": (
            ("code", 9, 0, "a694cd5b7d9f909b0965184adcc2b4049a34d7026415d671e0a3d5f1ea473fbf"),
            ("code", 12, 0, "4f611a149a1999170a3f21fb2bf50d4b93f80d720499adba05147daef49bc68a"),
            ("code", 2, 0, "106c9f2a4a1ded06589b24a2b1d5ce708aef5e3bbb2a6083e688b611480948fb"),
        ),
    },
    {
        "source": "content/operations/ns2-dedicated-server-linux.md",
        "page": "operations/ns2-dedicated-server-linux/index.html",
        "blocks": (
            ("bash", 32, 0, "820a4357342cbfb6f6f34749cc9d7119f9ac8338060a22e43a8e0f7cb3fd52f0"),
        ),
    },
    {
        "source": "content/operations/one-usb-drive-two-partitions-much-useful.md",
        "page": "operations/one-usb-drive-two-partitions-much-useful/index.html",
        "blocks": (
            ("bash", 89, 0, "03ff33d3e496de7f8525fd9dc62fb96ccbfb47f5ed6903f9f06f34c077d3508a"),
            ("bash", 30, 0, "823c6af0f336efc728e8001b11e8dd4bd0f73a14b6858ce1919e65301004ae51"),
            ("bash", 20, 0, "ea6070002f29d2f191d2531e164138c98f61255e79d92f24705d090a3c037836"),
        ),
    },
    {
        "source": "content/operations/psg.md",
        "page": "operations/psg/index.html",
        "blocks": (
            ("bash", 12, 0, "4f5a278ff5b98d0e9603afe4e8d25002415a503722845ae5e9718a62eb311b53"),
        ),
    },
    {
        "source": "content/operations/spell-check.md",
        "page": "operations/spell-check/index.html",
        "blocks": (
            ("bash", 28, 0, "bc10cff541d794cf2842aa5b92fb063a5138acf6424647eaa3b1970802149ecf"),
        ),
    },
    {
        "source": "content/operations/unlimited-bash-history.md",
        "page": "operations/unlimited-bash-history/index.html",
        "blocks": (
            ("bash", 2, 0, "c9ebd1b76665814e46a149d0a3f8365cefa022d9ab0c042ce11e6c20829e7b81"),
        ),
    },
    {
        "source": "content/operations/varnish-and-pelican.md",
        "page": "operations/varnish/index.html",
        "blocks": (
            ("bash", 61, 0, "b3c1ddd77ad47c3d4cd28dc06e1c37af87c18fd968f3b6129fa7d30485918992"),
            ("bash", 4, 0, "c7057de1bec64c627cc9c303169e1cb3576860a8704e84b1fa49acc21a6a39be"),
            ("bash", 5, 0, "a1c8f0e47f3996225aff23bbf4b6951ed74ace27791c4fa0195a476352c37528"),
            # The original first line had one leading space. Zola trims the
            # shortcode body, so the built block starts without it.
            ("bash", 8, 0, "1d99bd2a15d6e0abbca1a127ebb6c021ce691afb7383e58d1c54947b5a8c87f6"),
            ("bash", 2, 0, "ad42aa37980e5efe0dcca99a4768fbfd4a9d7f369ca49d07efaaf545f3305766"),
            ("bash", 38, 0, "32fd0227fed39fe2a0a6216b76064fe0ce50acaf0d1b779ed30375aa02e19210"),
            ("bash", 1, 0, "89290f90b8e05eda88abed72184e8ca7911f7c58071e03c08618f6ea35805a8d"),
        ),
    },
    {
        "source": "content/operations/wireshark-fun.md",
        "page": "operations/wireshark-fun/index.html",
        "blocks": (
            ("bash", 1, 0, "a736dc6f5a07dc38f972bd264cfd6ff193776b6f2dff0f7b3a58848182557b8c"),
            ("bash", 11, 0, "da5891046b7e5bde2e34718766b191996d1bcb75497cd3f54491c5814e8de742"),
            ("bash", 15, 0, "0eff150a25376431d5766ca2b22858a433261581d11d9e5115b3f01057952214"),
        ),
    },
)

# SHA-256 of varnish-and-pelican.md as it was before conversion (git history),
# with each `:::bash` block (marker line and code lines) taken out. Front matter,
# `description` and prose must stay byte-for-byte the same.
VARNISH_PROSE_SHA = "4a645a748d8c84fbb143113ad09e4305e609e8f7b0585ee054b7d08c57f0eb71"
SHORTCODE_BLOCK = re.compile(
    r'\{% code\(language="[^"]*"\) %\}\n.*?\n\{% end %\}\n', re.DOTALL)

LEGACY_MARKER = re.compile(r"^\s*:::\w+", re.MULTILINE)
SHORTCODE_OPEN = re.compile(r'\{%\s*code\(\s*language\s*=\s*"([^"]*)"\s*\)\s*%\}')
SHORTCODE_END = re.compile(r"\{%\s*end\s*%\}")
# Any literal legacy marker, wherever it sits in built HTML or feed content.
LEGACY_ANYWHERE = re.compile(r":::(?:bash|code|python|ruby)\b")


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


def element_children(node, tag):
    return [child for child in node.children if child.tag == tag]


def has_code_block_ancestor(node):
    parent = node.parent
    while parent is not None:
        if parent.tag == "figure" and parent.has_class("code-block"):
            return True
        parent = parent.parent
    return False


def built_pages():
    return sorted(site_dir().rglob("*.html"))


class CodeBlockMigration(unittest.TestCase):
    def test_source_has_no_legacy_markers(self):
        sources = sorted((ROOT / "content").rglob("*.md"))
        self.assertTrue(sources)
        names = {path.relative_to(ROOT).as_posix() for path in sources}
        # Drafts are content files too, and are scanned like the rest.
        self.assertIn("content/code/gopro-ffmpeg-conversion.md", names)
        self.assertIn("content/operations/logstash-rabbitmq-integration.md", names)
        for path in sources:
            text = path.read_text(encoding="utf-8")
            with self.subTest(source=path.relative_to(ROOT).as_posix()):
                self.assertIsNone(LEGACY_MARKER.search(text))
                self.assertIsNone(LEGACY_ANYWHERE.search(text))

    def test_original_twenty_files_and_language_sequences(self):
        sources = [entry["source"] for entry in MIGRATION]
        self.assertEqual(len(sources), 20)
        self.assertEqual(len(set(sources)), 20)
        drafts = {entry["source"] for entry in MIGRATION if entry["page"] is None}
        self.assertEqual(drafts, {"content/code/gopro-ffmpeg-conversion.md",
                                  "content/operations/logstash-rabbitmq-integration.md"})
        languages = [block[0] for entry in MIGRATION for block in entry["blocks"]]
        self.assertEqual(len(languages), 59)
        counts = {lang: languages.count(lang) for lang in set(languages)}
        self.assertEqual(counts, {"bash": 47, "code": 9, "python": 2, "ruby": 1})
        for entry in MIGRATION:
            path = ROOT / entry["source"]
            with self.subTest(source=entry["source"]):
                self.assertTrue(path.is_file())
                found = SHORTCODE_OPEN.findall(path.read_text(encoding="utf-8"))
                self.assertEqual(found, [block[0] for block in entry["blocks"]])

    def test_built_code_figures_have_language_and_no_copy_button(self):
        pages = built_pages()
        self.assertTrue(pages)
        figures_seen = 0
        for path in pages:
            doc = parse_html(path.read_text(encoding="utf-8"))
            rel = path.relative_to(site_dir()).as_posix()
            for pre in doc.find_all("pre"):
                with self.subTest(page=rel, check="pre inside figure.code-block"):
                    self.assertTrue(has_code_block_ancestor(pre))
            for figure in doc.find_all("figure", class_="code-block"):
                figures_seen += 1
                with self.subTest(page=rel, figure=figures_seen):
                    lang = figure.attr("data-language")
                    self.assertTrue(lang, "needs a non-empty data-language")
                    captions = element_children(figure, "figcaption")
                    self.assertEqual(len(captions), 1)
                    labels = [span for span in element_children(captions[0], "span")
                              if span.has_class("code-language")]
                    self.assertEqual(len(labels), 1)
                    self.assertEqual(labels[0].text.strip(), lang)
                    pres = element_children(figure, "pre")
                    self.assertEqual(len(pres), 1)
                    self.assertEqual(len(element_children(pres[0], "code")), 1)
                    self.assertEqual(figure.find_all("button"), [])
            for button in doc.find_all("button"):
                with self.subTest(page=rel, check="no Copy button"):
                    self.assertNotEqual(button.text.strip().lower(), "copy")
                    self.assertFalse(button.has_class("code-copy"))
            with self.subTest(page=rel, check="no code-copy class"):
                self.assertEqual(doc.find_all(class_="code-copy"), [])
        # 57 published blocks: the manifest less the two drafts' blocks.
        published = sum(len(entry["blocks"]) for entry in MIGRATION if entry["page"])
        self.assertGreaterEqual(figures_seen, published)

    def test_no_legacy_marker_in_built_pages_or_feed(self):
        pages = built_pages()
        self.assertTrue(pages)
        for path in pages:
            text = html.unescape(path.read_text(encoding="utf-8"))
            with self.subTest(page=path.relative_to(site_dir()).as_posix()):
                self.assertIsNone(LEGACY_ANYWHERE.search(text))
        feed = parse_xml((site_dir() / "atom.xml").read_text(encoding="utf-8"))
        entries = feed.findall("entry")
        self.assertTrue(entries)
        for index, entry in enumerate(entries):
            for name in ("content", "summary"):
                for part in entry.findall(name):
                    with self.subTest(entry=index, part=name):
                        self.assertIsNone(LEGACY_ANYWHERE.search(html.unescape(part.text)))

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

    def test_varnish_keeps_description_and_prose(self):
        source = (ROOT / "content/operations/varnish-and-pelican.md").read_text(encoding="utf-8")
        self.assertEqual(sha(SHORTCODE_BLOCK.sub("", source)), VARNISH_PROSE_SHA)
        built = (site_dir() / "operations/varnish/index.html").read_text(encoding="utf-8")
        meta = re.findall(r'<meta\s+name="description"\s+content="([^"]*)"', built)
        self.assertEqual([html.unescape(m) for m in meta], ["Varnish and Pelican migration fun!"])
        text = html.unescape(built)
        for line in ("Install varnish, included in Fedora's Main repos",
                     'Notice the "hit deliver", compared to:'):
            self.assertIn(line, text)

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
