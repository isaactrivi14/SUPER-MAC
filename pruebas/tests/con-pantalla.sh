#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Runs a command inside a Wayland screen that nobody sees, drawn by the processor. It is how the game
# starts in a computer of GitHub, that has neither a screen nor a graphics card.
#
# Usage: con-pantalla.sh COMMAND [ARGUMENT…]
#   PHOTOS  a folder where to leave a picture of the screen every 20 seconds
#   SCREEN  its size, 854x480 unless it is said
set -euo pipefail

if ! command -v weston > /dev/null; then
    sudo apt-get update -qq
    sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends \
        weston libegl-mesa0 libegl1 libgl1 libgl1-mesa-dri > /dev/null
fi
size="${SCREEN:-854x480}"
XDG_RUNTIME_DIR="$(mktemp --directory)"
export XDG_RUNTIME_DIR WAYLAND_DISPLAY=pruebas SDL_VIDEO_DRIVER=wayland LIBGL_ALWAYS_SOFTWARE=1
unset DISPLAY

# --debug lets the pictures be taken.
weston --backend=headless --renderer=gl --width="${size%x*}" --height="${size#*x}" --socket="$WAYLAND_DISPLAY" \
    --no-config --idle-time=0 --debug > "$XDG_RUNTIME_DIR/weston.log" 2>&1 &
ours=("$!")
trap 'kill "${ours[@]}" 2> /dev/null || true' EXIT
for _ in $(seq 1 50); do
    [[ ! -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY" ]] || break
    sleep 0.2
done
if [[ ! -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY" ]]; then
    tail -20 "$XDG_RUNTIME_DIR/weston.log" >&2
    exit 1
fi

if [[ -n "${PHOTOS:-}" ]]; then
    mkdir -p "$PHOTOS"
    (cd "$PHOTOS" && while sleep 20; do weston-screenshooter > /dev/null 2>&1 || true; done) &
    ours+=("$!")
fi

"$@"
