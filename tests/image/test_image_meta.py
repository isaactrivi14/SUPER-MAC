#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for .github/scripts/image-meta.sh, the publish gate of build.yml.

Only a push or a manual run on main may publish, and only with the signing
key configured and cosign.pub in the repository (ADR-002, rule 7). Branches
and pull requests build and test the image, but never publish it.

Usage (from the repository root):

    python3 -m unittest discover -s tests/image -v
"""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / ".github" / "scripts" / "image-meta.sh"


@unittest.skipUnless(shutil.which("bash"), "bash is required")
class ImageMetaTest(unittest.TestCase):
    def run_meta(self, *, event="push", ref="refs/heads/main", ref_name="main",
                 has_key="true", with_pub=True):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            (work / "image").mkdir()
            shutil.copy(ROOT / "image" / "Containerfile",
                        work / "image" / "Containerfile")
            if with_pub:
                (work / "cosign.pub").write_text("test key\n", encoding="utf-8")
            env = {
                **os.environ,
                "IMAGE_NAME": "lucius",
                "GITHUB_REPOSITORY_OWNER": "Example",
                "GITHUB_SHA": "0123456789abcdef0123456789abcdef01234567",
                "GITHUB_REF": ref,
                "GITHUB_REF_NAME": ref_name,
                "GITHUB_EVENT_NAME": event,
                "HAS_SIGNING_KEY": has_key,
            }
            result = subprocess.run(
                ["bash", str(SCRIPT)], cwd=work, env=env,
                capture_output=True, text=True, check=True,
            )
        return dict(
            line.split("=", 1) for line in result.stdout.splitlines() if "=" in line
        )

    def test_main_push_with_key_publishes(self):
        meta = self.run_meta()
        self.assertEqual(meta["publish"], "true")
        self.assertEqual(meta["image"], "ghcr.io/example/lucius")
        self.assertTrue(meta["tag"].endswith("-0123456"))
        self.assertIn("latest", meta["extra_tags"].split())

    def test_main_manual_run_with_key_publishes(self):
        meta = self.run_meta(event="workflow_dispatch")
        self.assertEqual(meta["publish"], "true")

    def test_branch_push_never_publishes(self):
        meta = self.run_meta(ref="refs/heads/cris/ejemplo",
                             ref_name="cris/ejemplo")
        self.assertEqual(meta["publish"], "false")
        self.assertIn("Solo main publica", meta["reason"])

    def test_branch_manual_run_never_publishes(self):
        meta = self.run_meta(event="workflow_dispatch",
                             ref="refs/heads/cris/ejemplo",
                             ref_name="cris/ejemplo")
        self.assertEqual(meta["publish"], "false")

    def test_pull_request_never_publishes(self):
        meta = self.run_meta(event="pull_request", ref="refs/pull/1/merge",
                             ref_name="1/merge")
        self.assertEqual(meta["publish"], "false")

    def test_main_without_secrets_does_not_publish(self):
        meta = self.run_meta(has_key="false")
        self.assertEqual(meta["publish"], "false")

    def test_main_without_public_key_does_not_publish(self):
        meta = self.run_meta(with_pub=False)
        self.assertEqual(meta["publish"], "false")


if __name__ == "__main__":
    unittest.main()
