#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for aurea_kde.py (Áurea v0 tokens -> KDE Plasma / SDDM files).

Usage (from the repository root, Python 3.9 or newer, standard library only):

    python3 -m unittest discover -s tools -v
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOKENS = ROOT / "design" / "aurea" / "tokens"

spec = importlib.util.spec_from_file_location("aurea_kde", ROOT / "tools" / "aurea_kde.py")
aurea_kde = importlib.util.module_from_spec(spec)
sys.modules["aurea_kde"] = aurea_kde
spec.loader.exec_module(aurea_kde)


class AureaKdeTest(unittest.TestCase):
    def test_generation_is_deterministic(self) -> None:
        first = aurea_kde.generate(TOKENS)
        second = aurea_kde.generate(TOKENS)
        self.assertEqual(first, second)
        hashes = {rel: hashlib.sha256(text.encode()).hexdigest()
                  for rel, text in first.items()}
        # The desktop theme's "colors" intentionally equals the Día scheme.
        self.assertEqual(
            hashes["usr/share/plasma/desktoptheme/lucius-aurea/colors"],
            hashes["usr/share/color-schemes/LuciusAureaDia.colors"])

    def test_expected_outputs(self) -> None:
        outputs = aurea_kde.generate(TOKENS)
        for scheme in ("LuciusAureaDia", "LuciusAureaNoche",
                       "LuciusAureaDiaEsencial", "LuciusAureaNocheEsencial"):
            rel = f"usr/share/color-schemes/{scheme}.colors"
            self.assertIn(rel, outputs)
            self.assertIn(f"ColorScheme={scheme}", outputs[rel])
        for rel in (
            "usr/share/plasma/desktoptheme/lucius-aurea/metadata.json",
            "usr/share/plasma/desktoptheme/lucius-aurea/colors",
            "usr/share/plasma/desktoptheme/lucius-aurea/widgets/panel-background.svg",
            "usr/share/sddm/themes/lucius-aurea/metadata.desktop",
            "usr/share/sddm/themes/lucius-aurea/theme.conf",
            "usr/share/sddm/themes/lucius-aurea/Main.qml",
            "etc/sddm.conf.d/10-lucius-aurea.conf",
            "etc/skel/.config/kdeglobals",
            "etc/skel/.config/plasmarc",
        ):
            self.assertIn(rel, outputs)

    def test_sddm_theme_is_not_activated_by_default(self) -> None:
        # First slice: a greeter that was never run in a VM must not become
        # the login default.
        conf = aurea_kde.generate(TOKENS)["etc/sddm.conf.d/10-lucius-aurea.conf"]
        self.assertNotIn("\nCurrent=lucius-aurea", conf)
        self.assertIn("# Current=lucius-aurea", conf)

    def test_defaults_only_touch_skel(self) -> None:
        outputs = aurea_kde.generate(TOKENS)
        self.assertIn("ColorScheme=LuciusAureaDia",
                      outputs["etc/skel/.config/kdeglobals"])
        self.assertIn("name=lucius-aurea", outputs["etc/skel/.config/plasmarc"])

    def test_esencial_glass_is_opaque(self) -> None:
        for theme in ("dia", "noche"):
            tokens = aurea_kde.load_tokens(TOKENS, theme, esencial=True)
            for path in ("color.surface.glass", "color.surface.glass-thick"):
                _, alpha = aurea_kde.color(tokens, path)
                self.assertEqual(alpha, 1.0, f"{theme} {path}")

    def test_panel_svg_uses_token_alpha(self) -> None:
        tokens = aurea_kde.load_tokens(TOKENS, "dia", esencial=False)
        _, alpha = aurea_kde.color(tokens, "color.surface.glass-thick")
        svg = aurea_kde.generate(TOKENS)[
            "usr/share/plasma/desktoptheme/lucius-aurea/widgets/panel-background.svg"]
        self.assertIn(f'fill-opacity="{alpha:.2f}"', svg)

    def test_missing_token_fails_loudly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            broken = Path(tmp)
            for name in ("core", "dia", "noche", "esencial"):
                shutil.copy2(TOKENS / f"{name}.tokens.json",
                             broken / f"{name}.tokens.json")
            dia = json.loads((broken / "dia.tokens.json").read_text())
            del dia["color"]["text"]["primary"]
            (broken / "dia.tokens.json").write_text(json.dumps(dia))
            with self.assertRaises(aurea_kde.TokenError):
                aurea_kde.generate(broken)

    def test_missing_token_file_fails_loudly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(aurea_kde.TokenError):
                aurea_kde.generate(Path(tmp))

    def test_dia_noche_required_parity(self) -> None:
        dia = aurea_kde.load_tokens(TOKENS, "dia", esencial=False)
        noche = aurea_kde.load_tokens(TOKENS, "noche", esencial=False)
        for path in aurea_kde.REQUIRED_COLORS:
            aurea_kde.color(dia, path)
            aurea_kde.color(noche, path)


if __name__ == "__main__":
    unittest.main()
