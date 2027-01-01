#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for the image build scripts in image/build/.

The scripts normally run inside the Containerfile build and write to /etc and /usr.
Here they run against a temporary root (LUCIUS_ROOT) and a temporary build context
(LUCIUS_CTX), so they can be checked on any Linux or macOS machine with bash and
Python 3.9 or newer.

Usage (from the repository root):

    python3 -m unittest discover -s tests/image -v
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / "image" / "build"
CONTAINERFILE = ROOT / "image" / "Containerfile"
# The files of Uriel that 40-uriel.sh installs, relative to the repository root.
URIEL_DATA = (
    "services/urield/data/urield.service",
    "services/urield/data/io.github.isaactrivi14.Uriel1.service",
    "services/uriel-core/data/uriel.toml",
)
URIEL_BUS_NAME = "io.github.isaactrivi14.Uriel1"
REGISTRY = "ghcr.io/example"
VARIANTS = ("lucius", "lucius-nvidia", "lucius-nvidia-legacy")
TEST_KEY = "-----BEGIN PUBLIC KEY-----\nTEST-ONLY-NOT-A-REAL-KEY\n-----END PUBLIC KEY-----\n"

# A policy like the one in the base image: other registries keep their own rules.
BASE_POLICY = {
    "default": [{"type": "insecureAcceptAnything"}],
    "transports": {
        "docker": {
            "ghcr.io/ublue-os": [{
                "type": "sigstoreSigned",
                "keyPath": "/etc/pki/containers/ublue-os.pub",
                "signedIdentity": {"type": "matchRepository"},
            }],
        },
    },
}


class BuildScriptsTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.root = base / "root"
        self.ctx = base / "ctx"
        (self.root / "etc" / "containers").mkdir(parents=True)
        (self.root / "usr" / "lib").mkdir(parents=True)
        (self.ctx / "image").mkdir(parents=True)
        self.policy_file = self.root / "etc" / "containers" / "policy.json"
        self.policy_file.write_text(json.dumps(BASE_POLICY), encoding="utf-8")
        (self.root / "usr" / "lib" / "os-release").write_text(
            'NAME="Fedora Linux"\nVERSION_ID=45\nID=fedora\n', encoding="utf-8")
        shutil.copy2(CONTAINERFILE, self.ctx / "image" / "Containerfile")
        # Áurea (50-aurea.sh) consumes the KDE package of the canon in
        # design/aurea/kde/; the whole tree goes into the context.
        shutil.copytree(ROOT / "design" / "aurea" / "kde",
                        self.ctx / "design" / "aurea" / "kde")
        for relative in URIEL_DATA:
            (self.ctx / relative).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / relative, self.ctx / relative)
        # Stand-ins for the binaries of the uriel-build stage.
        self.uriel_bin = base / "uriel-bin"
        self.uriel_bin.mkdir()
        for name in ("urield", "uriel"):
            fake = self.uriel_bin / name
            fake.write_text(f"#!/bin/sh\necho '{name} 0.1.0'\n", encoding="utf-8")
            fake.chmod(0o755)

    def run_script(self, name: str, check: bool = True,
                   **extra: str) -> subprocess.CompletedProcess:
        env = dict(os.environ, IMAGE_NAME="lucius", IMAGE_REGISTRY=REGISTRY,
                   IMAGE_VERSION="45-20261221-abc1234", IMAGE_REVISION="abc1234def",
                   LUCIUS_ROOT=str(self.root), LUCIUS_CTX=str(self.ctx),
                   URIEL_BIN=str(self.uriel_bin))
        env.update(extra)
        result = subprocess.run(["bash", str(BUILD / name)], env=env,
                                capture_output=True, text=True, encoding="utf-8")
        if check:
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def policy(self) -> dict:
        return json.loads(self.policy_file.read_text(encoding="utf-8"))

    # ------------------------------------------------------------ signatures

    def test_policy_requires_the_lucius_key_for_every_variant(self) -> None:
        (self.ctx / "cosign.pub").write_text(TEST_KEY, encoding="utf-8")
        self.run_script("10-signature-policy.sh")

        installed = self.root / "etc" / "pki" / "containers" / "lucius.pub"
        self.assertEqual(installed.read_text(encoding="utf-8"), TEST_KEY)

        docker = self.policy()["transports"]["docker"]
        for variant in VARIANTS:
            self.assertEqual(docker[f"{REGISTRY}/{variant}"], [{
                "type": "sigstoreSigned",
                "keyPath": "/etc/pki/containers/lucius.pub",
                "signedIdentity": {"type": "matchRepository"},
            }])

        registries = (self.root / "etc" / "containers" / "registries.d" / "lucius.yaml")
        text = registries.read_text(encoding="utf-8")
        for variant in VARIANTS:
            self.assertIn(f"  {REGISTRY}/{variant}:\n    use-sigstore-attachments: true\n", text)

    def test_policy_keeps_the_rules_of_the_base_image(self) -> None:
        (self.ctx / "cosign.pub").write_text(TEST_KEY, encoding="utf-8")
        self.run_script("10-signature-policy.sh")
        policy = self.policy()
        self.assertEqual(policy["default"], BASE_POLICY["default"])
        self.assertEqual(policy["transports"]["docker"]["ghcr.io/ublue-os"],
                         BASE_POLICY["transports"]["docker"]["ghcr.io/ublue-os"])

    def test_without_a_public_key_nothing_changes(self) -> None:
        result = self.run_script("10-signature-policy.sh")
        self.assertIn("cosign.pub is missing", result.stderr)
        self.assertEqual(self.policy(), BASE_POLICY)
        self.assertFalse((self.root / "etc" / "pki").exists())

    # ------------------------------------------------------------ image info

    def test_image_info_describes_the_image(self) -> None:
        self.run_script("20-image-info.sh")
        info = json.loads((self.root / "usr" / "share" / "lucius" / "image-info.json")
                          .read_text(encoding="utf-8"))
        from_line = re.search(r"^FROM (ghcr\.io/ublue-os/\S+)", CONTAINERFILE.read_text(
            encoding="utf-8"), re.M)
        self.assertIsNotNone(from_line)
        self.assertEqual(info, {
            "name": "lucius",
            "image": f"{REGISTRY}/lucius",
            "version": "45-20261221-abc1234",
            "revision": "abc1234def",
            "fedora": "45",
            "base": from_line.group(1),
        })

    def test_build_runs_every_numbered_script(self) -> None:
        (self.ctx / "cosign.pub").write_text(TEST_KEY, encoding="utf-8")
        result = self.run_script("build.sh")
        steps = re.findall(r"^==> (\S+)$", result.stdout, re.M)
        expected = sorted(p.name for p in BUILD.glob("[0-9][0-9]-*.sh"))
        self.assertEqual(steps, expected)
        self.assertTrue((self.root / "usr" / "share" / "lucius" / "image-info.json").exists())

    # -------------------------------------------------------- hardware quirks

    def test_mcelog_runs_only_on_intel_outside_a_vm(self) -> None:
        units = self.root / "usr" / "lib" / "systemd" / "system"
        units.mkdir(parents=True)
        (units / "mcelog.service").write_text("[Unit]\nDescription=mcelog\n", encoding="utf-8")
        self.run_script("30-hardware-quirks.sh")
        dropin = units / "mcelog.service.d" / "50-lucius-intel-only.conf"
        text = dropin.read_text(encoding="utf-8")
        self.assertIn("[Unit]\nConditionVirtualization=no\n", text)
        self.assertIn("[Service]\nExecCondition=/usr/bin/grep -q -m 1 -w GenuineIntel "
                      "/proc/cpuinfo\n", text)
        self.assertEqual(dropin.stat().st_mode & 0o777, 0o644)

    def test_without_mcelog_nothing_is_written(self) -> None:
        result = self.run_script("30-hardware-quirks.sh")
        self.assertIn("nothing to change", result.stdout)
        self.assertFalse((self.root / "usr" / "lib" / "systemd").exists())

    # ------------------------------------------------------------------ Uriel

    def test_uriel_is_installed(self) -> None:
        result = self.run_script("40-uriel.sh")
        self.assertIn("Uriel installed: uriel 0.1.0", result.stdout)
        expected = {
            "usr/libexec/urield": 0o755,
            "usr/bin/uriel": 0o755,
            "usr/lib/systemd/user/urield.service": 0o644,
            f"usr/share/dbus-1/services/{URIEL_BUS_NAME}.service": 0o644,
            "usr/share/uriel/uriel.toml": 0o644,
        }
        for relative, mode in expected.items():
            path = self.root / relative
            self.assertTrue(path.is_file(), relative)
            self.assertEqual(path.stat().st_mode & 0o777, mode, relative)
        self.assertEqual(
            (self.root / "usr/share/uriel/uriel.toml").read_bytes(),
            (ROOT / "services/uriel-core/data/uriel.toml").read_bytes())
        wants = self.root / "usr/lib/systemd/user/default.target.wants/urield.service"
        self.assertTrue(wants.is_symlink())
        self.assertEqual(os.readlink(wants), "../urield.service")
        self.assertTrue(wants.resolve().samefile(self.root / "usr/lib/systemd/user/urield.service"))

    def test_uriel_needs_its_binaries(self) -> None:
        (self.uriel_bin / "urield").unlink()
        result = self.run_script("40-uriel.sh", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("urield is missing", result.stderr)
        self.assertFalse((self.root / "usr" / "bin" / "uriel").exists())

    def test_uriel_files_agree_on_the_bus_name(self) -> None:
        unit = (ROOT / "services/urield/data/urield.service").read_text(encoding="utf-8")
        self.assertIn(f"\nType=dbus\nBusName={URIEL_BUS_NAME}\n", unit)
        self.assertIn("\nExecStart=/usr/libexec/urield\n", unit)
        self.assertIn("\nWantedBy=default.target\n", unit)
        activation = (ROOT / "services/urield/data" / f"{URIEL_BUS_NAME}.service").read_text(
            encoding="utf-8")
        self.assertIn(f"\nName={URIEL_BUS_NAME}\n", activation)
        self.assertIn("\nSystemdService=urield.service\n", activation)
        code = (ROOT / "services/uriel-core/src/lib.rs").read_text(encoding="utf-8")
        self.assertIn(f'pub const NAME: &str = "{URIEL_BUS_NAME}";', code)
        cli = (ROOT / "services/uriel-cli/src/main.rs").read_text(encoding="utf-8")
        self.assertIn(f'interface = "{URIEL_BUS_NAME}"', cli)

    # ------------------------------------------------------------------ Áurea

    def test_aurea_kde_package_is_installed_from_the_canon(self) -> None:
        result = self.run_script("50-aurea.sh")
        self.assertIn("Áurea KDE package installed", result.stdout)
        for relative in (
            "usr/share/color-schemes/AureaDia.colors",
            "usr/share/color-schemes/AureaNoche.colors",
            "usr/share/color-schemes/AureaEsencial.colors",
            "usr/share/plasma/desktoptheme/aurea-dia/metadata.json",
            "usr/share/plasma/desktoptheme/aurea-noche/metadata.json",
            "usr/share/plasma/desktoptheme/aurea-esencial/metadata.json",
            "usr/share/plasma/look-and-feel/org.lucius.aurea.dia/metadata.json",
            "usr/share/sddm/themes/aurea-dia/metadata.desktop",
            "usr/share/sddm/themes/aurea-noche/metadata.desktop",
            "usr/share/sddm/themes/aurea-esencial/metadata.desktop",
            "etc/skel/.config/kdeglobals",
            "etc/skel/.config/plasmarc",
            "etc/sddm.conf.d/10-lucius-aurea.conf",
        ):
            self.assertTrue((self.root / relative).is_file(), relative)
        # One route only: the retired v0 theme must not come back.
        self.assertFalse(
            (self.root / "usr/share/plasma/desktoptheme/lucius-aurea").exists())
        self.assertFalse(
            (self.root / "usr/share/color-schemes/LuciusAureaDia.colors").exists())
        # /etc/skel mirrors the complete Día defaults of the package.
        skel = self.root / "etc/skel/.config"
        kdeglobals = (skel / "kdeglobals").read_text(encoding="utf-8")
        self.assertIn("ColorScheme=AureaDia", kdeglobals)
        self.assertIn("widgetStyle=Breeze", kdeglobals)
        self.assertIn("AnimationDurationFactor=1", kdeglobals)
        self.assertIn("LookAndFeelPackage=org.lucius.aurea.dia", kdeglobals)
        self.assertIn("name=aurea-dia",
                      (skel / "plasmarc").read_text(encoding="utf-8"))
        kwinrc = (skel / "kwinrc").read_text(encoding="utf-8")
        self.assertIn("blurEnabled=true", kwinrc)
        self.assertIn("library=org.kde.breeze", kwinrc)
        self.assertIn("theme=Breeze", kwinrc)
        self.assertIn("cursorTheme=breeze_cursors",
                      (skel / "kcminputrc").read_text(encoding="utf-8"))
        self.assertIn("Theme=org.lucius.aurea.dia",
                      (skel / "ksplashrc").read_text(encoding="utf-8"))
        appletsrc = (skel / "plasma-org.kde.plasma.desktop-appletsrc"
                     ).read_text(encoding="utf-8")
        self.assertIn("Image=aurea-cielo-dia", appletsrc)
        # SDDM installed but not activated until VM verification.
        conf = (self.root / "etc/sddm.conf.d/10-lucius-aurea.conf").read_text(
            encoding="utf-8")
        self.assertIn("# Current=aurea-noche", conf)
        self.assertNotIn("\nCurrent=", conf)

    def test_aurea_build_stops_if_the_package_is_missing(self) -> None:
        (self.ctx / "design/aurea/kde/install.sh").unlink()
        result = self.run_script("50-aurea.sh", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Áurea KDE package is required", result.stderr)
        self.assertFalse((self.root / "usr/share/color-schemes").exists())

    def test_aurea_build_stops_if_the_package_is_incomplete(self) -> None:
        # Preflight covers every variant before install.sh copies, so a
        # missing piece cannot leave a partial installation behind.
        (self.ctx / "design/aurea/kde/wallpapers/aurea-cielo-noche"
         "/contents/images/1920x1080.svg").unlink()
        result = self.run_script("50-aurea.sh", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Áurea KDE package is required", result.stderr)
        self.assertFalse((self.root / "usr/share/color-schemes").exists())
        self.assertFalse((self.root / "etc/skel/.config/kdeglobals").exists())

    def test_aurea_build_stops_if_the_contrast_gate_fails(self) -> None:
        gate = self.ctx / "design/aurea/kde/puerta_contraste.py"
        gate.write_text("import sys\nsys.exit(1)\n", encoding="utf-8")
        result = self.run_script("50-aurea.sh", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.root / "usr/share/color-schemes").exists())
        self.assertFalse((self.root / "etc/skel/.config/kdeglobals").exists())

    # ------------------------------------------------------------- base image

    def test_base_image_is_pinned_by_digest(self) -> None:
        """ADR-001, rule 1: a Fedora major version and an exact digest."""
        text = CONTAINERFILE.read_text(encoding="utf-8")
        self.assertRegex(
            text, r"(?m)^FROM ghcr\.io/ublue-os/kinoite-main:\d+@sha256:[0-9a-f]{64}$")

    def test_uriel_is_built_on_the_same_base(self) -> None:
        """The binaries of the uriel-build stage need the libraries of the image."""
        text = CONTAINERFILE.read_text(encoding="utf-8")
        bases = re.findall(r"(?m)^FROM (ghcr\.io/ublue-os/\S+)( AS (\S+))?$", text)
        self.assertEqual([stage for _, _, stage in bases], ["uriel-build", ""])
        self.assertEqual(bases[0][0], bases[1][0])
        self.assertIn("--mount=type=bind,from=uriel-build,source=/out,target=/uriel", text)
        self.assertIn("cargo build --manifest-path /src/Cargo.toml", text)
        self.assertIn("--locked --release", text)


if __name__ == "__main__":
    unittest.main()
