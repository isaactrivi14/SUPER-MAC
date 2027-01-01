#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Build the LUCIUS alpha installer ISO from a bootc image with
# bootc-image-builder (anaconda-iso). The kickstart in config.toml is
# interactive: booting the ISO never wipes a disk on its own. The
# kickstart allowlist gate (check-kickstart.py) runs before anything is
# pulled, so a %pre/%post script section or a destructive command fails
# the build instead of reaching an installer.
#
# Usage:
#   sudo image/iso/build-iso.sh [IMAGE] [OUTPUT_DIR]
#
# IMAGE defaults to the last image published from main. It is unsigned
# (signing is parked, issue #17), so the ISO is a test installer and
# must be labelled as such wherever it is handed out. The reference
# stays a tag on purpose: the installed system records it as its update
# source. The digest it resolved to is recorded in the manifest.
# OUTPUT_DIR defaults to ./output; the ISO lands in OUTPUT_DIR/bootiso/.
#
# The builder is pinned by digest, never by tag. To bump it, resolve the
# new digest, update the default below and say in the commit why; an
# override through BOOTC_IMAGE_BUILDER is accepted only in digest form.
#
# Needs root, podman, python3 and roughly 30 GB of free disk. On success
# it prints the ISO path, size and SHA-256 and writes two sidecars next
# to the ISO: <iso>.manifest.json (source and builder digests, config
# hash, declared content, budgets, boot entries, ISO size and hash,
# unsigned label) and <iso>.sha256. Verify with verify-iso.py. If the
# ISO exceeds the size budget in budgets.json the sidecars are still
# written as evidence and the script exits non-zero: an over-budget ISO
# is not handed out.

set -euo pipefail

image="${1:-ghcr.io/isaactrivi14/lucius:45-20261230-df382a6}"
output_dir="${2:-output}"
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# quay.io/centos-bootc/bootc-image-builder, pinned by digest: a floating
# tag would make the alpha ISO unreproducible and silently change the
# installer. Bump deliberately, never to a bare tag.
builder_image="${BOOTC_IMAGE_BUILDER:-quay.io/centos-bootc/bootc-image-builder@sha256:705513cdf429c3c02828b213a40ae37990499dcd95870ba70a64c505b2a43e5d}"
if [[ ! "$builder_image" =~ @sha256:[0-9a-f]{64}$ ]]; then
  echo "error: builder image must be pinned by digest (@sha256:...), got: $builder_image" >&2
  exit 1
fi

if [[ "$(id -u)" -ne 0 ]]; then
  echo "error: bootc-image-builder needs root; run with sudo" >&2
  exit 1
fi
command -v podman >/dev/null || { echo "error: podman not found" >&2; exit 1; }
command -v python3 >/dev/null || { echo "error: python3 not found" >&2; exit 1; }

# Fail closed before pulling anything: interactive kickstart or no ISO.
python3 "$script_dir/check-kickstart.py" "$script_dir/config.toml"

mkdir -p "$output_dir"
output_dir="$(cd "$output_dir" && pwd)"

echo "Image:   $image"
echo "Builder: $builder_image"
echo "Output:  $output_dir"

# The source image must be in root's container storage for the builder.
# A localhost/ image is already local (CI build): pulling it would try a
# registry at localhost and fail. Require it to exist instead.
if [[ "$image" == localhost/* ]]; then
  podman image exists "$image" || { echo "error: local image $image not found in root storage" >&2; exit 1; }
else
  podman pull "$image"
fi
podman pull "$builder_image"

# Record exactly what will be built from, by digest: the registry digest
# for a published image, or the local image ID for a localhost/ CI build
# (recorded as such in the manifest, never dressed up as a registry
# digest). Anything else is refused instead of building an ISO whose
# origin cannot be recorded.
source_digest="$(podman image inspect --format '{{index .RepoDigests 0}}' "$image" 2>/dev/null || true)"
source_digest="${source_digest##*@}"
source_digest_kind="registry"
if [[ ! "$source_digest" =~ ^sha256:[0-9a-f]{64}$ && "$image" == localhost/* ]]; then
  source_digest="$(podman image inspect --format '{{.Id}}' "$image" 2>/dev/null || true)"
  source_digest_kind="local-image-id"
fi
if [[ ! "$source_digest" =~ ^sha256:[0-9a-f]{64}$ ]]; then
  echo "error: cannot resolve a digest for $image; refusing to build an unrecorded ISO" >&2
  exit 1
fi
echo "Source digest: $source_digest ($source_digest_kind)"

# The image is ID=fedora-remix, so the builder looks up a
# "fedora-remix-45" distribution it does not package. Force the
# Fedora 45 repos instead; --force-repo disables GPG checking for
# these build-time HTTPS repos only.
podman run \
  --rm \
  --privileged \
  --pull=never \
  --security-opt label=type:unconfined_t \
  --volume /var/lib/containers/storage:/var/lib/containers/storage \
  --volume "$script_dir/config.toml:/config.toml:ro" \
  --volume "$output_dir:/output" \
  "$builder_image" \
  --type anaconda-iso \
  --config /config.toml \
  --rootfs btrfs \
  --force-repo https://dl.fedoraproject.org/pub/fedora/linux/releases/45/Everything/x86_64/os/ \
  --force-repo https://dl.fedoraproject.org/pub/fedora/linux/updates/45/Everything/x86_64/ \
  "$image"

iso="$(find "$output_dir" -name '*.iso' -print | sort | head -n 1)"
if [[ -z "$iso" ]]; then
  echo "error: builder finished but no ISO found under $output_dir" >&2
  exit 1
fi

# Manifest and sha256 sidecars, plus the size budget gate. Budgets and
# declared content are embedded verbatim from budgets.json/content.json
# so the manifest, the guide and the tests cannot drift apart.
ISO_PATH="$iso" \
SOURCE_IMAGE="$image" \
SOURCE_DIGEST="$source_digest" \
SOURCE_DIGEST_KIND="$source_digest_kind" \
BUILDER_IMAGE="$builder_image" \
SCRIPT_DIR="$script_dir" \
python3 - <<'EOF'
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

iso = Path(os.environ["ISO_PATH"])
script_dir = Path(os.environ["SCRIPT_DIR"])
budgets = json.loads((script_dir / "budgets.json").read_text(encoding="utf-8"))
content = json.loads((script_dir / "content.json").read_text(encoding="utf-8"))
config_bytes = (script_dir / "config.toml").read_bytes()

digest = hashlib.sha256()
with iso.open("rb") as handle:
    for chunk in iter(lambda: handle.read(1024 * 1024), b""):
        digest.update(chunk)
iso_sha256 = digest.hexdigest()
size = iso.stat().st_size
size_max = budgets["iso_size_max_bytes"]
within_budget = size <= size_max

try:
    revision = subprocess.run(
        ["git", "-C", str(script_dir), "rev-parse", "HEAD"],
        capture_output=True, text=True, timeout=10,
    ).stdout.strip() or "unknown"
except Exception:
    revision = "unknown"

manifest = {
    "schema": 1,
    "kind": "lucius-alpha-iso",
    "unsigned": True,
    "signing_issue": 17,
    "label": "Unsigned alpha test installer (issue #17)",
    "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "git_revision": revision,
    "source_image": os.environ["SOURCE_IMAGE"],
    "source_image_digest": os.environ["SOURCE_DIGEST"],
    "source_image_digest_kind": os.environ["SOURCE_DIGEST_KIND"],
    "builder_image": os.environ["BUILDER_IMAGE"],
    "config_sha256": hashlib.sha256(config_bytes).hexdigest(),
    "iso": {"file": iso.name, "size_bytes": size, "sha256": iso_sha256},
    "size_budget_bytes": size_max,
    "size_within_budget": within_budget,
    "budgets": budgets,
    "content": content,
}
manifest_path = Path(str(iso) + ".manifest.json")
manifest_path.write_text(
    json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
    encoding="utf-8",
)
Path(str(iso) + ".sha256").write_text(
    "%s  %s\n" % (iso_sha256, iso.name), encoding="utf-8"
)
print("ISO:      %s" % iso)
print("Size:     %d bytes (%.2f GiB, budget %.1f GiB)"
      % (size, size / 1024 ** 3, size_max / 1024 ** 3))
print("SHA256:   %s" % iso_sha256)
print("Manifest: %s" % manifest_path)
if not within_budget:
    print(
        "error: ISO exceeds the %.1f GiB size budget; not handed out"
        % (size_max / 1024 ** 3),
        file=sys.stderr,
    )
    sys.exit(1)
EOF

echo "Unsigned alpha test installer: label it as such (issue #17)."
echo "Verify it with: python3 image/iso/verify-iso.py $iso"
