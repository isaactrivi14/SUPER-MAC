#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Entry point of the image build. Runs every numbered script in this directory,
# in order. It runs inside the Containerfile build, with the repository mounted
# at /ctx and the build arguments (IMAGE_NAME, IMAGE_REGISTRY, IMAGE_VERSION,
# IMAGE_REVISION) in the environment.
set -euo pipefail

here="$(dirname "$(readlink -f "$0")")"
for script in "$here"/[0-9][0-9]-*.sh; do
    echo "==> ${script##*/}"
    bash "$script"
done
