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

    def run_script(self, name: str, **extra: str) -> subprocess.CompletedProcess:
        env = dict(os.environ, IMAGE_NAME="lucius", IMAGE_REGISTRY=REGISTRY,
                   IMAGE_VERSION="45-20261221-abc1234", IMAGE_REVISION="abc1234def",
                   LUCIUS_ROOT=str(self.root), LUCIUS_CTX=str(self.ctx), **extra)
        result = subprocess.run(["bash", str(BUILD / name)], env=env,
                                capture_output=True, text=True, encoding="utf-8")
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

    # ------------------------------------------------------------- base image

    def test_base_image_is_pinned_by_digest(self) -> None:
        """ADR-001, rule 1: a Fedora major version and an exact digest."""
        text = CONTAINERFILE.read_text(encoding="utf-8")
        self.assertRegex(
            text, r"(?m)^FROM ghcr\.io/ublue-os/kinoite-main:\d+@sha256:[0-9a-f]{64}$")


if __name__ == "__main__":
    unittest.main()
