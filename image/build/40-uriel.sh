#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Installs Uriel, the LUCIUS assistant (docs/asistente/PLAN.md, phase A1): the
# urield user service, the uriel command, their systemd and D-Bus files and the
# default configuration. urield starts with every session, so that the model is
# warm before the first question, and the bus starts it if it is not running.
#
# The binaries come from the uriel-build stage of image/Containerfile, mounted
# at URIEL_BIN. LUCIUS_ROOT, LUCIUS_CTX and URIEL_BIN are set by the tests
# (tests/image/).
set -euo pipefail

root="${LUCIUS_ROOT:-}"
ctx="${LUCIUS_CTX:-/ctx}"
bin="${URIEL_BIN:-/uriel}"

for binary in urield uriel; do
    if [[ ! -x "$bin/$binary" ]]; then
        echo "ERROR: $bin/$binary is missing (built by the uriel-build stage of image/Containerfile)" >&2
        exit 1
    fi
done

install -D -m 0755 "$bin/urield" "$root/usr/libexec/urield"
install -D -m 0755 "$bin/uriel" "$root/usr/bin/uriel"
install -D -m 0644 "$ctx/services/urield/data/urield.service" \
    "$root/usr/lib/systemd/user/urield.service"
install -D -m 0644 "$ctx/services/urield/data/io.github.isaactrivi14.Uriel1.service" \
    "$root/usr/share/dbus-1/services/io.github.isaactrivi14.Uriel1.service"
install -D -m 0644 "$ctx/services/uriel-core/data/uriel.toml" "$root/usr/share/uriel/uriel.toml"

# Enabled for every user, from /usr: `systemctl --user mask urield.service` turns it off.
install -d -m 0755 "$root/usr/lib/systemd/user/default.target.wants"
ln -sfn ../urield.service "$root/usr/lib/systemd/user/default.target.wants/urield.service"

echo "Uriel installed: $("$root/usr/bin/uriel" --version)"
