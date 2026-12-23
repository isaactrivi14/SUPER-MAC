#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Checks of Uriel inside the test VM (phases A1 and A2 of docs/asistente/PLAN.md).
# tests/vm/boot-test.sh runs it over SSH as the test user, with
#   FAKE_PORT  the port of services/tests/fake_openai.py on the host, which
#              the VM reaches at 10.0.2.2 (QEMU user networking).
# Each check prints one line «URIEL-CHECK <name> ok|fail»; the rest of the
# output goes to the report.
set -uo pipefail

port="${FAKE_PORT:?}"
host="${FAKE_HOST:-10.0.2.2}"
config_dir="$HOME/.config/uriel"
config="$config_dir/uriel.toml"
mkdir -p "$config_dir"

check() {
    local name=$1
    shift
    if "$@"; then
        echo "URIEL-CHECK $name ok"
    else
        echo "URIEL-CHECK $name fail"
    fi
}

# Runs uriel: exit code in $code, output in $out, errors in /tmp/uriel-err.
ask() {
    out=$(uriel "$@" 2> /tmp/uriel-err)
    code=$?
    echo "\$ uriel $* → $code"
    [[ -z "$out" ]] || echo "$out"
    cat /tmp/uriel-err
}

check installed test -x /usr/bin/uriel -a -x /usr/libexec/urield -a -f /usr/share/uriel/uriel.toml
echo "$(uriel --version) · $(/usr/libexec/urield --version)"

# urield starts with the session (default.target.wants).
for _ in $(seq 30); do
    systemctl --user is-active --quiet urield.service && break
    sleep 1
done
check service-starts-with-the-session systemctl --user is-active --quiet urield.service

# 1. The mock provider, through the service on the session bus.
cat > "$config" << 'EOF'
cascade = ["mock"]
[mock]
reply = "Hola, soy Uriel: respuesta simulada."
EOF
ask ask hola
check mock-answer test "$code/$out" = "0/Hola, soy Uriel: respuesta simulada."

# 2. The fake model server on the host, as a local server of the network.
cat > "$config" << EOF
[local]
base_url = "http://$host:$port/v1"
[models]
allow = ["lucius-test:1b"]
EOF
ask ask hola
check local-answer test "$code/$out" = "0/Hola desde el servidor de prueba."
check local-stats grep -q '^— local · lucius-test:1b · primer token [0-9]* ms .*· coste 0$' /tmp/uriel-err
ask status
check status grep -q 'modelo «lucius-test:1b»' <<< "$out"
ask bench --rounds 2 --json
check bench grep -q '"recommended":"lucius-test:1b"' <<< "$out"

# 3. The cost guard: a public address and a cloud model are refused.
printf '[local]\nbase_url = "http://1.1.1.1:11434/v1"\n' > "$config"
ask ask hola
check guard-public-address test "$code" = 1 -a -n "$(grep 'guardia de coste.*1.1.1.1' /tmp/uriel-err)"
printf '[local]\nbase_url = "http://%s:%s/v1"\nmodel = "glm-5.3:cloud"\n[models]\nallow = ["glm-5.3:cloud"]\n' \
    "$host" "$port" > "$config"
ask ask hola
check guard-cloud-model test "$code" = 1 -a -n "$(grep 'modelo «cloud»' /tmp/uriel-err)"

# 4. Metrics without text, and a healthy service.
metrics="$HOME/.local/state/uriel/metrics.jsonl"
check metrics-without-text test -s "$metrics" -a -z "$(grep -E 'hola|Hola' "$metrics")"
rm -f "$config"

# 5. Reading the screen (phase A2): a nested KWin with a Qt application, read
# through the accessibility tree. urield turned the accessibility of the
# session on when it started, so the application publishes its tree by itself.
a11y_on() {
    grep -q '^b true$' <<< "$(busctl --user get-property org.a11y.Bus /org/a11y/bus org.a11y.Status IsEnabled 2> /dev/null)"
}
check screen-a11y-on a11y_on
app=""
for candidate in konsole kdialog systemsettings; do
    if command -v "$candidate" > /dev/null; then
        app=$candidate
        break
    fi
done
echo "kwin: $(kwin_wayland --version 2>&1 | head -n 1) · app: ${app:-ninguna}"
check screen-app test -n "$app"
QT_QPA_PLATFORM=wayland kwin_wayland --virtual --no-lockscreen --no-global-shortcuts \
    --width 1280 --height 800 --socket wayland-uriel "$app" > /tmp/uriel-kwin.log 2>&1 &
kwin_pid=$!
screen_json=""
for _ in $(seq 1 80); do
    screen_json=$(uriel screen --json 2> /tmp/uriel-err) || true
    if grep -q '"active":true' <<< "$screen_json"; then
        break
    fi
    sleep 0.5
done
screen_field() {
    python3 -c 'import json,sys; s=json.load(sys.stdin); print(eval(sys.argv[1]))' "$1" <<< "$screen_json" 2> /dev/null
}
check screen-kwin kill -0 "$kwin_pid"
check screen-active-window test "$(screen_field 'next((w["app"] for w in s["windows"] if w["active"]), "")')" = "$app"
nodes=$(screen_field 's["nodes"]')
elapsed=$(screen_field 's["elapsed_ms"]')
echo "uriel screen: ${nodes:-?} elementos en ${elapsed:-?} ms"
check screen-tree test "${nodes:-0}" -ge 5
check screen-fast test "${elapsed:-9999}" -lt 1000
# Where everything is (A2.3): nearly all has a place, and it is inside the window.
in_the_window() {
    python3 -c '
import json, sys
snapshot = json.load(sys.stdin)
window = next(w["rect"] for w in snapshot["windows"] if w["active"])
def places(node):
    yield node.get("rect")
    for child in node.get("children", []):
        yield from places(child)
found = list(places(snapshot["active"]))
known = [place for place in found if place]
print(f"ventana en {window}; {len(known)} de {len(found)} elementos con su sitio")
x, y, width, height = window
inside = all(a >= x and b >= y and a + c <= x + width and b + d <= y + height for a, b, c, d in known)
sys.exit(not (inside and len(known) >= 0.8 * len(found)))' <<< "$screen_json"
}
check screen-places in_the_window
out=$(uriel screen --max 60 2> /tmp/uriel-err)
code=$?
echo "\$ uriel screen --max 60 → $code"
echo "$out"
check screen-text test "$code" = 0 -a -n "$(grep -F '(activa)' <<< "$out")"
title=$(screen_field 'next((w["title"] for w in s["windows"] if w["active"]), "")')
check screen-no-text-in-journal test -z "$title" -o -z "$(journalctl --user -u urield.service --no-pager 2>&1 | grep -F "$title")"

# The compact format (A2.2) of typical KDE windows, for docs/asistente/FORMATO-PANTALLA.md.
compact_of() {
    local out
    out=$(uriel screen --compact 2> /dev/null) || return 1
    echo "\$ uriel screen --compact # $1: $(wc -l <<< "$out") líneas, $(wc -c <<< "$out") bytes"
    echo "$out"
}
check screen-compact compact_of "$app"
for extra in dolphin systemsettings; do
    command -v "$extra" > /dev/null || continue
    WAYLAND_DISPLAY=wayland-uriel QT_QPA_PLATFORM=wayland "$extra" > /dev/null 2>&1 &
    for _ in $(seq 1 60); do
        screen_json=$(uriel screen --json 2> /dev/null) || true
        [[ "$(screen_field 'next((w["app"] for w in s["windows"] if w["active"]), "")')" == "$extra" ]] && break
        sleep 0.5
    done
    sleep 2
    compact_of "$extra" || echo "uriel screen --compact # $extra: sin lectura"
done
# A question about the screen takes it along (the end of A2). The mock provider
# repeats what a model would read.
printf 'cascade = ["mock"]\n[mock]\nreply = "{prompt}"\n' > "$config"
ask ask "¿Qué hay en mi pantalla?"
check ask-sees-the-screen grep -qE '^win [0-9]+ ".+" app="[^"]+"( .+)? active$' <<< "$out"
check ask-says-it-looked grep -qE '· pantalla leída en [0-9]+ ms ·' /tmp/uriel-err
ask ask "¿Cuánto es dos y dos?"
check ask-without-looking test "$code/$out" = "0/¿Cuánto es dos y dos?"
rm -f "$config"
kill "$kwin_pid" 2> /dev/null
wait "$kwin_pid" 2> /dev/null
[[ "${nodes:-0}" -ge 5 ]] || { echo "-- kwin_wayland log"; tail -n 30 /tmp/uriel-kwin.log; }

check service-still-running systemctl --user is-active --quiet urield.service
echo "-- journalctl --user -u urield.service"
journal=$(journalctl --user -u urield.service --no-pager -o short-monotonic -n 40 2>&1)
echo "$journal"
check no-panic test -z "$(grep -i 'panicked' <<< "$journal")"
