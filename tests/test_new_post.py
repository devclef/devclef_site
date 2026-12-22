"""Tests for tools/new_post.py, run against a temporary fixture repository."""
import datetime
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "tools" / "new_post.py"

PRESERVATION_SENTINELS = {
    "data/projects.toml": b"# fake projects\n",
    "data/now.toml": b"# fake now\n",
    "config.toml": b'base_url = "https://example.invalid/"\n',
    "config.next.toml": b'theme = "fake-night"\n',
    "scripts/urls.txt": b"/fake/\n",
}

RUNNER = (
    "import datetime, sys\n"
    "sys.path.insert(0, sys.argv[1])\n"
    "import new_post\n"
    "sys.exit(new_post.main(sys.argv[2:], today=datetime.date(2031, 2, 3)))\n"
)

INDEX_COLLISION_RUNNER = (
    "import datetime, os, sys\n"
    "sys.path.insert(0, sys.argv[1])\n"
    "import new_post\n"
    "def collide_index(path, data):\n"
    "    if os.path.basename(path) == '_index.md':\n"
    "        with open(path, 'xb') as f:\n"
    "            f.write(b'foreign index\\n')\n"
    "        os.chmod(path, 0o640)\n"
    "        os.utime(path, (123456789, 123456789))\n"
    "    return new_post.write_exclusive(path, data)\n"
    "sys.exit(new_post.main(sys.argv[2:], today=datetime.date(2031, 2, 3),\n"
    "                        writer=collide_index))\n"
)

FAIL_AFTER_INDEX_RUNNER = (
    "import datetime, os, sys\n"
    "sys.path.insert(0, sys.argv[1])\n"
    "import new_post\n"
    "def fail_after_index(path, data):\n"
    "    if os.path.basename(path) == '_index.md':\n"
    "        return new_post.write_exclusive(path, data)\n"
    "    raise OSError('simulated post failure: %s' % path)\n"
    "sys.exit(new_post.main(sys.argv[2:], today=datetime.date(2031, 2, 3),\n"
    "                        writer=fail_after_index))\n"
)

EXCLUSIVE_WRITER_RUNNER = (
    "import os, sys\n"
    "sys.path.insert(0, sys.argv[1])\n"
    "import new_post\n"
    "def state(path):\n"
    "    st = os.lstat(path)\n"
    "    return '%o %d %d' % (st.st_mode, st.st_mtime_ns, st.st_size)\n"
    "path = sys.argv[2]\n"
    "new_post.write_exclusive(path, b'first\\n')\n"
    "before = state(path)\n"
    "try:\n"
    "    new_post.write_exclusive(path, b'second\\n')\n"
    "except FileExistsError:\n"
    "    result = 'FileExistsError'\n"
    "else:\n"
    "    result = 'no error'\n"
    "print(result)\n"
    "print(before)\n"
    "print(state(path))\n"
)


def make_repo():
    """Return (tempdir object, repo path) with tools/new_post.py and topic indexes.

    The fixture has a root home page, the four real topic names, and a stray
    directory without ``_index.md``. The home page and stray directory are
    not topics. Sentinel data, configuration, and URL files prove the command
    leaves them alone.
    """
    tmp = tempfile.TemporaryDirectory()
    repo = Path(tmp.name) / "repo"
    (repo / "tools").mkdir(parents=True)
    content = repo / "content"
    content.mkdir()
    (content / "_index.md").write_text(
        '+++\ntitle = "Fake Home"\n+++\n', encoding="utf-8"
    )
    for topic in ("code", "operations", "reef-tank", "tuba"):
        folder = content / topic
        folder.mkdir()
        (folder / "_index.md").write_text(
            '+++\ntitle = "Fake %s"\n+++\n' % topic, encoding="utf-8"
        )
    (content / "stray").mkdir()
    shutil.copy(TOOL, repo / "tools" / "new_post.py")
    for relative, data in PRESERVATION_SENTINELS.items():
        path = repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return tmp, repo


def run_tool(repo, *args):
    elsewhere = tempfile.TemporaryDirectory()
    try:
        return subprocess.run(
            [sys.executable, str(repo / "tools" / "new_post.py"), *args],
            cwd=elsewhere.name, capture_output=True, text=True,
        )
    finally:
        elsewhere.cleanup()


def run_harness(repo, source, *args):
    """Run a temporary standard-library harness against the copied tool."""
    elsewhere = tempfile.TemporaryDirectory()
    try:
        return subprocess.run(
            [sys.executable, "-B", "-c", source, str(repo / "tools"), *args],
            cwd=elsewhere.name, capture_output=True, text=True,
        )
    finally:
        elsewhere.cleanup()


def run_with_clock(repo, *args):
    return run_harness(repo, RUNNER, *args)


def front_matter(path):
    text = Path(path).read_text(encoding="utf-8")
    assert text.startswith("+++\n")
    head, sep, body = text[4:].partition("+++\n")
    assert sep
    return tomllib.loads(head), body


def snapshot(repo):
    return {
        str(p.relative_to(repo)): p.read_bytes() if p.is_file() else None
        for p in sorted(repo.rglob("*"))
    }


def stat_state(repo):
    """Return mode, mtime, and size for every entry, without following links."""
    return {
        str(p.relative_to(repo)): (
            p.lstat().st_mode,
            p.lstat().st_mtime_ns,
            p.lstat().st_size,
        )
        for p in sorted(repo.rglob("*"))
    }


class NewPostTest(unittest.TestCase):
    def setUp(self):
        tmp, self.repo = make_repo()
        self.addCleanup(tmp.cleanup)

    def post(self, topic="code", slug="hello"):
        return self.repo / "content" / topic / (slug + ".md")

    def assert_fails_clean(self, *args):
        before = snapshot(self.repo)
        r = run_tool(self.repo, *args)
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(r.stdout, "")
        self.assertNotEqual(r.stderr, "")
        self.assertEqual(snapshot(self.repo), before)
        return r

    def run_success(self, runner, *args):
        """Run one successful command and prove old files are untouched."""
        before = snapshot(self.repo)
        before_stat = stat_state(self.repo)
        r = runner(self.repo, *args)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stderr, "")
        after = snapshot(self.repo)
        after_stat = stat_state(self.repo)
        for path, data in before.items():
            self.assertIn(path, after)
            self.assertEqual(after[path], data, path)
            if data is not None:
                self.assertEqual(after_stat[path], before_stat[path], path)
        return r, before, after

    def test_success_writes_one_post_and_prints_relative_path(self):
        r, before, after = self.run_success(
            run_tool, "Hello", "code", "--date", "2030-01-02"
        )
        self.assertEqual(r.stdout, "content/code/hello.md\n")
        self.assertEqual(set(after) - set(before), {"content/code/hello.md"})

    def test_success_does_not_modify_data_configuration_or_url_files(self):
        cases = (
            (
                "existing topic",
                ("Hello", "code", "--date", "2030-01-02"),
            ),
            (
                "new topic",
                (
                    "Hello", "reef-notes", "--new-topic",
                    "--date", "2030-01-02",
                ),
            ),
        )
        for label, args in cases:
            with self.subTest(case=label):
                _, before, after = self.run_success(run_tool, *args)
                for path, data in PRESERVATION_SENTINELS.items():
                    self.assertEqual(before[path], data)
                    self.assertEqual(after[path], data)

    def test_post_front_matter_exact_keys_types_and_empty_body(self):
        self.run_success(
            run_tool, "Hello", "code", "--date", "2030-01-02"
        )
        fm, body = front_matter(self.post())
        self.assertEqual(set(fm), {"title", "date", "slug", "draft", "taxonomies", "extra"})
        self.assertEqual(fm["title"], "Hello")
        self.assertEqual(fm["date"], datetime.date(2030, 1, 2))
        self.assertEqual(fm["slug"], "hello")
        self.assertIs(fm["draft"], True)
        self.assertEqual(fm["taxonomies"], {"tags": []})
        self.assertEqual(fm["extra"], {"evergreen": False})
        self.assertEqual(body, "")

    def test_title_escaping_round_trips_through_tomllib(self):
        title = 'Say "hi" \\ back\tslash café ☃'
        self.run_success(
            run_tool, title, "code", "--slug", "esc", "--date", "2030-01-02"
        )
        fm, _ = front_matter(self.post(slug="esc"))
        self.assertEqual(fm["title"], title)

    def test_derived_slug_uses_ascii_words(self):
        r, _, _ = self.run_success(
            run_tool,
            "  Café: Reef & Tank -- v2!  ", "code", "--date", "2030-01-02",
        )
        self.assertEqual(r.stdout, "content/code/caf-reef-tank-v2.md\n")
        fm, _ = front_matter(self.post(slug="caf-reef-tank-v2"))
        self.assertEqual(fm["slug"], "caf-reef-tank-v2")

    def test_non_ascii_letter_between_ascii_runs_is_a_separator(self):
        r, _, _ = self.run_success(
            run_tool, "Caféolait", "code", "--date", "2030-01-02"
        )
        self.assertEqual(r.stdout, "content/code/caf-olait.md\n")
        fm, _ = front_matter(self.post(slug="caf-olait"))
        self.assertEqual(fm["slug"], "caf-olait")

    def test_compatibility_prefix_is_ignored_not_folded(self):
        r, _, _ = self.run_success(
            run_tool, "ＡＢＣHello", "code", "--date", "2030-01-02"
        )
        self.assertEqual(r.stdout, "content/code/hello.md\n")
        fm, _ = front_matter(self.post(slug="hello"))
        self.assertEqual(fm["slug"], "hello")

    def test_explicit_slug_is_not_rewritten(self):
        r, _, _ = self.run_success(
            run_tool,
            "Whatever Title", "code", "--slug", "my-slug-2",
            "--date", "2030-01-02",
        )
        self.assertEqual(r.stdout, "content/code/my-slug-2.md\n")
        fm, _ = front_matter(self.post(slug="my-slug-2"))
        self.assertEqual(fm["slug"], "my-slug-2")
        self.assert_fails_clean("Whatever", "code", "--slug", "My Slug")

    def test_unknown_topic_lists_sorted_topics_and_hint(self):
        r = self.assert_fails_clean("Hello", "nope", "--date", "2030-01-02")
        self.assertIn(
            "available topics: code, operations, reef-tank, tuba", r.stderr
        )
        self.assertIn("use --new-topic to create a new topic", r.stderr)
        self.assertNotIn("Fake Home", r.stderr)
        self.assertNotIn("stray", r.stderr)
        for topic in ("code", "operations", "reef-tank", "tuba"):
            self.assertEqual(r.stderr.count(topic), 1)

    def test_new_topic_writes_exact_index_and_post(self):
        r, before, after = self.run_success(
            run_tool,
            "Hello", "reef-notes", "--new-topic", "--date", "2030-01-02",
        )
        self.assertEqual(r.stdout, "content/reef-notes/hello.md\n")
        self.assertEqual(
            set(after) - set(before),
            {
                "content/reef-notes",
                "content/reef-notes/_index.md",
                "content/reef-notes/hello.md",
            },
        )
        for path, data in before.items():
            self.assertEqual(after[path], data)

        index = self.repo / "content" / "reef-notes" / "_index.md"
        self.assertEqual(
            index.read_text(encoding="utf-8"),
            '+++\ntitle = "Reef Notes"\n'
            'sort_by = "date"\ntemplate = "section.html"\n+++\n',
        )
        fm, body = front_matter(index)
        self.assertEqual(set(fm), {"title", "sort_by", "template"})
        self.assertEqual(fm["title"], "Reef Notes")
        self.assertEqual(fm["sort_by"], "date")
        self.assertEqual(fm["template"], "section.html")
        self.assertEqual(body, "")

        fm, body = front_matter(self.post(topic="reef-notes"))
        self.assertEqual(
            set(fm), {"title", "date", "slug", "draft", "taxonomies", "extra"}
        )
        self.assertEqual(fm["title"], "Hello")
        self.assertEqual(fm["slug"], "hello")
        self.assertEqual(body, "")

    def test_new_topic_refuses_existing_directory(self):
        (self.repo / "content" / "stray" / "keep.txt").write_text(
            "keep\n", encoding="utf-8"
        )
        (self.repo / "content" / "loose-file").write_text(
            "keep\n", encoding="utf-8"
        )
        outside = self.repo.parent / "outside-new-topic"
        outside.mkdir()
        (outside / "keep.txt").write_text("keep\n", encoding="utf-8")
        os.symlink(
            outside,
            self.repo / "content" / "linked-topic",
            target_is_directory=True,
        )
        outside_before = sorted(
            (p.name, p.read_bytes()) for p in outside.iterdir()
        )

        for topic in ("code", "stray", "loose-file", "linked-topic"):
            with self.subTest(topic=topic):
                before = snapshot(self.repo)
                before_stat = stat_state(self.repo)
                r = run_tool(
                    self.repo, "Hello", topic, "--new-topic",
                    "--date", "2030-01-02",
                )
                self.assertNotEqual(r.returncode, 0)
                self.assertEqual(r.stdout, "")
                self.assertIn("omit --new-topic", r.stderr)
                self.assertEqual(snapshot(self.repo), before)
                self.assertEqual(stat_state(self.repo), before_stat)
        self.assertEqual(
            sorted((p.name, p.read_bytes()) for p in outside.iterdir()),
            outside_before,
        )

    def test_index_collision_preserves_existing_file(self):
        before = snapshot(self.repo)
        before_stat = stat_state(self.repo)
        r = run_harness(
            self.repo, INDEX_COLLISION_RUNNER,
            "Hello", "reef-notes", "--new-topic", "--date", "2030-01-02",
        )
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(r.stdout, "")
        self.assertIn("content/reef-notes/_index.md", r.stderr)
        self.assertIn("omit --new-topic", r.stderr)

        index = self.repo / "content" / "reef-notes" / "_index.md"
        self.assertEqual(index.read_bytes(), b"foreign index\n")
        st = index.lstat()
        self.assertEqual(stat.S_IMODE(st.st_mode), 0o640)
        self.assertEqual(int(st.st_mtime), 123456789)
        self.assertFalse(
            (self.repo / "content" / "reef-notes" / "hello.md").exists()
        )

        after = snapshot(self.repo)
        self.assertEqual(
            set(after) - set(before),
            {"content/reef-notes", "content/reef-notes/_index.md"},
        )
        for path, data in before.items():
            self.assertEqual(after[path], data)
        after_stat = stat_state(self.repo)
        for path in before_stat:
            if path != "content":
                self.assertEqual(after_stat[path], before_stat[path])

    def test_post_collision_preserves_existing_file(self):
        post = self.post()
        post.write_bytes(b"existing post\n")
        os.chmod(post, 0o600)
        os.utime(post, (123456789, 123456789))
        before = snapshot(self.repo)
        before_stat = stat_state(self.repo)

        r = run_tool(self.repo, "Hello", "code", "--date", "2030-01-02")
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(r.stdout, "")
        self.assertIn("content/code/hello.md", r.stderr)
        self.assertIn("--slug", r.stderr)

        self.assertEqual(post.read_bytes(), b"existing post\n")
        st = post.lstat()
        self.assertEqual(stat.S_IMODE(st.st_mode), 0o600)
        self.assertEqual(int(st.st_mtime), 123456789)
        self.assertEqual(snapshot(self.repo), before)
        self.assertEqual(stat_state(self.repo), before_stat)

    def test_exclusive_writer_refuses_second_create(self):
        target = self.repo / "content" / "code" / "twice.md"
        r = run_harness(self.repo, EXCLUSIVE_WRITER_RUNNER, str(target))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stderr, "")
        lines = r.stdout.splitlines()
        self.assertEqual(lines[0], "FileExistsError")
        self.assertEqual(lines[1], lines[2])
        self.assertEqual(target.read_bytes(), b"first\n")

    def test_post_failure_rolls_back_new_topic(self):
        before = snapshot(self.repo)
        before_stat = stat_state(self.repo)
        r = run_harness(
            self.repo, FAIL_AFTER_INDEX_RUNNER,
            "Hello", "reef-notes", "--new-topic", "--date", "2030-01-02",
        )
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(r.stdout, "")
        self.assertIn("simulated post failure", r.stderr)

        after = snapshot(self.repo)
        self.assertEqual(after, before)
        self.assertNotIn("content/reef-notes", after)
        self.assertFalse(
            (self.repo / "content" / "reef-notes").exists()
        )
        after_stat = stat_state(self.repo)
        for path in before_stat:
            if path != "content":
                self.assertEqual(after_stat[path], before_stat[path])

    def test_symlinked_topic_directory_is_not_discovered(self):
        outside = self.repo.parent / "outside"
        outside.mkdir()
        (outside / "_index.md").write_text(
            '+++\ntitle = "Fake Outside"\n+++\n', encoding="utf-8"
        )
        os.symlink(
            outside,
            self.repo / "content" / "linked",
            target_is_directory=True,
        )
        r = self.assert_fails_clean("Hello", "linked", "--date", "2030-01-02")
        self.assertIn(
            "available topics: code, operations, reef-tank, tuba", r.stderr
        )
        self.assertEqual(sorted(p.name for p in outside.iterdir()), ["_index.md"])

    def test_overlong_slug_filename_fails_without_output(self):
        name_max = os.pathconf(self.repo / "content" / "code", "PC_NAME_MAX")
        slug = "a" * (name_max - len(".md") + 1)
        self.assertGreater(len((slug + ".md").encode("utf-8")), name_max)
        r = self.assert_fails_clean(
            "Hello", "code", "--slug", slug, "--date", "2030-01-02"
        )
        self.assertIn("--slug", r.stderr)
        self.assertNotIn(
            slug + ".md", os.listdir(self.repo / "content" / "code")
        )

    def test_empty_or_invalid_slug_fails_without_output(self):
        self.assert_fails_clean("!!!", "code", "--date", "2030-01-02")
        self.assert_fails_clean("Hello", "code", "--slug", "")
        self.assert_fails_clean("Hello", "code", "--slug", "Bad_Slug")
        self.assert_fails_clean("Hello", "code", "--slug", "-lead")
        self.assert_fails_clean("Hello", "code", "--slug", "../evil")

    def test_default_date_uses_injected_local_day(self):
        self.run_success(run_with_clock, "Hello", "code")
        fm, _ = front_matter(self.post())
        self.assertEqual(fm["date"], datetime.date(2031, 2, 3))

    def test_omitted_date_is_an_unquoted_toml_date(self):
        self.run_success(run_with_clock, "Hello", "code")
        lines = self.post().read_text(encoding="utf-8").splitlines()
        self.assertIn("date = 2031-02-03", lines)

    def test_explicit_date_controls_front_matter_only(self):
        r, _, _ = self.run_success(
            run_with_clock, "Hello", "code", "--date", "2029-12-31"
        )
        self.assertEqual(r.stdout, "content/code/hello.md\n")
        fm, _ = front_matter(self.post())
        self.assertEqual(fm["date"], datetime.date(2029, 12, 31))

    def test_invalid_dates_fail_without_output(self):
        for bad in ("2030-02-30", "2030-13-01", "2030-1-2", "20300102", "tomorrow", "", "2030-01-02T10:00:00"):
            with self.subTest(date=bad):
                self.assert_fails_clean("Hello", "code", "--date", bad)

    def test_missing_or_invalid_arguments_fail_on_stderr(self):
        self.assert_fails_clean()
        self.assert_fails_clean("Hello")
        self.assert_fails_clean("", "code")
        self.assert_fails_clean("Hello", "nope")
        self.assert_fails_clean("Hello", "Bad/Topic")
        self.assert_fails_clean("Hello", "code", "--bogus", "x")
        self.assert_fails_clean("Hello", "code", "extra")
        self.run_success(
            run_tool, "Hello", "code", "--date", "2030-01-02"
        )
        self.assert_fails_clean("Hello", "code", "--date", "2030-01-02")


if __name__ == "__main__":
    unittest.main()
