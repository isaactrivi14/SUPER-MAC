# SPDX-License-Identifier: GPL-3.0-or-later
"""Safety gate for the alpha ISO kickstart.

The default anaconda-iso kickstart is unattended and reformats the
first disk it finds. LUCIUS ships an interactive one instead: no
partitioning, user or reboot commands, so a person always chooses the
disk. These tests fail closed if that ever changes by accident.
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "image" / "iso" / "config.toml"
SCRIPT = ROOT / "image" / "iso" / "build-iso.sh"

# Kickstart commands that would make the installer destructive or
# unattended. `part`/`logvol`/`volgroup`/`raid` fix a layout in advance;
# `user`/`rootpw --plaintext` bake in credentials; `reboot`/`poweroff`
# remove the last human checkpoint.
FORBIDDEN = [
    "clearpart",
    "autopart",
    "zerombr",
    "part",
    "logvol",
    "volgroup",
    "raid",
    "user",
    "sshkey",
    "reboot",
    "poweroff",
    "shutdown",
    "halt",
]


def kickstart() -> str:
    text = CONFIG.read_text(encoding="utf-8")
    match = re.search(r'contents\s*=\s*"""(.*?)"""', text, re.DOTALL)
    assert match, "config.toml has no kickstart contents block"
    return match.group(1)


class IsoConfigTest(unittest.TestCase):
    def test_kickstart_is_interactive_and_not_destructive(self):
        commands = [
            line.strip().split()[0]
            for line in kickstart().splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
        for forbidden in FORBIDDEN:
            self.assertNotIn(
                forbidden,
                commands,
                f"kickstart must not contain {forbidden!r}: "
                "the alpha ISO installer stays interactive",
            )
        self.assertNotIn("--non-interactive", kickstart())
        self.assertNotIn("--plaintext", kickstart())

    def test_kickstart_defaults(self):
        ks = kickstart()
        self.assertIn("graphical", ks)
        self.assertIn("lang es_CO.UTF-8", ks)
        self.assertIn("timezone America/Bogota", ks)
        self.assertIn("rootpw --lock", ks)
        self.assertIn("selinux --enforcing", ks)

    def test_build_script_contract(self):
        script = SCRIPT.read_text(encoding="utf-8")
        self.assertIn("--type anaconda-iso", script)
        self.assertIn("config.toml:/config.toml:ro", script)
        self.assertIn("sha256sum", script)
        self.assertIn("Unsigned alpha test installer", script)
        # Builder pinned by digest: a floating tag would make the alpha
        # ISO unreproducible and silently change the installer.
        self.assertIn("bootc-image-builder@sha256:", script)
        self.assertNotIn("bootc-image-builder:latest", script)


if __name__ == "__main__":
    unittest.main()
