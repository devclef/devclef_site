#!/usr/bin/env python3
"""Create a draft post: content/<topic>/<slug>.md.

Usage: python3 tools/new_post.py "Post title" <topic> [--slug SLUG] [--date YYYY-MM-DD]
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


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Fail(message)


def _run(argv, today):
    p = _Parser(prog="new_post.py", add_help=False)
    p.add_argument("title")
    p.add_argument("topic")
    p.add_argument("--slug")
    p.add_argument("--date")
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

    folder = ROOT / "content" / args.topic
    topics = discover_topics()
    if args.topic not in topics:
        raise Fail(_unknown_topic(args.topic, topics))
    if folder.is_symlink() or not folder.is_dir():
        raise Fail("invalid topic folder: content/%s" % args.topic)
    filename = slug + ".md"
    if len(filename.encode("utf-8")) > _name_max(folder):
        raise Fail("empty or malformed slug: %r (use --slug)" % slug)
    target = folder / filename
    if target.exists():
        raise Fail("already exists: content/%s/%s.md" % (args.topic, slug))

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
    with open(target, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return "content/%s/%s.md" % (args.topic, slug)


def main(argv=None, today=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    try:
        rel = _run(argv, today)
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
