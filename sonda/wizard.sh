#!/bin/bash
# KDE's first-boot wizard as an ordinary program, on the screen of the runner.
export HOME=/root/sonda XDG_RUNTIME_DIR=/run/sonda LANG=es_ES.UTF-8 QT_QPA_PLATFORM=xcb LIBGL_ALWAYS_SOFTWARE=1
export XDG_CURRENT_DESKTOP=KDE KDE_FULL_SESSION=true KDE_SESSION_VERSION=6 QT_QPA_PLATFORMTHEME=kde
export XDG_CONFIG_DIRS=$HOME/.config/kdedefaults:/etc/xdg:/usr/share/kde-settings/kde-profile/default/xdg
mkdir -p /var/roothome; mkdir -p "$HOME/.config" "$XDG_RUNTIME_DIR"; chmod 700 "$XDG_RUNTIME_DIR"
cat > /tmp/inside.sh <<'IN'
plasma-apply-lookandfeel --apply org.lucius.aurea
if [ "$1" = lock ]; then timeout 20 /usr/libexec/kscreenlocker_greet --testing; exit; fi
PLASMA_SETUP_USER_CREATION_OVERRIDE=1 timeout 100 /usr/libexec/plasma-setup
echo "plasma-setup: $?"; cd "$HOME/.config"; grep -rn -A1 'LookAndFeelPackage\|ColorScheme\|^theme=\|^\[Theme\]' kdeglobals kwinrc plasmarc kdedefaults 2>/dev/null | head -40; ls -la . kdedefaults
IN
dbus-run-session -- bash /tmp/inside.sh "$@" 2>&1 | grep -v 'propagateSizeHints\|xkbcommon' | cut -c1-240 | head -120
