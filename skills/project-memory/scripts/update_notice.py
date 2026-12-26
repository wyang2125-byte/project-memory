#!/usr/bin/env python3
"""Optional weekly notice for project installs. Never install or run remote code."""

import argparse
import http.client
import json
import os
from pathlib import Path
import re
import time

REPO = "wyang2125-byte/project-memory"
SKILL = "skills/project-memory/SKILL.md"
WEEK = 7 * 24 * 60 * 60


def version(header):
    """Accept only our front matter and stable or numbered development versions."""
    first, sep, _ = header.replace(b"\r\n", b"\n").partition(b"\n---\n")
    if not sep or not first.startswith(b"---\nname: project-memory\n"):
        return None
    found = re.findall(rb'^  version: "([0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}(?:-dev\.[0-9]{1,6})?)"$',
                       first, re.M)
    return found[0].decode("ascii") if len(found) == 1 else None


def order(value):
    core, _, dev = value.partition("-dev.")
    return (*map(int, core.split(".")), not dev, int(dev or 0))


def installed_version(root, folder):
    # An explicit pin, manual install or global copy has a different update path.
    if folder not in (root / ".agents/skills/project-memory", root / ".claude/skills/project-memory"):
        return None
    lock = root / "skills-lock.json"
    if lock.is_symlink() or not lock.is_file() or lock.stat().st_size > 2_000_000:
        return None
    data = json.loads(lock.read_bytes())
    skills = data.get("skills") if isinstance(data, dict) else None
    entry = skills.get("project-memory") if isinstance(skills, dict) else None
    if (not isinstance(entry, dict) or entry.get("sourceType") != "github"
            or entry.get("source") != REPO or entry.get("skillPath") != SKILL
            or entry.get("ref") or entry.get("sourceUrl")):
        return None
    path = folder / "SKILL.md"
    if not path.is_file() or path.is_symlink():
        return None
    with path.open("rb") as f:
        return version(f.read(2048))


def due(root, current):
    # Reserve the check before going online. Concurrent clients share this marker.
    cache = Path.home().resolve() / ".cache/project-memory"
    if cache.resolve() != cache or cache.is_relative_to(root):
        return False
    cache.mkdir(mode=0o700, parents=True, exist_ok=True)
    stamp = cache / ("checked-" + current)
    if stamp.is_symlink() or (stamp.exists() and time.time() - stamp.stat().st_mtime < WEEK):
        return False
    # Only one client may refresh an expired timestamp at a time.
    lock = stamp.with_suffix(stamp.suffix + ".lock")
    lock.mkdir(mode=0o700)
    try:
        if stamp.is_symlink():
            return False
        if stamp.exists():
            info = stamp.stat()
            if (not stamp.is_file() or info.st_size or info.st_nlink != 1
                    or time.time() - info.st_mtime < WEEK):
                return False
        stamp.touch(mode=0o600)
        return True
    finally:
        lock.rmdir()


def latest_version():
    connection = http.client.HTTPSConnection("api.github.com", timeout=2)
    try:
        connection.request("GET", f"/repos/{REPO}/contents/{SKILL}?ref=main",
                           headers={"Accept": "application/vnd.github.raw+json",
                                    "User-Agent": "Project-Memory-Updates"})
        response = connection.getresponse()
        return version(response.read(2048)) if response.status == 200 else None
    finally:
        connection.close()


def notice(root):
    if os.getenv("PROJECT_MEMORY_UPDATE_CHECK", "1") != "1":
        return
    try:
        root = root.resolve(strict=True)
        current = installed_version(root, Path(__file__).resolve().parents[1])
        if current and due(root, current):
            latest = latest_version()
            if latest and order(latest) > order(current):
                print(f"Project Memory {current} → {latest} · optional update · "
                      f"https://github.com/{REPO}/releases")
    except (OSError, ValueError, RuntimeError, http.client.HTTPException):
        # Restricted, offline or malformed input. Never interrupt a handoff.
        return


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--root", required=True, type=Path)
    notice(parser.parse_args().root)
