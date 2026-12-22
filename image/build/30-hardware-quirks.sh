#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Fixes for units of the base image that fail on common hardware, so that a fresh
# LUCIUS install boots with no failed units ("running", not "degraded").
#
# mcelog only decodes Intel machine-check events. On AMD processors it exits with
# an error (there the kernel's EDAC driver reports those events), and in a virtual
# machine there is no hardware to watch. The drop-in runs it only on Intel
# hardware outside a VM. A unit skipped by a condition is not a failed unit.
#
# grub-boot-success writes down, two minutes after somebody logs in, that the boot went
# well, for the menu of GRUB to hide. In an image system the menu does not read that note,
# and writing it fails, so every session would have a failed unit.
#
# LUCIUS_ROOT is only set by the tests (tests/image/).
set -euo pipefail

root="${LUCIUS_ROOT:-}"
units="$root/usr/lib/systemd/system"

if [[ -e "$units/mcelog.service" ]]; then
    install -d -m 0755 "$units/mcelog.service.d"
    cat > "$units/mcelog.service.d/50-lucius-intel-only.conf" <<'EOC'
# Installed by LUCIUS (image/build/30-hardware-quirks.sh).
# mcelog decodes Intel machine-check events only, and a virtual machine has none.
[Unit]
ConditionVirtualization=no

[Service]
ExecCondition=/usr/bin/grep -q -m 1 -w GenuineIntel /proc/cpuinfo
EOC
    chmod 0644 "$units/mcelog.service.d/50-lucius-intel-only.conf"
    echo "mcelog.service: runs only on Intel processors outside a virtual machine"
else
    echo "mcelog.service is not in the base image: nothing to change"
fi

if [[ -e "$root/usr/lib/systemd/user/grub-boot-success.timer" ]]; then
    install -d -m 0755 "$root/etc/systemd/user"
    ln -sfn /dev/null "$root/etc/systemd/user/grub-boot-success.timer"
    echo "grub-boot-success.timer: masked for every user"
else
    echo "grub-boot-success.timer is not in the base image: nothing to change"
fi
