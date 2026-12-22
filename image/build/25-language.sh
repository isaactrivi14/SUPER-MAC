#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# LUCIUS starts in Spanish. The first-boot wizard asks for the language and writes
# /etc/locale.conf again, so this is what is seen until then, the wizard included.
#
# LUCIUS_ROOT is only set by the tests (tests/image/).
set -euo pipefail

root="${LUCIUS_ROOT:-}"
language=es_ES

if ! grep -qixF "$language.utf8" <<< "$(locale -a)"; then
    echo "ERROR: the base image does not have the locale $language.UTF-8" >&2
    exit 1
fi
echo "LANG=$language.UTF-8" > "$root/etc/locale.conf"
chmod 0644 "$root/etc/locale.conf"
echo "Language: $(cat "$root/etc/locale.conf")"
