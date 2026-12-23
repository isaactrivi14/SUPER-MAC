#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Installs the look of LUCIUS (docs/diseno/TEMA.md): fonts, KDE theme, window decoration,
# icons and sky. The defaults of a new account are in image/system_files/.
#
# Everything comes ready from theme/ and design/, except the icons, which are put together
# here: they are thousands of small files that would only be a burden in the repository.
#
# LUCIUS_ROOT and LUCIUS_CTX are only set by the tests (tests/image/).
set -euo pipefail
umask 022

root="${LUCIUS_ROOT:-}"
ctx="${LUCIUS_CTX:-/ctx}"

# Copies what a folder of the repository holds to a folder of the image.
copy() {
    install -d -m 0755 "$root$2"
    cp -R --no-preserve=mode,ownership "$ctx/$1/." "$root$2/"
}

# Inter and JetBrains Mono are the fonts of Áurea; everything else comes with Kinoite and is
# only checked. With their architecture, dnf takes the names for packages and nothing else: a
# plain "union" is also a program, and it brings EMBOSS, half a gigabyte of biology.
dnf5 -y install --setopt=install_weak_deps=False --skip-unavailable \
    rsms-inter-fonts.noarch jetbrains-mono-fonts.noarch

missing=()
families="$(fc-list : family)"
for family in "Inter" "JetBrains Mono"; do
    grep -qE "(^|,)$family(,|\$)" <<< "$families" || missing+=("the font $family")
done
plugins="$root/usr/lib64/qt6/plugins"
[[ -e "$plugins/org.kde.kdecoration3/org.kde.kwin.aurorae.v2.so" ]] || missing+=("Aurorae, which draws the windows")
[[ -e "$plugins/styles/UnionWidgetsStyle.so" ]] || missing+=("Union, which draws the controls")
[[ -e "$plugins/imageformats/libqwebp.so" ]] || missing+=("the WebP plugin of Qt, which reads the sky")
if (( ${#missing[@]} > 0 )); then
    printf 'ERROR: the theme needs %s\n' "${missing[@]}" >&2
    exit 1
fi

copy theme/plasma/color-schemes /usr/share/color-schemes
copy theme/plasma/desktoptheme /usr/share/plasma/desktoptheme
copy theme/plasma/look-and-feel /usr/share/plasma/look-and-feel
copy theme/previews /usr/share/plasma/look-and-feel
copy theme/plasmoids /usr/share/plasma/plasmoids
copy theme/plasma/union /usr/share/union/styles
copy theme/plasma/konsole /usr/share/konsole
copy theme/plasma/syntax-highlighting /usr/share/org.kde.syntax-highlighting/themes
for decoration in "$ctx"/theme/aurorae/lucius-*; do
    copy "theme/aurorae/${decoration##*/}" "/usr/share/aurorae/themes/${decoration##*/}"
done
copy theme/apps/kxmlgui5 /usr/share/kxmlgui5
python3 -B "$ctx/tools/aurea_icons.py" --out "$root/usr/share/icons/aurea"

# The logo, which os-release names, is also where every other icon theme looks. The files of
# an installed system all have the same date, so an old cache would never look out of date.
hicolor="$root/usr/share/icons/hicolor"
install -D -m 0644 "$ctx/design/marca/icono.svg" "$hicolor/scalable/apps/lucius-logo.svg"
if [[ -e "$hicolor/icon-theme.cache" ]]; then
    gtk-update-icon-cache --quiet --force "$hicolor" || rm "$hicolor/icon-theme.cache"
fi

# Each sky has two pictures, and Plasma shows the one of the theme. A new account has dawn and night;
# noon and sunset are in the list of wallpapers.
copy theme/plasma/wallpapers /usr/share/wallpapers
sky() {
    install -D -m 0644 "$ctx/design/aurea/v1/cielos/cielo-$2.webp" "$root/usr/share/wallpapers/$1/contents/images/3840x2160.webp"
    install -D -m 0644 "$ctx/design/aurea/v1/cielos/cielo-$3.webp" "$root/usr/share/wallpapers/$1/contents/images_dark/3840x2160.webp"
}
sky Lucius alba noche
sky LuciusTarde dia ocaso
# The night of the login and lock screens, with a veil behind the hour.
install -D -m 0644 "$ctx/theme/login/noche.webp" "$root/usr/share/lucius/noche/cielo.webp"

install -D -m 0644 -t "$root/usr/share/licenses/lucius" "$ctx"/LICENSES/*.txt
echo "Look installed: $(find "$root/usr/share/icons/aurea" -type f | wc -l) icon files, theme org.lucius.aurea"
