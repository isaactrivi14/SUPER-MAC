#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Fail-closed allowlist gate for the LUCIUS alpha ISO kickstart.

The default anaconda-iso kickstart is unattended and reformats the first
disk it finds. LUCIUS ships an interactive one instead. A denylist is not
enough: kickstart script sections (%pre, %post, %pre-install, %onerror,
%traceback, ...) run arbitrary shell before a person confirms anything,
so an injected ``%pre`` section with ``wipefs`` would bypass a list of
forbidden partitioning commands. This gate therefore works as an
allowlist: the kickstart in config.toml must contain exactly the known
commands below, each exactly once, with exactly the approved arguments.
Anything else -- unknown command, any %section, %include, a changed
argument, a duplicate -- fails the build.

Run by image/iso/build-iso.sh before anything is pulled or built, and by
tests/image/test_iso_config.py in CI.

Usage:
    python3 image/iso/check-kickstart.py [config.toml]
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

# The complete, exact kickstart. Order does not matter; membership does.
# Adding a line here is a security review: it changes what the installer
# does before a person chooses a disk and creates the account.
ALLOWED_LINES = frozenset(
    {
        "graphical",
        "lang es_CO.UTF-8",
        "keyboard --vckeymap=latam --xlayouts='latam'",
        "timezone America/Bogota",
        "network --bootproto=dhcp --device=link --activate --onboot=on "
        "--hostname=lucius",
        "rootpw --lock",
        "firewall --enabled",
        "selinux --enforcing",
    }
)


def extract_kickstart(config_text: str) -> str:
    """Return the kickstart contents block of a bootc-image-builder config."""
    match = re.search(r'contents\s*=\s*"""(.*?)"""', config_text, re.DOTALL)
    if not match:
        raise ValueError("config.toml has no kickstart contents block")
    return match.group(1)


def validate_kickstart(kickstart_text: str) -> list:
    """Return a list of problems; empty means the kickstart is approved.

    Fail-closed: every non-comment line must be one of ALLOWED_LINES,
    every allowed line must appear exactly once, and no %section or
    %include may appear at all (script sections execute shell).
    """
    problems = []
    seen = []
    for number, raw in enumerate(kickstart_text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("%"):
            problems.append(
                "line %d: kickstart section %r is forbidden: script "
                "sections (%%pre/%%post/...) execute shell before a "
                "person confirms anything" % (number, line.split()[0])
            )
            continue
        if line not in ALLOWED_LINES:
            problems.append(
                "line %d: %r is not in the kickstart allowlist; the "
                "alpha installer stays interactive and non-destructive"
                % (number, line)
            )
            continue
        seen.append(line)
    for allowed in sorted(ALLOWED_LINES):
        count = seen.count(allowed)
        if count == 0:
            problems.append("missing required kickstart line: %r" % allowed)
        elif count > 1:
            problems.append(
                "kickstart line appears %d times, expected once: %r"
                % (count, allowed)
            )
    return problems


def main(argv: list) -> int:
    config = Path(argv[1]) if len(argv) > 1 else Path(__file__).with_name(
        "config.toml"
    )
    try:
        kickstart = extract_kickstart(config.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        print("error: %s" % error, file=sys.stderr)
        return 1
    problems = validate_kickstart(kickstart)
    if problems:
        for problem in problems:
            print("error: %s" % problem, file=sys.stderr)
        return 1
    print("kickstart allowlist ok: %s" % config)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
