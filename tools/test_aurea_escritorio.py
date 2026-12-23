# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for tools/aurea_escritorio.py. Run: python3 -m unittest discover -s tools -v"""
from __future__ import annotations

import html
import json
import re
import sys
import unittest
import urllib.parse
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aurea_escritorio as desk  # noqa: E402
import aurea_kit as kit  # noqa: E402

try:
    from PIL import Image
except ImportError:
    Image = None

PAGE = desk.page()
STYLE = (desk.PAGE_DIR / "escritorio.css").read_text(encoding="utf-8")
SCRIPT = (desk.PAGE_DIR / "escritorio.js").read_text(encoding="utf-8")
GUIDE = (desk.PAGE_DIR / "README.md").read_text(encoding="utf-8")
KIT = kit.outputs()[kit.KIT_DIR / "aurea.css"]
PROFILES = ("mac", "win")       # who comes from neither uses the shortcuts of Windows

# Class names that the page takes from the kit on purpose, or that do no harm. Any other name that
# both use would get the kit's style by surprise, as happened with "view" and "drop".
SHARED = set("""acts ask avatar box btn cap cenit chip clock close ctl disc fi fill glass has-side hint i ic it kb lead lg lights main
    mat-solido max media menu mi min name now off on pill primary quiet radio search sec seg sep side sm st step stop sw symbol table tail
    tb theme-dia theme-noche tip tl todo toolbar view well widget win""".split())


def classes(css: str) -> set[str]:
    """The class names in the selectors of a style sheet."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return {name for selector in re.findall(r"(?:^|[{}])([^{}]+)(?=\{)", css) for name in re.findall(r"\.([a-zA-Z][\w-]*)", selector)}


def shortcut(keys: str, profile: str) -> str:
    """What a mark such as «M C» or «Super Q|Alt F4» means for a profile. Follows writeKeys() of the script."""
    mac, _, other = keys.partition("|")
    text = mac if profile == "mac" or "|" not in keys else other
    return re.sub(r"^M ", "Super " if profile == "mac" else "Ctrl ", text)


class Menus(HTMLParser):
    """The lines of the menus of each application: label, keys and what they do."""

    def __init__(self) -> None:
        super().__init__()
        self.apps: dict[str, list[list[str]]] = {}
        self.app, self.line = "", None

    def handle_starttag(self, tag: str, attributes: list) -> None:
        about = dict(attributes)
        if tag == "div" and "data-menus" in about:
            self.app = about["data-menus"]
        elif tag == "div" and about.get("class") == "status":
            self.app = ""
        elif self.app and tag == "button" and about.get("class") == "it" and "data-do" in about:
            self.line = ["", "", ":".join(filter(None, (about["data-do"], about.get("data-arg"))))]
        elif self.line and "data-keys" in about:
            self.line[1] = about["data-keys"]

    def handle_data(self, data: str) -> None:
        if self.line:
            self.line[0] += data

    def handle_endtag(self, tag: str) -> None:
        if self.line and tag == "button":
            self.apps.setdefault(self.app, []).append(self.line)
            self.line = None


MENUS = Menus()
MENUS.feed(PAGE)


class Files(unittest.TestCase):
    def test_the_committed_page_is_up_to_date(self) -> None:
        self.assertTrue(desk.PAGE.is_file() and desk.PAGE.read_text(encoding="utf-8") == PAGE,
                        "run python3 tools/aurea_escritorio.py and commit the result")

    def test_linked_files_exist(self) -> None:
        links = [link for link in re.findall(r'(?:src|href)="([^"#]+)"', PAGE) if not link.startswith("data:")]
        self.assertGreater(len(links), 6)
        for link in links:
            with self.subTest(link=link):
                self.assertTrue((desk.PAGE_DIR / urllib.parse.unquote(html.unescape(link))).is_file())

    def test_nothing_comes_from_the_network(self) -> None:
        for name, text in (("page", PAGE), ("style", STYLE), ("script", SCRIPT)):
            with self.subTest(file=name):
                self.assertEqual(set(re.findall(r"https?://[^\s\"'<>)]+", text)) - {"http://www.w3.org/2000/svg"}, set())
                for way in ("@import", "fetch(", "XMLHttpRequest", "WebSocket", "localStorage", "document.cookie", "eval(", "new Function"):
                    self.assertNotIn(way, text)

    def test_the_single_file_needs_no_other(self) -> None:
        text = desk.single()
        self.assertEqual(re.findall(r'(?:src|href)="(?!data:|#)[^"]+"', text), [])
        wanted = set(re.findall(r'data-inside="([^"]+)"', text))
        self.assertGreater(len(wanted), 3)
        self.assertEqual(wanted, set(json.loads(re.search(r"const inside = (\{.*?\});\n", text).group(1))))

    def test_only_free_fonts(self) -> None:
        for font in ("SF Pro", "SF Mono", "San Francisco", "-apple-system", "BlinkMacSystemFont", "Segoe", "Helvetica", "Arial"):
            with self.subTest(font=font):
                self.assertNotIn(font, PAGE + STYLE + SCRIPT)


class Style(unittest.TestCase):
    def test_every_custom_property_is_defined(self) -> None:
        everything = "\n".join((KIT, PAGE, STYLE))
        defined = set(re.findall(r"(--[\w-]+)\s*:", everything)) | set(re.findall(r'["`](--[\w-]+)["`]', SCRIPT))
        used = set(re.findall(r"var\((--[\w-]+)\s*\)", STYLE))   # those with no fallback
        self.assertEqual(sorted(used - defined), [])

    def test_no_class_takes_the_style_of_the_kit_by_surprise(self) -> None:
        self.assertEqual(sorted((classes(STYLE) & classes(KIT)) - SHARED), [])

    def test_every_glyph_is_defined_and_used(self) -> None:
        drawn = re.sub(r"<defs>.*?</defs>", "", PAGE, flags=re.S)
        for prefix, names in (("e", set(desk.GLYPHS)), ("g", set(kit.GLYPHS))):
            used = set(re.findall(rf"#{prefix}-([\w-]+)", drawn + SCRIPT))
            with self.subTest(prefix=prefix):
                self.assertEqual(sorted(used - names), [])
        self.assertEqual(sorted(set(desk.GLYPHS) - set(re.findall(r"#e-([\w-]+)", drawn + SCRIPT))), [])

    def test_the_preferences_of_the_system_are_respected(self) -> None:
        for preference in ("prefers-reduced-motion", "prefers-reduced-transparency"):
            self.assertIn(preference, SCRIPT)
        self.assertIn("prefers-contrast", STYLE)
        self.assertIn(".proto.calm { --move: 0ms; }", STYLE)
        self.assertIn("const most = calm() ? 0 : BIG;", SCRIPT)     # the icons of the dock do not grow

    def test_the_focus_cannot_scroll_the_screen(self) -> None:
        """With "hidden", tabbing to something that waits outside would move the whole desktop."""
        for box in ("canvas", "stage"):
            with self.subTest(box=box):
                self.assertRegex(STYLE, rf"(?m)^\.{box} \{{[^}}]*overflow: clip;")


class Moments(unittest.TestCase):
    def test_every_moment_can_be_opened_and_is_explained(self) -> None:
        for moment in desk.MOMENTS:
            with self.subTest(moment=moment.key):
                self.assertIn(f'class="moment" data-go="{moment.key}"', PAGE)
                self.assertIn(f'data-note="{moment.key}"', PAGE)
                self.assertRegex(SCRIPT, rf"(?m)^    {moment.key}\(\)")

    def test_the_guide_has_every_moment_and_every_gesture(self) -> None:
        for moment in desk.MOMENTS:
            with self.subTest(moment=moment.key):
                self.assertRegex(GUIDE, rf"(?m)^\| \*\*{re.escape(moment.name)}\*\* \(`{moment.key}`\) \|")
        for gesture in desk.gestures():
            with self.subTest(gesture=gesture.key):
                self.assertRegex(GUIDE, rf"(?m)^\| \*\*{gesture.name}\*\* \| {re.escape(gesture.when)} \|")

    def test_the_letters_of_the_page_are_the_ones_it_says(self) -> None:
        letters = dict(re.findall(r'(\w): "(\w+)"', re.search(r"const KEYS = \{([^}]*)\}", SCRIPT).group(1)))
        self.assertEqual({moment.here.lower(): moment.key for moment in desk.MOMENTS if moment.here}, letters)

    def test_everything_that_can_be_pressed_does_something(self) -> None:
        known = set(re.findall(r"(?:^\s*|[{,]\s*)(\w+)(?=: ?(?:\(|_|\w+ =>)|, \w+: \()", re.search(r"const DO = \{(.*?)\n  \};", SCRIPT, re.S).group(1), re.M))
        self.assertEqual(sorted(set(re.findall(r'data-do="([^"]+)"', PAGE)) - known), [])
        for key in set(re.findall(r'data-do="(?:app)" data-arg="([^"]+)"', PAGE)):
            with self.subTest(app=key):
                self.assertIn(key, desk.WORDS)
        for key in set(re.findall(r'data-do="go" data-arg="([^"]+)"', PAGE)):
            with self.subTest(moment=key):
                self.assertIn(key, {moment.key for moment in desk.MOMENTS})

    def test_the_page_says_that_it_is_invented(self) -> None:
        self.assertIn('<html lang="es">', PAGE)
        self.assertIn("Es un prototipo de diseño, no el sistema.", PAGE)

    def test_nothing_of_a_new_computer_is_shared_without_asking(self) -> None:
        privacy = re.search(r'aria-label="Tu privacidad".*?</section>', PAGE, re.S).group(0)
        self.assertEqual(set(re.findall(r'role="switch" aria-checked="(\w+)"', privacy)), {"false"})
        brain = re.search(r'aria-label="Uriel" hidden>.*?</section>', PAGE[PAGE.index("data-step="):], re.S).group(0)
        self.assertRegex(brain, r'aria-checked="true">.*?<b>En tu equipo</b>')


class Shortcuts(unittest.TestCase):
    """No shortcut may mean two things at the same time: that is what the plan of the design asks."""
    SAME = {"go:cambiar", "go:general", "go:lux"}

    def everywhere(self, profile: str) -> dict[str, str]:
        """The shortcuts of the system, with what each one does."""
        found = {shortcut("Super Espacio", profile): "go:lux", shortcut("Super U", profile): "uriel"}
        system = [item for item in desk.SYSTEM_MENU if item]
        window = [item for item in desk.WINDOW_MENU[1] if item]
        for item in system + window + [sub for item in system + window for sub in item.sub]:
            if item.keys and shortcut(item.keys, profile):
                self.add(found, shortcut(item.keys, profile), f"{item.do}:{item.arg}".rstrip(":") if item.do else item.label, profile)
        for moment in desk.MOMENTS:
            if moment.keys:
                action = "zone:izquierda" if moment.key == "mosaicos" else f"go:{moment.key}"
                self.add(found, shortcut(moment.keys, profile), action, profile)
        return found

    def add(self, found: dict[str, str], keys: str, action: str, profile: str) -> None:
        self.assertIn(found.setdefault(keys, action), {action}, f"{keys} means two things ({profile})")

    def test_the_ones_of_the_system(self) -> None:
        for profile in PROFILES:
            with self.subTest(profile=profile):
                self.assertGreater(len(self.everywhere(profile)), 12)

    def test_the_ones_of_each_application(self) -> None:
        for profile in PROFILES:
            system = self.everywhere(profile)
            for app in desk.MENUS:
                lines = [line for line in MENUS.apps[app] if line[1]]
                self.assertGreater(len(lines), 5)
                own: dict[str, str] = {}
                for label, marks, action in lines:
                    keys = shortcut(marks, profile)
                    if not keys:
                        continue
                    with self.subTest(profile=profile, app=app, keys=keys):
                        self.assertEqual(own.setdefault(keys, label), label, f"{keys}: {own[keys]} and {label}")
                        if action != system.get(keys, action):
                            # Asking Uriel about a file opens Uriel, with the question already written.
                            self.assertEqual((keys, action.split(":")[0]), ("Super U", "ask"), f"{keys} is «{label}» in {app} and {system[keys]} everywhere")

    def test_the_ones_that_the_plan_fixes(self) -> None:
        for profile in PROFILES:
            with self.subTest(profile=profile):
                system = self.everywhere(profile)
                self.assertEqual((system["Super Espacio"], system["Super U"]), ("go:lux", "uriel"))
        self.assertEqual((shortcut("M C", "mac"), shortcut("M C", "win")), ("Super C", "Ctrl C"))

    def test_the_guide_says_the_same(self) -> None:
        marks = {"Lux": "Super Espacio", "Uriel": "Super U"}
        marks.update({moment.name.split(",")[0]: moment.keys for moment in desk.MOMENTS if moment.keys and moment.key not in ("lux", "cenit")})
        must = set(marks)
        marks.update({item.label.rstrip("…"): item.keys for item in desk.SYSTEM_MENU + desk.WINDOW_MENU[1] if item and item.keys})
        marks.update({"Copiar": "M C", "Salir de la aplicación": next(keys for label, keys, _ in MENUS.apps["arca"] if label.startswith("Salir"))})
        table = GUIDE.split("## Atajos")[1].split("\n##")[0]
        said = {name: (mac.replace(" + ", " "), win.replace(" + ", " ")) for name, mac, win in re.findall(r"(?m)^\| ([^|`]+) \| `([^`]+)` \| `([^`]+)` \|$", table)}
        self.assertEqual(sorted(must - set(said)), [])
        for name, keys in said.items():
            with self.subTest(name=name):
                self.assertEqual(keys, tuple(shortcut(marks[name], profile) for profile in PROFILES))


class Movement(unittest.TestCase):
    def test_the_numbers_are_the_ones_of_the_tokens(self) -> None:
        values = desk.motion()
        for name in ("suave", "agil", "rebote"):
            omega = 2 * desk.math.pi / values[f"spring.{name}.response"]
            with self.subTest(spring=name):
                self.assertAlmostEqual(values[f"spring.{name}.stiffness"], omega ** 2, delta=1)
                self.assertAlmostEqual(values[f"spring.{name}.damping"], 2 * values[f"spring.{name}.damping-ratio"] * omega, delta=.1)
                self.assertAlmostEqual(desk.spring_at(name, 0), 0)
                self.assertAlmostEqual(desk.spring_at(name, 2), 1, places=3)
                self.assertIn(f"{values[f'spring.{name}.stiffness']:g}", KIT)

    def test_nothing_makes_anyone_wait(self) -> None:
        """The plan asks for a third of a second at most until things are in their place."""
        self.assertLessEqual(desk.settles("suave"), 350)
        self.assertLessEqual(desk.settles("agil"), 350)
        self.assertLessEqual(desk.motion()["signature.rayo.duration"]["value"], 350)

    def test_the_guide_has_the_numbers_of_the_springs(self) -> None:
        values = desk.motion()
        for title, name in (("Suave", "suave"), ("Ágil", "agil"), ("Con rebote", "rebote")):
            numbers = " | ".join(f"{values[f'spring.{name}.{part}']:g}".replace(".", ",") for part in ("stiffness", "damping", "damping-ratio"))
            with self.subTest(spring=name):
                self.assertIn(f"| {title} | {numbers} |", GUIDE)

    def test_every_gesture_says_what_happens_with_less_motion(self) -> None:
        self.assertEqual(PAGE.count("<dt>Con movimiento reducido</dt>"), len(desk.gestures()))
        for gesture in desk.gestures():
            with self.subTest(gesture=gesture.key):
                self.assertTrue(gesture.calm)

    @unittest.skipUnless(Image, "needs Pillow")
    def test_the_light_of_the_skies_is_the_one_of_the_pictures(self) -> None:
        for name, cells in desk.LIGHT.items():
            with Image.open(kit.SKIES_DIR / kit.SKIES[name]) as sky:
                small = sky.convert("RGB").resize((16, 9), Image.BOX)
            made = [small.getpixel((column, row)) for row in range(9) for column in range(16)]
            said = [tuple(int(cells[i + shift:i + shift + 2], 16) for shift in (0, 2, 4)) for i in range(0, len(cells), 6)]
            with self.subTest(sky=name):
                self.assertEqual(len(said), 16 * 9)
                self.assertLessEqual(max(abs(a - b) for one, two in zip(made, said) for a, b in zip(one, two)), 2)


if __name__ == "__main__":
    unittest.main()
