# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for the sky of the login and lock screens. Run from the repository root:

    python3 -m unittest discover -s tools
"""
import re
import sys
import unittest
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    Image = None

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aurea_kit as kit  # noqa: E402
import aurea_sky  # noqa: E402
import check_contrast as cc  # noqa: E402

# Where KDE writes the hour and the date, seen in the test VM: in parts of the height, from the middle of the screen.
# On a small screen the same letters take a greater part of it.
CLOCK = {"hour": (0.125, 0.21, 0.125), "date": (0.225, 0.262, 0.265), "date on a small screen": (0.225, 0.29, 0.36)}


class SkyTests(unittest.TestCase):
    def test_the_picture_is_the_one_of_todays_sky_and_veil(self) -> None:
        self.assertEqual(aurea_sky.json.loads(aurea_sky.MANIFEST.read_text(encoding="utf-8")),
                         aurea_sky.json.loads(aurea_sky.json.dumps(aurea_sky.recipe())), "run: python3 tools/aurea_sky.py")
        self.assertLess(aurea_sky.PICTURE.stat().st_size, 600_000)

    def test_the_veil_ends_without_a_line_across_the_sky(self) -> None:
        self.assertEqual(aurea_sky.share(0), kit.LOGIN_VEIL[1][0][1])
        self.assertEqual(aurea_sky.share(1), 0)
        shares = [aurea_sky.share(row / kit.SCENE_H) for row in range(kit.SCENE_H)]
        self.assertEqual(shares, sorted(shares, reverse=True))
        # From one pixel to the next one, how steep it is changes little by little.
        slopes = [above - below for above, below in zip(shares, shares[1:])]
        corners = [abs(slope - other) for slope, other in zip(slopes, slopes[1:])]
        self.assertLess(max(corners), 0.0008)

    def test_the_mockup_has_the_same_veil(self) -> None:
        css = (kit.KIT_DIR / "aurea.css").read_text(encoding="utf-8")
        rule = re.search(r"\.theme-noche \.login \{[^}]*linear-gradient\((.*)\); \}", css)[1]
        steps = [(int(y), float(share or 0)) for share, y in re.findall(r"(?:rgb\(10 5 30 / ([\d.]+)\)|transparent) (\d+)px", rule)]
        self.assertEqual(steps, [(y, share) for y, share in kit.LOGIN_VEIL[1]])

    @unittest.skipUnless(Image, "needs Pillow")
    def test_the_hour_can_be_read_over_the_ring(self) -> None:
        ink = cc.rgba("color.text.primary", cc.build("noche", None))[0]
        sky, veiled = (Image.open(path).convert("RGB").resize((1920, 1080)) for path in (aurea_sky.SOURCE, aurea_sky.PICTURE))

        def worst(picture, place) -> float:
            top, bottom, half = (round(part * picture.height) for part in place)
            part = picture.crop((picture.width // 2 - half, top, picture.width // 2 + half, bottom))
            return min(cc.contrast(ink, [value / 255 for value in colour]) for _, colour in part.getcolors(1 << 24))

        for name, place in CLOCK.items():
            # Large text: 3 to 1. Without the veil, the pale band of the ring and the letters are the same colour.
            self.assertGreaterEqual(worst(veiled, place), 3, name)
        self.assertLess(worst(sky, CLOCK["hour"]), 1.2)


if __name__ == "__main__":
    unittest.main()
