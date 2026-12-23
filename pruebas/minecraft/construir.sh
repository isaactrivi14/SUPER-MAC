#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Makes what the tests carry for the game: the mod, Fabric, Java for both systems, and the world with
# its options, that the mod makes by itself in a game that is not kept.
# Usage: construir.sh DESTINO   with Java 25. WORK_DIR is where it works.
set -euo pipefail

target="${1:?usage: construir.sh DESTINO}"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
work="${WORK_DIR:-$PWD/obra}"
mkdir -p "$work" "$target"
target="$(cd "$target" && pwd)"
work="$(cd "$work" && pwd)"

gradle_version=9.9.4
gradle_sha256=b2e9488498a2495d12f499d55c9a16fc48b1961ef051d384e13276e333de9f9b
if [[ ! -d "$work/gradle-$gradle_version" ]]; then
    curl -fsSL -o "$work/gradle.zip" "https://services.gradle.org/distributions/gradle-$gradle_version-bin.zip"
    sha256sum --check --quiet <<< "$gradle_sha256  $work/gradle.zip"
    unzip -q "$work/gradle.zip" -d "$work"
fi

echo "== El mod"
rm -rf "$work/mod"
cp -r "$here/mod" "$work/mod"
(cd "$work/mod" && "$work/gradle-$gradle_version/bin/gradle" --no-daemon --console=plain --quiet build)

echo "== Fabric y Java"
python3 "$here/reunir.py" "$work/minecraft" --obra "$work/descargas"
cp "$work"/mod/build/libs/lucius-pruebas-*.jar "$work/minecraft/mods/lucius-pruebas.jar"

echo "== El juego, solo para hacer el mundo"
cp -r "$work/minecraft/." "$target/"
python3 "$here/preparar.py" --carpeta "$work/minecraft"

echo "== El mundo"
rm -rf "$work/partida"
"$here/../tests/con-pantalla.sh" python3 "$here/mundo.py" "$work/minecraft" "$work/partida"
mkdir -p "$target/mundo"
cp -r "$work/partida/saves/pruebas" "$target/mundo/"
rm -f "$target/mundo/pruebas/session.lock"
cp "$work/partida/options.txt" "$target/opciones.txt"
du -sh "$target"/*
