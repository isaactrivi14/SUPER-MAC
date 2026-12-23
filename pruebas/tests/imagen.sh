#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Builds the LUCIUS image of this tree and keeps it in a folder, for the rehearsals of the tests.
# Usage: imagen.sh FOLDER   (on a runner prepared with .github/scripts/prepare-runner.sh)
set -euo pipefail

folder="${1:?usage: imagen.sh FOLDER}"
cd "$(dirname "${BASH_SOURCE[0]}")/../.."

version="$(sed -n 's/^FROM .*:\([0-9]*\)@sha256.*/\1/p' image/Containerfile | head -1)-$(date -u +%Y%m%d)-$(git rev-parse --short HEAD)"
sudo podman build --quiet --file image/Containerfile --tag localhost/lucius:ci \
    --build-arg IMAGE_NAME=lucius --build-arg IMAGE_REGISTRY=localhost \
    --build-arg IMAGE_VERSION="$version" --build-arg IMAGE_REVISION="$(git rev-parse HEAD)" .
mkdir -p "$folder"
sudo podman save --format oci-archive localhost/lucius:ci | zstd --quiet -T0 -3 --force -o "$folder/lucius.oci.zst"
echo "$version: $(du -h "$folder/lucius.oci.zst" | cut -f1)"
