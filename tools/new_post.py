#!/usr/bin/env python3
"""Create a draft post: content/<topic>/<slug>.md.

Usage: python3 tools/new_post.py "Post title" <topic> [--slug SLUG] [--date YYYY-MM-DD] [--new-topic]
"""
import argparse
import datetime
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SLUG_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


class Fail(Exception):
    pass


def slugify(title):
    return "-".join(run.lower() for run in re.findall(r"[A-Za-z0-9]+", title))


def toml_string(text):
    out = []
    for ch in text:
        if ch == "\\":
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif ord(ch) < 0x20 or ord(ch) == 0x7F:
            out.append("\\u%04X" % ord(ch))
        else:
            out.append(ch)
    return '"' + "".join(out) + '"'


def _name_max(folder):
    """The folder's filename component limit in bytes, or the usual 255."""
    try:
        return os.pathconf(str(folder), "PC_NAME_MAX")
    except (OSError, ValueError):
        return 255


def discover_topics():
    """Return the sorted names of the immediate content/ child topics.

    A topic is a real child directory containing a real ``_index.md``. The
    root ``content/_index.md`` is the home page, not a topic. Symbolic links
    are skipped so a link cannot redirect a post outside ``content/``.
    """
    content = ROOT / "content"
    topics = []
    try:
        entries = list(os.scandir(content))
    except FileNotFoundError:
        return topics
    for entry in entries:
        try:
            if entry.is_symlink() or not entry.is_dir(follow_symlinks=False):
                continue
            index = content / entry.name / "_index.md"
            if index.is_symlink() or not index.is_file():
                continue
        except OSError:
            continue
        topics.append(entry.name)
    return sorted(topics)


def _unknown_topic(topic, topics):
    listing = ", ".join(topics) if topics else "(none)"
    return (
        "unknown topic: %s\n"
        "available topics: %s\n"
        "use --new-topic to create a new topic" % (topic, listing)
    )


def topic_title(topic):
    """Turn a hyphenated topic name into its mechanical title."""
    return " ".join(word.capitalize() for word in topic.split("-"))


def topic_document(topic):
    """Return the complete minimal ``_index.md`` text for a new topic."""
    return (
        "+++\n"
        "title = %s\n"
        "sort_by = \"date\"\n"
        "template = \"section.html\"\n"
        "+++\n"
    ) % toml_string(topic_title(topic))


def write_exclusive(path, data):
    """Create one file exclusively and write bytes, never replacing it.

    ``"xb"`` is ``O_WRONLY | O_CREAT | O_EXCL`` with mode ``0o666``: an
    existing path, including a symbolic link, fails instead of being
    truncated. Once the exclusive open succeeds the invocation owns the
    path, so a write error removes only that new file.
    """
    created = False
    try:
        with open(path, "xb") as f:
            created = True
            f.write(data)
    except OSError:
        if created:
            try:
                os.unlink(path)
            except OSError:
                pass
        raise


def _remove_created_file(path):
    """Remove a path this invocation created, leaving anything else alone."""
    try:
        os.unlink(path)
    except OSError:
        pass


def _remove_created_dir(path):
    """Remove a directory this invocation created, never recursively."""
    try:
        os.rmdir(path)
    except OSError:
        # A foreign file may have appeared; it is not ours to delete.
        pass


def create_post(topic, slug, post_data, index_data, new_topic, writer=write_exclusive):
    """Create a new topic's index and/or post with ordered rollback.

    Ownership is recorded only after each exclusive create succeeds, and
    cleanup runs in reverse order over just those recorded paths.
    """
    content = ROOT / "content"
    folder = content / topic
    index = folder / "_index.md"
    target = folder / (slug + ".md")
    created_topic = False
    created_index = False
    created_post = False
    try:
        if new_topic:
            folder.mkdir()
            created_topic = True
            try:
                writer(index, index_data)
            except FileExistsError:
                raise Fail(
                    "already exists: content/%s/_index.md "
                    "(choose another topic name or omit --new-topic)" % topic
                )
            created_index = True
        try:
            writer(target, post_data)
        except FileExistsError:
            raise Fail(
                "already exists: content/%s/%s.md "
                "(use --slug to choose another)" % (topic, slug)
            )
        created_post = True
    except BaseException:
        if created_post:
            _remove_created_file(target)
        if created_index:
            _remove_created_file(index)
        if created_topic:
            _remove_created_dir(folder)
        raise
    return "content/%s/%s.md" % (topic, slug)


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Fail(message)


def _run(argv, today, writer=write_exclusive):
    p = _Parser(prog="new_post.py", add_help=False)
    p.add_argument("title")
    p.add_argument("topic")
    p.add_argument("--slug")
    p.add_argument("--date")
    p.add_argument("--new-topic", action="store_true")
    args = p.parse_args(argv)

    if not args.title.strip():
        raise Fail("the title is empty")
    if not SLUG_RE.fullmatch(args.topic):
        raise Fail("invalid topic: %r" % args.topic)
    slug = args.slug if args.slug is not None else slugify(args.title)
    if not SLUG_RE.fullmatch(slug):
        raise Fail("empty or malformed slug: %r (use --slug)" % slug)

    if args.date is not None:
        if not DATE_RE.fullmatch(args.date):
            raise Fail("invalid date: %r (use YYYY-MM-DD)" % args.date)
        try:
            day = datetime.date.fromisoformat(args.date)
        except ValueError:
            raise Fail("invalid date: %r" % args.date)
    else:
        day = today if today is not None else datetime.date.today()
        if isinstance(day, datetime.datetime):
            day = day.date()

    content = ROOT / "content"
    folder = content / args.topic
    topics = discover_topics()
    if args.new_topic:
        if os.path.lexists(folder):
            raise Fail(
                "topic destination already exists: content/%s "
                "(omit --new-topic to use an existing topic)" % args.topic
            )
    else:
        if args.topic not in topics:
            raise Fail(_unknown_topic(args.topic, topics))
        if folder.is_symlink() or not folder.is_dir():
            raise Fail("invalid topic folder: content/%s" % args.topic)
    filename = slug + ".md"
    name_max = _name_max(folder if not args.new_topic else content)
    if len(filename.encode("utf-8")) > name_max:
        raise Fail("empty or malformed slug: %r (use --slug)" % slug)
    target = folder / filename
    index = folder / "_index.md"
    if args.new_topic:
        if os.path.lexists(index):
            raise Fail(
                "already exists: content/%s/_index.md "
                "(choose another topic name or omit --new-topic)" % args.topic
            )
        if os.path.lexists(target):
            raise Fail(
                "already exists: content/%s/%s.md (use --slug to choose another)"
                % (args.topic, slug)
            )
    elif os.path.lexists(target):
        raise Fail(
            "already exists: content/%s/%s.md (use --slug to choose another)"
            % (args.topic, slug)
        )

    text = (
        "+++\n"
        "title = %s\n"
        "date = %s\n"
        "slug = %s\n"
        "draft = true\n"
        "\n"
        "[taxonomies]\n"
        "tags = []\n"
        "\n"
        "[extra]\n"
        "evergreen = false\n"
        "+++\n"
    ) % (toml_string(args.title), day.isoformat(), toml_string(slug))
    post_data = text.encode("utf-8")
    index_data = topic_document(args.topic).encode("utf-8") if args.new_topic else None

    return create_post(
        args.topic, slug, post_data, index_data, args.new_topic, writer
    )


def main(argv=None, today=None, writer=write_exclusive):
    argv = sys.argv[1:] if argv is None else list(argv)
    try:
        rel = _run(argv, today, writer)
    except Fail as e:
        sys.stderr.write("new_post: %s\n" % e)
        return 2
    except OSError as e:
        sys.stderr.write("new_post: %s\n" % e)
        return 1
    sys.stdout.write(rel + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
