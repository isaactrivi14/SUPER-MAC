#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Verify a LUCIUS alpha ISO against its manifest sidecar, fail-closed.

build-iso.sh writes two sidecars next to the ISO:

- ``<iso>.manifest.json``: what the ISO is (source image and builder by
  digest, config hash, declared content, budgets, boot entries, size and
  SHA-256 of the ISO itself, unsigned label).
- ``<iso>.sha256``: the classic ``sha256sum`` line.

This verifier recomputes the ISO hash and size, checks them against the
manifest and the size budget, checks that the manifest still declares
the unsigned label and the content that is not included, and checks the
expected UEFI boot entries against the ISO file listing (xorriso or
isoinfo). If no listing tool is available it fails unless
``--manifest-only`` is given explicitly; it never silently skips.

Usage:
    python3 image/iso/verify-iso.py output/bootiso/install.iso
    python3 image/iso/verify-iso.py --manifest-only install.iso
"""

from __future__ import annotations

import fnmatch
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
REF_DIGEST_RE = re.compile(r"@sha256:[0-9a-f]{64}$")


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_manifest(manifest: dict, iso_path: Path) -> list:
    """Return problems with the manifest versus the ISO on disk."""
    problems = []
    if manifest.get("schema") != 1:
        problems.append("manifest schema is not 1")
    if manifest.get("unsigned") is not True:
        problems.append("manifest must declare unsigned: true (issue #17)")
    builder = str(manifest.get("builder_image", ""))
    if not REF_DIGEST_RE.search(builder):
        problems.append(
            "builder_image %r is not pinned by digest" % builder
        )
    source_digest = str(manifest.get("source_image_digest", ""))
    if not DIGEST_RE.match(source_digest):
        problems.append(
            "source_image_digest %r is not a sha256 digest" % source_digest
        )
    budgets = manifest.get("budgets") or {}
    size_max = budgets.get("iso_size_max_bytes")
    if not isinstance(size_max, int) or size_max <= 0:
        problems.append("manifest budgets have no iso_size_max_bytes")
        size_max = None
    content = manifest.get("content") or {}
    not_included = {
        entry.get("name") for entry in content.get("not_included", [])
    }
    for required in ("Custodio", "Empresa y Finanzas pilot"):
        if required not in not_included:
            problems.append(
                "manifest content must declare %r as not included"
                % required
            )
    boot_entries = (content.get("boot_entries") or {}).get("iso_uefi") or []
    if not boot_entries:
        problems.append("manifest declares no ISO UEFI boot entries")

    iso = manifest.get("iso") or {}
    if iso.get("file") != iso_path.name:
        problems.append(
            "manifest iso.file %r does not match %r"
            % (iso.get("file"), iso_path.name)
        )
    actual_size = iso_path.stat().st_size
    if iso.get("size_bytes") != actual_size:
        problems.append(
            "manifest size_bytes %r does not match actual %d"
            % (iso.get("size_bytes"), actual_size)
        )
    if size_max is not None and actual_size > size_max:
        problems.append(
            "ISO is %d bytes, over the %d byte (8.5 GiB) budget"
            % (actual_size, size_max)
        )
    if iso.get("sha256") != sha256_of(iso_path):
        problems.append("manifest sha256 does not match the ISO on disk")
    return problems


def missing_boot_entries(listing: list, expected: list) -> list:
    """Expected boot entries absent from an ISO file listing.

    Comparison is case-insensitive (ISO9660/Joliet/Rock Ridge spell the
    same EFI paths differently) and expected entries may contain globs.
    """
    present = {entry.strip().lstrip("/").lower() for entry in listing}
    missing = []
    for entry in expected:
        pattern = entry.strip().lstrip("/").lower()
        if not any(fnmatch.fnmatch(path, pattern) for path in present):
            missing.append(entry)
    return missing


def iso_listing(iso_path: Path) -> list:
    """List files inside the ISO with xorriso or isoinfo, fail-closed."""
    xorriso = shutil.which("xorriso")
    if xorriso:
        result = subprocess.run(
            [xorriso, "-indev", str(iso_path), "-find", "/", "-type", "f",
             "-exec", "echo", "--"],
            capture_output=True, text=True, encoding="utf-8",
        )
        if result.returncode != 0:
            raise RuntimeError(
                "xorriso failed: %s" % (result.stderr.strip() or result.stdout)
            )
        listing = []
        for line in (result.stdout + chr(10) + result.stderr).splitlines():
            path = line.strip().strip("'").strip('"')
            if path.startswith("/"):
                listing.append(path)
        if not listing:
            raise RuntimeError(
                "xorriso listed no files in the ISO: %s"
                % (result.stderr.strip() + chr(10) + result.stdout.strip())
            )
        return listing
    isoinfo = shutil.which("isoinfo")
    if isoinfo:
        result = subprocess.run(
            [isoinfo, "-R", "-l", "-i", str(iso_path)],
            capture_output=True, text=True, encoding="utf-8",
        )
        if result.returncode != 0:
            raise RuntimeError(
                "isoinfo failed: %s" % (result.stderr.strip() or result.stdout)
            )
        paths = []
        directory = ""
        for line in result.stdout.splitlines():
            if line.startswith("Directory listing of "):
                directory = line.split("Directory listing of ", 1)[1].strip()
            elif line.startswith("-") and directory:
                name = line.split()[-1]
                paths.append(directory.rstrip("/") + "/" + name)
        return paths
    raise RuntimeError(
        "neither xorriso nor isoinfo is available to list the ISO; "
        "install one or pass --manifest-only explicitly"
    )


def main(argv: list) -> int:
    args = [arg for arg in argv[1:] if arg != "--manifest-only"]
    manifest_only = "--manifest-only" in argv[1:]
    if len(args) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    iso_path = Path(args[0])
    manifest_path = Path(str(iso_path) + ".manifest.json")
    sidecar_path = Path(str(iso_path) + ".sha256")
    problems = []
    if not iso_path.is_file():
        print("error: ISO not found: %s" % iso_path, file=sys.stderr)
        return 1
    if not manifest_path.is_file():
        print("error: manifest sidecar missing: %s" % manifest_path,
              file=sys.stderr)
        return 1
    if not sidecar_path.is_file():
        problems.append("sha256 sidecar missing: %s" % sidecar_path)
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        print("error: cannot read manifest: %s" % error, file=sys.stderr)
        return 1
    problems.extend(validate_manifest(manifest, iso_path))
    if sidecar_path.is_file():
        expected_line = "%s  %s" % (sha256_of(iso_path), iso_path.name)
        actual = sidecar_path.read_text(encoding="utf-8").strip()
        if actual != expected_line:
            problems.append(
                "sha256 sidecar %r does not match %r"
                % (actual, expected_line)
            )
    if not manifest_only:
        expected = (
            (manifest.get("content") or {}).get("boot_entries") or {}
        ).get("iso_uefi") or []
        try:
            listing = iso_listing(iso_path)
        except RuntimeError as error:
            problems.append(str(error))
        else:
            missing = missing_boot_entries(listing, expected)
            for entry in missing:
                problems.append("ISO boot entry missing: %s" % entry)
            if missing:
                print(
                    "ISO listing (%d files):" % len(listing),
                    file=sys.stderr,
                )
                for path in sorted(listing)[:200]:
                    print(path, file=sys.stderr)
    if problems:
        for problem in problems:
            print("error: %s" % problem, file=sys.stderr)
        return 1
    print(
        "ISO verified: %s (%d bytes, sha256 %s, unsigned alpha)"
        % (iso_path, iso_path.stat().st_size, sha256_of(iso_path))
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
