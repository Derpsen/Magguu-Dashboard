#!/usr/bin/env python3
"""Compare the researched Home Assistant version in MEMORY.md with a release tag.

No compatibility claim. Without an argument the script asks the public GitHub
API for the latest stable core release. Tests pass the tag in and stay offline.
"""
from __future__ import annotations

import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MEMORY = ROOT / "MEMORY.md"
RELEASES = "https://api.github.com/repos/home-assistant/core/releases/latest"
RESEARCHED = re.compile(
    r"Home-Assistant-Version in der Recherche: \*\*(\d+\.\d+\.\d+)\*\*"
)


def researched_version(text: str) -> str:
    match = RESEARCHED.search(text)
    if match is None:
        raise SystemExit("MEMORY.md nennt keine Home-Assistant-Version")
    return match.group(1)


def latest_release(payload: str) -> str:
    name = json.loads(payload).get("tag_name") or ""
    if not re.fullmatch(r"\d+\.\d+\.\d+", name):
        raise SystemExit(f"unerwarteter Release-Tag: {name!r}")
    return name


def fetch_latest() -> str:
    request = urllib.request.Request(
        RELEASES,
        headers={"Accept": "application/vnd.github+json", "User-Agent": "magguu-dashboard"},
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        return latest_release(response.read().decode("utf-8"))


def main(argv: list[str]) -> int:
    researched = researched_version(MEMORY.read_text(encoding="utf-8"))
    latest = argv[1] if len(argv) > 1 else fetch_latest()
    if researched != latest:
        print(f"MEMORY.md nennt {researched}, Release ist {latest}", file=sys.stderr)
        return 1
    print(f"Home Assistant {researched}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
