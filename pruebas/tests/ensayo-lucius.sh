#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Makes the disk for the USB with the image of this tree and starts it in virtual machines
# (ensayo-lucius.py says what it proves).
# Usage: ensayo-lucius.sh FOLDER IMAGE_FOLDER   on a runner prepared with .github/scripts/prepare-runner.sh
#   FOLDER        what goes on the partition PRUEBAS (pruebas/usb/carpeta.py)
#   IMAGE_FOLDER  what imagen.sh leaves; its file is taken out once it is loaded, to make room
set -euo pipefail

folder="$(realpath "${1:?usage: ensayo-lucius.sh FOLDER IMAGE_FOLDER}")"
image="$(realpath "${2:?usage: ensayo-lucius.sh FOLDER IMAGE_FOLDER}")/lucius.oci.zst"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
work="${WORK_DIR:-/var/tmp}/ensayo-lucius"
mkdir -p "$work"

echo "== Preparar"
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends \
    grub-efi-amd64-bin grub-common python3-virt-firmware sbsigntool mtools dosfstools ntfs-3g exfatprogs > /dev/null
if ! { sudo modprobe exfat && sudo modprobe nbd max_part=8; } 2> /dev/null; then
    sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq "linux-modules-extra-$(uname -r)" > /dev/null
    sudo modprobe exfat
    sudo modprobe nbd max_part=8
fi
if ! sudo podman image exists localhost/lucius:ci; then
    zstd --quiet --decompress --stdout "$image" | sudo podman load --quiet
fi
rm -f "$image"
df -h "$work"

echo "== El juego"
if [[ -f "$folder/minecraft/preparar.py" ]]; then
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
sudo python3 "$here/ensayo-lucius.py" "$work/disco.raw" "$work/ensayos"
