#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Makes the disk for the USB with the image of this tree and starts it in virtual machines
# (ensayo-lucius.py says what it proves).
# Usage: ensayo-lucius.sh FOLDER IMAGE_FOLDER [PARTS]   on a runner prepared with .github/scripts/prepare-runner.sh
#   FOLDER        what goes on the partition PRUEBAS (pruebas/usb/carpeta.py)
#   IMAGE_FOLDER  what imagen.sh leaves; its file is taken out once it is loaded, to make room
#   PARTS         with it, the disk is for a person: it goes without the game, that can't be given to
#                 anybody; it only does its first start, and its parts are left in this folder
set -euo pipefail

folder="$(realpath "${1:?usage: ensayo-lucius.sh FOLDER IMAGE_FOLDER}")"
image="$(realpath "${2:?usage: ensayo-lucius.sh FOLDER IMAGE_FOLDER}")/lucius.oci.zst"
parts="${3:-}"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
work="${WORK_DIR:-/var/tmp}/ensayo-lucius"
mkdir -p "$work"

echo "== Preparar"
"$here/../usb/preparar-ejecutor.sh"
if ! sudo podman image exists localhost/lucius:ci; then
    zstd --quiet --decompress --stdout "$image" | sudo podman load --quiet
fi
rm -f "$image"
df -h "$work"

if [[ -z "$parts" && -f "$folder/minecraft/preparar.py" ]]; then
    echo "== El juego"
    python3 "$folder/minecraft/preparar.py"
fi

echo "== El disco"
time sudo "$here/../usb/hacer.sh" localhost/lucius:ci "$folder" "$work/disco.raw"
esp=$(( $(sudo sfdisk --json "$work/disco.raw" | python3 -c 'import json, sys; print(json.load(sys.stdin)["partitiontable"]["partitions"][1]["start"])') * 512 ))
sudo mcopy -n -i "$work/disco.raw@@$esp" ::/EFI/BOOT/BOOTX64.EFI "$work/shim.efi"
echo "Quién firma el cargador:"
sudo sbverify --list "$work/shim.efi" 2>&1 | grep -E "subject|issuer" || true
sudo podman system prune --all --force > /dev/null 2>&1 || true

echo "== Los ensayos"
if [[ -z "$parts" ]]; then
    sudo python3 "$here/ensayo-lucius.py" "$work/disco.raw" "$work/ensayos"
else
    sudo python3 "$here/ensayo-lucius.py" --solo-arranque "$work/disco.raw" "$work/ensayos"
    python3 "$here/../usb/partir.py" "$work/disco.raw" "$parts"
fi
