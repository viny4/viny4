#!/usr/bin/env python3
"""Rewrites the "Next launch" line in README.md from Launch Library 2 (thespacedevs.com).

Run by .github/workflows/next-launch.yml. Uses only the standard library. If the API fails
or returns nothing, README.md is left as it is.
"""
from __future__ import annotations

import json
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

README = Path(__file__).resolve().parent.parent / "README.md"
API = "https://ll.thespacedevs.com/2.3.0/launches/upcoming/?limit=5&mode=list&net__gte={now}"
BLOCK = re.compile(r"(<!-- launch:start -->\n).*?(\n<!-- launch:end -->)", re.S)


def next_launch() -> dict | None:
    now = datetime.now(timezone.utc)
    url = API.format(now=now.strftime("%Y-%m-%dT%H:%M:%SZ"))
    req = urllib.request.Request(url, headers={"User-Agent": "profile-readme-next-launch"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        results = json.load(resp).get("results", [])
    for launch in results:
        net = datetime.fromisoformat(launch["net"].replace("Z", "+00:00"))
        if net > now and launch.get("status", {}).get("abbrev") not in ("Success", "Failure", "Partial Failure"):
            return {**launch, "net": net}
    return None


def line(launch: dict) -> str:
    name = launch["name"].replace(" | ", " · ")
    net: datetime = launch["net"]
    precise = (launch.get("net_precision") or {}).get("abbrev") in (None, "SEC", "MIN", "HR")
    when = net.strftime("%b %-d, %H:%M UTC") if precise else net.strftime("%b %-d")
    return f"> 🚀 **Next launch:** {name} · {when}"


def main():
    try:
        launch = next_launch()
    except Exception as err:  # the API is free and rate-limited; try again next run
        print(f"Launch Library unavailable: {err}", file=sys.stderr)
        return
    if launch is None:
        print("No upcoming launch found.")
        return
    text = README.read_text(encoding="utf-8")
    updated = BLOCK.sub(lambda m: m.group(1) + line(launch) + m.group(2), text)
    if updated != text:
        README.write_text(updated, encoding="utf-8")
    print(line(launch))


if __name__ == "__main__":
    main()
