#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# What hacer.sh and the rehearsals need on an Ubuntu computer of GitHub: programs and two modules of
# the kernel, that only some of those computers have.
set -euo pipefail

sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends \
    grub-efi-amd64-bin grub-common python3-virt-firmware sbsigntool mtools dosfstools ntfs-3g exfatprogs > /dev/null
if ! { sudo modprobe exfat && sudo modprobe nbd max_part=8; } 2> /dev/null; then
    sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq "linux-modules-extra-$(uname -r)" > /dev/null
    sudo modprobe exfat
    sudo modprobe nbd max_part=8
fi
