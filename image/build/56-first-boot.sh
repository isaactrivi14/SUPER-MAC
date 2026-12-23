#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# KDE's first-boot wizard (plasma-setup) as the start of LUCIUS: our night behind it, our name
# in the greeting, a page to choose between the day and the night, and our logo at the end.
#
# The wizard is a program, but it reads from the disk the picture behind it, always with the
# same name, its translations, its pages and the picture of the last one.
#
# LUCIUS_ROOT and LUCIUS_CTX are only set by the tests (tests/image/).
set -euo pipefail
umask 022

root="${LUCIUS_ROOT:-}"
ctx="${LUCIUS_CTX:-/ctx}"
wallpapers="$root/usr/share/wallpapers"
page=plasma/packages/org.kde.plasmasetup.prepare/contents/ui/main.qml
farewell=plasma/packages/org.kde.plasmasetup.finished/contents/ui/konqi-calling

for part in "$page" "$farewell.png"; do
    [[ -e "$root/usr/share/$part" ]] || { echo "ERROR: the wizard has no $part" >&2; exit 1; }
done
[[ -d "$wallpapers/Lucius" ]] || { echo "ERROR: 50-aurea.sh has to install the sky first" >&2; exit 1; }

# "Default" and "Fedora" are links to the picture of this Fedora. The first one is for the
# wizard, and without metadata nobody has it twice in the list of wallpapers. The second one
# is what the settings of Fedora name.
rm -rf "$wallpapers/Default" "$wallpapers/Fedora"
install -D -m 0644 "$ctx/theme/setup/sky/5120x2880.jxl" "$wallpapers/Default/contents/images/5120x2880.jxl"
ln -s Lucius "$wallpapers/Fedora"

install -m 0644 "$ctx/theme/setup/org.kde.plasmasetup.prepare/contents/ui/main.qml" "$root/usr/share/$page"
python3 -B "$ctx/tools/setup_texts.py" "$root/usr/share/locale"

# The dragons of KDE say goodbye in the last page. Qt takes the second picture where a point has
# more than one pixel.
install -m 0644 "$ctx/theme/icons/256/lucius.png" "$root/usr/share/$farewell.png"
install -m 0644 "$ctx/theme/icons/512/lucius.png" "$root/usr/share/$farewell@2x.png"
printf 'SPDX-%s\n' "FileCopyrightText: 2026 Los autores de LUCIUS" "License-Identifier: CC-BY-SA-4.0" \
    > "$root/usr/share/$farewell.png.license"
