#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# The lock screen always shows the night of LUCIUS (image/system_files/etc/xdg/kscreenlockerrc),
# but KDE draws its box and its button with the theme of the account, that by day is a light one.
# KDE's program goes to a folder of its own, and in its place there are two lines that give it the
# theme of the night (image/system_files/usr/share/lucius/noche/). The program is the same.
#
# LUCIUS_ROOT is only set by the tests (tests/image/).
set -euo pipefail
umask 022

root="${LUCIUS_ROOT:-}"
greeter=/usr/libexec/kscreenlocker_greet
real=/usr/libexec/lucius/kscreenlocker_greet

if [[ ! -x "$root$greeter" ]]; then
    echo "ERROR: $greeter is not in the image" >&2
    exit 1
fi
install -d -m 0755 "$root${real%/*}"
mv "$root$greeter" "$root$real"
cat > "$root$greeter" <<END
#!/usr/bin/sh
export XDG_CONFIG_DIRS="/usr/share/lucius/noche:\${XDG_CONFIG_DIRS:-/etc/xdg}"
exec $real "\$@"
END
chmod 0755 "$root$greeter"
echo "The lock screen has the theme of the night: $greeter starts $real"
