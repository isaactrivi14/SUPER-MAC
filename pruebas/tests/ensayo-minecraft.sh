#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Rehearses the test of the game in this Linux, drawn by the processor: the download, the four scenes
# and what is kept of them. What it measures says nothing about any computer.
#
# Usage: ensayo-minecraft.sh FOLDER    FOLDER: what goes on the USB (usb/carpeta.py)
set -euo pipefail

folder="$(realpath "${1:?usage: ensayo-minecraft.sh FOLDER}")"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
work="$(mktemp --directory)"
results="$folder/resultados/ensayo"

# What comes from another job has forgotten which files are programs. On the USB all of them are.
chmod -R u+x "$folder"
grep SOURCE "$folder/minecraft/java/linux/release" || true
for jar in $(find "$folder/minecraft/fabric" "$folder/minecraft/mods" -name '*.jar'); do
    printf '%s: %s\n' "$(basename "$jar")" "$(unzip -Z1 "$jar" | grep -i license | tr '\n' ' ')"
done

echo "== El juego"
python3 "$folder/minecraft/preparar.py"
du -sh "$folder"/minecraft/*
python3 -c 'import json, sys; print(*json.load(open(sys.argv[1]))["ordenes"]["windows"][1:14], sep="\n")' "$folder/minecraft/listo.json" | cut -c1-200

echo "== La prueba 1, en corto"
status=0
PHOTOS="$work/fotos" "$here/con-pantalla.sh" python3 "$folder/correr.py" --carpeta "$results" --propio "$work/propio" \
    --perfil ensayo --pruebas 1 2>&1 | grep -v 'Failed to synchronize SDL window' | cut -c1-400 || status=$?

echo "== Lo que queda"
cat "$results/so.jsonl"
for file in "$results"/minecraft/*.txt; do cat "$file"; done
ls -l "$results/minecraft"
grep -ohE 'PRUEBAS .*' "$results"/minecraft/*.log | tail -n 20 || true
grep -hE '"minecraft_|"sistema"|"gpu' "$results/condiciones-so.json"
grep -hE 'WARN|ERROR' "$results"/minecraft/*.log | cut -c1-200 | sort | uniq -c | sort -rn | head -20
python3 - "$results/so.jsonl" "$folder" <<'PY' || status=1
import json, sys
sys.path.insert(0, sys.argv[2])
from comun.catalogue import BY_NUMBER
found = {record["metrica"]: record["valor"] for record in map(json.loads, open(sys.argv[1], encoding="utf-8"))}
missing = [metric.name for metric in BY_NUMBER[1].metrics if not found.get(metric.name) and metric.name != "tirones"]
print("Faltan:", ", ".join(missing) or "nada")
sys.exit(bool(missing))
PY

echo "== Fotos"
command -v cwebp > /dev/null || sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends webp > /dev/null
mapfile -t photos < <(find "$work/fotos" -name '*.png' | sort)
for index in 1 "$(( ${#photos[@]} / 2 ))" "$(( ${#photos[@]} - 2 ))"; do
    [[ -n "${photos[$index]:-}" ]] || continue
    cwebp -quiet -q 70 "${photos[$index]}" -o "$work/foto-$index.webp"
    printf -- '-----BEGIN juego-%s.webp-----\n%s\n-----END juego-%s.webp-----\n' "$index" "$(base64 "$work/foto-$index.webp")" "$index"
done
exit "$status"
