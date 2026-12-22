#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# The boot screen of LUCIUS (docs/diseno/TEMA.md): the first light comes out from behind the
# world while the system starts, and hides when it turns off. Plymouth draws it, with the
# plugin that Fedora uses.
#
# Plymouth starts in the initramfs, before the disk is there, so the theme has to be inside.
# The one of the base image is not made again: the theme goes at its end, where the kernel
# finds it too (tools/initramfs_add.py). What the base tested stays as it was. The kernel is
# asked for a graphical boot in image/system_files/usr/lib/bootc/kargs.d/.
#
# LUCIUS_ROOT and LUCIUS_CTX are only set by the tests (tests/image/).
set -euo pipefail
umask 022

root="${LUCIUS_ROOT:-}"
ctx="${LUCIUS_CTX:-/ctx}"
plymouth=usr/share/plymouth
defaults="$root/$plymouth/plymouthd.defaults"

fail() {
    echo "ERROR: $*" >&2
    exit 1
}

[[ -e "$root/usr/lib64/plymouth/two-step.so" ]] || fail "the two-step plugin of Plymouth is not in the image"
grep -q '^Theme=' "$defaults" || fail "$plymouth/plymouthd.defaults does not say which theme it uses"
inter="$(fc-match -f '%{file}' 'Inter:style=Regular')"
[[ "${inter##*/}" == Inter* && -e "$root$inter" ]] || fail "the font Inter is not in the image: $inter"
shopt -s nullglob
images=("$root"/usr/lib/modules/*/initramfs.img)
(( ${#images[@]} > 0 )) || fail "there is no initramfs in the image"

python3 -B "$ctx/tools/aurea_boot.py" "$root/$plymouth/themes/lucius"
# The signs of the keyboard that go with a password: its layout and the capital letters.
for picture in keyboard.png keymap-render.png capslock.png; do
    if [[ -e "$root/$plymouth/themes/spinner/$picture" ]]; then
        ln -sfn "../spinner/$picture" "$root/$plymouth/themes/lucius/$picture"
    fi
done
for file in "$defaults" "$root/etc/plymouth/plymouthd.conf"; do
    if [[ -e "$file" ]]; then
        sed -i 's/^Theme=.*/Theme=lucius/' "$file"
    fi
done

# There is no fontconfig that early: the text is written with the font of this name.
for image in "${images[@]}"; do
    python3 -B "$ctx/tools/initramfs_add.py" --root "$root/" "$image" \
        "$plymouth/plymouthd.defaults" "$plymouth/themes/lucius" "usr/share/fonts/Plymouth.ttf=${inter#/}"
done

echo "Boot screen installed: theme lucius, in ${#images[@]} initramfs"
