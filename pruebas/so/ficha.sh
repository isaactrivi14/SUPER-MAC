#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# What LUCIUS carries that matters for its speed, in plain text: the options of the kernel, the
# initramfs, the disk, the memory, what starts with the system and how long each thing took. It
# only looks. In the running system it goes next to the results; inside the image, which nobody
# has started, it leaves out what needs a running system.
#
# Usage: ficha.sh   (as root it also reads the memory of every process)
set -uo pipefail
export LC_ALL=C SYSTEMD_PAGER='' SYSTEMD_COLORS=0

section() { printf '\n== %s\n' "$*"; }
running() { [[ -d /run/systemd/system ]]; }
# show FILE…: its name and what it says, in one line.
show() {
    local file
    for file in "$@"; do
        [[ -r $file ]] && printf '%s: %s\n' "$file" "$(tr '\n' ' ' < "$file" 2> /dev/null)"
    done
}

section "Sistema"
show /usr/share/lucius/image-info.json
rpm -q kernel-core systemd plasma-workspace kwin mesa-vulkan-drivers qt6-qtbase btrfs-progs tuned scx-scheds 2>&1
rpm -qa --queryformat '%{NAME} %{VERSION}, ' 'libva*' 'intel-*' 'mesa*' 'igt*' 2>&1 # what decodes video and draws
echo
running && uname -a
show /proc/cmdline
grep -hs . /usr/lib/bootc/kargs.d/*.toml

section "Cómo están compilados los paquetes"
rpm -q --queryformat '%{NAME}: %{OPTFLAGS}\n' glibc kwin qt6-qtbase mesa-vulkan-drivers kernel-core

section "Opciones del núcleo"
for modules in /usr/lib/modules/*/; do
    echo "$modules"
    grep -E '^(# )?CONFIG_(HZ_[0-9]+|PREEMPT[A-Z_]*|SCHED_(CLASS_EXT|AUTOGROUP|CORE|MC_PRIO)|LRU_GEN[A-Z_]*|ZSWAP(_DEFAULT_ON)?|TRANSPARENT_HUGEPAGE[A-Z_]*|NTSYNC|IOSCHED_BFQ|MQ_IOSCHED_[A-Z]+|CPU_FREQ_DEFAULT_GOV_[A-Z]+|INIT_ON_[A-Z_]+|SLAB_[A-Z_]+|RANDOM_KMALLOC_CACHES|HARDENED_USERCOPY[A-Z_]*|DEBUG_LIST|LTO_[A-Z_]+|AUTOFDO_CLANG|PROPELLER_CLANG|CC_OPTIMIZE_FOR_[A-Z]+|CC_VERSION_TEXT|MODULE_COMPRESS_[A-Z]+|KERNEL_(ZSTD|XZ|GZIP)|RCU_LAZY|NO_HZ_FULL|X86_NATIVE_CPU|USB_(UAS|STORAGE)|BTRFS_FS)[ =]' \
        "$modules/config" 2> /dev/null
    ls -l "$modules/vmlinuz" "$modules/initramfs.img" 2> /dev/null

    section "Qué ocupa dentro del initramfs (MB sin comprimir)"
    lsinitrd "$modules/initramfs.img" 2> /dev/null | awk '
        $1 ~ /^-/ && $5 ~ /^[0-9]+$/ {
            name = $9; n = split(name, part, "/"); depth = (name ~ /firmware|modules|drivers/) ? 7 : 4
            key = part[1]; for (i = 2; i < n && i <= depth; i++) key = key "/" part[i]
            size[key] += $5; total += $5
        }
        END {
            printf "%9.1f total\n", total / 1048576
            for (key in size) if (size[key] > 1048576) printf "%9.1f %s\n", size[key] / 1048576, key
        }' | sort -rn | head -45
    lsinitrd -m "$modules/initramfs.img" 2> /dev/null | tr '\n' ' '
    echo
done
grep -hs . /usr/lib/dracut/dracut.conf.d/*.conf /etc/dracut.conf.d/*.conf | grep -v '^#'

section "Reglas de los discos"
grep -Hs 'scheduler' /usr/lib/udev/rules.d/*.rules /etc/udev/rules.d/*.rules
for queue in /sys/block/*/queue; do
    [[ -d ${queue%/queue}/device ]] || continue
    echo "-- ${queue%/queue} -> $(readlink -f "${queue%/queue}/device/driver" 2> /dev/null)"
    show "$queue"/{scheduler,rotational,nr_requests,read_ahead_kb,max_sectors_kb,wbt_lat_usec,write_cache,discard_max_bytes,rq_affinity,iostats}
done
for usb in /sys/bus/usb/drivers/{uas,usb-storage}/*:*; do
    [[ -e $usb ]] && echo "USB: ${usb%/*} a $(cat "$(readlink -f "$usb")/../speed") Mb/s, $(cat "$(readlink -f "$usb")/../power/control")"
done
running && findmnt --real --output TARGET,FSTYPE,OPTIONS
systemctl is-enabled fstrim.timer 2>&1 | sed 's/^/fstrim.timer: /'

section "Memoria"
grep -Hs . /usr/lib/systemd/zram-generator.conf /etc/systemd/zram-generator.conf /usr/lib/systemd/zram-generator.conf.d/*
grep -Hs . /usr/lib/sysctl.d/*.conf /etc/sysctl.d/*.conf /etc/sysctl.conf | grep -v ':#' | grep -v ':;'
if running; then
    cat /proc/swaps
    sysctl vm kernel.sched_autogroup_enabled kernel.numa_balancing net.ipv4.tcp_congestion_control net.core.default_qdisc 2> /dev/null
    show /sys/kernel/mm/lru_gen/enabled /sys/kernel/mm/transparent_hugepage/{enabled,defrag,shmem_enabled} \
        /sys/module/zswap/parameters/enabled
    free -m
fi

section "Procesador y energía"
running && show /sys/kernel/sched_ext/state /sys/devices/system/cpu/cpu0/cpufreq/{scaling_driver,scaling_governor,energy_performance_preference} \
    /sys/devices/system/clocksource/clocksource0/current_clocksource /sys/devices/system/cpu/vulnerabilities/*
running && [[ -r /sys/kernel/debug/sched/preempt ]] && show /sys/kernel/debug/sched/{preempt,base_slice_ns}
command -v tuned-adm > /dev/null && running && tuned-adm active 2>&1
grep -Hs . /etc/tuned/ppd.conf

section "Lo que arranca con el sistema"
systemctl list-unit-files --no-legend --state=enabled --type=service,socket,timer,path 2> /dev/null | awk '{ print $1 }' | tr '\n' ' '
echo
section "Lo que arranca con la sesión"
systemctl --global list-unit-files --no-legend --state=enabled 2> /dev/null | awk '{ print $1 }' | tr '\n' ' '
echo
for entry in /etc/xdg/autostart/*.desktop; do
    printf '%s: %s | %s\n' "${entry##*/}" "$(sed -n 's/^Exec=//p' "$entry" | head -1)" \
        "$(grep -E '^(OnlyShowIn|NotShowIn|X-KDE-autostart-condition|Hidden|X-systemd-skip)' "$entry" | tr '\n' ' ')"
done

running || exit 0

section "Tiempo de arranque"
systemd-analyze time 2>&1
systemd-analyze critical-chain --no-pager graphical.target 2>&1
systemd-analyze blame --no-pager 2>&1 | head -40
if [[ $EUID -ne 0 ]]; then
    section "Lo que esta persona guarda para ir más rápido"
    for cache in ~/.cache/fontconfig ~/.cache/*/qmlcache ~/.cache/ksycoca6* ~/.cache/icon-cache.kcache ~/.cache/plasma_theme_* ~/.cache/mesa_shader_cache* ~/.cache/union; do
        [[ -e $cache ]] && printf '%s: %s archivos, %s\n' "$cache" "$(find "$cache" -type f | wc -l)" "$(du -sh "$cache" | cut -f1)"
    done
    section "Tiempo de la sesión"
    systemd-analyze --user time 2>&1
    systemd-analyze --user critical-chain --no-pager 2>&1
    systemd-analyze --user blame --no-pager 2>&1 | head -30
fi

section "Memoria de cada proceso (MB propios, contando su parte de lo compartido)"
for rollup in /proc/[0-9]*/smaps_rollup; do
    pss="$(awk '$1 == "Pss:" { print $2 }' "$rollup" 2> /dev/null)"
    [[ -n $pss ]] && printf '%8.1f %s\n' "$(awk -v k="$pss" 'BEGIN { print k / 1024 }')" "$(cat "${rollup%/*}/comm" 2> /dev/null)"
done | sort -rn | head -45
exit 0
