#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the Áurea icon theme: the 3D tiles and the line glyphs, with the names KDE asks for.

- Applications and file types are the 3D renders of design/aurea/v1/iconos/, at every size.
- Places and drives are line glyphs in the accent colour where they are small (side bars and
  menus) and 3D from 32 px on (the desktop and the file views).
- Actions, states and categories are line glyphs that KDE paints with the colour scheme.
- The modules of the system settings are coloured tiles with a white glyph.
- Whatever is missing here comes from Breeze.

KDE looks for a name by extension first and by size later, so a name is either SVG or PNG in
every size: the 3D drawings of the places are PNG files embedded in SVG.

Usage (from the repository root, Python 3.9 or newer):

    python3 tools/aurea_icons.py --out DIR    # write the theme (standard library only)
    python3 tools/aurea_icons.py --check      # exit code 1 if theme/icons/ is stale
    python3 tools/aurea_icons.py --tiles      # redraw theme/icons/ from the renders (Pillow)

The theme is written when the image is built; the repository keeps only theme/icons/, the
renders at the sizes of the theme.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_contrast as cc  # noqa: E402  (token loading)
import lucius_logo as logo  # noqa: E402
from aurea_glyphs import body  # noqa: E402

ROOT = cc.ROOT
TILES = ROOT / "theme" / "icons"
RENDERS = ROOT / "design" / "aurea" / "v1" / "iconos"
BRAND = ROOT / "design" / "marca" / "icono.webp"
MANIFEST = TILES / "manifest.json"
LICENSE = "CC-BY-SA-4.0"
SPDX = "SPDX-License-Identifier"

# Size of the drawing: the sizes it serves.
TILE_SIZES = {16: (1, 18), 22: (19, 27), 32: (28, 40), 48: (41, 56), 64: (57, 96), 128: (97, 192), 256: (193, 1024)}
WIZARD_SIZE = 512                      # of the logo, for the last page of the wizard in high density screens
LARGE = {size: span for size, span in TILE_SIZES.items() if size >= 32}
LINE_SIZES = {16: (1, 20), 22: (21, 31), 32: (32, 1024)}
SMALL = {16: (1, 20), 22: (21, 31)}
SCALES = (2, 3)                        # of the high density screens, for the line glyphs
LARGE_FIRST = {**LARGE, 32: (32, 40)}

# --------------------------------------------------------------------------- applications

APPS = {
    "arca": "system-file-manager org.kde.dolphin file-manager",
    "navegador": "internet-web-browser web-browser",
    "terminal": "utilities-terminal org.kde.konsole konsole terminal",
    "ajustes": "systemsettings preferences-system org.kde.systemsettings",
    "eden": "plasmadiscover org.kde.discover system-software-install muondiscover",
    "codigo": "kate org.kde.kate kdevelop",
    "notas": "kwrite org.kde.kwrite accessories-text-editor accessories-notes knotes",
    "musica": "elisa org.kde.elisa multimedia-audio-player",
    "video": "multimedia-video-player org.kde.dragonplayer dragonplayer haruna org.kde.haruna",
    "foto": "gwenview org.kde.gwenview multimedia-photo-viewer koko org.kde.koko image-viewer",
    "uriel": "uriel io.github.isaactrivi14.Uriel",
    "juegos": "lucius-games",
    "descargas": "lucius-downloads",
    "calculadora": "accessories-calculator kcalc org.kde.kcalc",
    "documento": "okular org.kde.okular",
    "comprimido": "ark org.kde.ark utilities-file-archiver",
    "captura": "spectacle org.kde.spectacle applets-screenshooter",
    "monitor": "utilities-system-monitor ksysguardd org.kde.plasma-systemmonitor",
    "informacion": "hwinfo kinfocenter org.kde.kinfocenter khelpcenter org.kde.khelpcenter",
    "enlace": "kdeconnect org.kde.kdeconnect.app kdeconnect-app",
    "disco": "partitionmanager org.kde.partitionmanager filelight org.kde.filelight",
    "lucius": "lucius-logo lucius-logo-icon distributor-logo",
}

FILES = {
    "carpeta": "inode-directory",
    "documento": "text-x-generic text-plain application-x-generic application-pdf application-octet-stream x-office-document "
                 "x-office-spreadsheet x-office-presentation unknown application-x-zerosize text-x-readme text-markdown "
                 "text-calendar text-vcard message-rfc822 font-x-generic application-epub+zip none",
    "video": "video-x-generic application-x-kdenlive",
    "musica": "audio-x-generic audio-midi",
    "foto": "image-x-generic application-x-krita image-svg+xml image-x-xcf",
    "navegador": "text-html application-xhtml+xml application-x-mswinurl",
    "codigo": "text-x-script application-x-shellscript text-x-python text-x-csrc text-x-c++src text-x-chdr text-x-c++hdr "
              "text-x-java text-rust text-x-qml text-x-go text-x-lua text-x-makefile text-x-cmake text-x-patch text-x-sql text-css "
              "text-javascript application-javascript application-json application-xml text-xml application-x-yaml "
              "application-toml application-x-php application-x-ruby application-x-perl application-sql text-x-typescript "
              "text-x-kotlin text-x-csharp text-x-haskell text-x-log application-x-ipynb+json",
    "terminal": "application-x-executable application-x-sharedlib application-x-pie-executable",
    "comprimido": "package-x-generic application-zip application-x-tar application-x-compressed-tar application-x-xz-compressed-tar "
                  "application-x-bzip-compressed-tar application-x-zstd-compressed-tar application-x-7z-compressed application-vnd.rar "
                  "application-gzip application-x-xz application-x-bzip application-zstd application-x-rpm "
                  "application-vnd.debian.binary-package application-x-archive application-vnd.flatpak application-vnd.appimage "
                  "application-java-archive",
    "disco": "application-x-cd-image application-vnd.efi.iso application-x-raw-disk-image application-x-qemu-disk "
             "application-x-virtualbox-vdi application-x-iso9660-image",
}

# --------------------------------------------------------------------------- places and drives
# name: (glyph where it is small, 3D render where it is large, glyph on the front of the folder, other names)

PLACES = {
    "folder": ("folder", "carpeta", "", "stock_folder folder-blue folder-open"),
    "user-home": ("home", "carpeta", "home", "folder-home go-home-large"),
    "user-desktop": ("desktop", "carpeta", "desktop", "desktop folder-desktop"),
    "folder-documents": ("doc", "carpeta", "doc", "folder-document folder-text folder-txt document-multiple"),
    "folder-download": ("download", "carpeta", "download", "folder-downloads"),
    "folder-pictures": ("image", "carpeta", "image", "folder-picture folder-images folder-image"),
    "folder-music": ("music", "carpeta", "music", "folder-sound library-music"),
    "folder-videos": ("film", "carpeta", "film", "folder-video"),
    "folder-publicshare": ("users", "carpeta", "users", "folder-public"),
    "folder-templates": ("docs", "carpeta", "docs", "folder-template"),
    "folder-network": ("globe", "carpeta", "globe", "folder-remote network-workgroup folder-cloud folder-html"),
    "folder-favorites": ("star", "carpeta", "star", "folder-bookmark favorites"),
    "folder-recent": ("clock", "carpeta", "clock", "folder-temp"),
    "folder-games": ("gamepad", "carpeta", "gamepad", ""),
    "folder-development": ("code", "carpeta", "code", "folder-script folder-git folder-build repository"),
    "folder-locked": ("lock", "carpeta", "lock", "folder-encrypted"),
    "folder-tag": ("tag", "carpeta", "tag", ""),
    "user-trash": ("trash", "papelera", "", "user-trash-full folder-trash trash-empty"),
    "network-server": ("drive", "disco", "", "network-server-database server-database"),
    "drive-harddisk": ("drive", "disco", "", "drive drive-harddisk-root drive-harddisk-encrypted drive-multidisk drive-partition "
                                             "drive-multipartition"),
    "drive-removable-media": ("usb", "disco", "", "drive-removable-media-usb drive-removable-media-usb-pendrive media-removable"),
}

# --------------------------------------------------------------------------- line glyphs

ACTIONS = {
    # navigation
    "chev-l": "go-previous arrow-left go-previous-view pan-start",
    "chev-r": "go-next arrow-right go-next-view go-next-context pan-end",
    "chev-u": "go-up arrow-up pan-up collapse",
    "chev-d": "go-down arrow-down pan-down expand",
    "chev-ud": "unfold handle-sort",
    "chev-dd": "arrow-down-double go-bottom expand-all", "chev-uu": "arrow-up-double go-top collapse-all",
    "chev-ll": "arrow-left-double go-first", "chev-rr": "arrow-right-double go-last",
    "arrow-up": "go-parent-folder draw-arrow-up", "arrow-d": "draw-arrow-down go-jump",
    "arrow-l": "draw-arrow-back", "arrow-r": "draw-arrow-forward go-jump-locationbar",
    "home": "go-home",
    "menu": "application-menu open-menu global-menu format-justify-fill",
    "dots": "view-more-horizontal overflow-menu overflow-menu-left", "dots-v": "view-more",
    # views
    "split": "view-split-left-right view-split-auto view-right-new", "split-h": "view-split-top-bottom",
    "grid": "view-list-icons view-grid", "columns": "view-list-details view-file-columns", "list": "view-list-tree view-list-text view-list",
    "tree": "view-sidetree view-list-symbolic", "group": "view-group activities",
    "sidebar": "sidebar-show sidebar-collapse sidebar-expand sidebar-collapse-left sidebar-expand-left view-left-close view-left-new",
    "search": "edit-find search system-search plasma-search nepomuk edit-find-project", "sort-d": "view-sort-descending view-sort",
    "sort-a": "view-sort-ascending", "filter": "view-filter filter", "expand": "view-fullscreen zoom-out-map",
    "shrink": "view-restore zoom-in-map", "eye": "view-visible view-preview document-preview document-print-preview password-show-on visibility",
    "eye-off": "view-hidden password-show-off hint",
    "calendar": "view-calendar view-calendar-day view-calendar-week view-calendar-month view-calendar-list view-pim-calendar "
                "office-calendar go-jump-today",
    "zoom-in": "zoom-in", "zoom-out": "zoom-out", "zoom-1": "zoom-original zoom-fit-best zoom-fit-page",
    "window": "window output_win", "windows": "window-duplicate window-restore",
    "tab-plus": "tab-new tab-new-background window-new",
    # editing
    "plus": "list-add add contact-new", "minus": "list-remove remove window-minimize",
    "check": "dialog-ok dialog-ok-apply checkmark object-select answer-correct",
    "x": "dialog-cancel dialog-close window-close tab-close document-close process-stop edit-delete-remove",
    "copy": "edit-copy edit-duplicate", "cut": "edit-cut", "paste": "edit-paste edit-paste-in-place klipper clipboard",
    "trash": "edit-delete delete edit-delete-shred", "undo": "edit-undo edit-reset", "redo": "edit-redo",
    "pencil": "document-edit edit-entry draw-freehand editor", "rename": "edit-rename",
    "clear": "edit-clear edit-clear-all edit-clear-list edit-clear-history edit-clear-locationbar-ltr edit-clear-locationbar-rtl",
    "select-none": "edit-select-none edit-select-all edit-select edit-none", "font": "font-select font", "link": "insert-link edit-link link",
    "cursor": "input-mouse-click-left", "move": "transform-move", "hand": "transform-browse",
    # files
    "doc-plus": "document-new document-new-from-template", "docs": "document-duplicate",
    "folder-open": "document-open document-open-folder project-open quickopen", "folder-plus": "folder-new folder-add",
    "clock": "document-open-recent clock chronometer appointment-new appointment-soon", "backup": "view-history history document-revert",
    "download": "document-save document-save-as document-save-all download", "import": "document-import", "export": "document-export document-send upload",
    "printer": "document-print", "info": "document-properties help-about documentinfo", "share": "document-share emblem-shared send-to",
    "tag": "tag tag-new tag-edit tag-places", "code": "dialog-scripts code-context code-class",
    # system
    "controls": "configure settings-configure configure-toolbars plasma-configure adjustlevels",
    "keyboard": "configure-shortcuts input-keyboard-virtual input-keyboard-virtual-on input-keyboard-virtual-show",
    "wrench": "tools configure-tools", "gear": "run-build run-build-configure",
    "pin": "window-pin pin", "pin-off": "window-unpin unpin", "key": "dialog-password password-copy password-generate",
    "lock": "object-locked lock document-encrypt system-lock-screen emblem-readonly", "unlock": "object-unlocked unlock document-decrypt",
    "power": "system-shutdown", "restart": "view-refresh system-reboot object-rotate-right", "sync": "system-software-update update-none emblem-synchronizing",
    "logout": "system-log-out application-exit", "moon": "system-suspend system-hibernate system-suspend-hibernate",
    "users": "system-switch-user system-users group resource-group", "user": "user user-identity im-user avatar-default system-user-prompt",
    "place": "mark-location mark-location-symbolic",
    "help": "help-contents help-contextual system-help help-whatsthis question help-hint", "terminal": "system-run dialog-xml-editor akonadiconsole",
    "forbidden": "action-unavailable", "sparkle": "tools-wizard", "puzzle": "plugins",
    # media
    "play": "media-playback-start media-playback-playing player-play", "pause": "media-playback-pause media-playback-paused",
    "stop": "media-playback-stop media-playback-stopped", "prev": "media-skip-backward media-seek-backward",
    "next": "media-skip-forward media-seek-forward", "record": "media-record", "eject": "media-eject", "shuffle": "media-playlist-shuffle",
    "repeat": "media-playlist-repeat media-repeat-all media-playlist-repeat-song",
    # people and messages
    "bookmark": "bookmark-new bookmarks bookmark-add bookmarks-organize", "star": "non-starred rating-unrated", "star-on": "starred favorite rating",
    "mail": "mail-message mail-message-new mail-send mail-unread internet-mail", "chat": "dialog-messages", "flag": "flag",
    "bell": "notifications", "bell-off": "notifications-disabled notification-disabled", "globe": "internet-services globe",
    "palette": "color-management color-picker", "contrast": "contrast color-mode-black-white lighttable",
    "access": "accessibility", "sidebar-r": "",
}

STATES = {
    "bell": "notification-inactive", "bell-dot": "notification-active new-messages",
    "volume-0": "audio-volume-low", "volume-1": "audio-volume-medium", "volume-2": "audio-volume-high audio-ready player-volume",
    "volume-x": "audio-volume-muted player-volume-muted", "mic": "microphone-sensitivity-high microphone-sensitivity-medium "
    "microphone-sensitivity-low irc-voice", "mic-off": "microphone-sensitivity-muted",
    "wifi-4": "network-wireless network-wireless-100 network-wireless-80 network-wireless-connected-100 network-wireless-connected-80 "
              "network-wireless-signal-excellent network-wireless-on network-wireless-activated network-wireless-symbolic",
    "wifi-3": "network-wireless-60 network-wireless-connected-75 network-wireless-connected-60 network-wireless-signal-good",
    "wifi-2": "network-wireless-40 network-wireless-connected-50 network-wireless-connected-40 network-wireless-signal-ok",
    "wifi-1": "network-wireless-20 network-wireless-connected-25 network-wireless-connected-20 network-wireless-signal-weak",
    "wifi-0": "network-wireless-0 network-wireless-connected-00 network-wireless-signal-none network-wireless-available network-wireless-acquiring "
              "network-wireless-disconnected",
    "wifi-off": "network-wireless-off", "hotspot": "network-wireless-hotspot",
    "wired": "network-wired network-wired-activated network-wired-symbolic network-connect", "wired-off": "network-wired-unavailable network-wired-disconnected "
    "network-wired-available network-unavailable network-disconnect network-offline",
    "shield": "network-vpn", "plane": "network-flightmode-on", "bluetooth": "network-bluetooth network-wireless-bluetooth preferences-system-bluetooth-inactive",
    "bluetooth-on": "network-bluetooth-activated", "bluetooth-off": "network-bluetooth-inactive",
    "sun": "brightness-high video-display-brightness high-brightness redshift-status-day weather-clear", "sun-low": "brightness-low low-brightness",
    "moon": "redshift-status-on weather-clear-night", "warm": "redshift-status-off redshift-status-disabled",
    "leaf": "battery-profile-powersave", "gauge": "battery-profile-balanced speedometer", "bolt": "battery-profile-performance",
    "phone": "kdeconnect-tray kdeconnect-tray-on kdeconnect-tray-off smartphone-connected", "camera": "camera-on camera-ready",
    "camera-off": "camera-off", "download": "update-low update-medium update-high", "usb": "device-notifier",
}
for _percent, _names in ((100, "battery-full"), (90, ""), (80, "battery-good battery"), (70, ""), (60, ""), (50, ""), (40, ""),
                         (30, "battery-low"), (20, ""), (10, "battery-caution"), (0, "battery-empty battery-missing")):
    STATES[f"battery-{_percent}"] = f"battery-{_percent:03d} {_names}"
    STATES[f"battery-{_percent}+"] = " ".join(f"{name}-charging" for name in f"battery-{_percent:03d} {_names}".split()
                                              if name != "battery-missing")

# Meaning by colour as well: KDE paints these with the colours of its scheme.
SIGNS = {"info": ("Highlight", "dialog-information emblem-information data-information security-medium"),
         "help": ("Highlight", "dialog-question"),
         "warning": ("NeutralText", "dialog-warning emblem-warning data-warning"),
         "error": ("NegativeText", "dialog-error emblem-error data-error security-low"),
         "ok": ("PositiveText", "dialog-positive emblem-success data-success security-high emblem-ok-symbolic")}

DEVICES = {
    "desktop": "computer video-display monitor", "laptop": "computer-laptop", "phone": "phone smartphone", "tablet": "tablet input-tablet",
    "printer": "printer cups cupsprinter", "keyboard": "input-keyboard", "mouse": "input-mouse", "touchpad": "input-touchpad input-touchscreen",
    "gamepad": "input-gamepad input-gaming", "camera": "camera-photo camera-web", "camcorder": "camera-video",
    "mic": "audio-input-microphone", "headphones": "audio-headphones audio-headset", "speaker": "audio-speakers audio-card",
    "disc": "drive-optical media-optical media-optical-video media-optical-data", "card": "media-flash media-flash-sd-mmc",
    "cpu": "cpu", "music": "emblem-music media-album-track",
}

CATEGORIES = {
    "grid": "applications-all applications-other", "wrench": "applications-utilities applications-accessories", "code": "applications-development",
    "cap": "applications-education", "ruler": "applications-engineering", "gamepad": "applications-games", "palette": "applications-graphics",
    "globe": "applications-internet applications-network", "film": "applications-multimedia", "briefcase": "applications-office",
    "flask": "applications-science", "gear": "applications-system",
}

# --------------------------------------------------------------------------- the system settings
# tint: glyph: names

BLUE, CYAN, GREEN, AMBER, ORANGE, RED, PINK, VIOLET, INDIGO, SLATE = (
    "#2f7bf2", "#16a3c4", "#25a35f", "#e2a100", "#ee7421", "#e0445a", "#e0489a", "#8a5cf0", "#4b52d6", "#667085")
MODULES = {
    BLUE: {"wifi-4": "preferences-system-network", "bluetooth": "preferences-system-bluetooth", "user": "preferences-system-users preferences-desktop-user",
           "access": "preferences-desktop-accessibility", "globe": "preferences-online-accounts preferences-system-network-sharing",
           "desktop": "preferences-desktop-display preferences-desktop-display-randr", "arrow-r": "preferences-system-network-proxy",
           "hotspot": "preferences-system-network-server", "shield-ok": "preferences-system-network-vpn", "info": "ktip",
           "spell": "tools-check-spelling"},
    CYAN: {"image": "preferences-desktop-wallpaper", "clock": "preferences-system-time", "cloud": "preferences-system-network-share",
           "flag": "preferences-desktop-locale", "phone": "preferences-kde-connect", "link": "knetattach"},
    GREEN: {"battery-100": "preferences-system-power-management", "gamepad": "preferences-desktop-gaming", "backup": "preferences-system-backup",
            "check": "preferences-desktop-default-applications", "leaf": "preferences-desktop-feedback", "pulse": "preferences-system-performance"},
    AMBER: {"sun": "preferences-desktop-display-color", "font": "preferences-desktop-font preferences-desktop-font-installer kfontview",
            "star": "preferences-other", "key": "preferences-desktop-user-password preferences-desktop-cryptography",
            "wallet": "kwalletmanager", "smile": "preferences-desktop-emoticons"},
    ORANGE: {"rocket": "preferences-system-startup preferences-system-session-services", "sync": "preferences-system-services",
             "docs": "preferences-desktop-filetype-association", "puzzle": "preferences-plugin"},
    RED: {"bell": "preferences-desktop-notification preferences-desktop-notification-bell", "lock": "preferences-desktop-screensaver "
          "preferences-system-login", "shield": "preferences-security preferences-security-firewall"},
    PINK: {"volume-2": "preferences-desktop-sound", "music": "preferences-desktop-multimedia emblem-music-symbolic", "sparkle": "preferences-desktop-effects "
           "preferences-system-splash", "play": "preferences-desktop-animations preferences-desktop-launch-feedback", "disc": "media-optical-audio"},
    VIOLET: {"palette": "preferences-desktop-color", "contrast": "preferences-desktop-theme preferences-desktop-theme-global "
             "preferences-desktop-theme-applications preferences-desktop-plasma-theme preferences-desktop-plasma", "grid": "preferences-desktop-icons",
             "group": "preferences-desktop-activities", "desktop": "preferences-desktop-virtual"},
    INDIGO: {"windows": "preferences-system-windows preferences-system-windows-behavior preferences-system-tabbox",
             "window": "preferences-desktop-theme-windowdecorations", "bolt": "preferences-system-windows-actions",
             "move": "preferences-desktop-gestures-screenedges preferences-system-windows-move preferences-desktop-navigation",
             "search": "preferences-desktop-search preferences-desktop-baloo baloo krunner"},
    SLATE: {"controls": "preferences-desktop", "keyboard": "preferences-desktop-keyboard", "keyboard ": "preferences-desktop-keyboard-shortcut",
            "mouse": "preferences-desktop-mouse preferences-desktop-peripherals", "touchpad": "preferences-desktop-touchpad", "cursor": "preferences-desktop-cursors",
            "pen": "preferences-desktop-tablet", "tablet": "preferences-desktop-touchscreen preferences-desktop-gestures-touch", "drive": "preferences-system-disks",
            "printer": "preferences-devices-printer", "cpu": "preferences-devices-cpu preferences-system-linux", "disc": "preferences-devices-tree",
            "camera": "preferences-devices-scanner"},
}

# --------------------------------------------------------------------------- drawings


def sheet_style() -> str:
    """The colours outside KDE; inside, KDE replaces this style with the ones of its scheme."""
    tokens = cc.build("dia", None)
    colours = {"Text": "text.primary", "Highlight": "accent.fill", "Accent": "accent.base", "PositiveText": "state.success.text",
               "NeutralText": "state.warning.text", "NegativeText": "state.error.text"}
    rules = "".join(f".ColorScheme-{name}{{color:{tokens[f'color.{path}']['value'] if isinstance(tokens[f'color.{path}']['value'], str) else tokens[f'color.{path}']['value']['hex']}}}"
                    for name, path in colours.items())
    return f'<style type="text/css" id="current-color-scheme">{rules}</style>'


def svg(size: int, content: str, extra: str = "") -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg"{extra} width="{size}" height="{size}" viewBox="0 0 {size} {size}">'
            f"{content}</svg>\n")


def placed(size: int) -> tuple[str, str]:
    """The transform and the stroke of the 16 px grid in a drawing of `size`: the glyph keeps its
    16 px in the tool bars, whose icons measure 22 px, and is thinner where it is large."""
    return {16: ("", "1.5"), 22: (' transform="translate(3 3)"', "1.5"), 32: (' transform="scale(2)"', "1.15")}[size]


def line_icon(style: str, glyph: str, size: int, colour: str = "Text") -> str:
    transform, stroke = placed(size)
    return svg(size, f'{style}<g class="ColorScheme-{colour}" fill="none" stroke="currentColor" stroke-width="{stroke}" '
                     f'stroke-linecap="round" stroke-linejoin="round"{transform}>{body(glyph)}</g>')


def symbol_icon(style: str, size: int) -> str:
    """The LUCIUS symbol, in its drawing for small sizes or in the large one."""
    span = {16: 14, 22: 16, 32: 28}[size]
    world, light = logo.symbol(logo.PEQUENO if size < 32 else logo.SIMBOLO, (size - span) / 2, (size - span) / 2, span)
    return svg(size, f'{style}<path class="ColorScheme-Text" fill="currentColor" d="{world.d()}{light.d()}"/>')


def lighten(colour: str, amount: float) -> str:
    channels = [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(c + (255 - c) * amount):02x}" for c in channels)


def module_icon(tint: str, glyph: str) -> str:
    """A tile of the system settings: colour with light from above, and a white glyph."""
    return svg(32, f'<defs><linearGradient id="t" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{lighten(tint, .34)}"/>'
                   f'<stop offset="1" stop-color="{tint}"/></linearGradient><linearGradient id="h" x1="0" y1="0" x2="0" y2="1">'
                   f'<stop offset="0" stop-color="#fff" stop-opacity=".6"/><stop offset=".35" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>'
                   f'<rect x="2" y="2" width="28" height="28" rx="8" fill="url(#t)"/>'
                   f'<rect x="2.5" y="2.5" width="27" height="27" rx="7.5" fill="none" stroke="url(#h)"/>'
                   f'<g fill="none" style="color:#fff" stroke="#fff" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" '
                   f'transform="translate(6.8 6.8) scale(1.15)">{body(glyph.strip()).replace("currentColor", "#fff").replace("class=", "data-role=")}</g>')


# Where the front of the 3D folder is, as fractions of the icon: centre and height.
FRONT = (0.5, 0.572, 0.47)


def render_icon(size: int, render: str, mark: str, tiles: Path) -> str:
    """A 3D render inside an SVG, with a glyph engraved on the front of the folders."""
    data = base64.b64encode((tiles / str(size) / f"{render}.png").read_bytes()).decode("ascii")
    content = f'<image width="{size}" height="{size}" xlink:href="data:image/png;base64,{data}"/>'
    if mark and size >= 48:
        x, y, height = (value * size for value in FRONT)
        scale = height * 0.62 / 16
        place = f'transform="translate({x - 8 * scale:.2f} {y - 8 * scale:.2f}) scale({scale:.4f})"'
        for colour, opacity, dy in (("#ffffff", ".55", 0.55), ("#1a4fc4", ".78", 0)):
            drawing = body(mark).replace("currentColor", colour)
            content += (f'<g fill="none" stroke="{colour}" opacity="{opacity}" stroke-width="1.5" stroke-linecap="round" '
                        f'stroke-linejoin="round" {place[:-1]} translate(0 {dy})">{drawing}</g>')
    return svg(size, content, ' xmlns:xlink="http://www.w3.org/1999/xlink"')


# --------------------------------------------------------------------------- the theme

class Theme:
    """Files, links and folders of an icon theme."""

    def __init__(self, tiles: Path) -> None:
        self.tiles = tiles
        self.files: dict[str, bytes] = {}
        self.links: dict[str, str] = {}
        self.folders: dict[str, dict] = {}
        self.names: dict[tuple[str, str], str] = {}    # (kind of file, name) -> folder

    def folder(self, name: str, context: str, size: int, span: tuple[int, int], dense: bool) -> str:
        self.folders[name] = {"Size": size, "Context": context, "Type": "Scalable", "MinSize": span[0], "MaxSize": span[1]}
        if dense:
            for scale in SCALES:
                self.folders[f"{name}@{scale}x"] = {**self.folders[name], "Scale": scale}
                self.links[f"{name}@{scale}x"] = name.rsplit("/", 1)[-1]
        return name

    def claim(self, name: str, kind: str, where: str) -> None:
        """A name must have one owner and one kind of file: see the module's description."""
        for other in ("svg", "png"):
            owner = self.names.get((other, name))
            if owner is not None and (other != kind or owner != where):
                raise SystemExit(f"ERROR: {name} is in {owner} and in {where}")
        self.names[(kind, name)] = where

    def add(self, folder: str, names: str, kind: str, content: bytes) -> None:
        first, *others = names.split()
        where = folder.split("/")[0]
        self.claim(first, kind, where)
        if f"{folder}/{first}.{kind}" in self.files:
            raise SystemExit(f"ERROR: {folder}/{first} is drawn twice")
        self.files[f"{folder}/{first}.{kind}"] = content
        for name in others:
            self.claim(name, kind, where)
            if f"{folder}/{name}.{kind}" in self.links or f"{folder}/{name}.{kind}" in self.files:
                raise SystemExit(f"ERROR: {folder}/{name} is there twice")
            self.links[f"{folder}/{name}.{kind}"] = f"{first}.{kind}"

    # ---- the groups

    def renders(self) -> None:
        for size, span in TILE_SIZES.items():
            apps = self.folder(f"apps/{size}", "Applications", size, span, dense=False)
            files = self.folder(f"mimetypes/{size}", "MimeTypes", size, span, dense=False)
            for render, names in APPS.items():
                self.add(apps, f"lucius-{render} {names}", "png", (self.tiles / str(size) / f"{render}.png").read_bytes())
            for render, names in FILES.items():
                self.add(files, names, "png", (self.tiles / str(size) / f"{render}.png").read_bytes())

    def places(self, style: str) -> None:
        for size, span in SMALL.items():
            folder = self.folder(f"places/{size}", "Places", size, span, dense=True)
            for name, (glyph, _, _, others) in PLACES.items():
                self.add(folder, f"{name} {others}", "svg", line_icon(style, glyph, size, "Accent").encode())
        for size, span in LARGE_FIRST.items():
            folder = self.folder(f"places/{size}", "Places", size, span, dense=False)
            for name, (_, render, mark, others) in PLACES.items():
                self.add(folder, f"{name} {others}", "svg", render_icon(size, render, mark, self.tiles).encode())

    def lines(self, style: str) -> None:
        for size, span in LINE_SIZES.items():
            for group, context, table in (("actions", "Actions", ACTIONS), ("status", "Status", STATES), ("devices", "Devices", DEVICES),
                                          ("categories", "Categories", CATEGORIES)):
                folder = self.folder(f"{group}/{size}", context, size, span, dense=size < 32)
                for glyph, names in table.items():
                    if names:
                        self.add(folder, names, "svg", line_icon(style, glyph, size).encode())
            for glyph, (colour, names) in SIGNS.items():
                self.add(f"status/{size}", names, "svg", line_icon(style, glyph, size, colour).encode())
            self.add(f"actions/{size}", "lucius start-here start-here-kde start-here-kde-plasma plasma plasma-symbolic", "svg", symbol_icon(style, size).encode())

    def modules(self) -> None:
        folder = self.folder("preferences/32", "Applications", 32, (1, 1024), dense=False)
        for tint, table in MODULES.items():
            for glyph, names in table.items():
                self.add(folder, names, "svg", module_icon(tint, glyph).encode())

    def index(self) -> str:
        plain = [name for name in self.folders if "@" not in name]
        dense = [name for name in self.folders if "@" in name]
        lines = [f"# {SPDX}: {LICENSE}", "# Generated by tools/aurea_icons.py; do not edit.", "", "[Icon Theme]", "Name=Áurea",
                 "Comment=Los iconos de LUCIUS", "Inherits=breeze,hicolor", "Example=folder", "FollowsColorScheme=true",
                 "KDE-Extensions=.svg,.png", "DisplayDepth=32"]
        for group, default, sizes in (("Desktop", 48, "16,22,32,48,64,128,256"), ("Toolbar", 22, "16,22,32,48"),
                                      ("MainToolbar", 22, "16,22,32,48"), ("Small", 16, "16,22,32,48"),
                                      ("Panel", 48, "16,22,32,48,64,128,256"), ("Dialog", 32, "16,22,32,48,64,128,256")):
            lines += [f"{group}Default={default}", f"{group}Sizes={sizes}"]
        lines += [f"Directories={','.join(plain)}", f"ScaledDirectories={','.join(dense)}", ""]
        for name, keys in self.folders.items():
            lines += [f"[{name}]"] + [f"{key}={value}" for key, value in keys.items()] + [""]
        return "\n".join(lines)

    def write(self, out: Path) -> None:
        if out.exists():
            if not (out / "index.theme").is_file() and any(out.iterdir()):
                raise SystemExit(f"ERROR: {out} is not an icon theme; it is not replaced")
            shutil.rmtree(out)
        for name, content in self.files.items():
            path = out / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        for name, target in self.links.items():
            (out / name).parent.mkdir(parents=True, exist_ok=True)
            os.symlink(target, out / name)


def theme(tiles: Path = TILES) -> Theme:
    result, style = Theme(tiles), sheet_style()
    result.renders()
    result.places(style)
    result.lines(style)
    result.modules()
    result.files["index.theme"] = result.index().encode()
    return result


# --------------------------------------------------------------------------- the renders at each size

def sources() -> dict[str, Path]:
    """The renders that the theme uses, by name."""
    used = set(APPS) | set(FILES) | {render for _, render, _, _ in PLACES.values()}
    return {name: BRAND if name == "lucius" else RENDERS / f"{name}.webp" for name in sorted(used)}


def sizes(name: str) -> list[int]:
    return [*TILE_SIZES, WIZARD_SIZE] if name == "lucius" else list(TILE_SIZES)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def draw_tiles() -> dict[str, str]:
    """Scale every render to every size. Large ones get a soft shadow; small ones, more room and an edge."""
    from PIL import Image, ImageChops, ImageFilter

    hashes = {}
    for name, source in sources().items():
        image = Image.open(source).convert("RGBA")
        hashes[source.relative_to(ROOT).as_posix()] = digest(source)
        solid = image.getchannel("A").point(lambda v: 255 if v > 200 else 0).getbbox()
        image = image.crop(solid)
        for size in sizes(name):
            fill = 1.0 if size < 32 else 0.94 if size == 32 else 0.875
            if name == "carpeta":
                fill = 1.0 if size <= 32 else 0.94
            scale = size * fill / max(image.size)
            width, height = (max(1, round(side * scale)) for side in image.size)
            small = image.convert("RGBa").resize((width, height), Image.LANCZOS).convert("RGBA")
            if size <= 32:
                sharp = small.filter(ImageFilter.UnsharpMask(radius=0.6, percent=70, threshold=0))
                sharp.putalpha(small.getchannel("A"))
                small = sharp
            canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
            left, top = (size - width) // 2, (size - height) // 2 - (round(size * 0.012) if size >= 48 else 0)
            if size >= 48:
                for dy, blur, alpha in ((0.022, 0.022, 0.30), (0.006, 0.006, 0.20)):
                    shade = Image.new("L", (size, size), 0)
                    shade.paste(small.getchannel("A"), (left, top + round(size * dy)))
                    shade = shade.filter(ImageFilter.GaussianBlur(size * blur)).point(lambda v, a=alpha: round(v * a))
                    layer = Image.new("RGBA", (size, size), (22, 20, 58, 255))
                    layer.putalpha(shade)
                    canvas = Image.alpha_composite(canvas, layer)
            layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
            layer.paste(small, (left, top))
            canvas = Image.alpha_composite(canvas, layer)
            clear = canvas.getchannel("A").point(lambda v: 255 if v else 0)
            canvas = Image.composite(canvas, Image.new("RGBA", canvas.size, (0, 0, 0, 0)), ImageChops.lighter(clear, clear))
            path = TILES / str(size) / f"{name}.png"
            path.parent.mkdir(parents=True, exist_ok=True)
            canvas.save(path, optimize=True)
            hashes[path.relative_to(ROOT).as_posix()] = digest(path)
    return hashes


def stale(renders: bool = True) -> list[str]:
    """Renders that changed since theme/icons/ was drawn, or files of it that are not the ones drawn.
    The build of the image does not have the renders, only what was drawn from them."""
    recorded = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.is_file() else {}
    wanted = {path.relative_to(ROOT).as_posix() for path in sources().values()}
    wanted |= {f"theme/icons/{size}/{name}.png" for name in sources() for size in sizes(name)}
    problems = [f"not in the manifest: {name}" for name in sorted(wanted - set(recorded))]
    problems += [f"not used: {name}" for name in sorted(set(recorded) - wanted)]
    for name in sorted(wanted & set(recorded)):
        if not renders and not name.startswith("theme/icons/"):
            continue
        if not (ROOT / name).is_file():
            problems.append(f"missing: {name}")
        elif digest(ROOT / name) != recorded[name]:
            problems.append(f"changed: {name}")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--out", type=Path, help="write the theme to this folder, replacing it")
    action.add_argument("--check", action="store_true", help="exit 1 if theme/icons/ is stale or the theme is wrong")
    action.add_argument("--tiles", action="store_true", help="redraw theme/icons/ from the renders (needs Pillow)")
    args = parser.parse_args()
    if args.tiles:
        hashes = draw_tiles()
        MANIFEST.write_text(json.dumps(hashes, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        print(f"drew {len(hashes) - len(sources())} files from {len(sources())} renders")
        return 0
    problems = stale(renders=args.check)
    if problems:
        print("\n".join(problems + ["Run: python3 tools/aurea_icons.py --tiles"]), file=sys.stderr)
        return 1
    result = theme()
    if args.out:
        result.write(args.out)
    print(f"{len(result.files)} drawings and {len(result.links)} other names")
    return 0


if __name__ == "__main__":
    sys.exit(main())
