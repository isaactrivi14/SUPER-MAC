#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Checks of Uriel inside the test VM (phase A1 of docs/asistente/PLAN.md).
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
check service-still-running systemctl --user is-active --quiet urield.service
echo "-- journalctl --user -u urield.service"
journal=$(journalctl --user -u urield.service --no-pager -o short-monotonic -n 40 2>&1)
echo "$journal"
check no-panic test -z "$(grep -i 'panicked' <<< "$journal")"
