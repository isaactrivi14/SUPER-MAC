#!/bin/bash
# Runs inside the base image and prints what LUCIUS has to change in it.
section() { printf '\n######## %s\n' "$*"; }
show() { local f; for f in "$@"; do [ -f "$f" ] || continue; echo "--- $f ($(rpm -qf "$f" 2>/dev/null | head -1))"; grep -vE '^\s*(#|$)' "$f" | head -120; done; }
section wallpapers
ls -la /usr/share/wallpapers
find -L /usr/share/wallpapers -maxdepth 4 -type f -printf '%s %p\n' | sort -k2 | head -60
for d in /usr/share/wallpapers/*; do echo "$d <- $(rpm -qf "$d" 2>&1 | head -1)"; done
ls -la /usr/share/backgrounds | head -30
section look-and-feel
ls /usr/share/plasma/look-and-feel
show /usr/share/plasma/look-and-feel/org.fedoraproject*/contents/defaults
section plasmalogin
rpm -ql plasma-login-manager | grep -vE 'locale|LC_MESSAGES' | head -80
find /usr/lib/plasmalogin /etc/plasmalogin* -type f 2>/dev/null | while read -r f; do show "$f"; done
grep -E 'plasmalogin|plasma-setup' /etc/passwd /usr/lib/passwd /usr/lib/sysusers.d/* 2>/dev/null
section plasma-setup
rpm -ql plasma-setup | grep -vE 'locale|LC_MESSAGES' | head -80
rpm -q --changelog plasma-setup | head -12
for f in $(rpm -ql plasma-setup | grep -vE 'LC_MESSAGES'); do [ -f "$f" ] && grep -aoE 'wallpapers/[A-Za-z0-9_.-]+/contents/[a-z_]+/|[0-9]{4}x[0-9]{4}\.[a-z]{3,4}|Plasma Desktop|Fedora[A-Za-z ]{0,20}' "$f" | sort | uniq -c | sed "s|^|$f: |"; done
section texts of the first-boot wizard and of the login screen
command -v python3 strings lsinitrd cpio plymouth-set-default-theme
python3 -I /sonda/texts.py
section plymouth
rpm -qa 'plymouth*' | sort
show /etc/plymouth/plymouthd.conf /usr/share/plymouth/plymouthd.defaults
ls -la /usr/share/plymouth/themes /usr/share/plymouth/themes/*
for f in /usr/share/plymouth/themes/*/*.plymouth; do show "$f"; done
ls -la /usr/lib64/plymouth /usr/lib64/plymouth/renderers
section kernel arguments
ls -la /usr/lib/bootc/kargs.d /usr/lib/bootc/install 2>/dev/null; show /usr/lib/bootc/kargs.d/* /usr/lib/bootc/install/*
section initramfs
ls -la /usr/lib/modules/*/ | head -40
for image in /usr/lib/modules/*/initramfs.img; do
  head -c 6 "$image" | od -An -tx1; lsinitrd "$image" 2>/dev/null > /tmp/initrd; head -60 /tmp/initrd
  grep -iE 'plymouth|/fonts/|label' /tmp/initrd | head -80; wc -l /tmp/initrd; tail -3 /tmp/initrd
done
ls /usr/lib/dracut/dracut.conf.d; show /usr/lib/dracut/dracut.conf.d/*
section grub units
show /usr/lib/systemd/user/grub-boot-success.service /usr/lib/systemd/user/grub-boot-success.timer
ls -la /usr/lib/systemd/user/*.wants 2>/dev/null | head -60
find /usr/lib/bootupd -type f | head -40; grep -rnE 'boot_success|grubenv|menu_auto_hide' /usr/lib/bootupd | head
section defaults of KDE
ls /etc/xdg /usr/share/kde-settings/kde-profile/default/xdg /usr/share/kde-settings/kde-profile/default/* 2>/dev/null
show /etc/xdg/kdeglobals /etc/xdg/kwinrc /etc/xdg/plasmarc /etc/xdg/ksplashrc /etc/xdg/kcm-about-distrorc /etc/xdg/kscreenlockerrc /etc/xdg/plasma-welcomerc /etc/xdg/plasma-org.kde.plasma.desktop-appletsrc
for f in /usr/share/kde-settings/kde-profile/default/xdg/*; do show "$f"; done
section disks
show /usr/lib/ostree/prepare-root.conf /usr/lib/udev/rules.d/80-udisks2.rules
find /etc/skel -print
ls /usr/lib/udev/rules.d | grep -iE 'udisks|ostree|lucius'; find /etc/skel -type f | head
section containers
show /etc/containers/storage.conf /usr/share/containers/storage.conf
section icons, cursors, sounds
ls /usr/share/icons /usr/share/sounds; show /usr/share/icons/default/index.theme
section applications
ls /usr/share/applications | tr '\n' ' '; echo; rpm -qa | wc -l; du -sm /usr/share/wallpapers /usr/share/backgrounds /usr/share/plymouth /usr/share/icons 2>/dev/null
section on-screen keyboard
rpm -qa | grep -iE 'plasma-keyboard|maliit'; show /usr/share/applications/org.kde.plasma.keyboard.desktop
section sddm and lock screen
rpm -qa | grep -iE 'sddm|kscreenlocker'
