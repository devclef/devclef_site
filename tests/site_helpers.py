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


def document_text(node):
    """Return all descendant text of a node."""
    return node.text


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
