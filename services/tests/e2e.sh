#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# End-to-end test of Uriel without a desktop: urield on a private session bus
# and the uriel command, with the mock provider, a fake model server and the
# cost guard. Needs dbus-run-session, busctl and python3; no model, no network.
#
#   cargo build --workspace && tests/e2e.sh            (from services/)
#   URIEL_BIN_DIR=target/release tests/e2e.sh
set -euo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
services=$(dirname "$here")
bin=${URIEL_BIN_DIR:-$services/target/debug}
bin=$(cd "$bin" && pwd)

if [[ -z ${URIEL_E2E_BUS:-} ]]; then
  for tool in dbus-run-session busctl python3; do
    command -v "$tool" >/dev/null || { echo "e2e: falta $tool" >&2; exit 2; }
  done
  for binary in urield uriel; do
    [[ -x $bin/$binary ]] || { echo "e2e: falta $bin/$binary; compila antes con cargo build" >&2; exit 2; }
  done
  exec env URIEL_E2E_BUS=1 URIEL_BIN_DIR="$bin" dbus-run-session -- "$0" "$@"
fi

work=$(mktemp -d)
urield_pid=
server_pid=
cleanup() {
  local pid
  for pid in "$urield_pid" "$server_pid"; do
    if [[ -n $pid ]]; then
      kill "$pid" 2>/dev/null || true
    fi
  done
  wait 2>/dev/null || true
  rm -rf "$work"
}
trap cleanup EXIT

export HOME=$work/home XDG_CONFIG_HOME=$work/config XDG_STATE_HOME=$work/state
mkdir -p "$HOME" "$XDG_CONFIG_HOME/uriel"
config=$XDG_CONFIG_HOME/uriel/uriel.toml
failures=0

check() {
  local name=$1
  shift
  if "$@"; then
    echo "E2E $name ok"
  else
    echo "E2E $name fail"
    failures=$((failures + 1))
  fi
}

# Runs uriel: its exit code in $code, its output in $out and in $work/out, its errors in $work/err.
run() {
  set +e
  "$bin/uriel" "$@" >"$work/out" 2>"$work/err"
  code=$?
  set -e
  out=$(cat "$work/out")
}

json_field() {
  python3 -c 'import json,sys; v=json.load(sys.stdin)
for k in sys.argv[1].split("."): v=v[int(k)] if k.isdigit() else v[k]
print(v if not isinstance(v,(dict,list,bool)) else json.dumps(v))' "$1"
}

# 1. The mock provider, through the service.
cat >"$config" <<'EOF'
cascade = ["mock"]
[local]
warmup = false
[mock]
reply = "Has dicho: {prompt}"
EOF
URIEL_LOG=debug "$bin/urield" 2>"$work/urield.log" &
urield_pid=$!
for _ in $(seq 100); do
  "$bin/uriel" status >/dev/null 2>&1 && break
  sleep 0.1
done

run ask hola Uriel
check mock-answer test "$code/$out" = "0/Has dicho: hola Uriel"
check mock-stats-line grep -q '^— mock · mock · primer token [0-9]* ms .*· coste 0$' "$work/err"

run ask --json "¿qué tal?"
check mock-json test "$(json_field text <<<"$out")/$(json_field stats.provider <<<"$out")/$(json_field cost <<<"$out")" = "Has dicho: ¿qué tal?/mock/0"

run status --json
check status-json test "$(json_field providers.0.kind <<<"$out")/$(json_field running <<<"$out")" = "mock/0"
run status
check status-text grep -q '^Uriel [0-9.]* · coste 0$' "$work/out"

run ask ""
check empty-question test "$code" = 1 -a -n "$(grep 'vacía' "$work/err")"
run ask "$(head -c 40000 /dev/zero | tr '\0' x)"
check long-question test "$code" = 1 -a -n "$(grep 'demasiado larga' "$work/err")"
run nada
check unknown-command test "$code" = 2 -a -n "$(grep 'no conozco la orden «nada»' "$work/err")"

# Only the program that asked can read the answer.
id=$(busctl --user call io.github.isaactrivi14.Uriel1 /io/github/isaactrivi14/Uriel1 \
  io.github.isaactrivi14.Uriel1 Ask s "secreto" | awk '{print $2}')
set +e
other=$(busctl --user call io.github.isaactrivi14.Uriel1 /io/github/isaactrivi14/Uriel1 \
  io.github.isaactrivi14.Uriel1 Next t "$id" 2>&1)
set -e
check answers-are-private grep -qiE 'access ?denied|es de otro programa' <<<"$other"

# Ctrl+C stops the answer.
cat >"$config" <<'EOF'
cascade = ["mock"]
[local]
warmup = false
[mock]
reply = "uno dos tres cuatro cinco seis siete ocho nueve diez once doce"
delay_ms = 300
EOF
"$bin/uriel" ask cuenta >"$work/cancel.out" 2>"$work/cancel.err" &
ask_pid=$!
sleep 1
kill -INT "$ask_pid"
set +e
wait "$ask_pid"
cancel_code=$?
set -e
sleep 0.2
run status --json
check ctrl-c test "$cancel_code/$(json_field running <<<"$out")" = "130/0"

# 2. A fake OpenAI-compatible server on 127.0.0.1.
python3 "$here/fake_openai.py" --port 0 --port-file "$work/port" --log "$work/requests.jsonl" >/dev/null &
server_pid=$!
for _ in $(seq 100); do
  [[ -s $work/port ]] && break
  sleep 0.1
done
port=$(cat "$work/port")
cat >"$config" <<EOF
[local]
base_url = "http://127.0.0.1:$port/v1"
warmup = false
[models]
allow = ["lucius-test:1b"]
EOF
run ask hola
check local-answer test "$code/$out" = "0/Hola desde el servidor de prueba."
check local-stats-line grep -q '^— local · lucius-test:1b · primer token [0-9]* ms · [0-9,]* tokens/s · coste 0$' "$work/err"
check local-request-shape test "$(tail -n 1 "$work/requests.jsonl" | json_field reasoning_effort)/$(tail -n 1 "$work/requests.jsonl" | json_field roles)" = 'none/["system", "user"]'
run status --json
check local-status test "$(json_field providers.0.model <<<"$out")" = "lucius-test:1b"
run bench --rounds 1 --json
check bench test "$code/$(json_field recommended <<<"$out")/$(json_field results.0.error <<<"$out")" = "0/lucius-test:1b/None"

# 3. The cost guard.
printf '[local]\nbase_url = "http://1.1.1.1:11434/v1"\n' >"$config"
run ask hola
check guard-public-address test "$code" = 1 -a -n "$(grep 'guardia de coste.*1.1.1.1' "$work/err")"
printf '[local]\nbase_url = "https://127.0.0.1:%s/v1"\n' "$port" >"$config"
run ask hola
check guard-no-tls test "$code" = 1 -a -n "$(grep 'http://' "$work/err")"
printf '[local]\nbase_url = "http://127.0.0.1:%s/v1"\nmodel = "glm-5.3:cloud"\n[models]\nallow = ["glm-5.3:cloud"]\n' "$port" >"$config"
run ask hola
check guard-cloud-model test "$code" = 1 -a -n "$(grep 'modelo «cloud»' "$work/err")"
printf 'cascade = ["openai"]\n' >"$config"
run ask hola
check no-paid-provider test "$code" = 1 -a -n "$(grep 'error en la configuración' "$work/err")"

# 4. Metrics: one line per answer, without the text.
metrics=$XDG_STATE_HOME/uriel/metrics.jsonl
check metrics-written test "$(grep -c '"outcome":"ok"' "$metrics")" -ge 3
check metrics-without-text test -z "$(grep -E 'hola|secreto|cuenta|Has dicho' "$metrics")"

check urield-alive kill -0 "$urield_pid"
check urield-no-panic test -z "$(grep -i panick "$work/urield.log")"

if ((failures)); then
  echo "e2e: $failures prueba(s) fallida(s). Registro de urield:" >&2
  cat "$work/urield.log" >&2
  exit 1
fi
echo "e2e: todo bien"
