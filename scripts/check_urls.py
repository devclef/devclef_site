#!/usr/bin/env python3
"""Fail when a URL the site has already published is missing from a build.

    python3 scripts/check_urls.py <build dir> [<build dir> ...]

scripts/urls.txt lists one path per line (`/operations/garmin-elk/`). Each
must exist in every build dir as `<path>index.html`. Links to these pages are
out in the world, so a redesign may add URLs but never drop one. Add a line
when a post is published. Owner-only, like the rest of scripts/.
"""
from __future__ import annotations

import sys
from pathlib import Path


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    listed = Path(__file__).with_name("urls.txt").read_text().splitlines()
    urls = [line.strip() for line in listed if line.strip() and not line.startswith("#")]
    failed = False
    for build in map(Path, argv):
        missing = [u for u in urls if not (build / u.strip("/") / "index.html").is_file()]
        if missing:
            failed = True
            print(f"{build}: {len(missing)} published URL(s) missing:")
            for u in missing:
                print(f"  {u}")
        else:
            print(f"{build}: all {len(urls)} published URLs present")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
