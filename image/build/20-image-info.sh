#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Records which LUCIUS image this is in /usr/share/lucius/image-info.json, for
# support, for the VM tests and, later, for the "About this system" panel.
#
# LUCIUS_ROOT and LUCIUS_CTX are only set by the tests (tests/image/).
set -euo pipefail

: "${IMAGE_NAME:?}" "${IMAGE_REGISTRY:?}"
export LUCIUS_ROOT="${LUCIUS_ROOT:-}" LUCIUS_CTX="${LUCIUS_CTX:-/ctx}"

python3 - <<'EOF'
import json
import os
import re
from pathlib import Path

root = os.environ["LUCIUS_ROOT"]
ctx = Path(os.environ["LUCIUS_CTX"])

os_release = {}
for line in Path(f"{root}/usr/lib/os-release").read_text(encoding="utf-8").splitlines():
    key, sep, value = line.partition("=")
    if sep:
        os_release[key] = value.strip().strip('"')

base = "unknown"
for line in (ctx / "image" / "Containerfile").read_text(encoding="utf-8").splitlines():
    match = re.match(r"FROM\s+(ghcr\.io/ublue-os/\S+)", line)
    if match:
        base = match.group(1)
        break

info = {
    "name": os.environ["IMAGE_NAME"],
    "image": f"{os.environ['IMAGE_REGISTRY']}/{os.environ['IMAGE_NAME']}",
    "version": os.environ.get("IMAGE_VERSION", "dev"),
    "revision": os.environ.get("IMAGE_REVISION", "unknown"),
    "fedora": os_release.get("VERSION_ID", "unknown"),
    "base": base,
}
target = Path(f"{root}/usr/share/lucius/image-info.json")
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
print(json.dumps(info))
EOF
