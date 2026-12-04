#!/usr/bin/env python3
"""Fail if any page links to a local file or #anchor that doesn't exist.

External (http/https/mailto) links are not fetched, so the check never
depends on the network. Run from the repo root: python3 scripts/check-links.py
"""
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
LINK_ATTRS = {"href", "src"}


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = []

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name in ("id", "name") and value:
                self.ids.add(value)
            elif name in LINK_ATTRS and value:
                self.links.append((value, self.getpos()[0]))


def parse(path):
    page = Page()
    page.feed(path.read_text(encoding="utf-8"))
    return page


def main():
    pages = {p: parse(p) for p in sorted(ROOT.glob("*.html"))}
    errors = []
    for path, page in pages.items():
        for link, line in page.links:
            parts = urlsplit(link)
            if parts.scheme or parts.netloc:
                continue
            target = (path.parent / unquote(parts.path)).resolve() if parts.path else path
            where = f"{path.name}:{line}: {link}"
            if not target.is_file():
                errors.append(f"{where} -> missing file")
            elif parts.fragment and target.suffix == ".html":
                ids = pages[target].ids if target in pages else parse(target).ids
                if unquote(parts.fragment) not in ids:
                    errors.append(f"{where} -> missing anchor #{parts.fragment}")
    for error in errors:
        print(error)
    print(f"Checked {len(pages)} pages: {len(errors)} broken link(s).")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
