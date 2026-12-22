#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""The line glyphs that the desktop needs besides the ones of the design kit.

They are drawn like those (tools/aurea_kit.py): on a 16 px grid, stroked at 1.5 px with
round ends, and original. DOT marks the parts that are filled instead of stroked. The
glyphs with several states (Wi-Fi, volume, battery) are functions of their level.
"""
from __future__ import annotations

import math

from aurea_kit import DOT, GLYPHS as KIT

FAINT = 'opacity=".32"'                # the part of a meter that is not lit
SLASH = '<path d="M2.75 2.75 13.25 13.25"/>'
SPEAKER = ('<path d="M2.25 6.25v3.5c0 .41.34.75.75.75h2l3.2 2.56c.33.26.8.03.8-.39V3.33c0-.42-.47-.65-.8-.39'
           'L5 5.5H3c-.41 0-.75.34-.75.75Z"/>')
FOLDER = ('<path d="M1.75 4.75C1.75 3.78 2.53 3 3.5 3h2.38c.46 0 .9.18 1.24.51l.88.88c.33.33.77.51 1.24.51h3.26'
          'c.97 0 1.75.78 1.75 1.75v5.1c0 .97-.78 1.75-1.75 1.75h-9c-.97 0-1.75-.78-1.75-1.75Z"/>')
WINDOW = '<rect x="1.75" y="2.75" width="12.5" height="10.5" rx="2.25"/>'
CIRCLE = '<circle cx="8" cy="8" r="6.25"/>'
TRAY = ('<path d="M2.75 11v1.5c0 .69.56 1.25 1.25 1.25h8c.69 0 1.25-.56 1.25-1.25V11"/>')
BELL = '<path d="M4 11.25V7.5a4 4 0 0 1 8 0v3.75l1.25 1.5H2.75Z"/><path d="M6.5 14.25h3"/>'


def kit(name: str) -> str:
    return KIT[name][1]


def number(value: float) -> str:
    return f"{value:.2f}".rstrip("0").rstrip(".").replace("-0.", "-.") if value else "0"


def star(filled: bool) -> str:
    """Five points with rounded tips, centred on the grid."""
    points = []
    for i in range(10):
        radius, angle = (6.3 if i % 2 == 0 else 2.9), math.radians(-90 + 36 * i)
        points.append(f"{number(8 + radius * math.cos(angle))} {number(8.5 + radius * math.sin(angle))}")
    fill = ' fill="currentColor"' if filled else ""
    return f'<path d="M{"L".join(points)}Z"{fill}/>'


def gear() -> str:
    """A ring with eight teeth and its axle."""
    teeth = []
    for i in range(8):
        a = math.radians(45 * i)
        teeth.append(f"M{number(8 + 4.9 * math.cos(a))} {number(8 + 4.9 * math.sin(a))}"
                     f"L{number(8 + 6.25 * math.cos(a))} {number(8 + 6.25 * math.sin(a))}")
    return f'<circle cx="8" cy="8" r="4.4"/><circle cx="8" cy="8" r="1.5"/><path d="{"".join(teeth)}" stroke-width="2"/>'


def wifi(bars: int) -> str:
    """The dot and three waves; `bars` of the four are lit."""
    parts = [f'<circle cx="8" cy="13.2" r="1" {DOT}{{}}/>', '<path d="M5.88 11.08a3 3 0 0 1 4.24 0"{}/>',
             '<path d="M3.76 8.96a6 6 0 0 1 8.48 0"{}/>', '<path d="M1.64 6.84a9 9 0 0 1 12.72 0"{}/>']
    return "".join(part.format("" if i < bars else f" {FAINT}") for i, part in enumerate(parts))


def volume(waves: int) -> str:
    both = ('<path d="M11 5.75a3.2 3.2 0 0 1 0 4.5"{}/>', '<path d="M12.75 4a5.7 5.7 0 0 1 0 8"{}/>')
    return SPEAKER + "".join(wave.format("" if i < waves else f" {FAINT}") for i, wave in enumerate(both))


def battery(level: float, charging: bool = False) -> str:
    """The charge fills the body. Low charges and charging change its colour (KDE colours it)."""
    body = ('<rect x=".9" y="4.25" width="12.2" height="7.5" rx="2.4" stroke-width="1.25"/>'
            '<path d="M14.9 7.1v1.8" stroke-width="1.5"/>')
    width = max(8.7 * level, 1.3 if level > 0 else 0)
    role = "Positive" if charging else "Negative" if level <= 0.1 else "Neutral" if level <= 0.2 else ""
    colour = f'class="ColorScheme-{role}Text" ' if role else ""
    charge = f'<rect {colour}x="2.65" y="6" width="{number(width)}" height="4" rx="1.1" {DOT}/>' if width else ""
    bolt = f'<path d="M8.1 2.6 4.6 8.5h2.3l-.9 4.9 3.7-6.1H7.3Z" {DOT}/>' if charging else ""
    return body + charge + bolt


EXTRA: dict[str, str] = {
    # navigation
    "chev-u": '<path d="M4.25 9.75 8 6l3.75 3.75"/>',
    "chev-dd": '<path d="M4.25 3.75 8 7.5l3.75-3.75M4.25 8.5 8 12.25l3.75-3.75"/>',
    "chev-uu": '<path d="M4.25 12.25 8 8.5l3.75 3.75M4.25 7.5 8 3.75l3.75 3.75"/>',
    "chev-ll": '<path d="M7.5 4.25 3.75 8l3.75 3.75M12.25 4.25 8.5 8l3.75 3.75"/>',
    "chev-rr": '<path d="M8.5 4.25 12.25 8 8.5 11.75M3.75 4.25 7.5 8l-3.75 3.75"/>',
    "arrow-d": '<path d="M8 3v9.5M3.75 8.5 8 12.75l4.25-4.25"/>',
    "arrow-l": '<path d="M13 8H3.5M7.5 3.75 3.25 8l4.25 4.25"/>',
    "menu": '<path d="M2.25 4.25h11.5M2.25 8h11.5M2.25 11.75h11.5"/>',
    "dots": f'<circle cx="3" cy="8" r="1.25" {DOT}/><circle cx="8" cy="8" r="1.25" {DOT}/><circle cx="13" cy="8" r="1.25" {DOT}/>',
    "dots-v": f'<circle cx="8" cy="3" r="1.25" {DOT}/><circle cx="8" cy="8" r="1.25" {DOT}/><circle cx="8" cy="13" r="1.25" {DOT}/>',
    # views
    "split": f'{WINDOW}<path d="M8 2.75v10.5"/>',
    "split-h": f'{WINDOW}<path d="M1.75 8h12.5"/>',
    "tree": '<path d="M2.25 3.25h5.5M6.75 8h7M6.75 12.75h7M3.75 5.5v6c0 .7.55 1.25 1 1.25M3.75 6.75c0 .7.45 1.25 1 1.25"/>',
    "sort-d": '<path d="M4.25 3v10M2 10.75 4.25 13l2.25-2.25M9 4h5M9 8h3.75M9 12h2.5"/>',
    "sort-a": '<path d="M4.25 13V3M2 5.25 4.25 3 6.5 5.25M9 4h2.5M9 8h3.75M9 12h5"/>',
    "filter": '<path d="M2 4.25h12M4.25 8h7.5M6.5 11.75h3"/>',
    "expand": '<path d="M9.75 2.75h3.5v3.5M6.25 13.25h-3.5v-3.5M13.25 2.75l-4 4M2.75 13.25l4-4"/>',
    "shrink": '<path d="M13 6.5H9.5V3M3 9.5h3.5V13M9.5 6.5l4-4M6.5 9.5l-4 4"/>',
    "eye": '<path d="M1.5 8S3.75 3.75 8 3.75 14.5 8 14.5 8 12.25 12.25 8 12.25 1.5 8 1.5 8Z"/><circle cx="8" cy="8" r="2"/>',
    "eye-off": '<path d="M6.2 4c.56-.16 1.16-.25 1.8-.25 4.25 0 6.5 4.25 6.5 4.25s-.6 1.13-1.73 2.23M10.7 11.7c-.8.35-1.7.55-2.7.55'
               'C3.75 12.25 1.5 8 1.5 8s.85-1.6 2.45-2.85"/><path d="M6.6 6.6a2 2 0 0 0 2.8 2.8M2.75 2.75l10.5 10.5"/>',
    "calendar": '<rect x="2" y="3" width="12" height="11" rx="2.25"/><path d="M2 6.75h12M5.25 1.75V4M10.75 1.75V4"/>',
    "zoom-in": f'{kit("search")}<path d="M7.25 5.25v4M5.25 7.25h4"/>',
    "zoom-out": f'{kit("search")}<path d="M5.25 7.25h4"/>',
    "zoom-1": f'{kit("search")}<circle cx="7.25" cy="7.25" r="1.1" {DOT}/>',
    "window": f'{WINDOW}<path d="M1.75 6h12.5"/>',
    "windows": '<rect x="1.75" y="2.25" width="9.5" height="8" rx="1.9"/><path d="M5 13.25h6.75a2.5 2.5 0 0 0 2.5-2.5V6"/>',
    "tab-plus": f'{WINDOW}<path d="M5.75 8h4.5M8 5.75v4.5"/>',
    "group": f'<circle cx="4.75" cy="4.75" r="2.5"/><circle cx="11.25" cy="4.75" r="2.5"/><circle cx="8" cy="11.25" r="2.5"/>',
    # editing
    "copy": '<rect x="5.25" y="5.25" width="8.5" height="8.5" rx="1.9"/>'
            '<path d="M10.75 4.1A1.85 1.85 0 0 0 8.9 2.25H4.1A1.85 1.85 0 0 0 2.25 4.1v4.8a1.85 1.85 0 0 0 1.85 1.85"/>',
    "cut": '<circle cx="4.25" cy="12" r="1.85"/><circle cx="11.75" cy="12" r="1.85"/><path d="M5.35 10.5 11.25 2.25M10.65 10.5 4.75 2.25"/>',
    "paste": '<path d="M10.75 3H11a2 2 0 0 1 2 2v7.25a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h.25"/>'
             '<rect x="5.25" y="1.75" width="5.5" height="2.75" rx="1.1"/><path d="M5.75 8h4.5M5.75 10.75h3"/>',
    "pencil": '<path d="m2.75 13.25.7-3.05 7.1-7.1a1.35 1.35 0 0 1 1.9 0l.45.45a1.35 1.35 0 0 1 0 1.9l-7.1 7.1ZM9.4 4.25l2.35 2.35"/>',
    "rename": '<path d="M8 3.75v8.5M6.25 2.5c1 0 1.75.4 1.75 1.25 0-.85.75-1.25 1.75-1.25M6.25 13.5c1 0 1.75-.4 1.75-1.25 0 .85.75 1.25 1.75 1.25"/>'
              '<path d="M5.25 5H3.5A1.75 1.75 0 0 0 1.75 6.75v2.5C1.75 10.22 2.53 11 3.5 11h1.75M10.75 5h1.75c.97 0 1.75.78 1.75 1.75v2.5'
              'c0 .97-.78 1.75-1.75 1.75h-1.75"/>',
    "undo": '<path d="M3 6.25h6.5a3.5 3.5 0 0 1 0 7H6.75M5.75 3.5 3 6.25 5.75 9"/>',
    "redo": '<path d="M13 6.25H6.5a3.5 3.5 0 0 0 0 7h2.75M10.25 3.5 13 6.25 10.25 9"/>',
    "clear": f'{CIRCLE}<path d="m5.9 5.9 4.2 4.2M10.1 5.9l-4.2 4.2"/>',
    "select-none": '<path d="M2.75 5v-.5c0-.97.78-1.75 1.75-1.75H5M11 2.75h.5c.97 0 1.75.78 1.75 1.75V5M13.25 11v.5c0 .97-.78 1.75-1.75 1.75H11'
                   'M5 13.25h-.5c-.97 0-1.75-.78-1.75-1.75V11M7.5 2.75h1M7.5 13.25h1M2.75 7.5v1M13.25 7.5v1"/>',
    "font": '<path d="M3.25 13 8 3l4.75 10M4.9 9.75h6.2"/>',
    "link": '<path d="M6.7 9.3a2.6 2.6 0 0 0 3.7 0l2.1-2.1a2.6 2.6 0 0 0-3.7-3.7l-.6.6M9.3 6.7a2.6 2.6 0 0 0-3.7 0L3.5 8.8a2.6 2.6 0 0 0 3.7 3.7l.6-.6"/>',
    "cursor": '<path d="M3.5 2.75 13 7.4l-4 1.35L7.25 13Z"/>',
    "move": '<path d="M8 1.75v12.5M1.75 8h12.5M6 3.75l2-2 2 2M6 12.25l2 2 2-2M3.75 6l-2 2 2 2M12.25 6l2 2-2 2"/>',
    "hand": '<path d="M5.5 8.25V4a1.1 1.1 0 0 1 2.2 0v3.25V3a1.1 1.1 0 0 1 2.2 0v4.5V4.25a1.1 1.1 0 0 1 2.2 0V9.5c0 2.75-1.6 4.75-4.2 4.75'
            '-1.9 0-3-.9-3.8-2.35L2.6 9.1c-.5-.95.7-1.8 1.45-1.05Z"/>',
    # files
    "doc-plus": f'{kit("doc")}<path d="M5.9 10h4M7.9 8v4"/>',
    "docs": '<rect x="5" y="1.75" width="8.25" height="10" rx="1.75"/><path d="M10.5 14.25H5.25a2.5 2.5 0 0 1-2.5-2.5V5"/>',
    "folder-open": '<path d="M1.9 11.9V4.5C1.9 3.67 2.57 3 3.4 3h2.4c.4 0 .78.16 1.06.44l.8.8c.28.28.66.44 1.06.44h3.18c.83 0 1.5.67 1.5 1.5v.72"/>'
                   '<path d="m2 12 1.35-3.95A1.7 1.7 0 0 1 4.96 6.9h8.3c.78 0 1.33.76 1.09 1.5l-1.17 3.52A1.6 1.6 0 0 1 11.66 13H2.75a.76.76 0 0 1-.75-1Z"/>',
    "folder-plus": f'{FOLDER}<path d="M5.75 8.9h4.5M8 6.65v4.5"/>',
    "export": f'<path d="M8 10.25v-8.5M4.75 5 8 1.75 11.25 5"/>{TRAY}',
    "import": '<path d="M8 1.75V9.5M5 6.5l3 3 3-3"/><path d="M4.75 4.25H4A1.75 1.75 0 0 0 2.25 6v6.5c0 .97.78 1.75 1.75 1.75h8'
              'c.97 0 1.75-.78 1.75-1.75V6c0-.97-.78-1.75-1.75-1.75h-.75"/>',
    "printer": '<path d="M4.5 5.75v-3.5h7v3.5M4.5 11.25H3.4c-.91 0-1.65-.74-1.65-1.65V7.4c0-.91.74-1.65 1.65-1.65h9.2c.91 0 1.65.74 1.65 1.65'
               'v2.2c0 .91-.74 1.65-1.65 1.65h-1.1"/><rect x="4.5" y="9.25" width="7" height="4.75" rx=".9"/>',
    "code": '<path d="M5.25 4.5 1.75 8l3.5 3.5M10.75 4.5 14.25 8l-3.5 3.5M9.1 3.25 6.9 12.75"/>',
    # system
    "gear": gear(),
    "wrench": '<path d="M13.75 5.1a3.75 3.75 0 0 1-5.1 4.4l-4.2 4.2a1.45 1.45 0 0 1-2.05-2.05l4.2-4.2a3.75 3.75 0 0 1 4.4-5.1L8.9 4.45l.45 2.2 2.2.45Z"/>',
    "pin": '<path d="M5.75 1.75h4.5l-.6 4.1 2.1 2.15v1.25h-7.5V8l2.1-2.15ZM8 9.25v5"/>',
    "pin-off": f'<path d="M5.75 1.75h4.5l-.6 4.1 2.1 2.15v1.25h-7.5V8l2.1-2.15ZM8 9.25v5"/>{SLASH}',
    "key": '<circle cx="5" cy="11" r="2.75"/><path d="m7 9 6.25-6.25M10.75 5.25 12.5 7M8.9 7.1l1.35 1.35"/>',
    "unlock": '<rect x="3" y="7" width="10" height="7.25" rx="2"/><path d="M5.25 7V4.75a2.75 2.75 0 0 1 5.2-1.25"/>',
    "logout": '<path d="M6.25 2.75h-2a1.5 1.5 0 0 0-1.5 1.5v7.5a1.5 1.5 0 0 0 1.5 1.5h2M6.5 8h7M10.75 5.25 13.5 8l-2.75 2.75"/>',
    "users": '<circle cx="6" cy="5.5" r="2.6"/><path d="M1.25 13.5a4.75 4.75 0 0 1 9.5 0M10.4 3.05a2.6 2.6 0 0 1 0 4.9M12.4 9.35a4.75 4.75 0 0 1 2.35 4.15"/>',
    "help": f'{CIRCLE}<path d="M6.15 6.35a1.87 1.87 0 1 1 2.75 1.7c-.6.33-.9.7-.9 1.35"/><circle cx="8" cy="11.35" r=".95" {DOT}/>',
    "warning": f'<path d="M7.02 2.95 1.75 12.1c-.43.75.11 1.65.98 1.65h10.54c.87 0 1.41-.9.98-1.65L8.98 2.95a1.13 1.13 0 0 0-1.96 0Z"/>'
               f'<path d="M8 6.5v3"/><circle cx="8" cy="11.35" r=".95" {DOT}/>',
    "error": f'{CIRCLE}<path d="M8 4.75v3.75"/><circle cx="8" cy="11.1" r=".95" {DOT}/>',
    "ok": f'{CIRCLE}<path d="m5.25 8.25 2 2 3.5-4"/>',
    "forbidden": f'{CIRCLE}<path d="m3.75 12.25 8.5-8.5"/>',
    "sync": '<path d="M13.6 6.6A5.8 5.8 0 0 0 3.3 4.7M2.4 9.4a5.8 5.8 0 0 0 10.3 1.9M3 1.9v3h3M13 14.1v-3h-3"/>',
    "shield": '<path d="M8 1.75 13 3.6v3.9c0 3.2-2 5.6-5 6.75-3-1.15-5-3.55-5-6.75V3.6Z"/>',
    "shield-ok": '<path d="M8 1.75 13 3.6v3.9c0 3.2-2 5.6-5 6.75-3-1.15-5-3.55-5-6.75V3.6Z"/><path d="m5.75 7.9 1.6 1.6 2.9-3.1"/>',
    "bolt": '<path d="M9 1.75 3.75 9h4L7 14.25 12.25 7h-4Z"/>',
    "leaf": '<path d="M3 13c-.5-6.5 3-10.25 10.25-10.25C13.25 9.5 9.75 13 5 12M2.25 14.25C4 10.5 6 8.5 9 7"/>',
    "cpu": '<rect x="4" y="4" width="8" height="8" rx="1.75"/><path d="M6 1.75V4M10 1.75V4M6 12v2.25M10 12v2.25M1.75 6H4M1.75 10H4M12 6h2.25M12 10h2.25"/>',
    "pulse": '<path d="M1.75 8.25h2.5L6.25 3l3.25 10 2-4.75h2.75"/>',
    "terminal": f'{WINDOW}<path d="m4.75 6 2.25 2-2.25 2M8.5 10.25h2.75"/>',
    "rocket": '<path d="M6 10 4 8c1-3 3.25-5.75 8.75-6.25C12.25 7.25 9.5 9.5 6.5 10.5ZM5 6.5 2.5 7l-.75 2 2.25-.25M9.5 11 9 13.5l-2 .75.25-2.25"/>'
              f'<circle cx="9.75" cy="6.25" r="1" {DOT}/><path d="m4 12-1.75 1.75"/>',
    # people and messages
    "mail": '<rect x="1.75" y="3.25" width="12.5" height="9.5" rx="2"/><path d="m2.5 4.75 5.5 4 5.5-4"/>',
    "chat": '<path d="M3.75 2.75h8.5a2 2 0 0 1 2 2v4.5a2 2 0 0 1-2 2H7.5L4.25 14v-2.75h-.5a2 2 0 0 1-2-2v-4.5a2 2 0 0 1 2-2Z"/>',
    "bell-dot": f'{BELL}<circle cx="12.25" cy="3.5" r="2" {DOT}/>',
    "bell-off": f'{BELL}{SLASH}',
    "bookmark": '<path d="M4.4 2.25h7.2c.63 0 1.15.52 1.15 1.15v10.35L8 10.5l-4.75 3.25V3.4c0-.63.52-1.15 1.15-1.15Z"/>',
    "star": star(False), "star-on": star(True),
    "flag": '<path d="M3.5 14.25V2.5M3.5 3.25c3-1.5 5.5 1.5 9 0v6c-3.5 1.5-6-1.5-9 0"/>',
    # devices and media
    "mic-off": f'{kit("mic")}{SLASH}',
    "camera": '<path d="M5.4 4.25 6.3 2.9c.2-.4.6-.65 1-.65h1.4c.4 0 .8.25 1 .65l.9 1.35h1.65c.97 0 1.75.78 1.75 1.75v5.5c0 .97-.78 1.75-1.75 1.75'
              'h-8.5C2.78 13.25 2 12.47 2 11.5V6c0-.97.78-1.75 1.75-1.75Z"/><circle cx="8" cy="8.6" r="2.4"/>',
    "camera-off": '<path d="M5.4 4.25 6.3 2.9c.2-.4.6-.65 1-.65h1.4c.4 0 .8.25 1 .65l.9 1.35h1.65c.97 0 1.75.78 1.75 1.75v5.5c0 .97-.78 1.75-1.75 1.75'
                  f'h-8.5C2.78 13.25 2 12.47 2 11.5V6c0-.97.78-1.75 1.75-1.75Z"/>{SLASH}',
    "camcorder": '<rect x="1.5" y="4" width="8.75" height="8" rx="2"/><path d="m10.25 7.25 3.25-2c.33-.2.75.03.75.42v4.66c0 .39-.42.62-.75.42l-3.25-2"/>',
    "usb": '<rect x="4.25" y="6" width="7.5" height="8.25" rx="1.75"/><path d="M5.75 6V2.75c0-.28.22-.5.5-.5h3.5c.28 0 .5.22.5.5V6"/>',
    "disc": f'{CIRCLE}<circle cx="8" cy="8" r="1.75"/>',
    "card": '<path d="M5 1.75h6c.97 0 1.75.78 1.75 1.75v9c0 .97-.78 1.75-1.75 1.75H5c-.97 0-1.75-.78-1.75-1.75V5Z"/><path d="M6.25 2v2.25M8.5 2v2.25"/>',
    "laptop": '<rect x="3" y="3" width="10" height="7" rx="1.5"/><path d="M1.5 12.75h13"/>',
    "tablet": f'<rect x="2.75" y="1.75" width="10.5" height="12.5" rx="1.9"/><circle cx="8" cy="12" r=".8" {DOT}/>',
    "mouse": '<rect x="4.25" y="1.75" width="7.5" height="12.5" rx="3.75"/><path d="M8 4.5v2.25"/>',
    "touchpad": f'{WINDOW}<path d="M1.75 10h12.5M8 10v3.25"/>',
    "pen": '<path d="m2.75 13.25 1-3.5L11 2.5l2.5 2.5-7.25 7.25ZM9.25 4.25l2.5 2.5"/><path d="M9 13.75h4.75"/>',
    "speaker": f'<rect x="3.75" y="1.75" width="8.5" height="12.5" rx="2"/><circle cx="8" cy="9.75" r="2.25"/><circle cx="8" cy="4.6" r=".95" {DOT}/>',
    "headphones": '<path d="M2.5 11V8a5.5 5.5 0 0 1 11 0v3"/><rect x="2" y="9.5" width="2.9" height="4.5" rx="1.25"/><rect x="11.1" y="9.5" width="2.9" height="4.5" rx="1.25"/>',
    "volume-x": f'{SPEAKER}<path d="m11.25 6.25 3.25 3.5M14.5 6.25l-3.25 3.5"/>',
    "eject": '<path d="M7.45 3.1 3.3 8.35c-.33.42-.03 1.03.5 1.03h8.4c.53 0 .83-.61.5-1.03L8.55 3.1a.7.7 0 0 0-1.1 0Z"/><path d="M3.25 12.75h9.5"/>',
    "shuffle": '<path d="M1.75 4.5h1.9c1 0 1.9.48 2.45 1.3l3 4.4c.55.82 1.46 1.3 2.45 1.3h2.7M1.75 11.5h1.9c1 0 1.9-.48 2.45-1.3l.3-.45M14.25 4.5h-2.7'
               'c-1 0-1.9.48-2.45 1.3l-.3.45M12.5 2.75l1.75 1.75-1.75 1.75M12.5 9.75l1.75 1.75-1.75 1.75"/>',
    "repeat": '<path d="M2.75 7.25V6.5c0-1.24 1-2.25 2.25-2.25h8M11.25 2.25l2 2-2 2M13.25 8.75v.75c0 1.24-1 2.25-2.25 2.25H3M4.75 13.75l-2-2 2-2"/>',
    # networks
    "wired": '<rect x="5.75" y="1.75" width="4.5" height="4" rx="1.1"/><rect x="1.75" y="10.25" width="4.5" height="4" rx="1.1"/>'
             '<rect x="9.75" y="10.25" width="4.5" height="4" rx="1.1"/><path d="M8 5.75V8M4 10.25V8h8v2.25"/>',
    "wired-off": '<rect x="5.75" y="1.75" width="4.5" height="4" rx="1.1"/><rect x="1.75" y="10.25" width="4.5" height="4" rx="1.1"/>'
                 '<rect x="9.75" y="10.25" width="4.5" height="4" rx="1.1"/><path d="m6.25 7.5 3.5 1.75M9.75 7.5l-3.5 1.75"/>',
    "wifi-off": f'{wifi(0)}{SLASH}',
    "bluetooth": '<path d="m4.5 5 6.75 5.75L8 13.75V2.25l3.25 3L4.5 11"/>',
    "bluetooth-on": f'<path d="m3.5 5 6.75 5.75L7 13.75V2.25l3.25 3L3.5 11"/><circle cx="13" cy="8" r="1.1" {DOT}/>',
    "bluetooth-off": f'<path d="m4.5 5 6.75 5.75L8 13.75V2.25l3.25 3L4.5 11" {FAINT}/>{SLASH}',
    "plane": '<path d="M8 1.75c.75 0 1.15.9 1.15 1.9v2.6l4.85 2.9v1.45l-4.85-1.45v2.7l1.5 1.15v1.25L8 13.6l-2.65.65V13l1.5-1.15v-2.7'
             'L2 10.6V9.15l4.85-2.9v-2.6c0-1 .4-1.9 1.15-1.9Z"/>',
    "hotspot": f'<circle cx="8" cy="7.5" r="1.25" {DOT}/><path d="M5.35 10.15a3.75 3.75 0 1 1 5.3 0M3.4 12.1a6.5 6.5 0 1 1 9.2 0M8 9.5v4.75"/>',
    "cloud": '<path d="M4.5 12.75a3 3 0 0 1-.35-5.98 4.1 4.1 0 0 1 7.93.72 2.65 2.65 0 0 1-.33 5.26Z"/>',
    # light
    "sun-low": '<circle cx="8" cy="8" r="2.75"/><path d="M8 2.9v.1M8 13v.1M2.9 8h.1M13 8h.1M4.4 4.4l.05.05M11.55 11.55l.05.05M4.4 11.6l.05-.05M11.55 4.45l.05-.05"/>',
    # categories
    "palette": f'<path d="M8 1.75a6.25 6.25 0 1 0 0 12.5c1 0 1.5-.68 1.5-1.4 0-.98-.9-1.2-.9-2.1 0-.78.6-1.25 1.4-1.25h1.5c1.6 0 2.75-1.2 2.75-2.75'
               f'C14.25 3.9 11.4 1.75 8 1.75Z"/><circle cx="5" cy="7.5" r=".95" {DOT}/><circle cx="7" cy="4.8" r=".95" {DOT}/><circle cx="10.25" cy="5" r=".95" {DOT}/>',
    "briefcase": '<rect x="1.75" y="4.75" width="12.5" height="8.75" rx="2"/><path d="M5.5 4.75V3.5c0-.69.56-1.25 1.25-1.25h2.5c.69 0 1.25.56 1.25 1.25v1.25M1.75 8.75h12.5"/>',
    "flask": '<path d="M6 1.75h4M6.75 1.75V5.9l-3.9 6.2c-.6.95.08 2.15 1.2 2.15h7.9c1.12 0 1.8-1.2 1.2-2.15L9.25 5.9V1.75M4.6 10h6.8"/>',
    "cap": '<path d="M8 3 1.5 6 8 9l6.5-3ZM4 7.25v3.4c0 .9 1.8 1.85 4 1.85s4-.95 4-1.85v-3.4"/>',
    "ruler": '<rect x=".6" y="5" width="14.8" height="6" rx="1.4" transform="rotate(-45 8 8)"/><path d="m5.2 7.9 1.3 1.3M7.4 5.7l1.3 1.3M9.6 3.5l1.3 1.3"/>',
    "puzzle": '<path d="M6.25 3.5a1.75 1.75 0 0 1 3.5 0v.75H12c.69 0 1.25.56 1.25 1.25v2H12.5a1.75 1.75 0 0 0 0 3.5h.75v2c0 .69-.56 1.25-1.25 1.25H4'
              'c-.69 0-1.25-.56-1.25-1.25v-7.5c0-.69.56-1.25 1.25-1.25h2.25Z"/>',
    # settings
    "wallet": f'<path d="M12.25 5V3.6c0-.86-.84-1.47-1.66-1.2L3.3 4.8A1.5 1.5 0 0 0 2.25 6.25v5.5c0 .97.78 1.75 1.75 1.75h8c.97 0 1.75-.78 1.75-1.75v-5'
              f'C13.75 5.78 12.97 5 12 5H3.4"/><circle cx="11" cy="9.25" r="1.05" {DOT}/>',
    "smile": f'<circle cx="8" cy="8" r="6.25"/><path d="M5.25 9.5c.6 1.15 1.55 1.75 2.75 1.75s2.15-.6 2.75-1.75"/>'
             f'<circle cx="5.9" cy="6.4" r=".95" {DOT}/><circle cx="10.1" cy="6.4" r=".95" {DOT}/>',
    "spell": '<path d="M1.9 9.25 4.65 2.5 7.4 9.25M2.85 7h3.6M7.6 11.75l2 2 4.4-5"/>',
    "place": '<path d="M8 14.25c2.9-2.55 4.75-5.05 4.75-7.6a4.75 4.75 0 0 0-9.5 0c0 2.55 1.85 5.05 4.75 7.6Z"/><circle cx="8" cy="6.6" r="1.7"/>',
}
for _bars in range(5):
    EXTRA[f"wifi-{_bars}"] = wifi(_bars)
for _waves in range(3):
    EXTRA[f"volume-{_waves}"] = volume(_waves)
for _level in range(0, 101, 10):
    EXTRA[f"battery-{_level}"] = battery(_level / 100)
    EXTRA[f"battery-{_level}+"] = battery(_level / 100, charging=True)


def body(name: str) -> str:
    """The drawing of a glyph, on the 16 px grid."""
    if name in EXTRA:
        return EXTRA[name]
    box, drawing = KIT[name]
    if box != "0 0 16 16":
        raise KeyError(f"{name} is not on the 16 px grid")
    return drawing
