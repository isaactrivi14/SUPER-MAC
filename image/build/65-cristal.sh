#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Installs the glass of the applications (shell/cristal/README.md): a style that takes the place
# and the name of Union, KDE's one, and draws with it everything but the glass. So the real one
# goes aside: in the folder of the styles, Qt would take any of the two.
#
# It comes from the shell-build stage of image/Containerfile, mounted at CRISTAL.
# LUCIUS_ROOT and CRISTAL are set by the tests (tests/image/).
set -euo pipefail

root="${LUCIUS_ROOT:-}"
cristal="${CRISTAL:-/shell/cristal}"
styles=usr/lib64/qt6/plugins/styles
expected="CristalStyle over UnionStyle"

for file in "$cristal/$styles/LuciusCristalStyle.so" "$root/$styles/UnionWidgetsStyle.so"; do
    if [[ ! -e "$file" ]]; then
        echo "ERROR: $file is missing" >&2
        exit 1
    fi
done
install -d -m 0755 "$root/usr/lib64/lucius"
mv "$root/$styles/UnionWidgetsStyle.so" "$root/usr/lib64/lucius/"
install -m 0755 -t "$root/$styles" "$cristal/$styles/LuciusCristalStyle.so"

# What a program of the image gets when it asks for the style of the theme. It gets a home of its
# own: Union keeps a cache there and stops without one, and root has none until the system starts.
home="$(mktemp -d)"
found="$(HOME="$home" QT_QPA_PLATFORM=offscreen QT_STYLE_OVERRIDE=Union "$cristal/usr/libexec/cristal-check")"
rm -rf "$home"
if [[ "$found" != "$expected" ]]; then
    echo "ERROR: the applications get the style '$found', not '$expected'" >&2
    exit 1
fi
echo "Style of the applications: $found"
