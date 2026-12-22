#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Validate the Áurea tokens with Terrazzo, a DTCG parser independent of our own
# checker. It checks the six combinations the system uses: core + theme, alone, with
# the Esencial profile and with the theme's Luz pura (high-contrast) profile.
#
# Requires Node.js 20 or newer; npx downloads @terrazzo/cli the first time.
# Usage (from the repository root): tools/check_dtcg.sh
set -euo pipefail

TERRAZZO_VERSION="2.11.0"

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
tokens="$root/design/aurea/tokens"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

status=0
for combo in "dia" "noche" "dia esencial" "noche esencial" "dia luz-pura-dia" "noche luz-pura-noche"; do
  files="\"$tokens/core.tokens.json\""
  for name in $combo; do
    files+=", \"$tokens/$name.tokens.json\""
  done
  cat > "$work/terrazzo.config.mjs" <<EOF
export default { tokens: [$files], outDir: "./out/", plugins: [] };
EOF
  label="core + ${combo// / + }"
  if (cd "$work" && npx --yes --package="@terrazzo/cli@$TERRAZZO_VERSION" tz check); then
    echo "ok: $label"
  else
    echo "ERROR: Terrazzo rejected $label" >&2
    status=1
  fi
done
exit "$status"
