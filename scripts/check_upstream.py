#!/usr/bin/env python3
"""Detect changes to GLEIF's API documentation.

GLEIF publishes its API documentation as a Postman collection. This script
downloads the collection and compares it with the copy in
``src/gleif_openapi/upstream/postman-collection.json``.

    python scripts/check_upstream.py           # exit 1 if it changed
    python scripts/check_upstream.py --update  # overwrite the stored copy

The weekly workflow runs it with ``--update`` and opens a pull request when
the stored copy changes, so that the change can be reviewed and carried over
to ``original.yaml``.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path

COLLECTION_URL = (
    "https://documenter.gw.postman.com/api/collections/7679680/SVYrrxuU?segregateAuth=true&versionTag=latest"
)
STORED = (
    Path(__file__).resolve().parent.parent / "src" / "gleif_openapi" / "upstream" / "postman-collection.json"
)


def fetch() -> str:
    request = urllib.request.Request(COLLECTION_URL, headers={"User-Agent": "gleif-openapi upstream check"})
    with urllib.request.urlopen(request, timeout=60) as response:
        data = json.load(response)
    return json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--update", action="store_true", help="overwrite the stored copy")
    args = parser.parse_args()

    current = fetch()
    stored = STORED.read_text(encoding="utf-8") if STORED.exists() else None
    if current == stored:
        print("Upstream documentation is unchanged.")
        return 0
    if args.update:
        STORED.write_text(current, encoding="utf-8")
        print(f"Upstream documentation changed; wrote {STORED}.")
        return 0
    print("Upstream documentation changed. Run with --update to store the new copy.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
