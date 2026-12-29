#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Low-risk pruning and boot-time deferral for background services/timers that
# are unnecessary on a typical LUCIUS desktop/laptop (especially 2-core, 8 GB).
#
# Disabled via preset and removal of /etc/systemd/system/*.wants symlinks (never
# masked to /dev/null), so any user can re-enable them normally with:
#   sudo systemctl enable --now ModemManager.service
#   sudo systemctl enable --now raid-check.timer mdmonitor.service
#
# LUCIUS_ROOT is only set by the tests (tests/image/).
set -euo pipefail
umask 022

root="${LUCIUS_ROOT:-}"
units="$root/usr/lib/systemd/system"
etc_systemd="$root/etc/systemd/system"
presets="$root/usr/lib/systemd/system-preset"

# 1. Disable rarely used hardware daemons if present in the base image.
disabled=()
for unit in ModemManager.service raid-check.timer mdmonitor.service; do
    if [[ -e "$units/$unit" ]]; then
        disabled+=("$unit")
        if [[ -d "$etc_systemd" ]]; then
            find "$etc_systemd" -maxdepth 2 -type l -name "$unit" -delete
        fi
    fi
done

if (( ${#disabled[@]} > 0 )); then
    install -d -m 0755 "$presets"
    {
        # REUSE-IgnoreStart
        cat <<'EOC'
# SPDX-License-Identifier: GPL-3.0-or-later
# Installed by LUCIUS (image/build/35-services.sh).
# Re-enable any unit with: sudo systemctl enable --now <unit>
EOC
        # REUSE-IgnoreEnd
        for unit in "${disabled[@]}"; do
            echo "disable $unit"
        done
    } > "$presets/80-lucius-perf.preset"
    chmod 0644 "$presets/80-lucius-perf.preset"
    echo "Disabled via preset 80-lucius-perf.preset: ${disabled[*]}"
else
    echo "No optional services to disable in base image"
fi

# 2. Defer periodic update/cache timers off the boot critical path.
deferred=()
for timer in flatpak-system-update.timer fwupd-refresh.timer dnf-makecache.timer; do
    if [[ -e "$units/$timer" ]]; then
        install -d -m 0755 "$units/$timer.d"
        cat > "$units/$timer.d/50-lucius-defer.conf" <<'EOC'
# SPDX-License-Identifier: GPL-3.0-or-later
# Installed by LUCIUS (image/build/35-services.sh).
# Keep maintenance off the first minutes after boot while still running daily.
[Timer]
OnBootSec=
OnBootSec=15min
OnCalendar=
OnCalendar=daily
Persistent=true
RandomizedDelaySec=5min
EOC
        chmod 0644 "$units/$timer.d/50-lucius-defer.conf"
        deferred+=("$timer")
    fi
done

if (( ${#deferred[@]} > 0 )); then
    echo "Deferred off boot path: ${deferred[*]}"
else
    echo "No maintenance timers found to defer in base image"
fi
