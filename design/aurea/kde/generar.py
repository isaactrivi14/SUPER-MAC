#!/usr/bin/env python3
"""Genera todos los archivos derivados de tokens/aurea-v1.json (fuente única).

Uso: python3 generar.py [--check] [raíz]
Sin --check escribe en la raíz (por defecto, junto a este script).
Con --check genera en un temporal y falla si algún archivo derivado
difiere del árbol (deriva tokens<->archivos). No genera README.md,
install.sh, verificar.py ni este script: son manuales y los audita
verificar.py.
"""
import filecmp
import json
import pathlib
import shutil
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent
VERSION = "1.1.0"  # revisión de paquete 2 sobre el canon Áurea v1


def rgb(h):
    return ",".join(str(int(h[i:i + 2], 16)) for i in (1, 3, 5))


def write(base, rel, text):
    p = base / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return rel


def scheme(t):
    """Esquema KDE completo: 8 secciones Colors + WM + efectos."""
    a = t["accents"]
    sections = {
        "Window": t["surface"], "View": t["surface"], "Button": t["surface"],
        "Tooltip": t["surface"], "Complementary": t["complementary"],
        "Header": t["surfaceAlternate"],
    }
    out = ["[General]", f"Name={t['label']}", f"ColorScheme={t['schemeId']}",
           "shadeSortColumn=true", ""]
    for name, bg in sections.items():
        out += [f"[Colors:{name}]",
                f"BackgroundNormal={rgb(bg)}",
                f"BackgroundAlternate={rgb(t['surfaceAlternate'])}",
                f"ForegroundNormal={rgb(t['text'])}",
                f"ForegroundInactive={rgb(t['textInactive'])}",
                f"ForegroundActive={rgb(a['celeste'])}",
                f"ForegroundLink={rgb(a['celeste'])}",
                f"ForegroundVisited={rgb(a['violeta'])}",
                f"ForegroundNegative={rgb(a['rosa'])}",
                f"ForegroundNeutral={rgb(a['neutro'])}",
                f"ForegroundPositive={rgb(a['positivo'])}",
                f"DecorationFocus={rgb(a['celeste'])}",
                f"DecorationHover={rgb(a['celeste'])}", ""]
    sel = t["selection"]
    out += ["[Colors:Selection]",
            f"BackgroundNormal={rgb(sel['background'])}",
            f"BackgroundAlternate={rgb(sel['background'])}",
            f"ForegroundNormal={rgb(sel['foreground'])}",
            f"ForegroundInactive={rgb(sel['foreground'])}",
            f"ForegroundActive={rgb(sel['foreground'])}",
            f"ForegroundLink={rgb(sel['foreground'])}",
            f"ForegroundVisited={rgb(sel['foreground'])}",
            f"ForegroundNegative={rgb(sel['foreground'])}",
            f"ForegroundNeutral={rgb(sel['foreground'])}",
            f"ForegroundPositive={rgb(sel['foreground'])}",
            f"DecorationFocus={rgb(sel['foreground'])}",
            f"DecorationHover={rgb(sel['foreground'])}", "",
            "[WM]",
            f"activeBackground={rgb(t['surface'])}",
            f"activeForeground={rgb(t['text'])}",
            f"inactiveBackground={rgb(t['surfaceAlternate'])}",
            f"inactiveForeground={rgb(t['textInactive'])}",
            f"activeBlend={rgb(a['celeste'])}",
            f"inactiveBlend={rgb(t['borderDense'])}", ""]
    for eff, amount in (("Disabled", "0.55"), ("Inactive", "0.25")):
        out += [f"[ColorEffects:{eff}]",
                f"Color={rgb(t['surfaceAlternate'])}",
                f"ColorAmount={amount}", "ColorEffect=2",
                "ContrastAmount=0.1", "ContrastEffect=2",
                "IntensityAmount=0", "IntensityEffect=0", ""]
    return "\n".join(out)


def frame_svg(t):
    """Fondo FrameSvg de Plasma con el cristal del token (fill-opacity).

    Elementos center/bordes/esquinas que Plasma espera; el desenfoque
    detrás depende del efecto blur de KWin (activado en defaults salvo
    Esencial). Sin probar en Plasma real: ver README.
    """
    base, op, border = t["glass"]["base"], t["glass"]["opacity"], t["borderDense"]
    parts = []
    for eid, x, y, w, h in (
            ("topleft", 0, 0, 8, 8), ("top", 8, 0, 48, 8), ("topright", 56, 0, 8, 8),
            ("left", 0, 8, 8, 48), ("center", 8, 8, 48, 48), ("right", 56, 8, 8, 48),
            ("bottomleft", 0, 56, 8, 8), ("bottom", 8, 56, 48, 8),
            ("bottomright", 56, 56, 8, 8)):
        parts.append(f'<rect id="{eid}" x="{x}" y="{y}" width="{w}" height="{h}" '
                     f'fill="{base}" fill-opacity="{op}" stroke="{border}" stroke-width="1"/>')
    for eid, v in (("hint-top-margin", 8), ("hint-bottom-margin", 8),
                   ("hint-left-margin", 8), ("hint-right-margin", 8)):
        parts.append(f'<rect id="{eid}" x="0" y="0" width="{v}" height="{v}" fill="none"/>')
    body = "".join(parts)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" '
            f'viewBox="0 0 64 64">{body}</svg>\n')


def cielo_svg(t):
    top, bottom = t["cielo"]
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080">'
            '<defs><linearGradient id="c" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{top}"/>'
            f'<stop offset="1" stop-color="{bottom}"/>'
            '</linearGradient></defs>'
            '<rect width="1920" height="1080" fill="url(#c)"/></svg>\n')


def metadata(id_, name, desc, extra=None):
    doc = {"KPlugin": {"Id": id_, "Name": name, "Description": desc,
                       "Version": VERSION, "License": "GPL-3.0-or-later",
                       "Authors": [{"Name": "LUCIUS"}]}}
    if extra:
        doc.update(extra)
    return json.dumps(doc, ensure_ascii=False, indent=2) + "\n"


def defaults(t):
    return f"""[Wallpaper]
Image={t['wallpaperId']}
[kdeglobals][General]
ColorScheme={t['schemeId']}
[kdeglobals][KDE]
widgetStyle=Breeze
AnimationDurationFactor={t['animationDurationFactor']}
[plasmarc][Theme]
name={t['desktopThemeId']}
[kwinrc][Plugins]
blurEnabled={'true' if t['blur'] else 'false'}
[kwinrc][org.kde.kdecoration2]
library=org.kde.breeze
theme=Breeze
[kcminputrc][Mouse]
cursorTheme=breeze_cursors
[ksplashrc][KSplash]
Theme={t['lookAndFeelId']}
"""


def layout(t):
    p = t["panel"]
    widgets = "\n".join(f'panel.addWidget("{w}");' for w in p["widgets"])
    return (f"// {t['label']}: panel inferior"
            f"{' flotante' if p['floating'] else ' fijo (Esencial: opaco, sin blur)'}, "
            f"{p['height']} px. Día/Noche comparten geometría a propósito:\n"
            "// cambiar de tema no debe mover la interfaz (transición atómica).\n"
            "var panel = new Panel;\n"
            f'panel.location = "bottom"; panel.height = {p["height"]}; '
            f"panel.floating = {'true' if p['floating'] else 'false'}; "
            'panel.alignment = "center";\n'
            f"{widgets}\n")


def splash(t):
    return f"""import QtQuick 2.15
// Splash {t['label']} (contents/splash/Splash.qml del Look-and-Feel).
Rectangle {{
    id: root
    property int stage: 0
    color: "{t['cielo'][1]}"
    Text {{
        anchors.centerIn: parent
        text: "LUCIUS"
        color: "{t['text']}"
        font.pixelSize: 48
        opacity: root.stage >= 1 ? 1 : 0
        Behavior on opacity {{ NumberAnimation {{ duration: 160 }} }}
    }}
    Text {{
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: parent.verticalCenter
        anchors.topMargin: 40
        text: "{t['label']}"
        color: "{t['textInactive']}"
        font.pixelSize: 16
    }}
}}
"""


def sddm_qml(key, t):
    g = t["glass"]
    return f"""import QtQuick 2.15
import QtQuick.Controls 2.15
// Login SDDM {t['label']}: valores de theme.conf con respaldo del token
// (si la config falta, el greeter sigue legible). Sin red, sin tamaño fijo.
Rectangle {{
    id: root
    anchors.fill: parent
    color: "{t['cielo'][0]}"
    property string variant: (typeof config !== "undefined" && config.variant) ? config.variant : "{key}"
    property color glassColor: (typeof config !== "undefined" && config.glassColor) ? config.glassColor : "{g['base']}"
    property real glassOpacity: (typeof config !== "undefined" && config.glassOpacity) ? parseFloat(config.glassOpacity) : {g['opacity']}
    Image {{ anchors.fill: parent; source: "cielo.svg"; fillMode: Image.PreserveAspectCrop }}
    function doLogin() {{
        var idx = sessionModel.lastIndex;
        if (idx < 0) idx = 0;
        sddm.login(user.text, pass.text, idx);
    }}
    Connections {{
        target: sddm
        function onLoginFailed() {{ error.text = "Usuario o contraseña incorrectos"; pass.text = ""; pass.forceActiveFocus(); }}
        function onLoginSucceeded() {{ error.text = ""; }}
    }}
    Rectangle {{
        anchors.centerIn: parent; width: 420; height: 360; radius: 24
        color: Qt.rgba(root.glassColor.r, root.glassColor.g, root.glassColor.b, root.glassOpacity)
        border.color: "{t['borderDense']}"; border.width: 1
        Column {{
            anchors.centerIn: parent; spacing: 16; width: 320
            Text {{ text: "LUCIUS"; color: "{t['text']}"; font.pixelSize: 32; anchors.horizontalCenter: parent.horizontalCenter }}
            Text {{ text: "{t['label']}"; color: "{t['textInactive']}"; font.pixelSize: 14; anchors.horizontalCenter: parent.horizontalCenter }}
            TextField {{ id: user; width: parent.width; placeholderText: "Usuario"; color: "{t['text']}"; placeholderTextColor: "{t['textInactive']}"; focus: true
                Keys.onReturnPressed: pass.forceActiveFocus() }}
            TextField {{ id: pass; width: parent.width; placeholderText: "Contraseña"; echoMode: TextInput.Password; color: "{t['text']}"; placeholderTextColor: "{t['textInactive']}"
                Keys.onReturnPressed: root.doLogin() }}
            Text {{ id: error; color: "{t['accents']['rosa']}"; font.pixelSize: 13; wrapMode: Text.WordWrap; width: parent.width }}
            Button {{ text: "Entrar"; width: parent.width; onClicked: root.doLogin() }}
        }}
    }}
}}
"""


def generate(base):
    tokens = json.loads((ROOT / "tokens/aurea-v1.json").read_text(encoding="utf-8"))
    written = []
    for key, t in tokens["themes"].items():
        written.append(write(base, f"color-schemes/{t['schemeId']}.colors", scheme(t)))
        dt = f"plasma/desktoptheme/{t['desktopThemeId']}"
        written.append(write(base, f"{dt}/colors", scheme(t)))
        written.append(write(base, f"{dt}/metadata.json", metadata(
            t["desktopThemeId"], t["label"],
            f"Tema Plasma {t['label']}: cristal {round(t['glass']['opacity'] * 100)} % "
            f"sobre {t['glass']['base']}, borde dense {t['borderDense']}",
            {"X-Plasma-API": "5.0"})))
        written.append(write(base, f"{dt}/widgets/panel-background.svg", frame_svg(t)))
        written.append(write(base, f"{dt}/dialogs/background.svg", frame_svg(t)))
        lnf = f"plasma/look-and-feel/{t['lookAndFeelId']}"
        written.append(write(base, f"{lnf}/metadata.json", metadata(
            t["lookAndFeelId"], t["label"],
            f"Look-and-Feel {t['label']} para KDE Plasma: esquema, tema, "
            f"Cielo {t['wallpaperId']} y splash propios",
            {"KPackageStructure": "Plasma/LookAndFeel", "X-Plasma-APIVersion": "2"})))
        written.append(write(base, f"{lnf}/contents/defaults", defaults(t)))
        written.append(write(base, f"{lnf}/contents/layouts/org.kde.plasma.desktop-layout.js", layout(t)))
        written.append(write(base, f"{lnf}/contents/splash/Splash.qml", splash(t)))
        wp = f"wallpapers/{t['wallpaperId']}"
        written.append(write(base, f"{wp}/metadata.json", metadata(
            t["wallpaperId"], t["wallpaperLabel"],
            f"Cielo {t['label']} SVG 1920x1080, degradado {t['cielo'][0]} a {t['cielo'][1]}")))
        written.append(write(base, f"{wp}/contents/images/1920x1080.svg", cielo_svg(t)))
        sd = f"sddm/themes/{t['sddmId']}"
        written.append(write(base, f"{sd}/Main.qml", sddm_qml(key, t)))
        written.append(write(base, f"{sd}/cielo.svg", cielo_svg(t)))
        written.append(write(base, f"{sd}/theme.conf",
                             "[General]\nbackground=cielo.svg\n"
                             f"variant={key}\nglassColor={t['glass']['base']}\n"
                             f"glassOpacity={t['glass']['opacity']}\n"))
        written.append(write(base, f"{sd}/metadata.desktop",
                             "[SddmGreeterTheme]\n"
                             f"Name={t['label']} (SDDM)\n"
                             f"Description=Login {t['label']}, cristal "
                             f"{round(t['glass']['opacity'] * 100)} %\n"
                             "Author=LUCIUS\nLicense=GPL-3.0-or-later\n"
                             f"Type=sddm-theme\nVersion={VERSION}\n"
                             "MainScript=Main.qml\nConfigFile=theme.conf\n"))
    return written


def main():
    args = [a for a in sys.argv[1:] if a != "--check"]
    check = "--check" in sys.argv
    target = pathlib.Path(args[0]).resolve() if args else ROOT
    if not check:
        written = generate(target)
        print(f"generados {len(written)} archivos en {target}")
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        written = generate(pathlib.Path(tmp))
        drift = [rel for rel in written
                 if not (target / rel).exists()
                 or not filecmp.cmp(pathlib.Path(tmp) / rel, target / rel, shallow=False)]
    if drift:
        print("DERIVA tokens<->archivos en:")
        for rel in drift:
            print(" ", rel)
        return 1
    print(f"sin deriva: {len(written)} archivos derivados == tokens")
    return 0


if __name__ == "__main__":
    sys.exit(main())
