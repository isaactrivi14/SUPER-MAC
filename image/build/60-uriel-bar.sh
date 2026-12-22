#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Installs Uriel's bar (shell/uriel/README.md): the program, its shortcut (Super + U, which
# KDE reads from kglobalaccel/) and the file with which D-Bus starts it the first time.
#
# It comes from the uriel-bar-build stage of image/Containerfile, mounted at URIEL_BAR.
# LUCIUS_ROOT and URIEL_BAR are set by the tests (tests/image/).
set -euo pipefail

root="${LUCIUS_ROOT:-}"
bar="${URIEL_BAR:-/uriel-bar}"
name=io.github.isaactrivi14.UrielBar1

for file in usr/bin/uriel-bar "usr/share/kglobalaccel/$name.desktop" "usr/share/dbus-1/services/$name.service"; do
    if [[ ! -s "$bar/$file" ]]; then
        echo "ERROR: $bar/$file is missing (built by the uriel-bar-build stage of image/Containerfile)" >&2
        exit 1
    fi
done
install -D -m 0755 "$bar/usr/bin/uriel-bar" "$root/usr/bin/uriel-bar"
install -D -m 0644 -t "$root/usr/share/kglobalaccel" "$bar/usr/share/kglobalaccel/$name.desktop"
install -D -m 0644 -t "$root/usr/share/dbus-1/services" "$bar/usr/share/dbus-1/services/$name.service"

# The build stage may have a newer Qt than the image: running it here finds out.
echo "Uriel's bar installed: $(QT_QPA_PLATFORM=offscreen "$root/usr/bin/uriel-bar" --version)"
