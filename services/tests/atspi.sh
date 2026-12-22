#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Test of `uriel screen` on a real accessibility tree (phase A2): a private
# session bus, a virtual X display, at-spi2-core and a GTK 3 window with known
# content (tests/atspi-app.py), read through urield. A KWin without a screen
# (tests/fake_kwin.py) says where the window is. Needs dbus-run-session,
# Xvfb, at-spi2-core, GTK 3 and PyGObject; no desktop, no network. When the
# default python3 cannot import gi, URIEL_TEST_PYTHON names one that can.
#
#   cargo build && tests/atspi.sh
#   URIEL_BIN_DIR=target/release tests/atspi.sh
set -euo pipefail

services=$(cd "$(dirname "$0")/.." && pwd)
bin=${URIEL_BIN_DIR:-$services/target/debug}

gtk_python() {
  local candidate
  for candidate in "${URIEL_TEST_PYTHON:-}" python3 python3.13 python3.12 python3.11 /usr/bin/python3; do
    if [[ -n $candidate ]] && command -v "$candidate" >/dev/null &&
      "$candidate" -c 'import gi; gi.require_version("Gtk", "3.0"); from gi.repository import Gtk' 2>/dev/null; then
      echo "$candidate"
      return 0
    fi
  done
  return 1
}

if [[ -z ${URIEL_ATSPI_BUS:-} ]]; then
  for tool in dbus-run-session Xvfb busctl python3; do
    command -v "$tool" >/dev/null || { echo "atspi.sh: falta $tool" >&2; exit 2; }
  done
  for binary in urield uriel; do
    [[ -x $bin/$binary ]] || { echo "atspi.sh: falta $bin/$binary; compila antes con cargo build" >&2; exit 2; }
  done
  python=$(gtk_python) || { echo "atspi.sh: ningún python3 puede cargar GTK 3 con PyGObject (URIEL_TEST_PYTHON)" >&2; exit 2; }
  exec env URIEL_ATSPI_BUS=1 URIEL_BIN_DIR="$bin" URIEL_TEST_PYTHON="$python" dbus-run-session -- "$0" "$@"
fi

work=$(mktemp -d)
pids=()
cleanup() {
  local pid
  for pid in "${pids[@]}"; do
    kill "$pid" 2>/dev/null || true
  done
  wait 2>/dev/null || true
  rm -rf "$work"
}
trap cleanup EXIT

export HOME=$work/home XDG_CONFIG_HOME=$work/config XDG_STATE_HOME=$work/state
export XDG_RUNTIME_DIR=$work/run
mkdir -p "$HOME" "$XDG_CONFIG_HOME/uriel"
mkdir -m 0700 "$XDG_RUNTIME_DIR"
printf 'cascade = ["mock"]\n[local]\nwarmup = false\n' >"$XDG_CONFIG_HOME/uriel/uriel.toml"
failures=0

check() {
  local name=$1
  shift
  if "$@"; then
    echo "ATSPI $name ok"
  else
    echo "ATSPI $name fail"
    failures=$((failures + 1))
  fi
}

# Runs uriel: its exit code in $code, its output in $work/out, its errors in $work/err.
run() {
  set +e
  "$bin/uriel" "$@" >"$work/out" 2>"$work/err"
  code=$?
  set -e
}

# Exits 0 when the snapshot on stdin has a node with these fields: role=…,
# name=…, text=…, value=…, state=… (in its states) or action=….
has_node() {
  python3 -c '
import json, sys
want = dict(arg.split("=", 1) for arg in sys.argv[1:])
def match(node):
    for key, value in want.items():
        if key == "state":
            if value not in node.get("states", []): return False
        elif key == "action":
            if value not in node.get("actions", []): return False
        elif key == "value":
            if node.get("value") != float(value): return False
        elif node.get(key) != value:
            return False
    return True
def walk(node):
    return match(node) or any(walk(child) for child in node.get("children", []))
snapshot = json.load(sys.stdin)
sys.exit(0 if snapshot.get("active") and walk(snapshot["active"]) else 1)' "$@"
}

# Exits 0 when the file has no line matching the pattern.
lacks() {
  ! grep -qE "$2" "$1"
}

field() {
  python3 -c 'import json,sys; v=json.load(sys.stdin)
for k in sys.argv[1].split("."): v=v[int(k)] if k.isdigit() else v[k]
print(v if not isinstance(v,(dict,list,bool)) else json.dumps(v))' "$1"
}

Xvfb -displayfd 3 -screen 0 1280x800x24 -nolisten tcp 3>"$work/display" 2>"$work/xvfb.log" &
pids+=($!)
for _ in $(seq 50); do
  [[ -s $work/display ]] && break
  sleep 0.1
done
DISPLAY=:$(cat "$work/display")
export DISPLAY

start_urield() {
  URIEL_LOG=debug "$bin/urield" 2>>"$work/urield.log" &
  urield=$!
  pids+=("$urield")
}
start_urield
URIEL_APP_PLACES=$work/places.json "$URIEL_TEST_PYTHON" "$services/tests/atspi-app.py" 2>"$work/app.log" &
app=$!
pids+=("$app")

# The window takes a moment to reach the registry.
for _ in $(seq 100); do
  run screen --json
  if [[ $code == 0 ]] && has_node role=frame name="Prueba de Uriel" <"$work/out"; then
    break
  fi
  sleep 0.1
done
cp "$work/out" "$work/snapshot.json"
snapshot=$work/snapshot.json

check window test "$(field windows.0.title <"$snapshot")/$(field windows.0.active <"$snapshot")" = "Prueba de Uriel/true"
check label has_node role=label name="Hola desde LUCIUS" <"$snapshot"
check entry has_node role=text text="texto visible" state=editable <"$snapshot"
check password-field has_node role=password_text name="Contraseña" <"$snapshot"
check password-never-read lacks "$snapshot" "secreto-123"
check hidden-left-out lacks "$snapshot" "No debería verse"
check check-box has_node role=check_box name=Recordarme state=checked <"$snapshot"
check spin-button has_node role=spin_button value=42 <"$snapshot"
check button has_node role=push_button name=Aceptar action=click <"$snapshot"
elapsed=$(field elapsed_ms <"$snapshot")
check fast test "$elapsed" -lt 500
check no-places-without-kwin lacks "$snapshot" '"rect"'
echo "ATSPI info: $(field nodes <"$snapshot") elementos en $elapsed ms"

run screen
check text-render grep -qF '* «Prueba de Uriel» — atspi-app.py (activa)' "$work/out"
check text-password grep -qF 'password_text «Contraseña» (texto oculto)' "$work/out"

run screen --compact
compact=$work/compact.txt
cp "$work/out" "$compact"
check compact-window grep -qxF 'win 1 "Prueba de Uriel" app="atspi-app.py" active' "$compact"
check compact-lines grep -qxE ' [0-9]+ textbox = "texto visible" focused' "$compact"
check compact-password grep -qxE ' [0-9]+ password "Contraseña"' "$compact"
check compact-terminal grep -qE ' [0-9]+ terminal = "….*fila-60\\ntester@lucius:~\$"' "$compact"
check compact-no-secret lacks "$compact" "secreto-123"
check compact-ids-stable test "$(grep -o '^ [0-9]* button' "$compact")" = "$(grep -o '^ [0-9]* button' <<<"$("$bin/uriel" screen --compact)")"
echo "ATSPI info: formato compacto $(wc -c <"$compact") bytes, JSON $(wc -c <"$snapshot") bytes"

# A question about the screen takes it along (the end of A2). The mock provider
# repeats what the model would read.
printf 'cascade = ["mock"]\n[local]\nwarmup = false\n[mock]\nreply = "{prompt}"\n' >"$XDG_CONFIG_HOME/uriel/uriel.toml"
run ask "¿Qué hay en mi pantalla?"
check ask-sees-the-window grep -qxF 'win 1 "Prueba de Uriel" app="atspi-app.py" active' "$work/out"
check ask-sees-the-text grep -qxE ' [0-9]+ textbox = "texto visible" focused' "$work/out"
check ask-keeps-the-question grep -qxF '¿Qué hay en mi pantalla?' "$work/out"
check ask-says-it-looked grep -qE '^— mock · mock · pantalla leída en [0-9]+ ms · ' "$work/err"
check ask-no-secret lacks "$work/out" "secreto-123"
run ask "¿Cuánto es dos y dos?"
check ask-without-looking test "$code/$(cat "$work/out")" = "0/¿Cuánto es dos y dos?"
check ask-says-nothing-of-it lacks "$work/err" "pantalla"
run ask --screen Hola
check ask-told-to-look grep -qF 'Hola desde LUCIUS' "$work/out"
run ask --no-screen "¿Qué hay en mi pantalla?"
check ask-told-not-to-look test "$code/$(cat "$work/out")" = "0/¿Qué hay en mi pantalla?"
check ask-leaves-no-text lacks "$XDG_STATE_HOME/uriel/metrics.jsonl" "Prueba|LUCIUS|pantalla"
check ask-measured grep -q '"screen_ms":' "$XDG_STATE_HOME/uriel/metrics.jsonl"

run screen --json --max 3
check limits test "$code/$(field nodes <"$work/out")/$(field truncated <"$work/out")" = "0/3/true"

# Where things are (A2.3). The fake KWin puts the window at 100,80 under a title
# bar of 36 pixels, and the rest of the desktop as each check needs it.
#   kwin_shows WHICH_IS_ACTIVE [minimized]
kwin_shows() {
  python3 - "$work/places.json" "$app" "$@" >"$work/windows.json.new" <<'EOF'
import json, sys
places, app, active = json.load(open(sys.argv[1])), int(sys.argv[2]), sys.argv[3]
width, height = places["window"][2:]
def window(id, pid, title, program, kind, client, bar=0):
    x, y, w, h = client
    return {"id": id, "pid": pid, "title": title, "app": program, "program": program, "kind": kind,
            "frame": [x, y - bar, w, h + bar], "client": client, "buffer": client,
            "active": id == active, "visible": True}
windows = [window("desktop", 1, "", "plasmashell", "desktop", [0, 0, 1280, 800]),
           window("test", app, "Prueba de Uriel", "atspi-app.py", "window", [100, 80, width, height], 36),
           window("game", 2, "Juego sin árbol", "juego", "window", [700, 200, 320, 240]),
           window("bar", 3, "Uriel", "uriel-bar", "window", [280, 700, 720, 56])]
windows[1]["visible"] = "minimized" not in sys.argv[4:]
json.dump(windows, sys.stdout)
EOF
  mv "$work/windows.json.new" "$work/windows.json"
}

# start_kwin LOG [OPTION…]
start_kwin() {
  local log=$1
  shift
  "$URIEL_TEST_PYTHON" "$services/tests/fake_kwin.py" "$work/windows.json" "$@" >"$log" 2>&1 &
  kwin=$!
  pids+=("$kwin")
  for _ in $(seq 50); do
    grep -qx ready "$log" && break
    sleep 0.1
  done
}

# KWin sends the list again. Exits 0 when `uriel screen` has the line given
# within a second.
then_says() {
  kill -USR1 "$kwin"
  for _ in $(seq 10); do
    run screen
    grep -qxF -- "$1" "$work/out" && return 0
    sleep 0.1
  done
  head -n 6 "$work/out"
  return 1
}

# Whether what Uriel says of the first element of a role is where GTK put it.
in_its_place() {
  python3 - "$work/out" "$work/places.json" "$@" <<'EOF'
import json, sys
snapshot, places = (json.load(open(name)) for name in sys.argv[1:3])
role, widget = sys.argv[3:5]
def find(node):
    if node["role"] == role: return node
    return next(filter(None, map(find, node.get("children", []))), None)
x, y, width, height = places[widget]
said, expected = find(snapshot["active"]).get("rect"), [100 + x, 80 + y, width, height]
if said != expected:
    sys.exit(f"{role}: Uriel dice {said} y está en {expected}")
EOF
}

width=$(field window.2 <"$work/places.json")
height=$(($(field window.3 <"$work/places.json") + 36))
in_place="  * «Prueba de Uriel» — atspi-app.py (activa), de $width × $height en 100,44"
kwin_shows test
start_kwin "$work/kwin.log"
run screen --json
check places-window test "$(field windows.0.rect <"$work/out")" = "[100, 44, $width, $height]"
check places-frame in_its_place frame window
check places-entry in_its_place text entry
check places-button in_its_place push_button accept
check window-without-tree test "$(field windows.1.title <"$work/out")" = "Juego sin árbol"
check bar-left-out lacks "$work/out" '"uriel-bar"'
check script-not-left-on-disk test -z "$(find "$XDG_RUNTIME_DIR" -name '*.js')"
check places-for-people then_says "$in_place"

# Uriel's bar takes the place of the active window, and the reading does not change.
kwin_shows bar
check in-front-of-the-bar then_says "$in_place"
kwin_shows game
check in-use-without-tree then_says "  * «Juego sin árbol» — juego (activa), de 320 × 240 en 700,200"
check in-use-without-tree-says-so grep -qxF 'La aplicación de la ventana activa no dice qué tiene dentro.' "$work/out"
kwin_shows bar minimized
check minimized-has-no-place then_says "    «Prueba de Uriel» — atspi-app.py"

# Nobody else can say where the windows are.
LC_ALL=C busctl --user call io.github.isaactrivi14.Uriel1 /io/github/isaactrivi14/Uriel1/Windows \
  io.github.isaactrivi14.Uriel1.Windows Update s '{"visit":1,"serial":99,"windows":[]}' >"$work/stranger" 2>&1 || true
check strangers-refused grep -qx 'Call failed: Access denied' "$work/stranger"

# KWin starts again, and one of its scripts has the number of ours.
kill "$kwin"
wait "$kwin" 2>/dev/null || true
kwin_shows test
run screen --json
check kwin-gone test "$code/$(grep -c '"rect"' "$work/out")" = "0/0"
start_kwin "$work/kwin2.log" --same-number
run screen --json
check kwin-again in_its_place push_button accept

# urield dies with its script in KWin, and the next one takes its place.
kill -KILL "$urield"
wait "$urield" 2>/dev/null || true
start_urield
for _ in $(seq 50); do
  run screen --json
  [[ $code == 0 ]] && break
  sleep 0.1
done
check urield-again in_its_place push_button accept

check enabled-true grep -q '^b true$' <<<"$(busctl --user get-property org.a11y.Bus /org/a11y/bus org.a11y.Status IsEnabled)"
check no-text-in-log lacks "$work/urield.log" "texto visible|Hola desde LUCIUS|Recordarme|Prueba de Uriel|Juego sin"
kill "$urield"
wait "$urield" 2>/dev/null || true
check script-out-of-kwin test "$(tail -n 1 "$work/kwin2.log")" = unloadScript

if ((failures > 0)); then
  echo "--- urield.log"
  tail -n 20 "$work/urield.log"
  echo "--- kwin.log"
  paste -s "$work/kwin.log" "$work/kwin2.log"
  echo "--- app.log"
  tail -n 5 "$work/app.log"
  echo "--- snapshot"
  head -c 3000 "$snapshot"
  echo
  echo "ATSPI: $failures fallos"
  exit 1
fi
echo "ATSPI: todo bien"
