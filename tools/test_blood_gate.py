#!/usr/bin/env python3
"""Blood gate coverage inside the existing tools CI job.

The dedicated "Blood" job for .github/workflows/checks.yml is still pending
workflow permission, so until it lands this test runs the real gate
(blood/ci.sh: pinned version asserted, check, test and lint with
BLOOD_CPU=generic) from the "Tokens y documentación" job, which already
runs `python -m unittest discover -s tools`.

How the toolchain is obtained, fail-closed in every case:

- If `blood` is already in PATH (developer machine), it is used as-is;
  blood/ci.sh asserts it is exactly the pinned version.
- In CI (GITHUB_ACTIONS=true), or when LUCIUS_REQUIRE_BLOOD=1, the pinned
  release tarball is downloaded from anomalyco/blood, verified against the
  SHA-256 pinned below (the same value published in the release
  SHA256SUMS.txt) and only then extracted, rejecting absolute paths, ".."
  segments and non-regular entries. Any mismatch or download failure fails
  the test; the gate is never silently skipped in CI.
- Locally without `blood` in PATH the test skips with an explicit reason,
  so offline development is not blocked; the skip is visible in -v output.

When the dedicated Blood job lands in checks.yml, delete this test so the
gate runs exactly once, in its own job.

Usage (from the repository root, Python 3.9 or newer, standard library only):

    python3 -m unittest discover -s tools -v
"""
from __future__ import annotations

import hashlib
import os
import platform
import shutil
import subprocess
import tarfile
import tempfile
import unittest
import urllib.request
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent

BLOOD_VERSION = "0.0.28"
# sha256 of blood-0.0.28-linux-x86_64.tar.gz, as published in the release
# SHA256SUMS.txt of anomalyco/blood v0.0.28. Bump together with the pin in
# blood/workspace.blood and blood/ci.sh, in the release-bump branch.
BLOOD_TARBALL_SHA256 = (
    "6722f48ec0407017595c0539682077132385607710f1657e3766884a6483365b"
)
BLOOD_TARBALL_URL = (
    "https://github.com/anomalyco/blood/releases/download/"
    f"v{BLOOD_VERSION}/blood-{BLOOD_VERSION}-linux-x86_64.tar.gz"
)
DOWNLOAD_TIMEOUT_SECONDS = 300
GATE_TIMEOUT_SECONDS = 600


def _download_pinned_toolchain(destination: Path) -> Path:
    """Download, verify and extract the pinned Blood tarball.

    Returns the directory containing the `blood` binary. Raises on any
    verification or extraction problem; nothing is extracted before the
    pinned SHA-256 matches.
    """
    archive = destination / "blood.tar.gz"
    digest = hashlib.sha256()
    request = urllib.request.Request(
        BLOOD_TARBALL_URL, headers={"User-Agent": "lucius-ci-blood-gate"}
    )
    with urllib.request.urlopen(
        request, timeout=DOWNLOAD_TIMEOUT_SECONDS
    ) as response, archive.open("wb") as out:
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
            out.write(chunk)
    if digest.hexdigest() != BLOOD_TARBALL_SHA256:
        raise AssertionError(
            "Blood tarball SHA-256 mismatch: expected "
            f"{BLOOD_TARBALL_SHA256}, got {digest.hexdigest()}"
        )

    toolchain = destination / "toolchain"
    toolchain.mkdir()
    with tarfile.open(archive, "r:gz") as tar:
        for member in tar.getmembers():
            parts = PurePosixPath(member.name).parts
            if member.name.startswith("/") or ".." in parts:
                raise AssertionError(f"unsafe path in tarball: {member.name}")
            if not (member.isfile() or member.isdir()):
                raise AssertionError(
                    f"non-regular entry in tarball: {member.name}"
                )
            target = toolchain.joinpath(*parts)
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            source = tar.extractfile(member)
            if source is None:
                raise AssertionError(f"unreadable entry: {member.name}")
            with source, target.open("wb") as out:
                shutil.copyfileobj(source, out)
            target.chmod(member.mode & 0o777)
    archive.unlink()
    binary = toolchain / "blood"
    if not binary.is_file():
        raise AssertionError("tarball did not contain a blood binary")
    return toolchain


class BloodGateTest(unittest.TestCase):
    def test_blood_gate_passes(self) -> None:
        required = (
            os.environ.get("GITHUB_ACTIONS") == "true"
            or os.environ.get("LUCIUS_REQUIRE_BLOOD") == "1"
        )
        env = dict(os.environ)
        env["BLOOD_CPU"] = "generic"

        if shutil.which("blood", path=env.get("PATH")) is not None and not (
            required and os.environ.get("GITHUB_ACTIONS") == "true"
        ):
            # Developer machine with Blood installed; ci.sh asserts the pin.
            self._run_gate(env)
            return

        if not required:
            self.skipTest(
                "blood not in PATH locally; CI downloads the pinned "
                f"{BLOOD_VERSION} toolchain and runs the gate fail-closed"
            )

        if platform.system() != "Linux" or platform.machine() not in (
            "x86_64",
            "AMD64",
        ):
            self.fail(
                "pinned Blood tarball is linux-x86_64 but this runner is "
                f"{platform.system()}/{platform.machine()}"
            )
        with tempfile.TemporaryDirectory(prefix="lucius-blood-") as tmp:
            toolchain = _download_pinned_toolchain(Path(tmp))
            env["PATH"] = str(toolchain) + os.pathsep + env.get("PATH", "")
            self._run_gate(env)

    def _run_gate(self, env: dict) -> None:
        result = subprocess.run(
            ["sh", str(ROOT / "blood" / "ci.sh")],
            capture_output=True,
            text=True,
            encoding="utf-8",
            cwd=ROOT,
            env=env,
            timeout=GATE_TIMEOUT_SECONDS,
        )
        self.assertEqual(
            result.returncode,
            0,
            "blood/ci.sh failed:\n" + result.stdout + result.stderr,
        )
        self.assertIn(f"blood {BLOOD_VERSION}", result.stdout)


if __name__ == "__main__":
    unittest.main()
