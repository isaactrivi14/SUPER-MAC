#!/bin/sh
# Instala Áurea KDE. Semántica estándar, sin sorpresas:
#   ./install.sh --user            -> $HOME/.local/share (sin SDDM)
#   ./install.sh [--prefix /usr]   -> $PREFIX/share (con temas SDDM)
#   DESTDIR=/ruta/staging ./install.sh --prefix /usr
#                                  -> /ruta/staging/usr/share/... (imagen)
# DESTDIR es raíz de staging que se antepone a PREFIX; nunca sustituye
# a PREFIX (ese era el fallo de la revisión 1: DESTDIR/share).
set -eu
SRC=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PREFIX=/usr
USER_INSTALL=0
while [ $# -gt 0 ]; do
  case "$1" in
    --user) USER_INSTALL=1; PREFIX="$HOME/.local"; shift ;;
    --prefix) [ $# -ge 2 ] || { echo "--prefix necesita un valor" >&2; exit 2; }
              PREFIX=$2; shift 2 ;;
    --prefix=*) PREFIX=${1#--prefix=}; shift ;;
    -h|--help) echo "uso: $0 [--user | --prefix /usr]  (DESTDIR=staging opcional)"; exit 0 ;;
    *) echo "opción desconocida: $1" >&2; exit 2 ;;
  esac
done
case "$PREFIX" in
  /*) ;;
  *) echo "PREFIX debe ser absoluto: $PREFIX" >&2; exit 2 ;;
esac
DESTDIR=${DESTDIR:-}
case "$DESTDIR" in
  ""|/*) ;;
  *) echo "DESTDIR debe ser absoluto: $DESTDIR" >&2; exit 2 ;;
esac
# Con --user, DESTDIR no aplica: sería mezclar staging con el home real.
if [ "$USER_INSTALL" = 1 ] && [ -n "$DESTDIR" ]; then
  echo "--user y DESTDIR son incompatibles" >&2; exit 2
fi
SHARE="$DESTDIR$PREFIX/share"
mkdir -p "$SHARE/color-schemes" "$SHARE/plasma/desktoptheme" \
         "$SHARE/plasma/look-and-feel" "$SHARE/wallpapers"
cp -R "$SRC/color-schemes/." "$SHARE/color-schemes/"
cp -R "$SRC/plasma/desktoptheme/." "$SHARE/plasma/desktoptheme/"
cp -R "$SRC/plasma/look-and-feel/." "$SHARE/plasma/look-and-feel/"
cp -R "$SRC/wallpapers/." "$SHARE/wallpapers/"
if [ "$USER_INSTALL" = 1 ]; then
  echo "Áurea instalada en $SHARE (SDDM no: el login es del sistema, usa --prefix)"
else
  mkdir -p "$SHARE/sddm/themes"
  cp -R "$SRC/sddm/themes/." "$SHARE/sddm/themes/"
  echo "Áurea instalada en $SHARE (incluye sddm/themes/aurea-{dia,noche,esencial})"
fi
