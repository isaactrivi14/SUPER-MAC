#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Installs a bootc image on a new virtual disk as an installer does: a partition for EFI,
# another one for /boot and a btrfs root. All the tools come from the image itself, bootc
# among them. bootc-image-builder makes the same disk, but it unpacks the image once more
# to work inside it and copies the disk twice at the end.
#
# Runs on Linux as root, with podman, losetup and udev.
# Usage: make-disk.sh IMAGE DISK [KERNEL_ARGUMENT...]
#   IMAGE  a bootc image in root's container storage, e.g. localhost/lucius:ci
#   DISK   the file to write, in raw format; it takes only the space in use
# Optional environment: DISK_SIZE (20G); ROOT_SIZE, for a root that leaves room for more partitions,
# and DISK_ID, the identifier of the partition table.
set -euo pipefail

# The second half, inside the image: make-disk.sh --inside DEVICE [KERNEL_ARGUMENT...]
if [[ "${1:-}" == --inside ]]; then
    device="$2"
    shift 2
    # BIOS boot, EFI, /boot and the root, with the types that systemd knows.
    sfdisk --quiet "$device" <<EOF
label: gpt
${DISK_ID:+label-id: $DISK_ID}
size=1MiB, type=21686148-6449-6E6F-744E-656564454649, bootable
size=512MiB, type=C12A7328-F81F-11D2-BA4B-00A0C93EC93B
size=1GiB, type=0FC63DAF-8483-4772-8E79-3D69D8477DE4
${ROOT_SIZE:+size=$ROOT_SIZE, }type=4F68BCE3-E8CD-4DB1-96E7-FBCAF984B709
EOF
    mkfs.fat -F 32 -n EFI-SYSTEM "${device}p2" > /dev/null
    mkfs.ext4 -q -L boot "${device}p3"
    mkfs.btrfs -q -L root "${device}p4"

    target=/run/lucius-disk
    mkdir -p "$target"
    mount -o compress=zstd:1 "${device}p4" "$target"
    mkdir "$target/boot"
    mount "${device}p3" "$target/boot"
    mkdir "$target/boot/efi"
    mount "${device}p2" "$target/boot/efi"

    # bootc asks findmnt for the identifiers of these file systems, and findmnt asks udev. If udev looked
    # at a partition when it still had no format, the answer is empty: make it look until it knows them.
    known() {
        local place
        for place in "$target" "$target/boot" "$target/boot/efi"; do
            [[ -n "$(findmnt --noheadings --output UUID --mountpoint "$place")" ]] || return 1
        done
    }
    for _ in {1..60}; do
        if known; then break; fi
        for part in "/sys/class/block/${device#/dev/}p"[234]; do echo change > "$part/uevent"; done
        sleep 0.5
    done
    known || { echo "ERROR: udev does not see the file systems of $device" >&2; exit 1; }

    # The computer that runs this has no SELinux; the system of the disk does.
    BOOTC_SKIP_SELINUX_HOST_CHECK=true bootc install to-filesystem --generic-image \
        --skip-fetch-check "${@/#/--karg=}" "$target"
    umount --recursive "$target"
    exit 0
fi

image="${1:?usage: make-disk.sh IMAGE DISK [KERNEL_ARGUMENT...]}"
disk="${2:?usage: make-disk.sh IMAGE DISK [KERNEL_ARGUMENT...]}"
shift 2
self="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/$(basename "${BASH_SOURCE[0]}")"

rm -f "$disk"
truncate --size="${DISK_SIZE:-20G}" "$disk"
device="$(losetup --find --show --partscan "$disk")"
trap 'losetup --detach "$device"' EXIT
# bootc takes the image out of the same storage, and has to see the processes and the udev of the host.
podman run --rm --privileged --pid=host --security-opt label=type:unconfined_t \
    --env ROOT_SIZE --env DISK_ID \
    -v /dev:/dev -v /run/udev:/run/udev:ro -v /var/lib/containers:/var/lib/containers -v "$self:/run/make-disk.sh:ro" \
    "$image" bash /run/make-disk.sh --inside "$device" "$@"
