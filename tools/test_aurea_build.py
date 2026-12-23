#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for aurea_build.py, the generator of the Plasma look.

They check that the committed files under theme/plasma/ are the generated ones, that the
frames have the nine pieces KSvg's FrameSvg looks up and stay inside their bounds, that the
dock gives its icons the size and the pitch of the design, that the colour schemes keep the
contrast of the tokens, and that the parts of the global theme name each other.

Usage (from the repository root, Python 3.9 or newer, standard library only):

    python3 -m unittest discover -s tools -v
"""
from __future__ import annotations

import configparser
import contextlib
import io
import json
import re
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aurea_build as ab  # noqa: E402
import aurea_icons as icons  # noqa: E402
from test_aurea_aurorae import SVG, bounds, groups, points  # noqa: E402

PIECE = re.compile(r"^(.*?)(topleft|topright|bottomleft|bottomright|top|bottom|left|right|center)$")


def read_config(text: str) -> configparser.ConfigParser:
    parser = configparser.ConfigParser(interpolation=None, comment_prefixes=("#",))
    parser.optionxform = str
    # KConfig nests groups as [a][b]; a section name can hold the inner brackets.
    parser.SECTCRE = re.compile(r"^\[(?P<header>.+)\]$")
    parser.read_string(text)
    return parser


def luminance(rgb: tuple) -> float:
    channels = [c / 255 for c in rgb]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(a: str, b: str) -> float:
    one, two = (luminance(tuple(int(v) for v in colour.split(","))) for colour in (a, b))
    return (max(one, two) + 0.05) / (min(one, two) + 0.05)


class BuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.files = ab.outputs()
        cls.svgs = {path: ET.fromstring(text) for path, text in cls.files.items() if path.endswith(".svg")}

    def test_committed_files_are_up_to_date(self) -> None:
        self.assertEqual(ab.stale(self.files), [], "run python3 tools/aurea_build.py and commit the result")

    def test_check_mode_reports_a_stale_file(self) -> None:
        report = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(report):
            out = Path(tmp)
            self.assertEqual(ab.main(["--out", str(out)]), 0)
            self.assertEqual(ab.main(["--check", "--out", str(out)]), 0)
            (out / "color-schemes" / "AureaDia.colors").write_text("[General]\n", encoding="utf-8")
            (out / "color-schemes" / "Old.colors").write_text("[General]\n", encoding="utf-8")
            self.assertEqual(ab.main(["--check", "--out", str(out)]), 1)
        self.assertIn("out of date: color-schemes/AureaDia.colors", report.getvalue())
        self.assertIn("out of date: color-schemes/Old.colors", report.getvalue())

    def test_the_applets_of_the_panels_exist(self) -> None:
        """Those of LUCIUS; the image has KDE's."""
        used = set()
        for theme in ab.GLOBAL.values():
            used |= set(re.findall(r'addWidget\("(org\.lucius\.[^"]+)"\)', self.files[
                f"look-and-feel/{theme}/contents/layouts/org.kde.plasma.desktop-layout.js"]))
        applets = ab.OUT.parent / "plasmoids"
        self.assertEqual(used, {path.name for path in applets.iterdir() if path.is_dir()})
        for name in used:
            applet = json.loads((applets / name / "metadata.json").read_text(encoding="utf-8"))
            self.assertEqual(applet["KPackageStructure"], "Plasma/Applet")
            self.assertEqual(applet["KPlugin"]["Id"], name)
            self.assertIn("Name[es]", applet["KPlugin"])
            self.assertTrue((applets / name / "contents/ui/main.qml").is_file())

    def test_frames_have_nine_pieces_inside_their_bounds(self) -> None:
        """A piece larger than its bounds would be drawn shrunk by KSvg."""
        for path, root in self.svgs.items():
            found = groups(root)
            prefixes = {}
            for name in found:
                match = PIECE.match(name)
                if match and "expander" not in name and "hint" not in name:
                    prefixes.setdefault(match.group(1), set()).add(match.group(2))
            for prefix, pieces in prefixes.items():
                if len(pieces) < 4:            # a plain element that ends like a piece
                    continue
                missing = set(ab.PIECES) - pieces - ({"center"} if prefix.endswith("shadow-") else set())
                self.assertEqual(missing, set(), f"{path}: {prefix}")
                for piece in pieces:
                    x0, y0, x1, y1 = bounds(found[prefix + piece])
                    for element in list(found[prefix + piece])[1:]:
                        for x, y in points(element):
                            self.assertTrue(x0 - 0.02 <= x <= x1 + 0.02 and y0 - 0.02 <= y <= y1 + 0.02,
                                            f"{path}: {prefix}{piece} draws ({x}, {y}) outside {x0, y0, x1, y1}")

    def hint(self, path: str, name: str, size: str) -> float:
        for element in self.svgs[path].iter():
            if element.get("id") == name:
                rect = element if element.tag == f"{SVG}rect" else list(element)[0]
                return float(rect.get(size))
        raise AssertionError(f"{path}: no {name}")

    def test_the_icons_of_the_dock(self) -> None:
        """Plasma gives a task the height of the panel plus its side margins times iconSpacing."""
        for theme in ab.THEMES:
            layout = self.files[f"look-and-feel/{ab.GLOBAL[theme]}/contents/layouts/org.kde.plasma.desktop-layout.js"]
            spacing = int(re.search(r'writeConfig\("iconSpacing", (-?\d+)\)', layout).group(1))
            tasks = f"desktoptheme/{ab.STYLES[theme]}/widgets/tasks.svg"
            for prefix, along, across in (("", ("left", "right"), ("top", "bottom")), ("west-", ("top", "bottom"), ("left", "right")),
                                          ("east-", ("top", "bottom"), ("left", "right"))):
                read = {side: self.hint(tasks, f"{prefix}normal-hint-{side}-margin", "width" if side in ("left", "right") else "height")
                        for side in along + across}
                pitch = ab.NIMBO_HEIGHT + spacing * sum(read[side] for side in along)
                self.assertEqual(pitch, ab.NIMBO_PITCH, prefix)
                self.assertEqual(pitch - sum(read[side] for side in along), ab.NIMBO_ICON, prefix)
                self.assertEqual(ab.NIMBO_HEIGHT - sum(read[side] for side in across), ab.NIMBO_ICON, prefix)
            for version in ("", "solid/", "translucent/"):     # the bin
                panel = f"desktoptheme/{ab.STYLES[theme]}/{version}widgets/panel-background.svg"
                margins = self.hint(panel, "south-hint-top-margin", "height") + self.hint(panel, "south-hint-bottom-margin", "height")
                self.assertEqual(ab.NIMBO_HEIGHT - margins, ab.NIMBO_ICON, panel)

    def test_colour_schemes_can_be_read(self) -> None:
        for theme in ab.THEMES:
            scheme = read_config(self.files[f"color-schemes/{ab.SCHEMES[theme]}.colors"])
            for group in ("Window", "View", "Button", "Tooltip", "Complementary", "Header", "Selection"):
                colours = scheme[f"Colors:{group}"]
                for name, least in (("ForegroundNormal", 4.5), ("ForegroundLink", 4.5), ("ForegroundInactive", 4.5),
                                    ("ForegroundNegative", 4.5), ("ForegroundNeutral", 4.5), ("ForegroundPositive", 4.5)):
                    ratio = contrast(colours[name], colours["BackgroundNormal"])
                    self.assertGreaterEqual(ratio, least, f"{theme} {group} {name}: {ratio:.2f}")

    def test_the_menus_under_the_pointer_can_be_read(self) -> None:
        """Plasma writes them with the text of a selection, whatever their background is."""
        for style in ab.STYLES.values():
            colours = read_config(self.files[f"desktoptheme/{style}/colors"])["Colors:Selection"]
            pieces = groups(self.svgs[f"desktoptheme/{style}/widgets/menubaritem.svg"])
            for prefix in ("hover-", "pressed-"):
                shape = list(pieces[prefix + "center"])[1]
                self.assertEqual(shape.get("fill-opacity", "1"), "1", f"{style} {prefix}")
                fill = ",".join(str(int(shape.get("fill")[i:i + 2], 16)) for i in (1, 3, 5))
                ratio = contrast(colours["ForegroundNormal"], fill)
                self.assertGreaterEqual(ratio, 4.5, f"{style} {prefix}: {ratio:.2f}")

    def test_the_texts_on_glass_can_be_read(self) -> None:
        """Over the worst background: black behind the glass of Día, white behind that of Noche."""
        for theme, behind in (("dia", (0.0,) * 3), ("noche", (1.0,) * 3)):
            tint, alpha = ab.Look.of(theme).rgba(f"surface.{ab.MATERIAL}")
            self.assertLess(alpha, 1)
            surface = ",".join(str(round(v * 255)) for v in ab.over(tint, alpha, behind))
            colours = read_config(self.files[f"desktoptheme/{ab.STYLES[theme]}/colors"])
            for group in ("Window", "View", "Header", "Tooltip"):
                for name in ("ForegroundNormal", "ForegroundInactive"):
                    ratio = contrast(colours[f"Colors:{group}"][name], surface)
                    self.assertGreaterEqual(ratio, 4.5, f"{theme} {group} {name}: {ratio:.2f}")

    def tint(self, path: str, prefix: str = "") -> float:
        """The opacity of the middle of a frame."""
        shape = list(groups(self.svgs[path])[f"{prefix}center"])[1]
        return float(shape.get("fill-opacity", "1"))

    def test_the_hover_and_the_focus_hug_the_control(self) -> None:
        """Plasma draws them outside it, as far as their margins say."""
        drawn = {"button": {"hover-": 0, "focus-": 4, "toolbutton-focus-": 4}, "lineedit": {"hover-": 0, "focus-": 2, "focusframe-": 2}}
        for style in ab.STYLES.values():
            for name, distances in drawn.items():
                for prefix, distance in distances.items():
                    for side in ("top", "bottom", "left", "right"):
                        margin = self.hint(f"desktoptheme/{style}/widgets/{name}.svg", f"{prefix}hint-{side}-margin",
                                           "height" if side in ("top", "bottom") else "width")
                        self.assertGreater(margin, 0, "KSvg would take the width of the border")
                        self.assertAlmostEqual(margin, distance, 2, f"{name} {prefix}{side}")

    def test_what_floats_is_glass(self) -> None:
        """Glass where KWin blurs, nearly opaque where it does not, and solid where the user asks."""
        for theme, style in ab.STYLES.items():
            look = ab.Look.of(theme)
            for name, prefix, material in (("widgets/panel-background", "north-", "glass-thin"), ("widgets/panel-background", "south-", "glass-thin"),
                                           ("dialogs/background", "", "glass"), ("widgets/tooltip", "", "glass")):
                self.assertAlmostEqual(self.tint(f"desktoptheme/{style}/translucent/{name}.svg", prefix), look.rgba(f"surface.{material}")[1], 3)
                self.assertEqual(self.tint(f"desktoptheme/{style}/{name}.svg", prefix), ab.NO_BLUR_ALPHA)
                self.assertEqual(self.tint(f"desktoptheme/{style}/solid/{name}.svg", prefix), 1)
            # Plasma blurs behind the desktop widgets only with these pieces.
            for version in ("", "translucent/"):
                widgets = f"desktoptheme/{style}/{version}widgets/background.svg"
                self.assertAlmostEqual(self.tint(widgets, "blurred-"), look.rgba("surface.glass")[1], 3)
                self.assertEqual(self.tint(widgets, "blurred-mask-"), 1)
                self.assertEqual(self.hint(widgets, "blurred-hint-left-margin", "width"), self.hint(widgets, "hint-left-margin", "width"))

    def test_the_dock_is_blurred_up_to_its_corners(self) -> None:
        """KSvg forgets the corner pieces of a mask when the files have the date 0, as in OSTree."""
        thick, radius = ab.NIMBO_HEIGHT, round(ab.Look.of("noche").radius("dock"))
        for style in ab.STYLES.values():
            for version in ("", "translucent/", "solid/"):
                path = f"desktoptheme/{style}/{version}widgets/panel-background.svg"
                pieces = groups(self.svgs[path])
                for side, ends, size in (("south", ("left", "right"), (radius, thick)), ("west", ("top", "bottom"), (thick, radius)),
                                         ("east", ("top", "bottom"), (thick, radius))):
                    mask = {name.rpartition("-")[2] for name in pieces if name.startswith(f"mask-{side}-")}
                    self.assertEqual(mask, {*ends, "center"}, path)
                    for end in ends:
                        box = list(pieces[f"mask-{side}-{end}"])[0]
                        self.assertEqual((float(box.get("width")), float(box.get("height"))), size, f"{path} {side} {end}")
                        # The end has the two corners of the frame, and nothing else is round.
                        self.assertEqual(list(pieces[f"mask-{side}-{end}"])[1].get("d").count("A"), 2)

    def test_the_bars_stay_of_glass_over_a_window(self) -> None:
        """Plasma's own panels turn solid when a window touches them."""
        for theme in ab.GLOBAL.values():
            script = self.files[f"look-and-feel/{theme}/contents/layouts/org.kde.plasma.desktop-layout.js"]
            for panel in ("cenit", "nimbo"):
                self.assertIn(f'{panel}.opacity = "translucent";', script)

    def test_the_blur_of_kwin_is_the_one_of_the_material(self) -> None:
        installed = read_config((ab.cc.ROOT / "image/system_files/etc/xdg/kwinrc").read_text(encoding="utf-8"))["Effect-blur"]
        for theme in ab.THEMES:
            self.assertEqual({key: int(value) for key, value in installed.items()}, ab.kwin_blur(ab.Look.of(theme)))

    def test_the_terminal_can_be_read_over_anything(self) -> None:
        """It is glass: behind there may be a white document, or a black film."""
        scheme = read_config(self.files["konsole/Lucius.colorscheme"])
        self.assertEqual(scheme["General"]["Blur"], "true")
        opacity = float(scheme["General"]["Opacity"])
        self.assertLess(opacity, 1)
        background = [int(v) / 255 for v in scheme["Background"]["Color"].split(",")]
        for behind in (ab.WHITE, (0, 0, 0)):
            seen = ",".join(str(round(v * 255)) for v in ab.over(background, opacity, behind))
            for name in ("Foreground", *(f"Color{number}{kind}" for number in range(1, 8) for kind in ("", "Intense"))):
                self.assertGreaterEqual(contrast(scheme[name]["Color"], seen), 4.5, name)
            self.assertGreaterEqual(contrast(scheme["Color0Intense"]["Color"], seen), 3, "the grey of the comments")
        self.assertEqual(len({scheme[f"Color{number}"]["Color"] for number in range(8)}), 8)

    def test_the_terminal_starts_with_its_profile(self) -> None:
        name = read_config((ab.cc.ROOT / "image/system_files/etc/xdg/konsolerc").read_text(encoding="utf-8"))
        profile = read_config(self.files[f"konsole/{name['Desktop Entry']['DefaultProfile']}"])
        self.assertIn(f"konsole/{profile['Appearance']['ColorScheme']}.colorscheme", self.files)
        self.assertTrue(profile["General"]["Name"], "Konsole leaves out a profile without a name")

    def test_the_code_has_the_colours_of_the_theme(self) -> None:
        """KDE picks the colours of an editor by the background and the selection of the colour scheme."""
        for theme in ab.THEMES:
            code = json.loads(self.files[f"syntax-highlighting/{ab.STYLES[theme]}.theme"])
            scheme = read_config(self.files[f"color-schemes/{ab.SCHEMES[theme]}.colors"])
            page, selection = ("#" + "".join(f"{int(v):02x}" for v in scheme[f"Colors:{group}"]["BackgroundNormal"].split(","))
                               for group in ("View", "Selection"))
            editor = code["editor-colors"]
            self.assertEqual((editor["BackgroundColor"], editor["TextSelection"]), (page, selection), theme)

            def ratio(text: str, behind: str) -> float:
                return ab.cc.contrast(*(ab.cc.parse_literal(colour)[0] for colour in (text, behind)))

            # Every kind of text can be read on the page, on the line of the cursor and selected.
            self.assertEqual(len(code["text-styles"]), 31)
            for name, style in code["text-styles"].items():
                for behind in (page, editor["CurrentLine"], style.get("background-color", page)):
                    self.assertGreaterEqual(ratio(style["text-color"], behind), 4.5, f"{theme}: {name} on {behind}")
                self.assertGreaterEqual(ratio(style["selected-text-color"], selection), 4.5, f"{theme}: {name}")
            ink = code["text-styles"]["Normal"]["text-color"]
            for name in ("SearchHighlight", "ReplaceHighlight", "BracketMatching", "CodeFolding", "TemplateBackground",
                         "TemplatePlaceholder", "TemplateFocusedPlaceholder", "TemplateReadOnlyPlaceholder"):
                self.assertGreaterEqual(ratio(ink, editor[name]), 4.5, f"{theme}: {name}")
            self.assertGreaterEqual(ratio(editor["LineNumbers"], editor["IconBorder"]), 3, theme)
            self.assertEqual(len(editor), 28)

    def test_a_tool_button_that_is_on_is_readable(self) -> None:
        """Its icon and text are the link colour, over a tint of the accent on the bar."""
        for theme in ab.THEMES:
            scheme = read_config(self.files[f"color-schemes/{ab.SCHEMES[theme]}.colors"])
            accent, link, bar = ([int(v) / 255 for v in scheme[f"Colors:{group}"][key].split(",")]
                                 for group, key in (("Selection", "BackgroundNormal"), ("Window", "ForegroundLink"),
                                                    ("Header", "BackgroundNormal")))
            tint = ab.over(accent, ab.TINT, bar)
            ratio = contrast(",".join(str(round(v * 255)) for v in link), ",".join(str(round(v * 255)) for v in tint))
            self.assertGreaterEqual(ratio, 4.5, f"{theme}: {ratio:.2f}")

    def test_the_global_theme_names_its_parts(self) -> None:
        for theme in ab.THEMES:
            defaults = read_config(self.files[f"look-and-feel/{ab.GLOBAL[theme]}/contents/defaults"])
            scheme = defaults["kdeglobals][General"]["ColorScheme"]
            self.assertIn(f"color-schemes/{scheme}.colors", self.files)
            self.assertIn(f"desktoptheme/{defaults['plasmarc][Theme']['name']}/metadata.json", self.files)
            decoration = defaults["kwinrc][org.kde.kdecoration2"]["theme"].replace("__aurorae__svg__", "")
            self.assertTrue((ab.cc.ROOT / "theme" / "aurorae" / decoration / "decoration.svg").is_file())
            self.assertEqual(defaults["kdeglobals][Icons"]["Theme"], "aurea")
            # Plasma reads the buttons of the windows from the layout, not from the defaults.
            buttons = read_config(self.files[f"look-and-feel/{ab.GLOBAL[theme]}/contents/layouts/defaults"])
            self.assertEqual(buttons["kwinrc][org.kde.kdecoration2"]["ButtonsOnLeft"], "XIA")
            self.assertNotIn("ButtonsOnLeft", defaults["kwinrc][org.kde.kdecoration2"])
            self.assertIn(f"wallpapers/{defaults['Wallpaper']['Image']}/metadata.json", self.files)
        # The names that the layout and the panels use are in the icon theme.
        self.assertIn(("svg", "lucius"), icons.theme().names)
        for path, text in self.files.items():
            if path.endswith("metadata.json"):
                metadata = json.loads(text)
                licence = metadata["license"] if path.startswith("union/") else metadata["KPlugin"]["License"]
                self.assertEqual(licence, "CC-BY-SA-4.0" if path.startswith("wallpapers/") else ab.LICENSE, path)

    def test_the_skies_can_be_told_apart(self) -> None:
        packages = {path.split("/")[1]: json.loads(text)["KPlugin"] for path, text in self.files.items() if path.startswith("wallpapers/")}
        self.assertEqual({name: about["Id"] for name, about in packages.items()}, {name: name for name in (ab.WALLPAPER, ab.OTHER_WALLPAPER)})
        self.assertEqual(len({about["Name"] for about in packages.values()}), 2)

    def test_the_splash_screen(self) -> None:
        """ksplashqml writes the stage in the first object of the theme that ksplashrc names."""
        for theme in ab.THEMES:
            package = f"look-and-feel/{ab.GLOBAL[theme]}/contents"
            named = read_config(self.files[f"{package}/defaults"])["ksplashrc][KSplash"]["Theme"]
            self.assertEqual(named, ab.GLOBAL[theme])
            qml = self.files[f"{package}/splash/Splash.qml"]
            self.assertRegex(qml, r"Rectangle \{\n    id: splash\n\n(    ///.*\n)?    property int stage\n")
            for picture in re.findall(r'source: "([^"]+)"', qml):
                self.assertIn(f"{package}/splash/{picture}", self.files)
            back = read_config(self.files[f"color-schemes/{ab.SCHEMES[theme]}.colors"])["Colors:Window"]["BackgroundNormal"]
            self.assertIn('color: "#{:02x}{:02x}{:02x}"'.format(*map(int, back.split(","))), qml)

    def test_union_sizes_have_four_values(self) -> None:
        """With two, Union reads the horizontal one first, unlike CSS."""
        css = self.files["union/aurea/contents/css/overrides.css"]
        self.assertEqual(css.count("{"), css.count("}"))
        plain = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
        for name, value in re.findall(r"\b(padding|margin|inset)\s*:\s*([^;]+);", plain):
            self.assertIn(len(value.split()), (1, 4), f"{name}: {value}")
        for name in set(re.findall(r"var\((--aurea-[\w-]+)\)", plain)):
            self.assertRegex(plain, rf"{name}\s*:", name)
        for image in re.findall(r'url\("?\.\./images/([^)"]+)"?\)', plain):
            self.assertIn(f"union/aurea/contents/images/{image}", self.files)


if __name__ == "__main__":
    unittest.main()
