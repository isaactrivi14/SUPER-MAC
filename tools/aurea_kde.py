#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate KDE Plasma / SDDM theme files from the Áurea v0 design tokens.

Single source of truth: design/aurea/tokens/{core,dia,noche,esencial}.tokens.json
(v0; the v1 contract in design/aurea/TOKENS-V1.md is not migrated yet, so no v1
value is copied here). Every colour below is resolved from a token path; a
missing or malformed token fails the generation instead of falling back to a
hand-written value.

Output (relative to --out, mirroring the installed system layout):

    usr/share/color-schemes/LuciusAurea{Dia,Noche,DiaEsencial,NocheEsencial}.colors
    usr/share/plasma/desktoptheme/lucius-aurea/{metadata.json,colors,widgets/panel-background.svg}
    usr/share/sddm/themes/lucius-aurea/{metadata.desktop,theme.conf,Main.qml}
    etc/sddm.conf.d/10-lucius-aurea.conf   (theme NOT activated; see below)
    etc/skel/.config/{kdeglobals,plasmarc}

Safety choices for this first slice:

- The SDDM theme is installed but not made the default: its greeter has not
  been exercised in a VM yet, and a broken greeter can lock the login screen.
  Activation is a separate, VM-verified step.
- Only /etc/skel defaults are written, so existing users keep their settings.
- Translucent "glass" surfaces are composited over the theme background for
  the opaque Plasma colour scheme; the panel SVG keeps the token alpha.
- Contrast is not re-implemented here: image/build/50-aurea.sh runs
  tools/check_contrast.py first and aborts the image build if AA fails.

Usage (from the repository root, Python 3.9 or newer, standard library only):

    python3 tools/aurea_kde.py --out /path/to/root
    python3 tools/aurea_kde.py --check   # print output paths and hashes only
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TOKENS = ROOT / "design" / "aurea" / "tokens"
ALIAS_RE = re.compile(r"^\{([^{}]+)\}$")

# (scheme id, display name, theme file, apply esencial profile)
SCHEMES = (
    ("LuciusAureaDia", "LUCIUS Áurea Día", "dia", False),
    ("LuciusAureaNoche", "LUCIUS Áurea Noche", "noche", False),
    ("LuciusAureaDiaEsencial", "LUCIUS Áurea Día Esencial", "dia", True),
    ("LuciusAureaNocheEsencial", "LUCIUS Áurea Noche Esencial", "noche", True),
)

REQUIRED_COLORS = (
    "color.background.base", "color.background.sunken", "color.background.raised",
    "color.surface.glass", "color.surface.glass-thick", "color.surface.solid",
    "color.surface.special", "color.text.primary", "color.text.secondary",
    "color.text.disabled", "color.text.on-accent", "color.text.link",
    "color.accent.base", "color.accent.fill", "color.focus.ring",
    "color.border.control", "color.selection.background", "color.selection.text",
    "color.state.success.text", "color.state.warning.text", "color.state.error.text",
    "color.nacar.start", "color.nacar.middle", "color.nacar.end",
)


class TokenError(Exception):
    """A missing or malformed token; generation must stop, not guess."""


def flatten(node: object, prefix: str = "") -> dict:
    out: dict = {}
    if isinstance(node, dict):
        if "$value" in node:
            out[prefix] = node["$value"]
        for key, value in node.items():
            if not key.startswith("$"):
                out.update(flatten(value, f"{prefix}.{key}" if prefix else key))
    return out


def load_tokens(tokens_dir: Path, theme: str, esencial: bool) -> dict:
    merged: dict = {}
    names = ["core", theme] + (["esencial"] if esencial else [])
    for name in names:
        path = tokens_dir / f"{name}.tokens.json"
        if not path.is_file():
            raise TokenError(f"missing token file: {path}")
        try:
            merged.update(flatten(json.loads(path.read_text(encoding="utf-8"))))
        except json.JSONDecodeError as exc:
            raise TokenError(f"invalid JSON in {path}: {exc}") from exc
    return merged


def resolve(tokens: dict, path: str, stack: tuple = ()) -> object:
    if path in stack:
        raise TokenError(f"alias cycle: {' -> '.join(stack + (path,))}")
    if path not in tokens:
        raise TokenError(f"missing token: {path}")
    value = tokens[path]
    if isinstance(value, str):
        match = ALIAS_RE.match(value)
        if match:
            return resolve(tokens, match.group(1), stack + (path,))
    return value


def color(tokens: dict, path: str) -> tuple:
    """Return ((r, g, b) in 0..1, alpha) for a colour token."""
    value = resolve(tokens, path)
    if not isinstance(value, dict) or "components" not in value:
        raise TokenError(f"token {path} is not a colour object: {value!r}")
    comps = value["components"]
    if len(comps) != 3 or not all(isinstance(c, (int, float)) for c in comps):
        raise TokenError(f"token {path} has bad components: {comps!r}")
    alpha = float(value.get("alpha", 1.0))
    if not 0.0 <= alpha <= 1.0:
        raise TokenError(f"token {path} has alpha out of range: {alpha}")
    return tuple(float(c) for c in comps), alpha


def composite(fg: tuple, bg: tuple) -> tuple:
    (fr, fg_, fb), alpha = fg
    return tuple(round((c * alpha + b * (1 - alpha)) * 255)
                 for c, b in zip((fr, fg_, fb), bg))


def rgb255(tokens: dict, path: str, over: str = "color.background.base") -> tuple:
    base, _ = color(tokens, over)
    return composite(color(tokens, path), base)


def kde_rgb(rgb: tuple) -> str:
    return ",".join(str(c) for c in rgb)


def hex_rgb(rgb: tuple) -> str:
    return "#" + "".join(f"{c:02x}" for c in rgb)


def validate(tokens: dict, esencial: bool, label: str) -> None:
    for path in REQUIRED_COLORS:
        color(tokens, path)
    if esencial:
        # Esencial is the opaque, no-blur profile: refuse translucent glass.
        for path in ("color.surface.glass", "color.surface.glass-thick"):
            _, alpha = color(tokens, path)
            if alpha != 1.0:
                raise TokenError(f"{label}: {path} must be opaque in Esencial")
        blur = resolve(tokens, "material.glass.blur")
        if not isinstance(blur, dict) or blur.get("value") != 0:
            raise TokenError(f"{label}: material.glass.blur must be 0 in Esencial")


def scheme_text(tokens: dict, scheme_id: str, name: str) -> str:
    def c(path: str) -> str:
        return kde_rgb(rgb255(tokens, path))

    window_bg = c("color.background.base")
    view_bg = c("color.surface.solid")
    text = c("color.text.primary")
    lines = [
        "# Generated by tools/aurea_kde.py from design/aurea/tokens (v0). Do not edit.",
        "[ColorEffects:Disabled]",
        "ChangeSelectionColor=true",
        "Color=" + c("color.background.sunken"),
        "ColorAmount=0",
        "ColorEffect=0",
        "ContrastAmount=0.65",
        "ContrastEffect=1",
        "IntensityAmount=0.1",
        "IntensityEffect=2",
        "",
        "[ColorEffects:Inactive]",
        "ChangeSelectionColor=true",
        "Color=" + c("color.background.raised"),
        "ColorAmount=0.025",
        "ColorEffect=2",
        "ContrastAmount=0.1",
        "ContrastEffect=2",
        "IntensityAmount=0",
        "IntensityEffect=0",
        "",
    ]
    sections = {
        "Colors:Button": ("color.surface.solid", "color.surface.special"),
        "Colors:Complementary": ("color.background.sunken", "color.background.raised"),
        "Colors:Header": ("color.surface.glass-thick", "color.surface.solid"),
        "Colors:Selection": ("color.selection.background", "color.accent.fill"),
        "Colors:Tooltip": ("color.surface.solid", "color.surface.special"),
        "Colors:View": ("color.surface.solid", "color.background.sunken"),
        "Colors:Window": ("color.background.base", "color.background.raised"),
    }
    for section, (bg, alt) in sections.items():
        sel_text = (c("color.selection.text") if section == "Colors:Selection"
                    else text)
        lines += [
            f"[{section}]",
            "BackgroundAlternate=" + c(alt),
            "BackgroundNormal=" + c(bg),
            "DecorationFocus=" + c("color.focus.ring"),
            "DecorationHover=" + c("color.accent.base"),
            "ForegroundActive=" + c("color.text.link"),
            "ForegroundInactive=" + c("color.text.secondary"),
            "ForegroundLink=" + c("color.text.link"),
            "ForegroundNegative=" + c("color.state.error.text"),
            "ForegroundNeutral=" + c("color.state.warning.text"),
            "ForegroundNormal=" + sel_text,
            "ForegroundPositive=" + c("color.state.success.text"),
            "ForegroundVisited=" + c("color.text.secondary"),
            "",
        ]
    lines += [
        "[General]",
        f"ColorScheme={scheme_id}",
        f"Name={name}",
        "shadeSortColumn=true",
        "",
        "[KDE]",
        "contrast=4",
        "",
        "[WM]",
        "activeBackground=" + window_bg,
        "activeBlend=" + text,
        "activeForeground=" + text,
        "inactiveBackground=" + c("color.background.sunken"),
        "inactiveBlend=" + c("color.text.secondary"),
        "inactiveForeground=" + c("color.text.secondary"),
        "",
    ]
    return "\n".join(lines)


def panel_svg(tokens: dict) -> str:
    (r, g, b), alpha = color(tokens, "color.surface.glass-thick")
    fill = hex_rgb(tuple(round(c * 255) for c in (r, g, b)))
    stroke = hex_rgb(rgb255(tokens, "color.border.control"))
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        "<!-- Generated by tools/aurea_kde.py from design/aurea/tokens (v0). "
        "Panel surface: color.surface.glass-thick at its token alpha. -->\n"
        '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" '
        'viewBox="0 0 64 64">\n'
        f'  <rect id="center" x="0" y="0" width="64" height="64" '
        f'fill="{fill}" fill-opacity="{alpha:.2f}"/>\n'
        f'  <rect id="hint-top-margin" x="0" y="0" width="64" height="1" '
        f'fill="{stroke}" fill-opacity="0.35"/>\n'
        "</svg>\n"
    )


def sddm_main_qml(tokens: dict) -> str:
    start = hex_rgb(rgb255(tokens, "color.nacar.start"))
    middle = hex_rgb(rgb255(tokens, "color.nacar.middle"))
    end = hex_rgb(rgb255(tokens, "color.nacar.end"))
    text = hex_rgb(rgb255(tokens, "color.text.primary"))
    field = hex_rgb(rgb255(tokens, "color.surface.solid"))
    accent = hex_rgb(rgb255(tokens, "color.accent.fill"))
    on_accent = hex_rgb(rgb255(tokens, "color.text.on-accent"))
    return f"""// Generated by tools/aurea_kde.py from design/aurea/tokens (v0). Do not edit.
// First-slice greeter: installed but NOT the SDDM default until it is
// exercised in a VM (a broken greeter can lock the login screen).
import QtQuick 2.15
import QtQuick.Controls 2.15
import SddmComponents 2.0

Rectangle {{
    width: 1920
    height: 1080
    gradient: Gradient {{
        GradientStop {{ position: 0.0; color: "{start}" }}
        GradientStop {{ position: 0.55; color: "{middle}" }}
        GradientStop {{ position: 1.0; color: "{end}" }}
    }}

    Text {{
        anchors.horizontalCenter: parent.horizontalCenter
        y: parent.height * 0.32
        text: "LUCIUS"
        color: "{text}"
        font.pixelSize: 42
        font.bold: true
    }}

    Column {{
        anchors.centerIn: parent
        spacing: 12

        TextField {{
            id: userField
            width: 320
            placeholderText: qsTr("Usuario")
            color: "{text}"
            background: Rectangle {{ color: "{field}"; radius: 8 }}
        }}

        TextField {{
            id: passwordField
            width: 320
            placeholderText: qsTr("Contraseña")
            echoMode: TextInput.Password
            color: "{text}"
            background: Rectangle {{ color: "{field}"; radius: 8 }}
            onAccepted: sddm.login(userField.text, passwordField.text, sessionModel.lastIndex)
        }}

        ComboBox {{
            id: sessionBox
            width: 320
            model: sessionModel
            textRole: "name"
            currentIndex: sessionModel.lastIndex
        }}

        Button {{
            width: 320
            text: qsTr("Iniciar sesión")
            onClicked: sddm.login(userField.text, passwordField.text, sessionBox.currentIndex)
            contentItem: Text {{
                text: parent.text
                color: "{on_accent}"
                horizontalAlignment: Text.AlignHCenter
            }}
            background: Rectangle {{ color: "{accent}"; radius: 8 }}
        }}
    }}

    Component.onCompleted: userField.forceActiveFocus()
}}
"""


def generate(tokens_dir: Path) -> dict:
    """Return {relative path: text} for every generated file, deterministically."""
    outputs: dict = {}
    by_scheme: dict = {}
    for scheme_id, name, theme, esencial in SCHEMES:
        tokens = load_tokens(tokens_dir, theme, esencial)
        validate(tokens, esencial, scheme_id)
        by_scheme[scheme_id] = tokens
        outputs[f"usr/share/color-schemes/{scheme_id}.colors"] = scheme_text(
            tokens, scheme_id, name)

    dia = by_scheme["LuciusAureaDia"]
    outputs["usr/share/plasma/desktoptheme/lucius-aurea/metadata.json"] = json.dumps({
        "KPlugin": {
            "Authors": [{"Name": "LUCIUS"}],
            "Category": "",
            "Description": "Áurea (v0 tokens) desktop theme for LUCIUS",
            "Id": "lucius-aurea",
            "License": "GPL-3.0-or-later",
            "Name": "LUCIUS Áurea",
            "Version": "0.1",
        },
        "X-Plasma-API": "5.0",
    }, indent=2, sort_keys=True) + "\n"
    outputs["usr/share/plasma/desktoptheme/lucius-aurea/colors"] = scheme_text(
        dia, "LuciusAureaDia", "LUCIUS Áurea Día")
    outputs["usr/share/plasma/desktoptheme/lucius-aurea/widgets/panel-background.svg"] = \
        panel_svg(dia)

    outputs["usr/share/sddm/themes/lucius-aurea/metadata.desktop"] = (
        "# Generated by tools/aurea_kde.py from design/aurea/tokens (v0). Do not edit.\n"
        "[SddmGreeterTheme]\n"
        "Name=LUCIUS Áurea\n"
        "Description=Áurea (v0 tokens) login theme for LUCIUS\n"
        "Author=LUCIUS\n"
        "License=GPL-3.0-or-later\n"
        "Type=sddm-theme\n"
        "Version=0.1\n"
        "MainScript=Main.qml\n"
        "ConfigFile=theme.conf\n"
        "Theme-Id=lucius-aurea\n"
    )
    outputs["usr/share/sddm/themes/lucius-aurea/theme.conf"] = (
        "# Generated by tools/aurea_kde.py from design/aurea/tokens (v0). Do not edit.\n"
        "[General]\n"
        "background=\n"
    )
    outputs["usr/share/sddm/themes/lucius-aurea/Main.qml"] = sddm_main_qml(dia)

    # Installed but deliberately not activated (see module docstring).
    outputs["etc/sddm.conf.d/10-lucius-aurea.conf"] = (
        "# Áurea SDDM theme is installed at /usr/share/sddm/themes/lucius-aurea\n"
        "# but is not the default yet: the greeter must be exercised in a VM\n"
        "# first. To activate after that verification, uncomment:\n"
        "# [Theme]\n"
        "# Current=lucius-aurea\n"
    )
    # New users only (/etc/skel); existing settings are never rewritten.
    outputs["etc/skel/.config/kdeglobals"] = (
        "# Generated by tools/aurea_kde.py from design/aurea/tokens (v0). Do not edit.\n"
        "[General]\n"
        "ColorScheme=LuciusAureaDia\n"
        "\n"
        "[KDE]\n"
        "LookAndFeelPackage=\n"
    )
    outputs["etc/skel/.config/plasmarc"] = (
        "# Generated by tools/aurea_kde.py from design/aurea/tokens (v0). Do not edit.\n"
        "[Theme]\n"
        "name=lucius-aurea\n"
    )
    return dict(sorted(outputs.items()))


def main(argv: list = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tokens-dir", type=Path, default=DEFAULT_TOKENS)
    parser.add_argument("--out", type=Path, help="root directory to write into")
    parser.add_argument("--check", action="store_true",
                        help="generate in memory and print path + sha256, write nothing")
    args = parser.parse_args(argv)
    if not args.check and args.out is None:
        parser.error("either --out or --check is required")
    try:
        outputs = generate(args.tokens_dir)
    except TokenError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    for rel, text in outputs.items():
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        print(f"{digest}  {rel}")
        if not args.check:
            dest = args.out / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
