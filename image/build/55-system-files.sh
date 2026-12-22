#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Installs image/system_files/: each file goes to the same place in the image.
#
#   etc/xdg/                      what a new account starts with; KDE reads it
#   etc/skel/                     what every new account gets a copy of. The list of places
#                                 only hides the disk of the system, which has no name; the
#                                 file manager adds the rest the first time that it opens
#   usr/lib/bootc/kargs.d/        how the kernel starts
#   usr/lib/plasmalogin/          the picture of the login screen
#   usr/lib/udev/rules.d/         the disks that the file manager leaves out
#
# LUCIUS_ROOT and LUCIUS_CTX are only set by the tests (tests/image/).
set -euo pipefail
umask 022

root="${LUCIUS_ROOT:-}"
files="${LUCIUS_CTX:-/ctx}/image/system_files"

count=0
while IFS= read -r -d '' file; do
    name="${file#"$files"}"
    target="$root$name"
    install -d -m 0755 "${target%/*}"
    if [[ -s "$target" && "$name" == /etc/xdg/* ]]; then
        # KDE joins the groups that a file repeats, and the last value wins.
        echo "$name is also in the base image: added at the end"
        echo >> "$target"
    elif [[ -e "$target" ]]; then
        echo "ERROR: $name is also in the base image" >&2
        exit 1
    fi
    cat "$file" >> "$target"
    chmod 0644 "$target"
    count=$(( count + 1 ))
done < <(find -L "$files" -type f -print0 | sort -z)
(( count > 0 )) || { echo "ERROR: there is nothing in $files" >&2; exit 1; }
echo "System files installed: $count"
