#!/bin/bash
# Goes through the pages of the wizard and takes their pictures. Runs in the runner.
set -uo pipefail
out=$1 image=$2; mkdir -p "$out"; export DISPLAY=:99
Xvfb :99 -screen 0 1920x1080x24 -ac > /dev/null 2>&1 & sleep 1
inside() { sudo podman run --rm --network=none --ipc=host -v /tmp/.X11-unix:/tmp/.X11-unix -v "$PWD/sonda:/sonda:ro" -e DISPLAY=:99 "$image" bash /sonda/wizard.sh "$@"; }
shoot() { import -window root "$out/$1.png"; cwebp -quiet -q 82 "$out/$1.png" -o "$out/$1.webp"; rm "$out/$1.png"; }
press() { xdotool mousemove "$1" "$2" click 1 mousemove 1890 540; sleep "${3:-2}"; }
inside > "$out/wizard.log" 2>&1 & 
for _ in $(seq 60); do xdotool search --onlyvisible --name . > /dev/null 2>&1 && break; sleep 0.5; done
sleep 7; shoot w1-bienvenida
# Without a window manager nobody gives the window the keyboard.
xdotool windowfocus "$(xdotool search --onlyvisible --name . | tail -1)"; sleep 1
xdotool key Return; sleep 3; shoot w2-idioma
press 1276 888; shoot w3-teclado
press 1276 888; shoot w4-dia-noche
press 1110 500 5; shoot w5-noche
press 1276 888; shoot w6-cuenta
xdotool type --delay 60 'Ana'; sleep 1; xdotool key Tab; sleep 1; shoot w7-cuenta
press 1276 888; shoot w8-siguiente
press 1276 888; shoot w9-siguiente
wait %2 2>/dev/null; wait_log=$(cat "$out/wizard.log"); echo "$wait_log"
inside lock > "$out/lock.log" 2>&1 & sleep 14; shoot w10-bloqueo; wait $!; cat "$out/lock.log"
