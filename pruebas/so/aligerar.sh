#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Measures inside the image, without changing it, what some ideas of docs/rendimiento/PLAN.md are
# worth: a smaller initramfs, how long the libraries of the applications take, the modules of the
# kernel in another format and the work of the first start that could come already done.
# It prints the times of the computer that runs it: only their proportion means something.
#
# Usage: aligerar.sh   (as root, in a container of the image that is thrown away afterwards)
set -uo pipefail
export LC_ALL=C TIMEFORMAT='%R s'
work="$(mktemp -d /var/tmp/aligerar.XXXX)"
kernel="$(basename "$(find /usr/lib/modules -mindepth 1 -maxdepth 1 | head -1)")"
mkdir -p "$(readlink -f /root)" # it only exists in an installed system

section() { printf '\n== %s\n' "$*"; }
size() { stat --format=%s "$1" 2> /dev/null || echo 0; }

section "El initramfs, con menos cosas"
gpus="nouveau nova_core nova_drm amdgpu radeon"
try() {
    local name="$1" file="$work/$1.img" start=$SECONDS
    shift
    DRACUT_NO_XATTR=1 dracut --quiet --force --no-hostonly --reproducible --kver "$kernel" --tmpdir "$work" "$@" "$file" > "$work/$name.txt" 2>&1
    echo "$((SECONDS - start)) s en hacerlo" >> "$work/$name.txt"
}
# Two at a time: the first one is how the image makes it now.
try igual --add ostree &
try sin-otras-graficas --add ostree --omit-drivers "$gpus" &
wait
try sin-ninguna-grafica --add ostree --omit-drivers "$gpus i915 xe" &
try sin-llaves --add ostree --omit-drivers "$gpus" --omit "fido2 pkcs11 pcsc nss-softokn" &
wait
now="/usr/lib/modules/$kernel/initramfs.img"
for file in "$now" "$work"/{igual,sin-otras-graficas,sin-ninguna-grafica,sin-llaves}.img; do
    [[ -s $file ]] || { echo "${file##*/}: no salió"; tail -5 "${file%.img}.txt"; continue; }
    /usr/lib/dracut/skipcpio "$file" > "$work/rest" 2> /dev/null
    before=$EPOCHREALTIME
    bytes="$(zstd --decompress --stdout --quiet "$work/rest" | wc -c)"
    after=$EPOCHREALTIME
    awk -v name="${file##*/}" -v all="$(size "$file")" -v rest="$(size "$work/rest")" -v bytes="$bytes" -v time="$(awk -v a="$after" -v b="$before" 'BEGIN { print a - b }')" \
        'BEGIN { printf "%-26s %7.1f MB: %.1f del procesador sin comprimir y %.1f MB comprimidos, que son %.1f MB y tardan %.2f s en abrirse\n", name, all / 1e6, (all - rest) / 1e6, rest / 1e6, bytes / 1e6, time }'
done
grep -Hs 's en hacerlo' "$work"/*.txt | sed "s|$work/||"
echo "Lo que más ocupa sin las otras gráficas:"
lsinitrd "$work/sin-otras-graficas.img" 2> /dev/null | awk '$1 ~ /^-/ && $5 ~ /^[0-9]+$/ { print $5, $9 }' | sort -rn | head -25 | awk '{ printf "%7.1f MB %s\n", $1 / 1e6, $2 }'

section "Las bibliotecas de cada aplicación"
export QT_QPA_PLATFORM=offscreen HOME="$work/home" XDG_RUNTIME_DIR="$work/run"
mkdir -p "$HOME" "$XDG_RUNTIME_DIR"
for program in plasmashell dolphin konsole kwrite systemsettings; do
    path="$(command -v "$program")" || continue
    ldd "$path" 2> /dev/null | awk '$3 ~ /^\// { print $3 }' > "$work/libraries"
    total="$(xargs stat --dereference --format=%s < "$work/libraries" | awk '{ s += $1 } END { printf "%.0f", s / 1e6 }')"
    echo "-- $program: $(wc -l < "$work/libraries") bibliotecas, $total MB en disco"
    for _ in 1 2 3; do LD_DEBUG=statistics "$path" --version > "$work/statistics" 2>&1; done
    grep -E 'total startup time|time needed for relocation|number of relocations:|time needed to load|number of relative' "$work/statistics" | head -6 | sed 's/^ *[0-9]*:\s*/   /'
    time "$path" --version > /dev/null 2>&1
done
/usr/lib64/ld-linux-x86-64.so.2 --help 2> /dev/null | sed -n '/hwcaps/,$p'

section "Los módulos del núcleo: xz como ahora, o zstd"
mapfile -t modules < <(for name in i915 iwlwifi iwlmvm mac80211 btusb bluetooth snd_hda_intel snd_sof_pci_intel_icl uvcvideo xhci_pci uas nvme btrfs kvm_intel; do modprobe --set-version "$kernel" --show-depends "$name" 2> /dev/null; done | awk '$1 == "insmod" { print $2 }' | sort -u)
echo "${#modules[@]} módulos, los de un portátil corriente"
cat "${modules[@]}" > "$work/modules.xz"
for file in "${modules[@]}"; do xz --decompress --stdout "$file" > "$work/$(basename "$file" .xz)"; done
for file in "$work"/*.ko; do zstd --quiet -19 "$file" -o "$file.zst"; done
cat "$work"/*.ko.zst > "$work/modules.zst"
du --apparent-size --block-size=K "$work"/modules.{xz,zst} | sed "s|$work/||"
echo -n "xz: "; time xz --decompress --stdout "$work/modules.xz" > /dev/null
echo -n "zstd: "; time zstd --decompress --stdout --quiet "$work/modules.zst" > /dev/null

section "Lo que se hace en el primer arranque y podría venir hecho"
systemctl cat --no-pager fedora-atomic-desktop-mandb-update.service 2> /dev/null | grep -v '^#'
echo -n "mandb: "; time mandb --quiet > /dev/null 2>&1
du -sh /var/cache/man 2> /dev/null
echo "Servicios que miran si el sistema ha cambiado: $(grep -ls 'ConditionNeedsUpdate' /usr/lib/systemd/system/*.service | xargs -n1 basename | tr '\n' ' ')"
echo "Servicios que esperan a la red: $(grep -lsE '^(After|Wants|Requires)=.*network-online' /usr/lib/systemd/system/*.service | xargs -n1 basename | tr '\n' ' ')"

section "La letra"
find /usr/lib/fontconfig/cache -type f 2> /dev/null | wc -l
echo -n "fc-list, la primera vez: "; time fc-list > /dev/null
echo -n "y la segunda: "; time fc-list > /dev/null
echo "Cachés que ha tenido que hacer en la carpeta de la persona: $(find "$HOME" -name '*.cache-*' | wc -l)"

section "Perfiles de energía de TuneD"
for profile in balanced balanced-battery throughput-performance powersave desktop latency-performance; do
    file="$(find /usr/lib/tuned -path "*/$profile/tuned.conf" | head -1)"
    [[ -n $file ]] && { echo "-- $file"; grep -vE '^\s*(#|$)' "$file"; }
done

section "El arranque"
rpm -q grub2-efi-x64 shim-x64 systemd-boot-unsigned bootupd 2>&1
grep -Hs . /usr/lib/bootupd/grub2-static/{grub-static-pre.cfg,configs.d/*.cfg} | grep -E 'timeout|serial|bli|terminal' | head
rm -rf "$work"
