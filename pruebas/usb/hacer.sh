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
# Runs on Linux as root, with podman, losetup, sfdisk, exfatprogs and ntfs-3g.
# Usage: hacer.sh IMAGE FOLDER DISK
#   IMAGE   a LUCIUS image in root's container storage, e.g. localhost/lucius:ci; or - for a disk that
#           does not start, with room in its place: Windows only looks at the last two partitions
#   FOLDER  the folder that carpeta.py puts together
#   DISK    the file to write, in raw format; it takes only the space in use
set -euo pipefail

image="${1:?usage: hacer.sh IMAGE FOLDER DISK}"
folder="${2:?usage: hacer.sh IMAGE FOLDER DISK}"
disk="${3:?usage: hacer.sh IMAGE FOLDER DISK}"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo="$(cd "$here/../.." && pwd)"
layer=localhost/lucius-pruebas:latest

new_id() { cat /proc/sys/kernel/random/uuid; }
disk_id="$(new_id)" data_id="$(new_id)" ntfs_id="$(new_id)"
# Any USB sold as 32 GB holds 27 GiB.
if [[ "$image" == - ]]; then
    rm -f "$disk"
    truncate --size=27G "$disk"
    printf 'label: gpt\nlabel-id: %s\nsize=1MiB\nsize=512MiB\nsize=1GiB\nsize=12GiB\n' "$disk_id" | sfdisk --quiet "$disk"
else
    podman build --quiet --build-arg BASE_IMAGE="$image" --build-arg DISCO="$disk_id" --build-arg DATOS="$data_id" \
        --tag "$layer" --file "$here/../so/Containerfile" "$here/../so" > /dev/null
    DISK_ID="$disk_id" DISK_SIZE=27G ROOT_SIZE=12GiB "$repo/tests/vm/make-disk.sh" "$layer" "$disk"
fi

sfdisk --quiet --append "$disk" <<END
size=11GiB, type=EBD0A0A2-B9E5-4433-87C0-68B6B72699C7, uuid=$data_id, name=PRUEBAS
size=2GiB, type=EBD0A0A2-B9E5-4433-87C0-68B6B72699C7, uuid=$ntfs_id, name=LUCIUS-NTFS
END
device="$(losetup --find --show --partscan "$disk")"
target="$(mktemp --directory)"
trap 'umount "$target" 2> /dev/null || true; losetup --detach "$device"; rmdir "$target"' EXIT

# Linux adds the partitions a little after the disk, and not at all if another program had the disk
# open just then: ask again until the last one is there.
for _ in {1..20}; do
    udevadm settle --timeout=5 || true
    if [[ -b "${device}p6" ]]; then break; fi
    partx --update "$device" 2> /dev/null || true
    sleep 0.5
done
[[ -b "${device}p6" ]] || { echo "ERROR: Linux does not show the partitions of $device" >&2; exit 1; }

mkfs.exfat -L PRUEBAS "${device}p5" > /dev/null
mkfs.ntfs --quick --quiet --label LUCIUS-NTFS "${device}p6" 2> /dev/null
mount "${device}p5" "$target"
cp -r "$folder/." "$target/"
printf '{\n  "disco": "%s",\n  "datos": "%s",\n  "ntfs": "%s"\n}\n' "$disk_id" "$data_id" "$ntfs_id" > "$target/usb.json"
umount "$target"

# shim opens the loader that is next to it. If the program of the entries (fbx64) is there too, it
# goes first: it adds LUCIUS to the firmware and puts it before Windows, for good.
if [[ "$image" != - ]]; then
    mount "${device}p2" "$target"
    rm -f "$target"/EFI/BOOT/fb*.efi
    cp "$target"/EFI/fedora/{grubx64.efi,mmx64.efi,grub.cfg,bootuuid.cfg} "$target/EFI/BOOT/"
    ls -l "$target/EFI" "$target/EFI/BOOT" "$target/EFI/fedora"
    umount "$target"
fi
sfdisk --verify "$disk"
echo "Disco hecho: $(du -h "$disk" | cut -f1) en uso"
