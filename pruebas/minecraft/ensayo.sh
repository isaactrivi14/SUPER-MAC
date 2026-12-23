#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Rehearsal of the game while it is being written: which virtual screen lets it draw, the world and one measure.
# Usage: ensayo.sh WORK_DIR
set -uo pipefail
work="${1:?usage: ensayo.sh WORK_DIR}"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$work"
nproc; free -m | head -2
sudo apt-get update -qq
sudo apt-get install -y -qq --no-install-recommends xvfb weston mesa-vulkan-drivers libgl1-mesa-dri libglx-mesa0 libegl-mesa0 libegl1 libgl1 libgles2 mesa-utils imagemagick x11-utils grim > "$work/apt.log" 2>&1 || tail -5 "$work/apt.log"
weston --version
export LIBGL_ALWAYS_SOFTWARE=1 XDG_RUNTIME_DIR="$work/run"
mkdir -p "$XDG_RUNTIME_DIR" && chmod 700 "$XDG_RUNTIME_DIR"
photo() { convert "$1" -resize 640x -quality 60 "$work/f.jpg"; echo "-----BEGIN $(basename "$1" .png).jpg-----"; base64 -w 200 "$work/f.jpg"; echo "-----END $(basename "$1" .png).jpg-----"; }

screen() {  # which virtual screen
    unset DISPLAY WAYLAND_DISPLAY SDL_VIDEO_FORCE_EGL SDL_VIDEO_DRIVER
    case "$1" in
    egl)
        Xvfb :77 -screen 0 854x480x24 > "$work/xvfb.log" 2>&1 &
        export DISPLAY=:77 SDL_VIDEO_FORCE_EGL=1 ;;
    glx-srgb)
        Xvfb :78 -screen 0 854x480x24 +extension GLX +iglx > "$work/xvfb.log" 2>&1 &
        export DISPLAY=:78
        sleep 1; glxinfo 2> /dev/null | grep -E "OpenGL (core profile )?(version|renderer)|srgb" | head -5 ;;
    weston)
        weston --backend=headless --renderer=gl --width=854 --height=480 --socket=pruebas --no-config --idle-time=0 > "$work/weston.log" 2>&1 &
        export WAYLAND_DISPLAY=pruebas SDL_VIDEO_DRIVER=wayland ;;
    esac
    keeper=$!
    sleep 2
}

status=1
for way in egl weston glx-srgb; do
    echo "== Con $way"
    screen "$way"
    WORK_DIR="$work/obra" timeout 1200 "$here/construir.sh" "$work/juego" 2>&1 | cut -c1-500 | grep -vE '^\s+(\|--|\\--)'
    status="${PIPESTATUS[0]}"
    [[ -n "${DISPLAY:-}" ]] && import -window root "$work/foto-$way.png" 2> /dev/null && photo "$work/foto-$way.png"
    [[ "$way" != weston ]] || tail -20 "$work/weston.log"
    [[ "$status" != 0 ]] || break
    kill "$keeper"
done
echo "== construir: $status con $way"
jar="$(find ~/.gradle/caches -name 'minecraft-merged-deobf*.jar' 2> /dev/null | grep -v sources | head -1)"
for name in $(unzip -Z1 "$jar" | grep -E 'renderpearl/backend/opengl/Gl(Backend|Device)[A-Za-z$0-9]*\.class' | sed 's/\.class$//; s|/|.|g'); do
    javap -c -p -constants -cp "$jar" "$name" 2> /dev/null | grep -B2 'SDL_GL_SetAttribute' | grep -vE '^--' | cut -c1-140
done
[[ "$status" == 0 ]] || exit 1

echo "== La medida"
usb="$work/usb"
mkdir -p "$usb"
cp -r "$here/../comun" "$here/../correr.py" "$here/../config.json" "$usb/"
mkdir -p "$usb/minecraft" && cp -r "$work/juego/." "$usb/minecraft/"
cp "$here/preparar.py" "$usb/minecraft/"
time python3 "$usb/minecraft/preparar.py"
if [[ -n "${DISPLAY:-}" ]]; then
    ( for turn in $(seq 1 20); do sleep 30; import -window root "$work/medida-$turn.png" 2> /dev/null; done ) &
    photos=$!
fi
time python3 "$usb/correr.py" --carpeta "$work/resultados" --propio "$work/propio" --perfil ensayo --pruebas 1 2>&1 | cut -c1-600
kill "${photos:-$$$$}" 2> /dev/null
cat "$work/resultados/so.jsonl" "$work"/resultados/minecraft/*.txt; ls -la "$work/resultados/minecraft"
head -70 "$work"/resultados/condiciones-so.json
for file in "$work"/medida-*.png; do [[ -e "$file" ]] && photo "$file"; done
grep -vE 'Downloading|sound' "$work"/resultados/minecraft/*.log | tail -40 | cut -c1-300
ls -la "$work"/propio/minecraft/saves/pruebas | head -20
du -sh "$work"/juego/* "$work"/usb/minecraft/*
