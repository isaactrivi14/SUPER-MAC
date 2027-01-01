# SPDX-License-Identifier: GPL-3.0-or-later
"""Safety and honesty gates for the alpha ISO.

The default anaconda-iso kickstart is unattended and reformats the first
disk it finds. LUCIUS ships an interactive one instead, guarded by an
allowlist (image/iso/check-kickstart.py): a denylist of partitioning
commands would let a %pre script section run wipefs before anyone
confirms anything. These tests also pin the builder by digest, the size
budget, the manifest/sidecar contract, the declared content, the boot
entries and the budgets, so the script, the guide and budgets.json
cannot drift apart.
"""

import hashlib
import importlib.util
import json
import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ISO_DIR = ROOT / "image" / "iso"
CONFIG = ISO_DIR / "config.toml"
SCRIPT = ISO_DIR / "build-iso.sh"
GUIDE = ROOT / "docs" / "guias" / "iso-alfa.md"


def load_module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ISO_DIR / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check_kickstart = load_module("check_kickstart", "check-kickstart.py")
verify_iso = load_module("verify_iso", "verify-iso.py")


def kickstart():
    return check_kickstart.extract_kickstart(
        CONFIG.read_text(encoding="utf-8")
    )


def budgets():
    return json.loads((ISO_DIR / "budgets.json").read_text(encoding="utf-8"))


def content():
    return json.loads((ISO_DIR / "content.json").read_text(encoding="utf-8"))


class KickstartAllowlistTest(unittest.TestCase):
    def test_shipped_kickstart_passes_the_allowlist(self):
        self.assertEqual(check_kickstart.validate_kickstart(kickstart()), [])

    def test_script_sections_are_rejected(self):
        # The exact hole a denylist leaves open: shell before confirmation.
        for section in ("%pre", "%post", "%pre-install", "%onerror",
                        "%traceback", "%anaconda", "%packages", "%addon"):
            poisoned = kickstart() + "\n%s\nwipefs -a /dev/sda\n%%end\n" % section
            problems = check_kickstart.validate_kickstart(poisoned)
            self.assertTrue(problems, section)
            self.assertIn(section, " ".join(problems))

    def test_destructive_and_unattended_commands_are_rejected(self):
        for line in ("clearpart --all", "autopart", "zerombr",
                     "part / --size=1", "user --name=x", "sshkey --username=x y",
                     "reboot", "poweroff", "ostreecontainer --url=x",
                     "rootpw --plaintext secret", "selinux --disabled",
                     "firewall --disabled", "text", "cmdline",
                     "%include /tmp/evil.ks", "bootloader --boot-drive=sda"):
            poisoned = kickstart() + "\n" + line + "\n"
            self.assertTrue(
                check_kickstart.validate_kickstart(poisoned), line
            )

    def test_missing_duplicate_or_changed_lines_are_rejected(self):
        lines = [line for line in kickstart().splitlines() if line.strip()]
        without_rootpw = "\n".join(
            line for line in lines if not line.startswith("rootpw")
        )
        self.assertTrue(check_kickstart.validate_kickstart(without_rootpw))
        duplicated = kickstart() + "\ngraphical\n"
        self.assertTrue(check_kickstart.validate_kickstart(duplicated))
        changed = kickstart().replace("selinux --enforcing",
                                      "selinux --permissive")
        self.assertTrue(check_kickstart.validate_kickstart(changed))


class BuildScriptContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.script = SCRIPT.read_text(encoding="utf-8")

    def test_builder_is_pinned_by_digest_never_by_tag(self):
        self.assertRegex(
            self.script,
            r"bootc-image-builder@sha256:[0-9a-f]{64}",
        )
        self.assertNotIn("bootc-image-builder:latest", self.script)
        self.assertNotIn("--pull=newer", self.script)
        self.assertIn("--pull=never", self.script)
        # Overrides are accepted only in digest form.
        self.assertIn("@sha256:[0-9a-f]{64}$", self.script)

    def test_kickstart_gate_runs_before_any_pull(self):
        gate = self.script.index("check-kickstart.py")
        pull = self.script.index("podman pull")
        self.assertLess(gate, pull)

    def test_manifest_sidecars_and_size_gate(self):
        for needle in (".manifest.json", ".sha256", "budgets.json",
                       "content.json", "source_image_digest",
                       "builder_image", "config_sha256", "unsigned",
                       "size_within_budget", "verify-iso.py",
                       "--type anaconda-iso", "config.toml:/config.toml:ro",
                       "Unsigned alpha test installer"):
            self.assertIn(needle, self.script)


class BudgetsAndContentTest(unittest.TestCase):
    def test_size_budget_is_8_5_gib(self):
        data = budgets()
        self.assertEqual(data["iso_size_max_bytes"], int(8.5 * 1024 ** 3))
        self.assertEqual(data["iso_size_max_gib"], 8.5)

    def test_budgets_match_first_experience_spec(self):
        # PE-01: power-on to usable welcome in 60 s. The guide used to
        # say 90 s; budgets.json is now the single source of truth.
        self.assertEqual(budgets()["medium_to_installer_max_seconds"], 60)
        self.assertEqual(budgets()["aurea_fps_target"], 60)
        self.assertEqual(budgets()["failed_units_max"], 0)

    def test_guide_mirrors_budgets_content_and_hyperv(self):
        guide = GUIDE.read_text(encoding="utf-8")
        data = budgets()
        self.assertIn(str(data["iso_size_max_bytes"]), guide)
        self.assertIn("≤ 60 s", guide)
        self.assertNotIn("≤ 90 s", guide)
        self.assertIn("≤ 35 s", guide)
        self.assertIn("1843 MiB", guide)
        for name in ("Custodio", "Empresa y Finanzas",
                     "Comunicación y Diseño", "Áurea"):
            self.assertIn(name, guide)
        for needle in ("Hyper-V", "Generación 2", "VHDX",
                       "Microsoft UEFI Certificate Authority",
                       "BitLocker", "EFI/BOOT/BOOTX64.EFI",
                       "EFI/fedora/shimx64.efi", "ostree-*.conf",
                       "manifest.json", "verify-iso.py", "%pre"):
            self.assertIn(needle, guide)

    def test_content_declares_what_is_not_included(self):
        data = content()
        included = {entry["name"] for entry in data["included"]}
        not_included = {entry["name"] for entry in data["not_included"]}
        self.assertTrue(any("Uriel" in name for name in included))
        for name in ("Custodio", "Empresa y Finanzas pilot",
                     "Comunicación y Diseño pilot"):
            self.assertIn(name, not_included)
        self.assertFalse(data["signed"])
        self.assertEqual(data["signing_issue"], 17)
        self.assertIn("EFI/BOOT/BOOTX64.EFI",
                      data["boot_entries"]["iso_uefi"])
        self.assertEqual(data["hyperv"]["generation"], 2)


class VerifyIsoTest(unittest.TestCase):
    def make_iso(self, directory, size=1024):
        iso = Path(directory) / "install.iso"
        iso.write_bytes(b"\0" * size)
        manifest = {
            "schema": 1,
            "unsigned": True,
            "builder_image": "quay.io/centos-bootc/bootc-image-builder@"
                             "sha256:" + "a" * 64,
            "source_image_digest": "sha256:" + "b" * 64,
            "budgets": budgets(),
            "content": content(),
            "iso": {
                "file": iso.name,
                "size_bytes": size,
                "sha256": hashlib.sha256(b"\0" * size).hexdigest(),
            },
        }
        return iso, manifest

    def test_valid_manifest_passes(self):
        with tempfile.TemporaryDirectory() as directory:
            iso, manifest = self.make_iso(directory)
            self.assertEqual(
                verify_iso.validate_manifest(manifest, iso), []
            )

    def test_tampered_or_over_budget_iso_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            iso, manifest = self.make_iso(directory)
            iso.write_bytes(b"\1" * 1024)
            problems = verify_iso.validate_manifest(manifest, iso)
            self.assertTrue(any("sha256" in p for p in problems))
            iso, manifest = self.make_iso(directory)
            manifest["budgets"] = dict(budgets(), iso_size_max_bytes=10)
            problems = verify_iso.validate_manifest(manifest, iso)
            self.assertTrue(any("budget" in p for p in problems))

    def test_tag_builder_and_missing_declaration_fail(self):
        with tempfile.TemporaryDirectory() as directory:
            iso, manifest = self.make_iso(directory)
            manifest["builder_image"] = (
                "quay.io/centos-bootc/bootc-image-builder:latest"
            )
            manifest["content"] = dict(content(), not_included=[])
            problems = verify_iso.validate_manifest(manifest, iso)
            self.assertTrue(any("digest" in p for p in problems))
            self.assertTrue(any("Custodio" in p for p in problems))

    def test_boot_entries_match_listing_case_insensitively(self):
        listing = ["/EFI/BOOT/BOOTX64.EFI", "/efi/fedora/shimx64.efi",
                   "/EFI/FEDORA/GRUBX64.EFI", "/images/install.img"]
        expected = content()["boot_entries"]["iso_uefi"]
        self.assertEqual(
            verify_iso.missing_boot_entries(listing, expected), []
        )
        missing = verify_iso.missing_boot_entries(listing[:1], expected)
        self.assertEqual(len(missing), 2)


if __name__ == "__main__":
    unittest.main()
