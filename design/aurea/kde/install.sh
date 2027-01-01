#!/bin/sh
set -eu
# Instala en el prefijo del usuario (o DESTDIR para imagen). No toca main ni red.
SRC=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PREFIX=${DESTDIR:-$HOME/.local}/share
mkdir -p "$PREFIX/color-schemes" "$PREFIX/plasma/desktoptheme" "$PREFIX/plasma/look-and-feel" "$PREFIX/wallpapers"
cp -R "$SRC/color-schemes/." "$PREFIX/color-schemes/"
cp -R "$SRC/plasma/desktoptheme/." "$PREFIX/plasma/desktoptheme/"
cp -R "$SRC/plasma/look-and-feel/." "$PREFIX/plasma/look-and-feel/"
cp -R "$SRC/wallpapers/." "$PREFIX/wallpapers/"
echo "Áurea instalada en $PREFIX (SDDM: copiar sddm/themes/aurea a /usr/share/sddm/themes/ en la imagen)"
