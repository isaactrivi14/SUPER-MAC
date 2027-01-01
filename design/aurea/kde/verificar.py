#!/usr/bin/env python3
"""Verificador reforzado de Áurea KDE: audita los archivos, no los tokens.

Comprueba contraste WCAG de cada par declarado, cristal en SVG/SDDM,
referencias de defaults que resuelven, Esencial distinto de Día,
metadatos Id=directorio, deriva de generación e instalación sandbox.
Con --mutaciones copia el árbol, rompe 4 cosas una a una y exige que
el verificador falle en cada copia (prueba de que no es tautológico).
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent
RESULTS = []
MINIMA = {}


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond)))
    print(f"{'PASS' if cond else 'FAIL'} {name}" + (f" — {detail}" if detail else ""))


def hex_rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def ini_rgb(s):
    return tuple(int(x) for x in s.split(","))


def luminance(rgb):
    def lin(c):
        c /= 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


class Ini(dict):
    """Sections by name, with the two ConfigParser queries used here."""

    def has_section(self, name):
        return name in self

    def sections(self):
        return list(self)


def parse_ini(path):
    # Manual parsing: look-and-feel defaults use KDE group headers such
    # as [kdeglobals][General], which ConfigParser on Python 3.9 (a
    # version this repository still tests) reads as a duplicate
    # [kdeglobals] section. Keeping the whole header as the section
    # name works on every supported Python and stays fail-closed on
    # duplicate sections or keys.
    ini = Ini()
    section = None
    for raw in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", ";")):
            continue
        if line.startswith("[") and line.endswith("]"):
            name = line[1:-1]
            if name in ini:
                raise ValueError(f"sección duplicada [{name}] en {path}")
            section = ini[name] = {}
        elif "=" in line and section is not None:
            key, value = line.split("=", 1)
            key = key.strip()
            if key in section:
                raise ValueError(f"clave duplicada {key} en {path}")
            section[key] = value.strip()
        else:
            raise ValueError(f"línea INI no reconocida en {path}: {raw}")
    return ini


COLOR_SECTIONS = ["Window", "View", "Button", "Tooltip", "Complementary",
                  "Header", "Selection"]
FG_KEYS = ["ForegroundNormal", "ForegroundInactive", "ForegroundActive",
           "ForegroundLink", "ForegroundVisited", "ForegroundNegative",
           "ForegroundNeutral", "ForegroundPositive"]


def audit_scheme(key, t):
    path = ROOT / f"color-schemes/{t['schemeId']}.colors"
    cp = parse_ini(path)
    check(f"{key}: esquema secciones completas",
          all(cp.has_section(f"Colors:{s}") for s in COLOR_SECTIONS)
          and cp.has_section("WM") and cp.has_section("ColorEffects:Disabled")
          and cp.has_section("ColorEffects:Inactive"),
          f"{len(cp.sections())} secciones")
    check(f"{key}: esquema Name/ColorScheme",
          cp["General"]["Name"] == t["label"]
          and cp["General"]["ColorScheme"] == t["schemeId"])
    worst_text, worst_deco, pairs = 99.0, 99.0, 0
    for s in COLOR_SECTIONS:
        sec = cp[f"Colors:{s}"]
        for bg_key in ("BackgroundNormal", "BackgroundAlternate"):
            bg = ini_rgb(sec[bg_key])
            for fg_key in FG_KEYS:
                worst_text = min(worst_text, contrast(ini_rgb(sec[fg_key]), bg))
                pairs += 1
            for fg_key in ("DecorationFocus", "DecorationHover"):
                worst_deco = min(worst_deco, contrast(ini_rgb(sec[fg_key]), bg))
                pairs += 1
    sel = cp["Colors:Selection"]
    sel_cr = contrast(ini_rgb(sel["ForegroundNormal"]), ini_rgb(sel["BackgroundNormal"]))
    check(f"{key}: selección AA", sel_cr >= 4.5, f"{sel_cr:.2f}:1")
    check(f"{key}: todo texto del esquema AA", worst_text >= 4.5,
          f"mínimo {worst_text:.2f}:1 en {pairs} pares")
    check(f"{key}: decoración >=3:1", worst_deco >= 3.0, f"mínimo {worst_deco:.2f}:1")
    wm = cp["WM"]
    wm_cr = min(contrast(ini_rgb(wm["activeForeground"]), ini_rgb(wm["activeBackground"])),
                contrast(ini_rgb(wm["inactiveForeground"]), ini_rgb(wm["inactiveBackground"])))
    check(f"{key}: WM AA", wm_cr >= 4.5, f"mínimo {wm_cr:.2f}:1")
    # Cristal compuesto en el peor fondo (sin blur: cota pesimista).
    glass, alpha = hex_rgb(t["glass"]["base"]), t["glass"]["opacity"]
    backgrounds = [(0, 0, 0), (255, 255, 255)] + [hex_rgb(c) for c in t["cielo"]]
    worst_glass, worst_who = 99.0, ""
    texts = {"texto": t["text"], "inactivo": t["textInactive"], **t["accents"]}
    for name, fg in texts.items():
        for bg in backgrounds:
            surface = tuple(alpha * g + (1 - alpha) * b for g, b in zip(glass, bg))
            cr = contrast(hex_rgb(fg), surface)
            if cr < worst_glass:
                worst_glass, worst_who = cr, name
    check(f"{key}: texto/acentos sobre cristal peor fondo AA", worst_glass >= 4.5,
          f"mínimo {worst_glass:.2f}:1 ({worst_who}, alfa {alpha})")
    border_cr = contrast(hex_rgb(t["borderDense"]), hex_rgb(t["surface"]))
    check(f"{key}: borde dense >=3:1", border_cr >= 3.0, f"{border_cr:.2f}:1")
    MINIMA[key] = (sel_cr, worst_text, worst_glass)
    return cp


def audit_metadata(rel_dir, expected_id, expected_name):
    doc = json.loads((ROOT / rel_dir / "metadata.json").read_text(encoding="utf-8"))
    kp = doc["KPlugin"]
    check(f"metadatos {rel_dir}",
          kp["Id"] == expected_id == pathlib.Path(rel_dir).name
          and kp["Name"] == expected_name
          and kp.get("Version") and kp.get("Description")
          and kp.get("License") == "GPL-3.0-or-later",
          f"Id={kp['Id']} Name={kp['Name']} v{kp.get('Version')}")


def audit_theme(key, t):
    audit_scheme(key, t)
    dt = f"plasma/desktoptheme/{t['desktopThemeId']}"
    audit_metadata(dt, t["desktopThemeId"], t["label"])
    check(f"{key}: colors del tema == esquema",
          (ROOT / dt / "colors").read_bytes()
          == (ROOT / f"color-schemes/{t['schemeId']}.colors").read_bytes())
    for svg_rel in ("widgets/panel-background.svg", "dialogs/background.svg"):
        root = ET.parse(ROOT / dt / svg_rel).getroot()
        center = next(e for e in root.iter() if e.get("id") == "center")
        check(f"{key}: cristal en {svg_rel}",
              center.get("fill") == t["glass"]["base"]
              and float(center.get("fill-opacity")) == t["glass"]["opacity"]
              and center.get("stroke") == t["borderDense"],
              f"fill={center.get('fill')} opacity={center.get('fill-opacity')}")
    lnf = f"plasma/look-and-feel/{t['lookAndFeelId']}"
    audit_metadata(lnf, t["lookAndFeelId"], t["label"])
    d = parse_ini(ROOT / lnf / "contents/defaults")
    refs_ok = (
        d["kdeglobals][General"]["ColorScheme"] == t["schemeId"]
        and (ROOT / f"color-schemes/{t['schemeId']}.colors").exists()
        and d["plasmarc][Theme"]["name"] == t["desktopThemeId"]
        and (ROOT / f"plasma/desktoptheme/{t['desktopThemeId']}").is_dir()
        and d["Wallpaper"]["Image"] == t["wallpaperId"]
        and (ROOT / f"wallpapers/{t['wallpaperId']}/contents/images/1920x1080.svg").exists()
        and d["ksplashrc][KSplash"]["Theme"] == t["lookAndFeelId"]
        and (ROOT / lnf / "contents/splash/Splash.qml").exists()
        and d["kwinrc][Plugins"]["blurEnabled"] == ("true" if t["blur"] else "false"))
    check(f"{key}: defaults resuelven (esquema/tema/Cielo/splash/blur)", refs_ok,
          f"Cielo={d['Wallpaper']['Image']} splash={d['ksplashrc][KSplash']['Theme']}")
    splash = (ROOT / lnf / "contents/splash/Splash.qml").read_text(encoding="utf-8")
    check(f"{key}: splash con colores del token",
          t["cielo"][1] in splash and t["text"] in splash and "stage" in splash)
    layout = (ROOT / lnf / "contents/layouts/org.kde.plasma.desktop-layout.js").read_text(encoding="utf-8")
    check(f"{key}: layout según token",
          f"panel.height = {t['panel']['height']}" in layout
          and f"panel.floating = {'true' if t['panel']['floating'] else 'false'}" in layout
          and all(w in layout for w in t["panel"]["widgets"]),
          f"{t['panel']['height']}px flotante={t['panel']['floating']} "
          f"{len(t['panel']['widgets'])} widgets")
    wp = f"wallpapers/{t['wallpaperId']}"
    audit_metadata(wp, t["wallpaperId"], t["wallpaperLabel"])
    svg = ET.parse(ROOT / wp / "contents/images/1920x1080.svg").getroot()
    stops = [e.get("stop-color") for e in svg.iter() if e.tag.endswith("stop")]
    check(f"{key}: Cielo degradado del token", stops == t["cielo"], f"{stops}")
    sd = ROOT / f"sddm/themes/{t['sddmId']}"
    conf = parse_ini(sd / "theme.conf")["General"]
    qml = (sd / "Main.qml").read_text(encoding="utf-8")
    check(f"{key}: SDDM propio y robusto",
          conf["variant"] == key and conf["background"] == "cielo.svg"
          and float(conf["glassOpacity"]) == t["glass"]["opacity"]
          and conf["glassColor"] == t["glass"]["base"]
          and (sd / "cielo.svg").exists()
          and "onLoginFailed" in qml and "idx < 0" in qml
          and "width: 1920" not in qml and "http" not in qml
          and t["text"] in qml and t["borderDense"] in qml,
          f"variant={conf['variant']} cristal={conf['glassOpacity']}")


def audit_install():
    with tempfile.TemporaryDirectory() as tmp:
        env = {**os.environ, "DESTDIR": f"{tmp}/staging"}
        r = subprocess.run(["sh", str(ROOT / "install.sh"), "--prefix", "/usr"],
                           capture_output=True, text=True, env=env)
        share = pathlib.Path(tmp) / "staging/usr/share"
        files = list(share.rglob("*")) if share.exists() else []
        n_files = sum(1 for f in files if f.is_file())
        check("install DESTDIR+PREFIX -> staging/usr/share",
              r.returncode == 0 and n_files >= 40
              and (share / "sddm/themes/aurea-noche/Main.qml").exists()
              and not (pathlib.Path(tmp) / "staging/share").exists(),
              f"{n_files} archivos")
        env = {**os.environ, "HOME": f"{tmp}/home"}
        env.pop("DESTDIR", None)
        r = subprocess.run(["sh", str(ROOT / "install.sh"), "--user"],
                           capture_output=True, text=True, env=env)
        home_share = pathlib.Path(tmp) / "home/.local/share"
        check("install --user sin SDDM",
              r.returncode == 0
              and (home_share / "color-schemes/AureaDia.colors").exists()
              and not (home_share / "sddm").exists())
        r = subprocess.run(["sh", str(ROOT / "install.sh"), "--prefix", "relativo"],
                           capture_output=True, text=True)
        check("install rechaza PREFIX relativo", r.returncode != 0)


def main():
    tokens = json.loads((ROOT / "tokens/aurea-v1.json").read_text(encoding="utf-8"))
    themes = tokens["themes"]
    check("motion 160ms atómico", tokens["motion"]["decorativeFadeMs"] == 160
          and tokens["motion"]["atomicTextSwap"] is True)
    for key, t in themes.items():
        audit_theme(key, t)
    dia, noche, esc = themes["dia"], themes["noche"], themes["esencial"]
    palette_keys = ["surface", "text", "textInactive", "borderDense"]
    diffs = sum(1 for k in palette_keys if dia[k] != esc[k]) + \
        sum(1 for k in dia["accents"] if dia["accents"][k] != esc["accents"][k])
    check("Esencial != Día renombrado", diffs >= 8 and esc["glass"]["opacity"] == 1.0
          and esc["blur"] is False and esc["panel"] != dia["panel"],
          f"{diffs} colores distintos, opaco, sin blur, panel {esc['panel']['height']}px fijo")
    check("Día/Noche misma geometría (intencional)", dia["panel"] == noche["panel"])
    gen = subprocess.run([sys.executable, str(ROOT / "generar.py"), "--check"],
                         capture_output=True, text=True)
    check("sin deriva tokens<->archivos", gen.returncode == 0, gen.stdout.strip())
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    check("README honesto", "No probado" in readme and "No son capturas reales" in readme
          and "sin ver" in readme)
    audit_install()
    passed = sum(1 for _, ok in RESULTS if ok)
    print(f"\n{passed}/{len(RESULTS)} PASS")
    for key, (sel, txt, glass) in MINIMA.items():
        print(f"  {key}: selección {sel:.2f}:1, peor texto {txt:.2f}:1, "
              f"peor cristal {glass:.2f}:1")
    return 0 if passed == len(RESULTS) else 1


MUTATIONS = [
    ("selección Día vuelve al 2,93:1",
     "color-schemes/AureaDia.colors", "ForegroundNormal=255,255,255",
     "ForegroundNormal=21,24,36"),
    ("cristal panel Día 0,88 -> 0,50",
     "plasma/desktoptheme/aurea-dia/widgets/panel-background.svg",
     'id="center" x="8" y="8" width="48" height="48" fill="#FFFFFF" fill-opacity="0.88"',
     'id="center" x="8" y="8" width="48" height="48" fill="#FFFFFF" fill-opacity="0.5"'),
    ("Cielo de defaults inexistente",
     "plasma/look-and-feel/org.lucius.aurea.noche/contents/defaults",
     "Image=aurea-cielo-noche", "Image=aurea-cielo-roto"),
    ("splash Noche con color ajeno",
     "plasma/look-and-feel/org.lucius.aurea.noche/contents/splash/Splash.qml",
     'color: "#1E1B2E"', 'color: "#FF0000"'),
]


def mutations():
    print("\n== Mutaciones: cada copia rota debe FALLAR ==")
    all_detected = True
    for name, rel, old, new in MUTATIONS:
        with tempfile.TemporaryDirectory() as tmp:
            copy = pathlib.Path(tmp) / "pkg"
            shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns("__pycache__"))
            target = copy / rel
            text = target.read_text(encoding="utf-8")
            assert old in text, (name, rel)
            target.write_text(text.replace(old, new, 1), encoding="utf-8")
            r = subprocess.run([sys.executable, str(copy / "verificar.py")],
                               capture_output=True, text=True)
            fails = [ln for ln in r.stdout.splitlines() if ln.startswith("FAIL")]
            detected = r.returncode != 0 and bool(fails)
            all_detected &= detected
            print(f"{'PASS' if detected else 'FAIL'} mutación detectada: {name} "
                  f"-> exit {r.returncode}, {len(fails)} FAIL")
            for ln in fails[:3]:
                print(f"     {ln}")
    return 0 if all_detected else 1


if __name__ == "__main__":
    code = main()
    if "--mutaciones" in sys.argv:
        code = mutations() or code
    sys.exit(code)
