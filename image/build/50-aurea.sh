#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Installs the Áurea theme (KDE Plasma colour schemes, Plasma desktop theme,
# SDDM theme and /etc/skel defaults) generated from the v0 design tokens in
# design/aurea/tokens/. The tokens are the single source of truth; nothing is
# copied by hand and nothing is downloaded.
#
# The build stops before installing anything if the tokens are missing or if
# tools/check_contrast.py fails: an image whose text does not meet WCAG 2.2 AA
# (worst-case backdrop included) must not ship. LUCIUS_ROOT and LUCIUS_CTX are
# set by the tests (tests/image/).
set -euo pipefail

root="${LUCIUS_ROOT:-}"
ctx="${LUCIUS_CTX:-/ctx}"

for required in \
    "$ctx/tools/aurea_kde.py" \
    "$ctx/tools/check_contrast.py" \
    "$ctx/design/aurea/contrast.json" \
    "$ctx/design/aurea/tokens/core.tokens.json" \
    "$ctx/design/aurea/tokens/dia.tokens.json" \
    "$ctx/design/aurea/tokens/noche.tokens.json" \
    "$ctx/design/aurea/tokens/esencial.tokens.json"; do
    if [[ ! -f "$required" ]]; then
        echo "ERROR: $required is missing (Áurea tokens/tools are required)" >&2
        exit 1
    fi
done

if ! command -v python3 >/dev/null 2>&1; then
    echo "ERROR: python3 is required to generate the Áurea theme" >&2
    exit 1
fi

# Contrast gate first: no AA, no theme, no image.
python3 "$ctx/tools/check_contrast.py"

python3 "$ctx/tools/aurea_kde.py" --out "${root:-/}"

echo "Áurea theme installed (v0 tokens; SDDM theme present, not yet default)"
