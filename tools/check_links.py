#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Check the relative links and #anchors in every Markdown file of the repository.

External links (http, https, mailto) are not fetched. Anchors are computed the way
GitHub does for headings: lower case, punctuation removed, spaces turned into hyphens.

Usage (from the repository root, Python 3.9 or newer, standard library only):

    python3 tools/check_links.py      # exit code 1 if any link is broken
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", "node_modules", "output"}
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
HEADING_RE = re.compile(r"#{1,6}\s+(.*?)\s*#*\s*$")
FENCE_RE = re.compile(r"^(```|~~~)")


def slug(heading: str) -> str:
    text = re.sub(r"[`*_]", "", heading.strip().lower())
    text = "".join(ch for ch in text if ch.isalnum() or ch in " -")
    return text.replace(" ", "-")


def strip_code(text: str) -> str:
    """Remove fenced code blocks and inline code, where links are not links."""
    lines, in_fence = [], False
    for line in text.splitlines():
        if FENCE_RE.match(line.strip()):
            in_fence = not in_fence
            continue
        if not in_fence:
            lines.append(re.sub(r"`[^`]*`", "", line))
    return "\n".join(lines)


def anchors(markdown: Path) -> set[str]:
    found, counts = set(), {}
    for line in strip_code(markdown.read_text(encoding="utf-8")).splitlines():
        match = HEADING_RE.match(line)
        if match:
            base = slug(match.group(1))
            n = counts.get(base, 0)
            found.add(base if n == 0 else f"{base}-{n}")
            counts[base] = n + 1
    return found


def markdown_files() -> list[Path]:
    return sorted(
        p for p in ROOT.rglob("*.md")
        if not SKIP_DIRS.intersection(p.relative_to(ROOT).parts)
    )


def main() -> int:
    checked, broken = 0, []
    cache: dict[Path, set[str]] = {}
    for md in markdown_files():
        for target in LINK_RE.findall(strip_code(md.read_text(encoding="utf-8"))):
            if re.match(r"[a-z][a-z0-9+.-]*:", target, re.I):
                continue  # external link
            checked += 1
            path, _, anchor = target.partition("#")
            dest = (md.parent / path).resolve() if path else md
            where = f"{md.relative_to(ROOT)} -> {target}"
            if not dest.exists():
                broken.append(f"missing file: {where}")
            elif anchor and dest.suffix == ".md":
                if dest not in cache:
                    cache[dest] = anchors(dest)
                if anchor not in cache[dest]:
                    broken.append(f"missing anchor: {where}")
    for line in broken:
        print(f"ERROR: {line}", file=sys.stderr)
    print(f"{checked} links checked, {len(broken)} broken")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
