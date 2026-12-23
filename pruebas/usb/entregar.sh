#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Leaves the parts of the USB in a draft release of this repository: only who can write in it sees it,
# and what is there does not count for the space of Actions. PREPARACION.md goes as its text.
# Usage: entregar.sh PARTS   with GH_TOKEN and GITHUB_REPOSITORY, as GitHub Actions gives them
#   PARTS  the folder that partir.py leaves
set -euo pipefail

parts="$(realpath "${1:?usage: entregar.sh PARTS}")"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

cd "$parts"
python3 -m zipfile --create LUCIUS-USB.zip PREPARAR-USB.cmd preparar-usb.ps1 lucius-usb.json
gh release create "pruebas-$(date -u +%Y%m%d-%H%M)" --repo "$GITHUB_REPOSITORY" --draft \
    --title "LUCIUS para el USB de las pruebas ($(date -u +%d-%m-%Y))" --notes-file "$here/../PREPARACION.md" \
    LUCIUS-USB.zip lucius-usb.[0-9]*
