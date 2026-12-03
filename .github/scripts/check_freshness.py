#!/usr/bin/env python3
"""Fail when the published feed is older than a limit.

Usage: check_freshness.py [--now ISO8601] MANIFEST MAX_HOURS

MANIFEST is a file path or an https URL of manifest.json. Its generated_at must be a UTC time
like 2026-11-10T04:15:58Z. Exit 0 when the feed is at most MAX_HOURS old, 1 when it is older, in
the future by more than five minutes, or the manifest cannot be read. Only the age is printed.
"""

import json
import sys
import urllib.request
from datetime import datetime, timezone

MAX_BYTES = 1024 * 1024
FUTURE_SLACK_SECONDS = 300


def parse_time(text):
    if not isinstance(text, str) or not text.endswith("Z"):
        raise ValueError("generated_at is not a UTC time")
    return datetime.fromisoformat(text[:-1] + "+00:00").astimezone(timezone.utc)


def age_hours(manifest, now):
    """Hours between the manifest's generated_at and now; raises ValueError for a bad manifest."""
    if not isinstance(manifest, dict):
        raise ValueError("the manifest is not an object")
    return (now - parse_time(manifest.get("generated_at"))).total_seconds() / 3600


def check(manifest, max_hours, now):
    """Return (ok, message)."""
    try:
        hours = age_hours(manifest, now)
    except ValueError as err:
        return False, "cannot read the feed time: %s" % err
    if hours * 3600 < -FUTURE_SLACK_SECONDS:
        return False, "the feed time is in the future"
    if hours > max_hours:
        return False, "the feed is %.1f hours old (limit %s)" % (hours, max_hours)
    return True, "the feed is %.1f hours old (limit %s)" % (hours, max_hours)


def load(source):
    if source.startswith("https://"):
        with urllib.request.urlopen(source, timeout=30) as response:
            raw = response.read(MAX_BYTES + 1)
    else:
        with open(source, "rb") as handle:
            raw = handle.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("the manifest is too large")
    return json.loads(raw)


def main(argv):
    args = list(argv)
    now = datetime.now(timezone.utc)
    if args[:1] == ["--now"] and len(args) >= 2:
        now = parse_time(args[1])
        args = args[2:]
    if len(args) != 2:
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    try:
        manifest = load(args[0])
        limit = float(args[1])
    except (OSError, ValueError) as err:
        print("cannot read the manifest: %s" % type(err).__name__)
        return 1
    ok, message = check(manifest, limit, now)
    print(message)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
