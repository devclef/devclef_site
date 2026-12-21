"""Shared helpers for tests over the built site.

Standard library only. No mutable module-level state: every call returns a
fresh object, so tests can run in any order.
"""
from __future__ import annotations

import os
import pathlib
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).resolve().parent.parent

VOID_TAGS = frozenset(
    {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "param",
        "source",
        "track",
        "wbr",
    }
)


def repo_path(rel):
    """Return the path under the repository root for a relative path."""
    return ROOT / rel


def config_file():
    """Return config.next.toml when it exists, otherwise config.toml."""
    next_config = repo_path("config.next.toml")
    if next_config.is_file():
        return next_config
    return repo_path("config.toml")


def site_dir():
    """Return the build directory: SITE_NEXT_OUT when non-empty, else SITE_OUT."""
    for name in ("SITE_NEXT_OUT", "SITE_OUT"):
        value = os.environ.get(name, "")
        if value:
            path = pathlib.Path(value)
            if not path.is_dir():
                raise FileNotFoundError(
                    f"{name} points at a missing directory: {value}"
                )
            return path
    raise RuntimeError("Neither SITE_NEXT_OUT nor SITE_OUT is set")


def site_file(url_path):
    """Resolve a URL path to a file inside the build directory."""
    path = url_path
    if path == "" or path == "/":
        return site_dir() / "index.html"
    if not path.startswith("/"):
        path = "/" + path
    if path.endswith("/"):
        return site_dir() / path.lstrip("/") / "index.html"
    target = site_dir() / path.lstrip("/")
    if target.is_dir():
        return target / "index.html"
    return target


class Node:
    """A DOM node: an element (with tag) or a text node (tag is None)."""

    def __init__(self, tag=None, attrs=None, text="", parent=None):
        self.tag = tag
        self.attrs = dict(attrs) if attrs else {}
        self.children = []
        self.parent = parent
        self._text = text

    @property
    def classes(self):
        return self.attrs.get("class", "").split()

    @property
    def class_list(self):
        return self.classes

    @property
    def text(self):
        if self.tag is None:
            return self._text
        return "".join(child.text for child in self.children)

    def attr(self, name, default=None):
        return self.attrs.get(name, default)

    def has_class(self, name):
        return name in self.classes

    def _matches(self, tag=None, class_=None, attrs=None, **attr_filters):
        if self.tag is None:
            return False
        if tag is not None:
            tags = (tag,) if isinstance(tag, str) else tuple(tag)
            if self.tag not in tags:
                return False
        if class_ is not None:
            wanted = (class_,) if isinstance(class_, str) else tuple(class_)
            if not all(name in self.classes for name in wanted):
                return False
        for key, value in attrs.items() if attrs else ():
            if self.attrs.get(key) != value:
                return False
        for key, value in attr_filters.items():
            key = key.rstrip("_").replace("_", "-")
            if self.attrs.get(key) != value:
                return False
        return True

    def find_all(self, tag=None, class_=None, attrs=None, **attr_filters):
        found = []
        for child in self.children:
            if child.tag is not None:
                if child._matches(tag, class_, attrs, **attr_filters):
                    found.append(child)
                found.extend(child.find_all(tag, class_, attrs, **attr_filters))
        return found

    def find(self, tag=None, class_=None, attrs=None, **attr_filters):
        for child in self.children:
            if child.tag is not None:
                if child._matches(tag, class_, attrs, **attr_filters):
                    return child
                match = child.find(tag, class_, attrs, **attr_filters)
                if match is not None:
                    return match
        return None

    def find_by_class(self, name):
        return self.find(class_=name)

    def find_all_by_class(self, name):
        return self.find_all(class_=name)

    def find_by_id(self, value):
        return self.find(id=value)

    def __repr__(self):
        return f"<Node {self.tag!r} attrs={self.attrs!r}>"


class _DOMBuilder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node(tag="#document")
        self._stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = Node(tag=tag, attrs=attrs, parent=self._stack[-1])
        self._stack[-1].children.append(node)
        if tag not in VOID_TAGS:
            self._stack.append(node)

    def handle_startendtag(self, tag, attrs):
        node = Node(tag=tag, attrs=attrs, parent=self._stack[-1])
        self._stack[-1].children.append(node)

    def handle_endtag(self, tag):
        for index in range(len(self._stack) - 1, 0, -1):
            if self._stack[index].tag == tag:
                del self._stack[index:]
                return

    def handle_data(self, data):
        text_node = Node(text=data, parent=self._stack[-1])
        self._stack[-1].children.append(text_node)

    def handle_comment(self, data):
        pass


def parse_html(text):
    """Parse HTML text with html.parser and return a fresh document Node."""
    builder = _DOMBuilder()
    builder.feed(text)
    builder.close()
    return builder.root


def parse_xml(text):
    """Parse XML (Atom) text with ElementTree and return a wrapper element."""
    try:
        element = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ValueError(f"Malformed XML: {exc}") from exc
    return XmlElement(element)


def _local_name(tag):
    if not isinstance(tag, str):
        return ""
    return tag.rsplit("}", 1)[-1]


class XmlElement:
    """Small wrapper over ElementTree elements matching by local name."""

    def __init__(self, element):
        self.element = element

    @property
    def local_name(self):
        return _local_name(self.element.tag)

    @property
    def text(self):
        return self.element.text or ""

    @property
    def attrs(self):
        return dict(self.element.attrib)

    def find(self, name):
        match = self.findall(name)
        return match[0] if match else None

    def findall(self, name):
        target = name.rsplit("}", 1)[-1] if "}" in name else name
        if "}" in name:
            elements = [el for el in self.element.iter() if el.tag == name]
        else:
            elements = [
                el
                for el in self.element.iter()
                if el is not self.element and _local_name(el.tag) == target
            ]
        return [XmlElement(el) for el in elements]

    def __repr__(self):
        return f"<XmlElement {self.local_name!r}>"


import datetime
import tomllib


def load_toml(rel="config.next.toml"):
    """Load a TOML file: config.next.toml when present, else config.toml."""
    if rel == "config.next.toml" and not repo_path(rel).is_file():
        rel = "config.toml"
    path = repo_path(rel)
    with path.open("rb") as handle:
        return tomllib.load(handle)


def _as_date(value):
    if isinstance(value, datetime.datetime):
        return value.date()
    if isinstance(value, datetime.date):
        return value
    if isinstance(value, str):
        text = value.strip()
        if "T" in text or " " in text:
            text = text.replace(" ", "T", 1).split("T", 1)[0]
        return datetime.date.fromisoformat(text)
    return value


def _normalise_dates(value):
    if isinstance(value, dict):
        return {key: _normalise_dates(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_normalise_dates(item) for item in value]
    if isinstance(value, (datetime.date, datetime.datetime)):
        return _as_date(value)
    if isinstance(value, str) and _looks_like_date(value):
        return _as_date(value)
    return value


def _looks_like_date(text):
    try:
        _as_date(text)
    except ValueError:
        return False
    return True


def _legacy_tags(value):
    if isinstance(value, str):
        return [part.strip() for part in value.split(",") if part.strip()]
    if isinstance(value, list):
        return [str(part).strip() for part in value if str(part).strip()]
    return []


_CANONICAL_KEYS = {"tags": "tags", "slug": "slug", "category": "category"}


def front_matter(path):
    """Read a file's +++ TOML front matter. Returns (front_matter dict, body)."""
    path = pathlib.Path(path)
    if not path.is_absolute():
        path = repo_path(path)
    text = path.read_text(encoding="utf-8")
    if not text.startswith("+++"):
        return {}, text
    lines = text.split("\n")
    end = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "+++":
            end = index
            break
    if end is None:
        return {}, text
    data = tomllib.loads("\n".join(lines[1:end]))
    body = "\n".join(lines[end + 1 :])

    result = {}
    tags = None
    for key, value in data.items():
        lower = key.lower()
        canonical = _CANONICAL_KEYS.get(lower)
        if canonical is not None:
            if canonical == "tags":
                if key == "tags":
                    tags = list(value) if isinstance(value, list) else _legacy_tags(value)
                elif tags is None:
                    tags = _legacy_tags(value)
                result["tags"] = tags
            elif key == lower or canonical not in result:
                result[canonical] = value
            if key != lower:
                result.setdefault(key, value)
            continue
        value = _normalise_dates(value)
        if key == "date":
            value = _as_date(value)
        result[key] = value

    result.setdefault("draft", False)

    taxonomies = data.get("taxonomies")
    if isinstance(taxonomies, dict):
        tax_tags = taxonomies.get("tags")
        if isinstance(tax_tags, list):
            result["tags"] = list(tax_tags)
        else:
            result["tags"] = []
    elif "tags" not in result:
        result["tags"] = []
    if isinstance(taxonomies, dict):
        result["taxonomies"] = dict(taxonomies)

    return result, body


def topic_sections():
    """List content/<folder>/ folders with _index.md, in folder-name order."""
    content = repo_path("content")
    if not content.is_dir():
        return []
    return sorted(
        folder.name
        for folder in content.iterdir()
        if folder.is_dir() and (folder / "_index.md").is_file()
    )


def sections():
    """Return {topic: front matter} for each topic section."""
    result = {}
    for topic in topic_sections():
        data, _ = front_matter(repo_path("content") / topic / "_index.md")
        result[topic] = data
    return result


def topics():
    """Return the topic sections with their front matter, in folder order."""
    result = []
    for topic in topic_sections():
        data, _ = front_matter(repo_path("content") / topic / "_index.md")
        entry = dict(data)
        entry["name"] = topic
        entry["slug"] = data.get("slug") or topic
        result.append(entry)
    return result


def posts(topic=None):
    """List every content/<topic>/*.md post (never _index.md), sorted by source."""
    content = repo_path("content")
    topics = [topic] if topic is not None else topic_sections()
    result = []
    for name in topics:
        folder = content / name
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob("*.md")):
            if path.name == "_index.md":
                continue
            data, _ = front_matter(path)
            extra = data.get("extra") if isinstance(data.get("extra"), dict) else {}
            result.append(
                {
                    "topic": name,
                    "relative_path": f"{name}/{path.name}",
                    "source_path": str(path.relative_to(ROOT)),
                    "slug": data.get("slug") or path.stem,
                    "date": data.get("date"),
                    "title": data.get("title"),
                    "description": data.get("description"),
                    "draft": bool(data.get("draft", False)),
                    "evergreen": bool(extra.get("evergreen", False)),
                    "tags": list(data.get("tags") or []),
                    "front_matter": data,
                }
            )
    result.sort(key=lambda post: post["relative_path"])
    return result


def published_posts(topic=None):
    """Posts that are not drafts."""
    return [post for post in posts(topic) if not post["draft"]]


def posts_for_topic(topic):
    return published_posts(topic)


def posts_for_tag(tag):
    return [post for post in published_posts() if tag in post["tags"]]


def published_tags():
    """Return {tag: count} over published posts, ordered by tag name."""
    counts = {}
    for post in published_posts():
        for tag in post["tags"]:
            counts[tag] = counts.get(tag, 0) + 1
    return {tag: counts[tag] for tag in sorted(counts)}


def expected_url(post):
    """Built URL for a post: <topic>/<slug>/."""
    url = f"{post['topic']}/{post['slug']}/"
    return "/" + url.lstrip("/")


def _point_date(point):
    if isinstance(point, dict):
        value = point.get("date")
    else:
        value = getattr(point, "date", None)
    return _as_date(value)


def _point_source(point):
    if isinstance(point, dict):
        for key in ("relative_path", "source_path", "path"):
            value = point.get(key)
            if value is not None:
                return str(value)
        return ""
    for key in ("relative_path", "source_path", "path"):
        value = getattr(point, key, None)
        if value is not None:
            return str(value)
    return ""


def _point_evergreen(point):
    if isinstance(point, dict):
        if "evergreen" in point:
            return bool(point["evergreen"])
        front = point.get("front_matter")
        if isinstance(front, dict):
            extra = front.get("extra")
            if isinstance(extra, dict):
                return bool(extra.get("evergreen", False))
        return False
    return bool(getattr(point, "evergreen", False))


def order_posts(points):
    """Return a new list of posts: date descending, source path ascending."""
    return sorted(
        list(points),
        key=lambda point: (
            _neg_date(_point_date(point)),
            _point_source(point),
        ),
    )


class _Descending:
    def __init__(self, value):
        self.value = value

    def __lt__(self, other):
        return self.value > other.value

    def __eq__(self, other):
        return self.value == other.value


def _neg_date(value):
    if value is None:
        return _Descending(datetime.date.min)
    return _Descending(value)


def year_groups(points):
    """Order posts and group them by four-digit year, newest year first."""
    ordered = order_posts(points)
    groups = {}
    for point in ordered:
        date = _point_date(point)
        year = date.year if date is not None else ""
        groups.setdefault(year, []).append(point)
    return dict(
        sorted(
            groups.items(),
            key=lambda item: (item[0] == "", -item[0] if isinstance(item[0], int) else 0),
        )
    )


def year_counts(points):
    """Return {year: '<n> post' or '<n> posts'} for each year group."""
    result = {}
    for year, items in year_groups(points).items():
        count = len(items)
        result[year] = "1 post" if count == 1 else f"{count} posts"
    return result


def _archive_years(years):
    if years is None:
        config = load_toml()
        extra = config.get("extra") if isinstance(config.get("extra"), dict) else {}
        value = extra.get("archive_after_years", 5)
    else:
        value = years
    return int(value)


def _shift_years(day, years):
    year = day.year - int(years)
    try:
        return day.replace(year=year)
    except ValueError:
        import calendar

        last = calendar.monthrange(year, day.month)[1]
        return day.replace(year=year, day=last)


def archive_cutoff(today=None, years=None):
    """Calendar date on which posts become archive notes.

    Posts strictly older than this date (ISO comparison) get the note.
    """
    if today is None:
        today = datetime.date.today()
    today = _as_date(today)
    return _shift_years(today, _archive_years(years))


def archive_predicate(post_date, evergreen=False, today=None, years=None):
    """True when a post gets the archive note."""
    if evergreen:
        return False
    date = _as_date(post_date)
    if date is None:
        return False
    cutoff = archive_cutoff(today=today, years=years)
    return date.isoformat() < cutoff.isoformat()


def load_projects():
    """Load data/projects.toml fresh. Returns projects in file order."""
    path = repo_path("data/projects.toml")
    if not path.is_file():
        return []
    with path.open("rb") as handle:
        data = tomllib.load(handle)
    raw = data.get("project", [])
    if isinstance(raw, dict):
        raw = [raw]
    result = []
    for entry in raw:
        if not isinstance(entry, dict):
            continue
        project = {
            "name": entry.get("name"),
            "url": entry.get("url"),
        }
        if "description" in entry:
            project["description"] = entry["description"]
        if "language" in entry:
            project["language"] = entry["language"]
        result.append(project)
    return result


def load_now():
    """Load data/now.toml fresh. Returns the note dict with text trimmed."""
    path = repo_path("data/now.toml")
    if not path.is_file():
        return {"text": ""}
    with path.open("rb") as handle:
        data = tomllib.load(handle)
    note = dict(data)
    text = note.get("text", "")
    note["text"] = str(text).strip() if text is not None else ""
    return note
