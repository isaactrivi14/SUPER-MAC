#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Makes the disk of the performance tests, ready to be written on a USB of 32 GB or more:
#   1 to 4  LUCIUS with its test mode (pruebas/so/Containerfile), installed as in any computer
#   5       PRUEBAS, in exFAT: what the two systems share (pruebas/usb/carpeta.py)
#   6       LUCIUS-NTFS, in NTFS: where Windows does its test of small files
#
# It starts from the generic file of the firmware for any disk that is plugged in, and it must leave
# no trace in the computer. That is why the programs that write entries in the firmware are out.
#
# Runs on Linux as root, with podman and losetup.
# Usage: hacer.sh IMAGE FOLDER DISK
#   IMAGE   a LUCIUS image in root's container storage, e.g. localhost/lucius:ci
#   FOLDER  the folder that carpeta.py puts together
#   DISK    the file to write, in raw format; it takes only the space in use
set -euo pipefail

# The second half, inside the image: hacer.sh --inside DEVICE FOLDER
if [[ "${1:-}" == --inside ]]; then
    device="$2" folder="$3"
    sfdisk --quiet --append "$device" <<END
size=11GiB, type=EBD0A0A2-B9E5-4433-87C0-68B6B72699C7, uuid=$DATA_ID, name=PRUEBAS
size=2GiB, type=EBD0A0A2-B9E5-4433-87C0-68B6B72699C7, uuid=$NTFS_ID, name=LUCIUS-NTFS
END
    partprobe "$device" || true
    udevadm settle || true
    mkfs.exfat -L PRUEBAS "${device}p5" > /dev/null
    mkfs.ntfs --quick --quiet --label LUCIUS-NTFS "${device}p6" 2> /dev/null

    target=/run/lucius-usb
    mkdir -p "$target"
    mount "${device}p5" "$target"
    cp -r "$folder/." "$target/"
    printf '{\n  "disco": "%s",\n  "datos": "%s",\n  "ntfs": "%s"\n}\n' "$DISK_ID" "$DATA_ID" "$NTFS_ID" > "$target/usb.json"
    umount "$target"

    # shim opens the loader that is next to it. If the program of the entries (fbx64) is there too, it
    # goes first: it adds LUCIUS to the firmware and puts it before Windows, for good.
    mount "${device}p2" "$target"
    rm -f "$target"/EFI/BOOT/fb*.efi
    cp --no-clobber "$target"/EFI/fedora/{grubx64.efi,mmx64.efi,grub.cfg,bootuuid.cfg} "$target/EFI/BOOT/"
    ls -l "$target/EFI" "$target/EFI/BOOT" "$target/EFI/fedora"
    umount "$target"
    sfdisk --verify "$device"
    exit 0
fi

image="${1:?usage: hacer.sh IMAGE FOLDER DISK}"
folder="$(realpath "${2:?usage: hacer.sh IMAGE FOLDER DISK}")"
disk="${3:?usage: hacer.sh IMAGE FOLDER DISK}"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo="$(cd "$here/../.." && pwd)"
layer=localhost/lucius-pruebas:latest

new_id() { cat /proc/sys/kernel/random/uuid; }
DISK_ID="$(new_id)" DATA_ID="$(new_id)" NTFS_ID="$(new_id)"
export DISK_ID DATA_ID NTFS_ID
podman build --quiet --build-arg BASE_IMAGE="$image" --build-arg DISCO="$DISK_ID" --build-arg DATOS="$DATA_ID" \
    --tag "$layer" --file "$here/../so/Containerfile" "$here/../so" > /dev/null
# Any USB sold as 32 GB holds 27 GiB.
DISK_SIZE=27G ROOT_SIZE=12GiB "$repo/tests/vm/make-disk.sh" "$layer" "$disk"

device="$(losetup --find --show --partscan "$disk")"
trap 'losetup --detach "$device"' EXIT
podman run --rm --privileged --security-opt label=type:unconfined_t --env DISK_ID --env DATA_ID --env NTFS_ID \
    -v /dev:/dev -v "$folder:$folder:ro" -v "$here/hacer.sh:/run/hacer.sh:ro" \
    "$layer" bash /run/hacer.sh --inside "$device" "$folder"
echo "Disco hecho: $(du -h "$disk" | cut -f1) en uso"
