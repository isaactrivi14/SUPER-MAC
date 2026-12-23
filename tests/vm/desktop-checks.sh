#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Checks of the desktop inside the test VM: the look of LUCIUS (docs/diseno/TEMA.md) and
# Uriel's bar (shell/uriel/README.md) in the first session of a new account.
#
# tests/vm/boot-test.sh runs it over SSH as that account, a step at a time, because between
# the steps it takes pictures and presses keys:
#
#   ready             the session is there, with its two panels and without the splash
#   look dia|noche    what the global theme sets, and what KWin and Plasma use
#   open NAME...      opens applications (arca, ajustes, terminal, codigo) and puts them in place
#   read NAME...      Uriel reads their windows
#   places            the side bar of the file manager, that is in front
#   where ROLE NAME [SCALE]   where Uriel says that something of the window in use is
#   opened NAME       the file manager shows that folder
#   in-front NAME     Uriel says that somebody works in that application
#   scale FACTOR      the scale of the screen, as System Settings changes it
#   about             «About this System» says LUCIUS
#   close             closes them
#   notify            a notification
#   lock, unlock      the lock screen
#   shortcut          Super + U belongs to the bar, which is not running yet
#   bar STATE         the bar gets to a state (idle, listening, thinking, hidden)
#   set STATE [LEVEL] asks the bar for a state, with the command that people use
#   change dia|noche  changes the theme, as System Settings does
#   wallpaper NAME    changes the wallpaper for another one of the image
#   session-check     shell/uriel/tests/session_check.py, from ~/session_check.py
#   health            nothing has crashed or restarted
#
# Each check prints one line «DESKTOP-CHECK <name> ok|fail»; the rest of the output goes to
# the report.
set -uo pipefail

bar=io.github.isaactrivi14.UrielBar1
bar_path=/${bar//./\/}

check() {
    local name=$1
    shift
    if "$@"; then
        echo "DESKTOP-CHECK $name ok"
    else
        echo "DESKTOP-CHECK $name fail"
    fi
}

# Tries a command until it works, for some seconds.
within() {
    local end=$(( SECONDS + $1 ))
    shift
    until "$@"; do
        (( SECONDS < end )) || return 1
        sleep 0.3
    done
}

# This comes in over SSH, but what it runs needs the environment of the graphical session.
enter_session() {
    local pid variable
    pid=$(pgrep -u "$UID" -x plasmashell | head -n 1)
    [[ -n "$pid" ]] || { echo "no hay un plasmashell de $USER"; return 1; }
    while IFS= read -r -d '' variable; do
        [[ "$variable" =~ ^[A-Za-z_][A-Za-z0-9_]*= ]] && export "${variable?}"
    done < "/proc/$pid/environ"
}

bus() { busctl --user "$@" 2> /dev/null; }

# The text that a D-Bus method answers.
answer() {
    bus --json=short call "$@" | python3 -c 'import json, sys; print(json.load(sys.stdin)["data"][0].strip())' 2> /dev/null
}

plasma() { answer org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell evaluateScript s "$1"; }

launch() { setsid --fork "$@" > /dev/null 2>&1 < /dev/null; }

# ------------------------------------------------------------------- the session

two_panels() { [[ "$(plasma 'print(panels().length)')" == 2 ]]; }
no_splash() { ! pgrep -u "$UID" -x ksplashqml > /dev/null; }

step_ready() {
    check session-panels within 120 two_panels
    check session-splash-ends within 60 no_splash
    echo "Plasma $(plasma 'print(platformVersion)') · idioma: $(plasma 'print(languageId)') · fuente: $(fc-match Inter)"
    for file in kdeglobals kwinrc ksplashrc plasmarc plasma-welcomerc; do
        for folder in /etc/xdg /usr/share/kde-settings/kde-profile/default/xdg "$HOME/.config/kdedefaults"; do
            [[ -s "$folder/$file" ]] && echo "$folder/$file: $(grep -cE '^[^#[]' "$folder/$file") valores"
        done
    done
}

# --------------------------------------------------------------------- the look

# setting NAME VALUE FILE GROUP KEY: a value ending in * is only the start.
setting() {
    local value
    value=$(kreadconfig6 --file "$3" --group "$4" --key "$5")
    echo "$3 [$4] $5 = $value"
    # shellcheck disable=SC2053  # the expected value is a pattern
    check "look-$1" test "$([[ "$value" == $2 ]] && echo same)" = same
}

step_look() {
    local time=$1 package colours windows shell
    case $time in
        dia) package=org.lucius.aurea colours=AureaDia ;;
        noche) package=org.lucius.aurea.noche colours=AureaNoche ;;
        *) echo "look: dia o noche"; return 1 ;;
    esac
    setting "theme-$time" "$package" kdeglobals KDE LookAndFeelPackage
    setting "colours-$time" "$colours" kdeglobals General ColorScheme
    setting "controls-$time" Union kdeglobals KDE widgetStyle
    setting "controls-style-$time" aurea kdeglobals KDE unionStyle
    setting "font-$time" 'Inter,*' kdeglobals General font
    setting "icons-$time" aurea kdeglobals Icons Theme
    setting "shell-$time" "aurea-$time" plasmarc Theme name
    setting "decoration-$time" "__aurorae__svg__lucius-$time" kwinrc org.kde.kdecoration2 theme
    setting "lights-$time" XIA kwinrc org.kde.kdecoration2 ButtonsOnLeft

    # And what the programs that draw the desktop say that they use.
    shell=$(plasma 'print(theme)')
    windows=$(answer org.kde.KWin /KWin org.kde.KWin supportInformation)
    echo "Plasma usa «$shell»"
    grep -E '^(KWin version|Qt Version|Compositing Type|OpenGL renderer string|OpenGL version string|Plugin|Theme|themeName|Scale|Geometry|Refresh Rate):' <<< "$windows"
    check "shell-in-use-$time" test "$shell" = "aurea-$time"
    check "controls-in-use-$time" grep -q LuciusCristalStyle "/proc/$(pgrep -u "$UID" -x plasmashell | head -n 1)/maps"
    check "decoration-in-use-$time" grep -q "__aurorae__svg__lucius-$time" <<< "$windows"
    [[ "$time" == dia ]] || return 0
    setting glass-blur 9 kwinrc Effect-blur BlurStrength
    check bars-of-glass test "$(plasma 'print(panels().map(panel => panel.opacity).join(" "))')" = "translucent translucent"
    check fonts-inter grep -qE '^Inter(,|$)' <<< "$(fc-match --format '%{family}' Inter)"
    check blur-loaded test "$(bus call org.kde.KWin /Effects org.kde.kwin.Effects isEffectLoaded s blur)" = "b true"
    for icon in org.kde.dolphin org.kde.konsole systemsettings user-trash go-previous folder; do
        file=$(kiconfinder6 "$icon" 2> /dev/null)
        echo "icono $icon: $file"
        check "icon-$icon" test "${file#/usr/share/icons/aurea/}" != "$file"
    done
    echo "Iconos de las aplicaciones y las preferencias que no son de Áurea:"
    sed -n 's/^Icon=//p' /usr/share/applications/*.desktop | sort -u | while read -r icon; do
        file=$(kiconfinder6 "$icon" 2> /dev/null)
        [[ "$file" == /usr/share/icons/aurea/* ]] || echo "  $icon: ${file:-no está}"
    done
}

# -------------------------------------------------------------------- the windows

# Files of somebody who makes things, to look at.
sample_files() {
    local folder="$HOME/Proyectos" file
    mkdir -p "$folder/Referencias" "$folder/Entregas" "$folder/Sonido"
    for file in "Aurora — montaje.mp4" "Aurora — mezcla final.wav" "Portada del sencillo.png" \
        "Guion — versión 4.html" sombreador.glsl Notas.txt copia.zip; do
        [[ -e "$folder/$file" ]] || head -c 20000 /dev/urandom > "$folder/$file"
    done
    printf 'Montar el vídeo del sencillo\nEnviar la portada\nLlamar al estudio\n' > "$folder/Notas.txt"
    cat > "$folder/script.py" << 'END'
"""Estrellas para la portada: cada una, con su brillo."""
import math
import random

ANCHO, ALTO = 1920, 1080
COLORES = {"oro": "#f0ba4a", "luz": "#eef1ff"}


class Estrella:
    def __init__(self, x: float, y: float, brillo: float = 0.5) -> None:
        self.x, self.y, self.brillo = x, y, brillo  # de 0 a 1

    def radio(self) -> float:
        return 1.5 + 3 * math.sqrt(self.brillo)


def cielo(cuantas: int):
    for _ in range(cuantas):
        if random.random() > 0.2:
            yield Estrella(random.uniform(0, ANCHO), random.uniform(0, ALTO))


print(f"{len(list(cielo(200)))} estrellas en oro {COLORES['oro']}")
END
}

# The application that a short name stands for, and where its window goes: x y width height.
application() {
    case $1 in
        arca) echo "org.kde.dolphin 190 90 1010 850" ;;
        arca-aro) echo "org.kde.dolphin 620 120 1000 780" ;;  # its side bar, on the ring of the sky
        arca-150) echo "org.kde.dolphin 150 50 980 560" ;;  # on a screen at 150 %
        ajustes) echo "systemsettings 940 190 860 770" ;;
        terminal) echo "org.kde.konsole 620 430 900 500" ;;  # half on arca, half on the wallpaper
        codigo) echo "org.kde.kwrite 620 130 900 780" ;;
        *) return 1 ;;
    esac
}

# tell_windows CLASS JAVASCRIPT: what KWin does with each «window» of an application.
tell_windows() {
    local script id
    script=$(mktemp --suffix=.js)
    cat > "$script" <<EOF
for (const window of workspace.windowList()) {
    if (window.normalWindow && window.resourceClass == "$1") {
        $2
    }
}
EOF
    id=$(bus call org.kde.KWin /Scripting org.kde.kwin.Scripting loadScript ss "$script" "tell-$1-$RANDOM" | cut -d' ' -f2)
    bus call org.kde.KWin "/Scripting/Script$id" org.kde.kwin.Script run > /dev/null
    sleep 1
    rm -f "$script"
}
place() { tell_windows "$1" "window.setMaximize(false, false); window.frameGeometry = { x: $2, y: $3, width: $4, height: $5 };"; }

step_maximize() {
    local id
    read -r id _ <<< "$(application "$1")"
    tell_windows "$id" "window.setMaximize(true, true);"
}

# The program (app) or the title of the window in use, as Uriel sees it.
in_use() {
    uriel screen --json 2> /dev/null | python3 -c '
import json, sys
print(next((w[sys.argv[1]] for w in json.load(sys.stdin)["windows"] if w["active"]), ""))' "$1" 2> /dev/null
}
program_is_active() { [[ "$(in_use app)" == "$1" ]]; }
title_is() { [[ "$(in_use title)" == "$1" ]]; }

step_open() {
    local name id place program
    sample_files
    for name in "$@"; do
        read -r id place <<< "$(application "$name")"
        program=${id##*.}
        case $name in
            arca*) launch dolphin "$HOME/Proyectos" ;;
            codigo) launch kwrite "$HOME/Proyectos/script.py" ;;
            *) launch "$program" ;;
        esac
        check "open-$name" within 60 program_is_active "$program"
        # shellcheck disable=SC2086  # four numbers
        place "$id" $place
    done
}

# Windows of the desktop's machinery, that nobody works in (docs/asistente/FORMATO-PANTALLA.md).
without_machinery() { ! grep -qE ' app="(plasma-keyboard|xwaylandvideobridge|uriel-bar)"' <<< "$1"; }

step_read() {
    local name id program text
    for name in "$@"; do
        read -r id _ <<< "$(application "$name")"
        program=${id##*.}
        text=$(uriel screen --compact 2>&1)
        echo "\$ uriel screen --compact # $program en la sesión: $(wc -l <<< "$text") líneas, $(wc -c <<< "$text") bytes"
        echo "$text"
        check "read-$name" test "$(wc -l <<< "$text")" -ge 10
        check "read-$name-in-front" grep -qE "^win [0-9]+ .*app=\"$program\".* active" <<< "$text"
        check "read-$name-only-people" without_machinery "$text"
    done
}

# The partitions of the system are not a place to go to, and the usual folders are. Without
# a name, the disk of the system is an empty line of the list.
step_places() {
    local text
    text=$(uriel screen --compact 2> /dev/null)
    grep -E '^ +[0-9]+ listitem' <<< "$text"
    check places-usual test "$(grep -cE ' listitem "(Carpeta personal|Descargas|Papelera)"' <<< "$text")" = 3
    check places-without-the-system test "$(grep -cE ' listitem( "(boot|root)")?$' <<< "$text")" = 0
    udevadm info --export-db | grep -E '^E: (DEVNAME|ID_FS_LABEL|ID_FS_TYPE|ID_PART_ENTRY_SCHEME|UDISKS_IGNORE)=' | grep -B4 'UDISKS_IGNORE'
}

window_says() { grep -qF -- "$1" <<< "$(uriel screen --compact 2> /dev/null)"; }

# The middle of an element, in the pixels of a screen drawn at SCALE, for a click of the mouse
# of the virtual machine (tests/vm/qmp.py). It prints «WHERE x y».
step_where() {
    uriel screen --json 2> /dev/null | python3 -c '
import json, sys
role, name, scale = sys.argv[1], sys.argv[2], float((sys.argv[3:] or ["1"])[0])
def find(node):
    if node["role"] == role and node.get("name") == name and "rect" in node:
        return node["rect"]
    return next(filter(None, map(find, node.get("children", []))), None)
place = find(json.load(sys.stdin)["active"])
print(role, name, place)
if place:
    x, y, width, height = place
    print("WHERE", round((x + width / 2) * scale), round((y + height / 2) * scale))' "$@"
}

step_opened() {
    check "click-opens-$1" within 10 title_is "$1 — Dolphin"
}

step_in-front() {
    local id
    read -r id _ <<< "$(application "$1")"
    check "in-front-$1" program_is_active "${id##*.}"
}

scale_is() { grep -qxE "Scale: $1(\.0+)?" <<< "$(answer org.kde.KWin /KWin org.kde.KWin supportInformation)"; }

step_scale() {
    kscreen-doctor "output.1.scale.$1" 2>&1 | tail -n 3
    check "scale-$1" within 15 scale_is "$1"
    sleep 4
}

step_about() {
    launch systemsettings kcm_about-distro
    check about-name within 30 window_says "LUCIUS $(sed -n 's/^VERSION_ID=//p' /etc/os-release)"
    check about-base window_says "basado en Fedora Linux"
}

# close [PROGRAM...]: all of them, unless it is told which ones.
step_close() {
    local program programs=("$@")
    (( $# )) || programs=(dolphin systemsettings konsole kwrite)
    for program in "${programs[@]}"; do
        pkill -u "$UID" -x "$program"
    done
    sleep 1
}

step_notify() {
    check notification bus call org.freedesktop.Notifications /org/freedesktop/Notifications \
        org.freedesktop.Notifications Notify 'susssasa{sv}i' Arca 0 org.kde.dolphin \
        "Copia terminada" "«Aurora — montaje.mp4» ya está en Entregas." 0 0 15000
}

lock_screen() { pgrep -u "$UID" -x kscreenlocker_g > /dev/null; }  # the kernel keeps 15 letters
no_lock_screen() { ! lock_screen; }

step_lock() {
    bus call org.freedesktop.ScreenSaver /ScreenSaver org.freedesktop.ScreenSaver Lock
    check lock-screen within 20 lock_screen
    sleep 3
}

step_unlock() {
    loginctl unlock-session "$(loginctl show-user "$UID" --property=Display --value)"
    check unlock within 20 no_lock_screen
}

# ------------------------------------------------------------------------- the bar

# D-Bus starts the bar when somebody calls it: this only looks.
bar_state() {
    local state
    state=$(bus --auto-start=no call "$bar" "$bar_path" org.freedesktop.DBus.Properties Get ss "$bar" State | cut -d'"' -f2)
    echo "${state:-absent}"
}
bar_is() { [[ "$(bar_state)" == "$1" ]]; }

step_shortcut() {
    local component=${bar//./_}_desktop
    check shortcut-registered grep -q "/component/$component" <<< "$(bus tree --list org.kde.kglobalaccel)"
    bus call org.kde.kglobalaccel "/component/$component" org.kde.kglobalaccel.Component allShortcutInfos | head -c 600
    echo
    check bar-not-running bar_is absent
}

step_bar() {
    check "bar-$1" within 15 bar_is "$1"
    echo "barra: $(bar_state)"
}

step_set() {
    uriel-bar --state "$1" ${2:+--level "$2"}
    step_bar "$1"
}

step_session-check() {
    pkill -u "$UID" -x uriel-bar
    within 10 bar_is absent
    timeout 180 python3 "$HOME/session_check.py" --software
    check bar-session test $? = 0
}

# ---------------------------------------------------------------------------- end

step_change() {
    local package=org.lucius.aurea
    [[ "$1" == dia ]] || package+=.$1
    plasma-apply-lookandfeel -a "$package"
    sleep 6
}

step_wallpaper() {
    check "wallpaper-$1" plasma-apply-wallpaperimage "/usr/share/wallpapers/$1"
    sleep 2
}

# Does KWin ask who takes a screenshot? 6.7 did, and in the source of 6.8.4 the question is gone. It is no
# requirement of LUCIUS: the answer goes to the report, for A2.5 and for what Custodio has to protect.
who_can_capture() {
    python3 - << 'END' || echo "Capturas: no se ha podido preguntar a KWin"
import os, threading, time
from gi.repository import Gio, GLib

bus = Gio.bus_get_sync(Gio.BusType.SESSION)
name, path = "org.kde.KWin.ScreenShot2", "/org/kde/KWin/ScreenShot2"
times = []
for _ in range(5):
    near, far = os.pipe()
    files = Gio.UnixFDList.new()
    handle = files.append(far)
    os.close(far)
    pieces = []
    def drain():
        while piece := os.read(near, 1 << 20):
            pieces.append(piece)
    start = time.monotonic()
    reader = threading.Thread(target=drain, daemon=True)
    reader.start()
    try:
        answer, _ = bus.call_with_unix_fd_list_sync(name, path, name, "CaptureActiveScreen", GLib.Variant("(a{sv}h)", ({}, handle)), None, 0, 10000, files)
    except GLib.Error as error:
        print("Capturas: KWin no deja a un programa cualquiera:", error.message)
        raise SystemExit
    del files
    reader.join(10)
    times.append(1000 * (time.monotonic() - start))
image = answer.unpack()[0]
print(f"Capturas: KWin deja a un programa cualquiera: {image['width']} x {image['height']}, {sum(map(len, pieces)) / 1e6:.1f} MB, en {sorted(times)[2]:.0f} ms, sin tarjeta gráfica")
END
}

step_health() {
    local unit restarts=0 count failed
    for unit in plasma-kwin_wayland plasma-plasmashell plasma-kded6 urield; do
        count=$(systemctl --user show --property=NRestarts --value "$unit.service")
        echo "$unit: $(systemctl --user is-active "$unit.service"), $count reinicios"
        restarts=$(( restarts + count ))
    done
    check nothing-restarted test "$restarts" = 0
    echo "Sonido: $(systemctl --user is-active pipewire wireplumber pipewire-pulse.socket | paste -sd' ')"
    check sound-services systemctl --user --quiet is-active pipewire wireplumber
    failed=$(systemctl --user --failed --no-legend --plain)
    echo "Unidades de usuario fallidas: ${failed:-ninguna}"
    while read -r unit _; do
        [[ -n "$unit" ]] && journalctl --user -b --no-pager -o short-monotonic -n 20 -u "$unit"
    done <<< "$failed"
    check no-failed-user-units test -z "$failed"
    # A mistake in one of our pieces of the panels is a line with its file.
    check applets-without-errors test "$(journalctl --user -b --no-pager -o cat | grep -cE 'plasmoids/org\.lucius\.')" = 0
    who_can_capture
    echo "-- Lo que dicen los programas sobre el tema"
    journalctl --user -b --no-pager -o cat | grep -iE 'aurea|lucius|union|aurorae|uriel-bar' | sort | uniq -c | sort -rn | head -n 40
}

step=$1
shift
enter_session || { echo "DESKTOP-CHECK $step-session fail"; exit 0; }
"step_$step" "$@"
