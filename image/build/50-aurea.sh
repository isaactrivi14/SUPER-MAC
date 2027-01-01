#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Installs Áurea in the image by consuming the KDE package that already
# lives in main at design/aurea/kde/ (Tina's canon, PR #37). This script
# is integration only: it does not generate a second theme, copy token
# values by hand or download anything. The v0 generator that used to
# live in tools/aurea_kde.py was retired when the canon landed in main,
# so there is exactly one Áurea route.
#
# The build stops before installing anything if the package is missing
# or if its own verifier / contrast gate fails: an image whose text
# does not meet WCAG 2.2 AA (worst-case backdrop included) must not
# ship. LUCIUS_ROOT and LUCIUS_CTX are set by the tests (tests/image/).
set -euo pipefail

root="${LUCIUS_ROOT:-}"
ctx="${LUCIUS_CTX:-/ctx}"
kde="$ctx/design/aurea/kde"

# Preflight of the complete package, before install.sh copies anything:
# every tree the installer copies must be present for the three
# variants, so a partial package cannot leave a partial installation.
for required in \
    "$kde/install.sh" \
    "$kde/verificar.py" \
    "$kde/puerta_contraste.py" \
    "$kde/tokens/aurea-v1.json"; do
    if [[ ! -f "$required" ]]; then
        echo "ERROR: $required is missing (Áurea KDE package is required)" >&2
        exit 1
    fi
done
for variant in dia noche esencial; do
    case "$variant" in
        dia) scheme=AureaDia ;;
        noche) scheme=AureaNoche ;;
        esencial) scheme=AureaEsencial ;;
    esac
    for required in \
        "$kde/color-schemes/$scheme.colors" \
        "$kde/plasma/desktoptheme/aurea-$variant/metadata.json" \
        "$kde/plasma/desktoptheme/aurea-$variant/colors" \
        "$kde/plasma/desktoptheme/aurea-$variant/widgets/panel-background.svg" \
        "$kde/plasma/desktoptheme/aurea-$variant/dialogs/background.svg" \
        "$kde/plasma/look-and-feel/org.lucius.aurea.$variant/metadata.json" \
        "$kde/plasma/look-and-feel/org.lucius.aurea.$variant/contents/defaults" \
        "$kde/plasma/look-and-feel/org.lucius.aurea.$variant/contents/splash/Splash.qml" \
        "$kde/wallpapers/aurea-cielo-$variant/metadata.json" \
        "$kde/wallpapers/aurea-cielo-$variant/contents/images/1920x1080.svg" \
        "$kde/sddm/themes/aurea-$variant/metadata.desktop" \
        "$kde/sddm/themes/aurea-$variant/Main.qml" \
        "$kde/sddm/themes/aurea-$variant/theme.conf"; do
        if [[ ! -f "$required" ]]; then
            echo "ERROR: $required is missing (Áurea KDE package is required)" >&2
            exit 1
        fi
    done
done

if ! command -v python3 >/dev/null 2>&1; then
    echo "ERROR: python3 is required to verify the Áurea KDE package" >&2
    exit 1
fi

# Canon gates first: no AA, no theme, no image. Both checks read the
# generated files of the package, not a copy made here.
python3 "$kde/verificar.py"
python3 "$kde/puerta_contraste.py"

# Standard DESTDIR/PREFIX semantics of the package installer: with an
# empty root this installs into /usr/share of the image being built.
DESTDIR="$root" sh "$kde/install.sh" --prefix /usr

# Defaults for new users only (/etc/skel): mirror the complete Día
# defaults of the package (Cielo, scheme, Breeze, blur, splash), read
# from its own defaults file so the canon stays the single source and
# nothing is copied by hand here. Existing users are untouched.
install -d -m 0755 "$root/etc/skel/.config"
LUCIUS_AUREA_DEFAULTS="$kde/plasma/look-and-feel/org.lucius.aurea.dia/contents/defaults" \
LUCIUS_SKEL_CONFIG="$root/etc/skel/.config" \
python3 - <<'PY'
import os
from pathlib import Path

defaults = Path(os.environ["LUCIUS_AUREA_DEFAULTS"]).read_text(encoding="utf-8")
config = Path(os.environ["LUCIUS_SKEL_CONFIG"])
files: dict[str, list[str]] = {}
target = None
for raw in defaults.splitlines():
    line = raw.strip()
    if not line:
        continue
    if line.startswith("[") and line.endswith("]"):
        parts = line[1:-1].split("][")
        if parts == ["Wallpaper"]:
            # Plasma wallpaper of the desktop containment.
            name = "plasma-org.kde.plasma.desktop-appletsrc"
            section = "Containments][1][Wallpaper][org.kde.image][General"
        elif len(parts) == 2:
            name, section = parts
        else:
            raise SystemExit(f"defaults no reconocido: {line}")
        target = files.setdefault(name, [])
        target.append(f"[{section}]")
    elif "=" in line and target is not None:
        target.append(line)
    else:
        raise SystemExit(f"defaults no reconocido: {line}")
# Integration choice on top of the mirrored defaults: which
# look-and-feel package new users start with.
kdeglobals = files.setdefault("kdeglobals", [])
if "[KDE]" not in kdeglobals:
    kdeglobals.append("[KDE]")
kdeglobals.append("LookAndFeelPackage=org.lucius.aurea.dia")
for name, lines in files.items():
    (config / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
PY

# SDDM themes (aurea-dia/noche/esencial) are installed, but the greeter
# is not switched yet: the canon default login is Noche, and activating
# it is a separate step after verifying boot and login in a VM. A
# broken greeter can lock users out, so this stays commented.
install -d -m 0755 "$root/etc/sddm.conf.d"
cat > "$root/etc/sddm.conf.d/10-lucius-aurea.conf" <<'EOF'
[Theme]
# Current=aurea-noche
EOF

echo "Áurea KDE package installed (canon in design/aurea/kde; SDDM present, not yet default)"
