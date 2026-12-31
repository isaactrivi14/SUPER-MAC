#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Build the LUCIUS alpha installer ISO from a bootc image with
# bootc-image-builder (anaconda-iso). The kickstart in config.toml is
# interactive: booting the ISO never wipes a disk on its own.
#
# Usage:
#   sudo image/iso/build-iso.sh [IMAGE] [OUTPUT_DIR]
#
# IMAGE defaults to the last image published from main. It is unsigned
# (signing is parked, issue #17), so the ISO is a test installer and
# must be labelled as such wherever it is handed out.
# OUTPUT_DIR defaults to ./output; the ISO lands in OUTPUT_DIR/bootiso/.
#
# Needs root, podman and roughly 30 GB of free disk. Prints the ISO
# path, size and SHA-256 when done; verify that hash after copying the
# ISO to USB.

set -euo pipefail

image="${1:-ghcr.io/isaactrivi14/lucius:45-20261230-df382a6}"
output_dir="${2:-output}"
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
builder_image="${BOOTC_IMAGE_BUILDER:-quay.io/centos-bootc/bootc-image-builder@sha256:705513cdf429c3c02828b213a40ae37990499dcd95870ba70a64c505b2a43e5d}"

if [[ "$(id -u)" -ne 0 ]]; then
  echo "error: bootc-image-builder needs root; run with sudo" >&2
  exit 1
fi
command -v podman >/dev/null || { echo "error: podman not found" >&2; exit 1; }

mkdir -p "$output_dir"
output_dir="$(cd "$output_dir" && pwd)"

echo "Image:   $image"
echo "Builder: $builder_image"
echo "Output:  $output_dir"

# The source image must be in root's container storage for the builder.
podman pull "$image"

podman run \
  --rm \
  --privileged \
  --pull=newer \
  --security-opt label=type:unconfined_t \
  --volume /var/lib/containers/storage:/var/lib/containers/storage \
  --volume "$script_dir/config.toml:/config.toml:ro" \
  --volume "$output_dir:/output" \
  "$builder_image" \
  --type anaconda-iso \
  --config /config.toml \
  --rootfs btrfs \
  "$image"

iso="$(find "$output_dir" -name '*.iso' -print -quit)"
if [[ -z "$iso" ]]; then
  echo "error: builder finished but no ISO found under $output_dir" >&2
  exit 1
fi

echo
echo "ISO:    $iso"
echo "Size:   $(du -h "$iso" | cut -f1)"
echo "SHA256: $(sha256sum "$iso" | cut -d' ' -f1)"
echo "Unsigned alpha test installer: label it as such (issue #17)."
