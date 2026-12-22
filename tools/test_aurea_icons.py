#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for aurea_icons.py, the generator of the icon theme.

They check that the renders in theme/icons/ are the ones drawn from the originals, that the
index describes every folder the way KDE's icon loader reads it, that every size of the
desktop has its folder, that no name is an SVG in one size and a PNG in another, that the
drawings parse, that KDE can paint the glyphs and that the links have a target.

Usage (from the repository root, Python 3.9 or newer, standard library only):

    python3 -m unittest discover -s tools -v
"""
from __future__ import annotations

import base64
import configparser
import contextlib
import io
import json
import re
import shutil
import struct
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aurea_glyphs as glyphs  # noqa: E402
import aurea_icons as icons  # noqa: E402

SVG = "{http://www.w3.org/2000/svg}"
HREF = "{http://www.w3.org/1999/xlink}href"
# What the desktop and its applications ask for (see docs/diseno/TEMA.md).
NEEDED = """org.kde.dolphin system-file-manager utilities-terminal systemsettings plasmadiscover user-trash user-trash-full
    inode-directory folder folder-documents folder-download folder-music folder-pictures folder-videos user-home user-desktop
    drive-harddisk drive-removable-media text-plain text-html image-x-generic audio-x-generic video-x-generic package-x-generic
    go-previous go-next edit-find application-menu view-list-icons view-list-details view-list-tree edit-copy edit-paste
    window-close list-add configure network-wireless-signal-excellent network-wired-activated audio-volume-high audio-volume-muted
    battery-050 battery-050-charging notification-active dialog-information dialog-warning dialog-error preferences-desktop-theme
    preferences-system-network lucius applications-games""".split()


def png_size(data: bytes) -> tuple:
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    return struct.unpack(">II", data[16:24])


class IconThemeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.theme = icons.theme()
        cls.index = configparser.ConfigParser(interpolation=None, comment_prefixes=("#",))
        cls.index.optionxform = str
        cls.index.read_string(cls.theme.files["index.theme"].decode("utf-8"))

    def names(self, folder: str) -> set:
        prefix = folder + "/"
        paths = [p for p in list(self.theme.files) + list(self.theme.links) if p.startswith(prefix)]
        return {p[len(prefix):].rsplit(".", 1)[0] for p in paths}

    def test_renders_are_up_to_date(self) -> None:
        self.assertEqual(icons.stale(), [], "run python3 tools/aurea_icons.py --tiles and commit the result")

    def test_a_changed_render_is_reported(self) -> None:
        recorded = json.loads(icons.MANIFEST.read_text(encoding="utf-8"))
        recorded["design/aurea/v1/iconos/arca.webp"] = "0" * 64
        del recorded["theme/icons/64/arca.png"]
        with tempfile.TemporaryDirectory() as tmp:
            manifest = Path(tmp) / "manifest.json"
            manifest.write_text(json.dumps(recorded), encoding="utf-8")
            with mock.patch.object(icons, "MANIFEST", manifest):
                self.assertEqual(icons.stale(), ["not in the manifest: theme/icons/64/arca.png",
                                                 "changed: design/aurea/v1/iconos/arca.webp"])
                with contextlib.redirect_stderr(io.StringIO()), mock.patch.object(sys, "argv", ["aurea_icons.py", "--check"]):
                    self.assertEqual(icons.main(), 1)

    def test_the_index_lists_every_folder(self) -> None:
        head = self.index["Icon Theme"]
        plain, scaled = head["Directories"].split(","), head["ScaledDirectories"].split(",")
        self.assertEqual(sorted(plain + scaled), sorted(set(self.index.sections()) - {"Icon Theme"}))
        for name in plain + scaled:
            section = self.index[name]
            self.assertEqual(section["Type"], "Scalable")
            self.assertLessEqual(int(section["MinSize"]), int(section["Size"]))
            self.assertLessEqual(int(section["Size"]), int(section["MaxSize"]))
            self.assertEqual(name in scaled, "Scale" in section, name)
        for name in scaled:
            self.assertIn(name.split("@")[0], plain)
            self.assertIn(name, self.theme.links, "a folder for dense screens is a link to the plain one")
        self.assertEqual(head["Inherits"], "breeze,hicolor")
        self.assertEqual(head["FollowsColorScheme"], "true")

    def test_every_size_has_one_folder(self) -> None:
        """The folders of a group share out the sizes, without gaps and without two answers."""
        for group in ("apps", "mimetypes", "places", "actions", "status", "devices", "categories", "preferences"):
            spans = sorted((int(s["MinSize"]), int(s["MaxSize"])) for name, s in self.index.items()
                           if name.startswith(group + "/") and "@" not in name)
            self.assertEqual(spans[0][0], 1, group)
            self.assertGreaterEqual(spans[-1][1], 512, group)
            for (_, end), (start, _) in zip(spans, spans[1:]):
                self.assertEqual(start, end + 1, group)

    def test_every_size_has_the_same_names(self) -> None:
        """Otherwise KDE would take a name from Breeze, or draw a small icon large."""
        groups = {}
        for name in self.theme.folders:
            if "@" not in name:
                groups.setdefault(name.split("/")[0], []).append(name)
        for group, folders in groups.items():
            for folder in folders[1:]:
                self.assertEqual(self.names(folder), self.names(folders[0]), folder)

    def test_a_name_is_svg_or_png_never_both(self) -> None:
        kinds = {}
        for path in list(self.theme.files) + [p for p in self.theme.links if "." in p.rsplit("/", 1)[-1]]:
            name, _, kind = path.rsplit("/", 1)[-1].rpartition(".")
            kinds.setdefault(name, set()).add(kind)
        self.assertEqual([name for name, found in kinds.items() if len(found) > 1], [])

    def test_the_desktop_has_what_it_asks_for(self) -> None:
        known = {path.rsplit("/", 1)[-1].rsplit(".", 1)[0] for path in list(self.theme.files) + list(self.theme.links)}
        self.assertEqual([name for name in NEEDED if name not in known], [])

    def test_a_name_has_one_owner(self) -> None:
        theme = icons.Theme(icons.TILES)
        theme.add("actions/16", "one two", "svg", b"")
        for folder, names, kind in (("status/16", "two", "svg"), ("actions/22", "one", "png"), ("actions/16", "one", "svg"),
                                    ("actions/16", "three two", "svg")):
            with self.assertRaises(SystemExit, msg=f"{folder} {names} {kind}"):
                theme.add(folder, names, kind, b"")

    def test_drawings_parse_and_have_their_size(self) -> None:
        for path, content in self.theme.files.items():
            folder, _, name = path.rpartition("/")
            if not folder:
                continue
            size = int(folder.rsplit("/", 1)[-1])
            if name.endswith(".png"):
                self.assertEqual(png_size(content), (size, size), path)
                continue
            root = ET.fromstring(content)
            self.assertEqual((root.get("width"), root.get("height"), root.get("viewBox")), (str(size), str(size), f"0 0 {size} {size}"), path)
            for image in root.iter(f"{SVG}image"):
                data = base64.b64decode(image.get(HREF).split("base64,")[1])
                self.assertEqual(png_size(data), (size, size), path)

    def test_kde_can_paint_the_glyphs(self) -> None:
        """KDE replaces the text of this style; a colour written elsewhere would not change."""
        for path, content in self.theme.files.items():
            group = path.split("/")[0]
            if group not in ("actions", "status", "devices", "categories") and not path.startswith(("places/16", "places/22")):
                continue
            root = ET.fromstring(content)
            style = root.find(f"{SVG}style")
            self.assertEqual((style.get("id"), style.get("type")), ("current-color-scheme", "text/css"), path)
            drawing = content.decode("utf-8").split("</style>")[1]
            self.assertIn('class="ColorScheme-', drawing, path)
            self.assertEqual(re.findall(r'(?:fill|stroke)="(#[^"]+)"', drawing), [], path)
            for name in re.findall(r"ColorScheme-(\w+)", drawing):
                self.assertIn(f".ColorScheme-{name}{{color:#", style.text, path)

    def test_links_have_a_target(self) -> None:
        for path, target in self.theme.links.items():
            wanted = f"{path.rpartition('/')[0]}/{target}"
            self.assertIn(wanted, set(self.theme.files) | set(self.theme.folders), path)

    def test_write_only_replaces_an_icon_theme(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "aurea"
            self.theme.write(out)
            self.theme.write(out)
            self.assertTrue((out / "actions/22/go-next.svg").is_file())
            self.assertTrue((out / "actions/22@2x/go-next.svg").is_file())
            self.assertTrue((out / "apps/64/org.kde.dolphin.png").resolve().is_file())
            other = Path(tmp) / "documents"
            other.mkdir()
            (other / "letter.txt").write_text("x", encoding="utf-8")
            with self.assertRaises(SystemExit):
                self.theme.write(other)
            self.assertTrue((other / "letter.txt").is_file())
            shutil.rmtree(out)


class GlyphTest(unittest.TestCase):
    def test_every_glyph_parses(self) -> None:
        for name in glyphs.EXTRA:
            ET.fromstring(f'<svg xmlns="http://www.w3.org/2000/svg">{glyphs.body(name)}</svg>')

    def test_an_unknown_glyph_is_an_error(self) -> None:
        with self.assertRaises(KeyError):
            glyphs.body("no-such-glyph")


if __name__ == "__main__":
    unittest.main()
