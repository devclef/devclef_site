"""Cut-over tests: config.toml is the Night config and the live build is Night."""
from __future__ import annotations

import re
import subprocess
import unittest
from html.parser import HTMLParser

from tests.site_helpers import (
    front_matter,
    load_toml,
    repo_path,
    site_dir,
    topic_sections,
)

# Tracked paths that may still name the old theme: owner-only files and this test.
NAME_ALLOWED_PREFIXES = (".kiro/", ".github/")
NAME_ALLOWED_FILES = ("CLAUDE.md", "tests/test_cut_over.py")

TERMINUS_KEYS = (
    "ignored_content",
    "main_menu",
    "socials",
    "author",
    "responsive_images",
)

SECTION_TERMINUS_KEYS = ("paginate_by", "transparent")


def _taxonomies(config):
    return [tax for tax in config.get("taxonomies", []) if isinstance(tax, dict)]


class _StylesheetLinks(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag != "link":
            return
        values = dict(attrs)
        rel = (values.get("rel") or "").lower().split()
        if "stylesheet" in rel and values.get("href"):
            self.hrefs.append(values["href"])

    handle_startendtag = handle_starttag


class ConfigTests(unittest.TestCase):
    def test_live_config_uses_night(self):
        self.assertEqual(load_toml("config.toml")["theme"], "night")

    def test_next_config_is_gone(self):
        self.assertFalse(repo_path("config.next.toml").exists())

    def test_terminus_only_keys_are_gone(self):
        config = load_toml("config.toml")
        extra = config.get("extra", {})
        for key in TERMINUS_KEYS:
            with self.subTest(key=key):
                self.assertNotIn(key, config)
                self.assertNotIn(key, extra)
        names = [tax.get("name") for tax in _taxonomies(config)]
        self.assertNotIn("categories", names)

    def test_next_site_keys_are_kept(self):
        config = load_toml("config.toml")
        self.assertIs(config.get("generate_feeds"), True)
        self.assertEqual(config.get("feed_filenames"), ["atom.xml"])
        tags = [tax for tax in _taxonomies(config) if tax.get("name") == "tags"]
        self.assertEqual(len(tags), 1)
        self.assertIs(tags[0].get("feed"), False)
        self.assertIn("archive_after_years", config.get("extra", {}))


class FrontMatterTests(unittest.TestCase):
    def test_no_terminus_section_keys(self):
        content = repo_path("content")
        indexes = sorted(content.rglob("_index.md"))
        self.assertTrue(indexes)
        for path in indexes:
            rel = path.relative_to(content).as_posix()
            data, _ = front_matter(path)
            for key in SECTION_TERMINUS_KEYS:
                with self.subTest(file=rel, key=key):
                    self.assertNotIn(key, data)
        home, _ = front_matter(content / "_index.md")
        self.assertIn("title", home)
        for topic in topic_sections():
            with self.subTest(topic=topic):
                data, _ = front_matter(content / topic / "_index.md")
                self.assertIn("title", data)
                self.assertIn("description", data)
                self.assertEqual(data.get("sort_by"), "date")
                self.assertEqual(data.get("template"), "section.html")


class TerminusTests(unittest.TestCase):
    def test_no_terminus_theme_folder(self):
        self.assertFalse(repo_path("themes/terminus").exists())
        names = sorted(p.name for p in repo_path("themes").iterdir())
        self.assertEqual(names, ["night"])

    def test_no_gitmodules_entry(self):
        gitmodules = repo_path(".gitmodules")
        if gitmodules.exists():
            self.assertNotIn("terminus", gitmodules.read_text(encoding="utf-8"))

    def test_no_tracked_file_names_terminus(self):
        if not repo_path(".git").exists():
            self.skipTest("not a git checkout")
        listed = subprocess.run(
            ["git", "ls-files", "-z"],
            cwd=repo_path("."),
            check=True,
            capture_output=True,
        ).stdout.decode("utf-8")
        paths = [p for p in listed.split("\0") if p]
        self.assertEqual([p for p in paths if "terminus" in p], [])
        for rel in paths:
            if rel.startswith(NAME_ALLOWED_PREFIXES) or rel in NAME_ALLOWED_FILES:
                continue
            path = repo_path(rel)
            if not path.is_file():
                continue
            with self.subTest(file=rel):
                self.assertNotIn(b"terminus", path.read_bytes())


class BuiltSiteTests(unittest.TestCase):
    def test_live_build_is_night(self):
        root = site_dir()
        parser = _StylesheetLinks()
        parser.feed((root / "index.html").read_text(encoding="utf-8"))
        parser.close()
        self.assertTrue(
            any(href.endswith("/css/night.css") for href in parser.hrefs),
            parser.hrefs,
        )
        for rel in ("about/index.html", "atom.xml", "404.html"):
            with self.subTest(file=rel):
                self.assertTrue((root / rel).is_file())


README_BANNED = ("config.next.toml", "--config", "submodule", "git submodule update")


def _publish_step_two(text):
    """Return the text of step 2 in README's '### Publish' section."""
    match = re.search(r"^### Publish\n(.*?)(?=^#{1,3} )", text, re.M | re.S)
    if not match:
        return ""
    step = re.search(r"^2\.(.*?)(?=^\d+\.)", match.group(1), re.M | re.S)
    return step.group(1) if step else ""


class ReadmeTests(unittest.TestCase):
    def test_readme_has_no_beside_build(self):
        text = repo_path("README.md").read_text(encoding="utf-8")
        flat = " ".join(text.split())
        for needle in README_BANNED:
            with self.subTest(banned=needle):
                self.assertFalse(needle in text, f"README.md contains {needle!r}")
        self.assertFalse("terminus" in text.lower(), "README.md names terminus")
        self.assertTrue("themes/night/" in text, "README.md lacks themes/night/")
        sentences = re.split(r"(?<=[.!?])\s+", flat)
        self.assertTrue(
            any("config.toml" in s and re.search(r"\bonly\b", s) for s in sentences),
            "README does not say config.toml is the only configuration",
        )
        self.assertTrue(
            "bash scripts/zola.sh serve" in text,
            "README.md lacks bash scripts/zola.sh serve",
        )
        step = " ".join(_publish_step_two(text).split())
        self.assertIn("This builds the site", step)


if __name__ == "__main__":
    unittest.main()
