#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# First rehearsal of the game: what its makers publish, the mod, the world and one measure, all drawn by the processor.
# Usage: ensayo.sh WORK_DIR
set -uo pipefail
work="${1:?usage: ensayo.sh WORK_DIR}"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$work"
nproc; free -m | head -2
sudo apt-get update -qq
sudo apt-get install -qq --no-install-recommends xvfb mesa-vulkan-drivers libgl1-mesa-dri libglx-mesa0 vulkan-tools imagemagick x11-utils > /dev/null 2>&1
python3 "$here/mirar-fuentes.py" "$here/fuentes.json" || exit 1

show() {
    jar="$(find ~/.gradle/caches -name 'minecraft-merged-deobf*.jar' 2> /dev/null | grep -v sources | head -1)"
    for name in "$@"; do echo "-- $name"; javap -cp "$jar" -public "$name" 2>&1 | cut -c1-420; done
}
export DISPLAY=:77 VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json LIBGL_ALWAYS_SOFTWARE=1
ls /usr/share/vulkan/icd.d
Xvfb :77 -screen 0 854x480x24 > /dev/null 2>&1 &
vulkaninfo --summary 2> /dev/null | grep -E "deviceName|apiVersion|driverInfo" | head -4
( for turn in $(seq 1 40); do sleep 45; import -window root "$work/foto-$turn.png" 2> /dev/null; done ) &
photos=$!
WORK_DIR="$work/obra" timeout 1500 "$here/construir.sh" "$work/juego" 2>&1 | cut -c1-600
status="${PIPESTATUS[0]}"
kill "$photos" 2> /dev/null
echo "== construir: $status"
show net.minecraft.client.Minecraft 'net.minecraft.world.level.LevelSettings$DifficultySettings' net.minecraft.client.gui.Gui com.mojang.renderpearl.api.device.GpuDevice
jar="$(find ~/.gradle/caches -name 'minecraft-merged-deobf*.jar' 2> /dev/null | grep -v sources | head -1)"
unzip -Z1 "$jar" | grep -E 'renderpearl/api/device/' | head -40
for name in $(unzip -Z1 "$jar" | grep -E 'renderpearl/api/device/[A-Za-z]*Info[A-Za-z$]*\.class' | sed 's/\.class$//; s|/|.|g'); do show "$name"; done
echo "== fotos"
photo() { convert "$1" -resize 640x -quality 60 "$work/f.jpg"; echo "-----BEGIN $(basename "$1" .png).jpg-----"; base64 -w 200 "$work/f.jpg"; echo "-----END $(basename "$1" .png).jpg-----"; }
for file in $(ls -t "$work"/foto-*.png 2> /dev/null | head -3); do photo "$file"; done
[[ "$status" == 0 ]] || { find "$work/obra/partida" -name '*.log' -size +0 | head -1 | xargs -r tail -120; exit 1; }

echo "== La medida"
usb="$work/usb"
mkdir -p "$usb"
cp -r "$here/../comun" "$here/../correr.py" "$here/../config.json" "$usb/"
mkdir -p "$usb/minecraft" && cp -r "$work/juego/." "$usb/minecraft/"
cp "$here/preparar.py" "$usb/minecraft/"
time python3 "$usb/minecraft/preparar.py"
( for turn in $(seq 1 20); do sleep 30; import -window root "$work/medida-$turn.png" 2> /dev/null; done ) &
photos=$!
python3 "$usb/correr.py" --carpeta "$work/resultados" --propio "$work/propio" --perfil ensayo --pruebas 1 2>&1 | cut -c1-600
kill "$photos" 2> /dev/null
cat "$work/resultados/so.jsonl" "$work"/resultados/minecraft/*.txt; ls -la "$work/resultados/minecraft"
cat "$work"/resultados/condiciones-so.json | head -60
for file in "$work"/medida-*.png; do photo "$file"; done
grep -vE 'Downloading|sound' "$work"/resultados/minecraft/*.log | tail -60
python3 - "$usb/minecraft/listo.json" <<'PY'
import json, sys
for system, words in json.load(open(sys.argv[1]))["ordenes"].items():
    print(system, [w if len(w) < 300 else w[:300] + "…" for w in words])
PY
