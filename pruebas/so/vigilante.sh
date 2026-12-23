#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# The watchdog of the test mode. It sleeps on a pipe until the tests say something, so it takes no
# time from them:
#   latido     they go on
#   reiniciar  they are done: restart, in the order that the computer has
#   windows    the same, but Windows has to be the next one, whatever the computer prefers
# With no news for ten minutes it saves the last of the journal on the USB and restarts, also if the
# desktop never got to open. When there is nothing to test it waits forever: the system is only used.
set -uo pipefail

pipe="${RUNTIME_DIRECTORY:-/run/lucius-pruebas}/aviso"
results=/var/pruebas/resultados
limit="$(cat /etc/lucius-pruebas-limite 2> /dev/null || echo 600)"

restart() {
    sync
    systemctl reboot
    # If something does not want to stop, the kernel restarts on its own: first it writes what is
    # left, and then it leaves.
    sleep 90
    echo s > /proc/sysrq-trigger
    sleep 5
    echo b > /proc/sysrq-trigger
}

# Asks the firmware for Windows once, without touching its order. It is only needed where the
# firmware goes first to any USB. A computer without Windows is turned off: it has nowhere to go.
to_windows() {
    local entry
    entry="$(efibootmgr 2> /dev/null | sed -n 's/^Boot\([0-9A-Fa-f]\{4\}\)\*\? Windows Boot Manager.*/\1/p' | head -1)"
    if [[ -n $entry ]] && efibootmgr --quiet --bootnext "$entry"; then
        restart
    fi
    sync
    systemctl poweroff
}

mkfifo --mode=0600 "$pipe" && chown pruebas: "$pipe" || exit 1
exec 3<> "$pipe"  # for reading and writing, so that it never ends

# The partition of the tests tells whether there is something to do; without it, there is no use in
# staying on.
under_way=1
if mountpoint -q /var/pruebas && ! grep -qsE '"fase": "(ensayo|so|windows|informe)"' "$results/recorrido.json"; then
    under_way=
fi
while :; do
    # shellcheck disable=SC2086  # nothing, or an option with its number
    if IFS= read -r ${under_way:+-t $limit} word <&3; then
        case "$word" in
            latido) under_way=1 ;;
            reiniciar) restart ;;
            windows) to_windows ;;
        esac
    else
        {
            echo "Las pruebas llevan $limit s sin decir nada, a los $(cut -d' ' -f1 /proc/uptime) s de encender."
            journalctl --boot --no-hostname --no-pager --output=short-monotonic --lines=300
        } > "$results/cuelgue.txt" 2>&1
        restart
    fi
done
