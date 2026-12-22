#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Boot test for a LUCIUS image (Phase 1, acceptance criterion CA2).
#
# 1. Adds a test-only layer to the image (SSH and sudo for a throwaway user).
# 2. Builds a qcow2 disk with bootc-image-builder.
# 3. Boots it in QEMU with UEFI firmware, with KVM when available.
# 4. Logs in over SSH with a throwaway key and checks that systemd finishes
#    booting, that there are no failed units and that graphical.target is active.
# 5. Checks Uriel (tests/vm/uriel-checks.sh) against a fake model server on the
#    host (services/tests/fake_openai.py), which the VM reaches at 10.0.2.2.
# 6. Looks at what a new computer shows: the boot screen (tests/vm/boot_screen.py), the
#    first-boot wizard, where it chooses the night, and the login screen.
# 7. Enters the first session of a new account and takes a tour of the desktop: the theme,
#    some applications and Uriel's bar (tests/vm/desktop-tour.sh and desktop-checks.sh).
# 8. Saves report.txt, serial.log and the pictures of the screen in OUTPUT_DIR.
#
# Runs on Linux as root, with podman, qemu-system-x86_64, OVMF, ssh and python3; with
# cwebp the pictures are WebP instead of PNG.
# Usage: sudo tests/vm/boot-test.sh IMAGE OUTPUT_DIR
#   IMAGE       a bootc image in root's container storage, e.g. localhost/lucius:ci
#   OUTPUT_DIR  where the results are written
# Optional environment: WORK_DIR, BIB_IMAGE, VM_CPUS, VM_MEMORY_MB, SSH_PORT.
set -euo pipefail

image="${1:?usage: boot-test.sh IMAGE OUTPUT_DIR}"
out="${2:?usage: boot-test.sh IMAGE OUTPUT_DIR}"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo="$(cd "$here/../.." && pwd)"
work="$(mktemp -d "${WORK_DIR:-/var/tmp}/boot-test.XXXXXX")"
bib_image="${BIB_IMAGE:-quay.io/centos-bootc/bootc-image-builder:latest}"
# By default the VM gets all CPUs but one (2 to 4) and 4 GB of RAM, or less
# on small hosts, so that the host keeps about 2.5 GB.
host_cpus="$(nproc)"
host_memory_mb="$(awk '/^MemTotal:/ { print int($2 / 1024) }' /proc/meminfo)"
default_cpus=$(( host_cpus > 5 ? 4 : (host_cpus > 2 ? host_cpus - 1 : 2) ))
default_memory_mb=$(( host_memory_mb - 2560 ))
(( default_memory_mb <= 4096 )) || default_memory_mb=4096
(( default_memory_mb >= 2048 )) || default_memory_mb=2048
cpus="${VM_CPUS:-$default_cpus}"
memory_mb="${VM_MEMORY_MB:-$default_memory_mb}"
ssh_port="${SSH_PORT:-2222}"
user=tester
newcomer=newcomer  # the new account that uses the desktop
test_image=localhost/lucius-boot-test:latest

mkdir -p "$out"
report="$out/report.txt"
: > "$report"
qemu_pid=""
fake_pid=""
watch_pid=""

log() { printf '%s\n' "$*" | tee -a "$report"; }
section() { printf '\n== %s\n' "$*" >> "$report"; }
elapsed() { echo $(( $(date +%s) - $1 )); }

cleanup() {
    if [[ -n "$qemu_pid" ]] && kill -0 "$qemu_pid" 2> /dev/null; then
        kill "$qemu_pid" 2> /dev/null || true
    fi
    if [[ -n "$fake_pid$watch_pid" ]]; then
        # shellcheck disable=SC2086  # one or two numbers
        kill $fake_pid $watch_pid 2> /dev/null || true
    fi
    rm -rf "$work"
    chmod -R a+rX "$out" 2> /dev/null || true
}
trap cleanup EXIT

find_file() {
    local candidate
    for candidate in "$@"; do
        if [[ -f "$candidate" ]]; then
            echo "$candidate"
            return 0
        fi
    done
    return 1
}

# ------------------------------------------------------------------ disk image
log "Imagen: $image"
start=$(date +%s)
ssh-keygen -q -t ed25519 -N '' -C boot-test -f "$work/id_ed25519"
podman build --quiet --build-arg BASE_IMAGE="$image" --tag "$test_image" \
    --file "$here/Containerfile" "$here" > /dev/null

cat > "$work/config.toml" <<EOF
[[customizations.user]]
name = "$user"
key = "$(cat "$work/id_ed25519.pub")"
groups = ["wheel"]

[[customizations.user]]
name = "$newcomer"
key = "$(cat "$work/id_ed25519.pub")"

# With a serial console Plymouth writes there, and draws nothing.
[customizations.kernel]
append = "console=tty0 console=ttyS0,115200n8 plymouth.ignore-serial-consoles"
EOF

mkdir -p "$work/output"
podman run --rm --privileged --pull=newer \
    --security-opt label=type:unconfined_t \
    -v "$work/config.toml:/config.toml:ro" \
    -v "$work/output:/output" \
    -v /var/lib/containers/storage:/var/lib/containers/storage \
    "$bib_image" --type qcow2 --rootfs btrfs "$test_image"
disk="$work/output/qcow2/disk.qcow2"
[[ -f "$disk" ]] || { log "ERROR: bootc-image-builder no generó $disk"; exit 1; }
log "Disco qcow2 creado en $(elapsed "$start") s ($(du -h "$disk" | cut -f1) en disco)"

# -------------------------------------------------------------------- boot VM
ovmf_code="$(find_file /usr/share/OVMF/OVMF_CODE_4M.fd /usr/share/OVMF/OVMF_CODE.fd \
    /usr/share/edk2/ovmf/OVMF_CODE.fd)" || { log "ERROR: no se encuentra OVMF"; exit 1; }
ovmf_vars="$(find_file /usr/share/OVMF/OVMF_VARS_4M.fd /usr/share/OVMF/OVMF_VARS.fd \
    /usr/share/edk2/ovmf/OVMF_VARS.fd)" || { log "ERROR: no se encuentra OVMF_VARS"; exit 1; }
cp "$ovmf_vars" "$work/OVMF_VARS.fd"

if [[ -r /dev/kvm && -w /dev/kvm ]]; then
    accel=kvm cpu=host wait_minutes=20
else
    accel=tcg cpu=max wait_minutes=60
fi
log "Máquina virtual: UEFI, aceleración $accel, $cpus CPU, $memory_mb MB de RAM"

start=$(date +%s)
qemu-system-x86_64 \
    -name lucius-boot-test \
    -machine q35,accel="$accel" -cpu "$cpu" -smp "$cpus" -m "$memory_mb" \
    -drive if=pflash,format=raw,readonly=on,file="$ovmf_code" \
    -drive if=pflash,format=raw,file="$work/OVMF_VARS.fd" \
    -drive file="$disk",if=virtio,format=qcow2 \
    -netdev user,id=net0,hostfwd=tcp:127.0.0.1:"$ssh_port"-:22 \
    -device virtio-net-pci,netdev=net0 \
    -device virtio-vga,xres=1920,yres=1080 \
    -device virtio-tablet-pci \
    -display none \
    -serial file:"$out/serial.log" \
    -qmp unix:"$work/qmp.sock",server=on,wait=off \
    -pidfile "$work/qemu.pid" -daemonize
qemu_pid="$(cat "$work/qemu.pid")"
python3 "$here/boot_screen.py" "$work/qmp.sock" "$work" arranque 240 > "$work/arranque.txt" 2>&1 &
watch_pid=$!

ssh_opts=(-i "$work/id_ed25519" -p "$ssh_port" -o BatchMode=yes -o ConnectTimeout=10
    -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR)
# Runs a command line inside the VM; it is expanded there, not here.
# shellcheck disable=SC2029
vm() { ssh "${ssh_opts[@]}" "$user@127.0.0.1" "$@"; }

deadline=$(( start + wait_minutes * 60 ))
until vm true 2> /dev/null; do
    if ! kill -0 "$qemu_pid" 2> /dev/null; then
        log "ERROR: QEMU se cerró antes de que la máquina virtual respondiera"
        exit 1
    fi
    if (( $(date +%s) > deadline )); then
        log "ERROR: la máquina virtual no respondió por SSH en $wait_minutes minutos"
        tail -n 40 "$out/serial.log" | tee -a "$report" || true
        exit 1
    fi
    sleep 10
done
log "SSH disponible a los $(elapsed "$start") s del encendido"

# --------------------------------------------------------------------- checks
state="$(vm 'timeout 900 systemctl is-system-running --wait' 2> /dev/null || true)"
failed="$(vm 'systemctl --failed --no-legend --plain' 2> /dev/null || true)"
graphical="$(vm 'systemctl is-active graphical.target' 2> /dev/null || true)"
display_manager="$(vm 'systemctl show --property=Id --value display-manager.service' 2> /dev/null || true)"
log "Arranque terminado a los $(elapsed "$start") s: estado «$state», graphical.target «$graphical»"
log "Gestor de inicio de sesión: ${display_manager:-ninguno}"

section "Unidades fallidas"
echo "${failed:-ninguna}" >> "$report"
# The journal of each failed unit, so that the cause is in the report itself.
while read -r unit _; do
    [[ -n "$unit" ]] || continue
    printf '\n-- journalctl -u %s\n' "$unit" >> "$report"
    vm "sudo journalctl -b --no-pager -o short-monotonic -n 40 -u '$unit'" >> "$report" 2>&1 || true
done <<< "$failed"

section "Sistema"
# shellcheck disable=SC2016  # $PRETTY_NAME is expanded inside the VM
vm 'cat /usr/share/lucius/image-info.json /etc/locale.conf; . /etc/os-release; echo "$PRETTY_NAME"; uname -r' \
    >> "$report" 2>&1 || true
vm "LC_ALL=C lscpu | grep -E '^(Vendor ID|Model name|Hypervisor vendor|Virtualization type):'" \
    >> "$report" 2>&1 || true

section "Paquetes"
vm "rpm -q --queryformat '%{NAME} %{VERSION}-%{RELEASE}\n' kernel plasma-workspace kwin \
    plasma-login-manager plasma-setup plasma-welcome mesa-dri-drivers bootc podman \
    aurorae layer-shell-qt qt6-qtbase qt6-qtimageformats rsms-inter-fonts jetbrains-mono-fonts \
    kde-settings kdeconnectd krdp firewalld; \
    echo \"Union: \$(rpm -qf /usr/lib64/qt6/plugins/styles/UnionWidgetsStyle.so)\"" >> "$report" 2>&1 || true

section "bootc status"
vm 'sudo bootc status' >> "$report" 2>&1 || true

section "Tiempo de arranque"
vm 'systemd-analyze; systemd-analyze blame | head -n 15' >> "$report" 2>&1 || true

section "Memoria (MB)"
vm 'free -m' >> "$report" 2>&1 || true

# ---------------------------------------------------------------------- Uriel
# The fake model server listens on the host's loopback; QEMU user networking
# takes the VM's connections to 10.0.2.2 there.
python3 "$repo/services/tests/fake_openai.py" --host 127.0.0.1 --port 0 \
    --port-file "$work/fake-port" --log "$out/uriel-requests.jsonl" > /dev/null 2>&1 &
fake_pid=$!
for _ in $(seq 1 50); do
    [[ -s "$work/fake-port" ]] && break
    sleep 0.2
done
uriel_checks=""
if [[ -s "$work/fake-port" ]]; then
    fake_port="$(cat "$work/fake-port")"
    uriel_checks="$(vm "FAKE_PORT=$fake_port bash -s" < "$here/uriel-checks.sh" 2>&1 || true)"
else
    log "ERROR: el servidor de modelos de prueba no arrancó"
fi
uriel_total="$(grep -c '^URIEL-CHECK ' <<< "$uriel_checks" || true)"
uriel_failed="$(grep '^URIEL-CHECK .* fail$' <<< "$uriel_checks" | awk '{print $2}' | paste -sd ' ' - || true)"
uriel_stats="$(grep -m 1 '^— local' <<< "$uriel_checks" || true)"
log "Uriel: $(( uriel_total - $(wc -w <<< "$uriel_failed") )) de $uriel_total comprobaciones bien${uriel_failed:+ (fallan: $uriel_failed)}"
section "Uriel"
echo "${uriel_checks:-sin salida}" >> "$report"

# -------------------------------------------------------------------- desktop
pictures=0
# keep NAME FILE: one more picture for the results.
keep() {
    local file
    pictures=$(( pictures + 1 ))
    file="$out/$(printf '%02d' "$pictures")-$1"
    if command -v cwebp > /dev/null && cwebp -quiet -q 90 "$2" -o "$file.webp"; then
        rm "$2"
    else
        mv "$2" "$file.png"
    fi
}
shoot() {
    sleep "${2:-3}"
    if python3 "$here/qmp.py" "$work/qmp.sock" screenshot "$work/shot.png"; then
        keep "$1" "$work/shot.png"
    else
        log "AVISO: no se pudo hacer la captura «$1»"
    fi
}
# watched NAME: what boot_screen.py saw, and its pictures.
watched() {
    local picture
    cat "$work/$1.txt" >> "$work/desktop.txt"
    log "Pantalla de $1: $(sed -n "s/^BOOT-SCREEN $1: //p" "$work/$1.txt")"
    for picture in "$work/$1"-[12].png; do
        [[ -f "$picture" ]] && keep "$(basename "$picture" .png)" "$picture"
    done
    return 0
}
check() {
    local name=$1 result=fail
    shift
    "$@" > /dev/null 2>&1 && result=ok
    echo "DESKTOP-CHECK $name $result" >> "$work/desktop.txt"
}
# dark NAME: what is on the screen now is the night, and not the day.
dark() {
    local brightness
    brightness="$(python3 "$here/qmp.py" "$work/qmp.sock" brightness)" || brightness=255
    echo "$1: brillo $brightness de 255" >> "$work/desktop.txt"
    check "$1" test "$brightness" -lt 150
}
keys() { python3 "$here/qmp.py" "$work/qmp.sock" "$@" || log "AVISO: no se pudo usar el teclado: $*"; }
# shellcheck disable=SC2029
as_newcomer() { ssh "${ssh_opts[@]}" "$newcomer@127.0.0.1" "$@"; }
desktop() {
    printf '\n-- desktop-checks.sh %s\n' "$*"
    as_newcomer "bash -s -- $*" < "$here/desktop-checks.sh" 2>&1 || true
}
# The login manager reads its settings when it starts.
enter_screen() {
    vm 'sudo systemctl reset-failed display-manager.service; sudo systemctl restart display-manager.service' || true
}
vm_within() {
    local end=$(( $(date +%s) + $1 ))
    until vm "$2" > /dev/null 2>&1; do
        (( $(date +%s) < end )) || return 1
        sleep 2
    done
}

# What a new computer shows first. The boot screen is over long before SSH answers.
check boot-screen wait "$watch_pid"
watch_pid=""
watched arranque
check boot-is-graphical vm 'grep -w rhgb /proc/cmdline | grep -w quiet'

# KDE's first-boot wizard has the screen until somebody finishes it. Its first page has a
# button, and the next ones the button of the corner; the third page is ours: Day and Night.
check wizard-running vm_within 120 'pgrep -u plasma-setup -x plasma-setup'
shoot asistente-bienvenida 12
keys press ret
sleep 3
keys click 1276 888
sleep 2
keys click 1276 888
shoot asistente-dia
keys click 1110 500
shoot asistente-noche 6
check wizard-night vm 'sudo grep -x LookAndFeelPackage=org.lucius.aurea.noche /run/plasma-setup/.config/kdeglobals'

vm 'sudo touch /etc/plasma-setup-done; sudo rm -f /etc/plasmalogin.conf.d/99-plasma-setup.conf' || true
enter_screen
vm_within 60 'pgrep -f "[p]lasma-login-greeter"' || log "AVISO: no aparece la pantalla de inicio de sesión"
shoot inicio-de-sesion 20
dark login-night
# With a key, the clock leaves its place to the account and its password.
keys press shift
shoot inicio-de-sesion-cuenta

vm "sudo mkdir -p /etc/plasmalogin.conf.d; printf '[Autologin]\nUser=$newcomer\nSession=plasma\n' \
    | sudo tee /etc/plasmalogin.conf.d/50-boot-test.conf" > /dev/null || true
start=$(date +%s)
enter_screen
if vm_within 180 "pgrep -u $newcomer -x plasmashell"; then
    log "Sesión nueva: plasmashell en marcha a los $(elapsed "$start") s de entrar"
    as_newcomer 'cat > session_check.py' < "$repo/shell/uriel/tests/session_check.py" || true
    # shellcheck source=tests/vm/desktop-tour.sh
    source "$here/desktop-tour.sh"
    desktop_tour >> "$work/desktop.txt" 2>&1 || true
else
    log "ERROR: la cuenta nueva no llega al escritorio"
    check first-session false
    vm 'sudo journalctl -b --no-pager -o short-monotonic -n 80 -u display-manager.service' >> "$work/desktop.txt" 2>&1 || true
fi

section "Memoria al terminar, con el escritorio abierto (MB)"
vm 'free -m' >> "$report" 2>&1 || true
section "Programas que se han cerrado con un error"
# shellcheck disable=SC2016  # expanded inside the VM
crashes="$(vm 'sudo coredumpctl list --no-pager --no-legend | while read -r _ day time _ pid uid _ what; do
    echo "$day $time $(id -nu "$uid") $pid $what"; done' 2> /dev/null || true)"
echo "${crashes:-ninguno}" >> "$report"

# It turns off with the same screen, backwards. In a machine without discs to wait for, that
# can take less than what there is between two looks, so it is not a condition.
python3 "$here/boot_screen.py" "$work/qmp.sock" "$work" apagado 60 > "$work/apagado.txt" 2>&1 &
watch_pid=$!
vm 'sudo systemctl poweroff' > /dev/null 2>&1 || true
wait "$watch_pid" || true
watch_pid=""
watched apagado
for _ in $(seq 1 30); do
    kill -0 "$qemu_pid" 2> /dev/null || break
    sleep 2
done

desktop_checks="$(cat "$work/desktop.txt")"
desktop_total="$(grep -c '^DESKTOP-CHECK ' <<< "$desktop_checks" || true)"
desktop_failed="$(grep '^DESKTOP-CHECK .* fail$' <<< "$desktop_checks" | awk '{print $2}' | paste -sd ' ' - || true)"
log "Escritorio: $(( desktop_total - $(wc -w <<< "$desktop_failed") )) de $desktop_total comprobaciones bien${desktop_failed:+ (fallan: $desktop_failed)}"
log "Capturas: $pictures"
section "Escritorio"
echo "${desktop_checks:-sin salida}" >> "$report"

# -------------------------------------------------------------------- verdict
ok=true
[[ "$state" == "running" ]] || ok=false
[[ -z "$failed" ]] || ok=false
[[ "$graphical" == "active" ]] || ok=false
(( uriel_total > 0 )) || ok=false
[[ -z "$uriel_failed" ]] || ok=false
(( desktop_total > 0 )) || ok=false
[[ -z "$desktop_failed" ]] || ok=false

if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
    {
        echo "### Prueba de arranque en máquina virtual"
        echo
        echo "| Comprobación | Resultado |"
        echo "|---|---|"
        echo "| Aceleración | $accel |"
        echo "| Estado de systemd | ${state:-sin respuesta} |"
        echo "| graphical.target | ${graphical:-sin respuesta} |"
        echo "| Unidades fallidas | $(if [[ -z "$failed" ]]; then echo ninguna; else echo "$failed" | wc -l; fi) |"
        echo "| Gestor de inicio de sesión | ${display_manager:-ninguno} |"
        echo "| Uriel (servidor de prueba, coste 0) | $(( uriel_total - $(wc -w <<< "$uriel_failed") )) de $uriel_total bien${uriel_failed:+; fallan: $uriel_failed} |"
        echo "| Uriel, medidas | ${uriel_stats:-sin datos} |"
        echo "| Primer arranque y escritorio de una cuenta nueva | $(( desktop_total - $(wc -w <<< "$desktop_failed") )) de $desktop_total bien${desktop_failed:+; fallan: $desktop_failed} |"
        echo
    } >> "$GITHUB_STEP_SUMMARY"
fi

if $ok; then
    log "RESULTADO: la imagen arranca sin unidades fallidas, una cuenta nueva llega al escritorio de LUCIUS y Uriel responde"
else
    log "RESULTADO: FALLO"
    [[ -z "$failed" ]] || log "Unidades fallidas: $failed"
    [[ -z "$uriel_failed" ]] || log "Comprobaciones de Uriel fallidas: $uriel_failed"
    [[ -z "$desktop_failed" ]] || log "Comprobaciones del escritorio fallidas: $desktop_failed"
    exit 1
fi
