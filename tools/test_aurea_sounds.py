# SPDX-License-Identifier: GPL-3.0-or-later
"""The sounds of LUCIUS: short, without clicks, never too loud, and always the same."""
from __future__ import annotations

import configparser
import tempfile
import unittest
import wave
from array import array
from pathlib import Path

import aurea_sounds

# The longest that each one may last, in seconds, and the loudest that it may be, in dB.
LIMITS = {"desktop-login": (2.0, -6), "message-new-instant": (1.0, -10), "dialog-error": (0.8, -9), "trash-empty": (1.0, -10)}


class SoundsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sounds = {name: score() for name, (score, _) in aurea_sounds.SOUNDS.items()}

    def test_every_sound_is_short_and_not_too_loud(self) -> None:
        self.assertEqual(set(self.sounds), set(LIMITS))
        for name, samples in self.sounds.items():
            with self.subTest(name):
                found = aurea_sounds.measure(samples)
                longest, loudest = LIMITS[name]
                self.assertLess(found["dura"], longest)
                self.assertLess(found["pico"], loudest)
                self.assertGreater(found["media"], -34, "nobody would hear it")

    def test_they_start_and_end_in_silence(self) -> None:
        for name, samples in self.sounds.items():
            with self.subTest(name):
                self.assertLess(max(map(abs, samples[:8])), 200)
                self.assertLess(max(map(abs, samples[-400:])), 40)

    def test_the_two_sides_weigh_the_same(self) -> None:
        for name, samples in self.sounds.items():
            with self.subTest(name):
                left, right = (sum(value * value for value in samples[side::2]) for side in (0, 1))
                self.assertLess(abs(left - right) / (left + right), 0.2)
                self.assertLess(abs(sum(samples)) / len(samples), 20, "it leans to one side of zero")

    def test_the_same_score_gives_the_same_file(self) -> None:
        self.assertEqual(aurea_sounds.emptied(), self.sounds["trash-empty"])

    def test_the_theme_is_one_of_freedesktop(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            written = aurea_sounds.write(Path(folder))
            aurea_sounds.write(Path(folder))  # twice, as when the image is built again
            theme = Path(folder) / "lucius"
            index = configparser.ConfigParser()
            index.read(theme / "index.theme", encoding="utf-8")
            self.assertEqual(index["Sound Theme"]["Directories"], "stereo")
            self.assertIn("ocean", index["Sound Theme"]["Inherits"])
            for _, others in aurea_sounds.SOUNDS.values():
                for other in others:
                    self.assertTrue((theme / "stereo" / f"{other}.wav").exists())
            with wave.open(str(written[0])) as file:
                self.assertEqual((file.getnchannels(), file.getsampwidth(), file.getframerate()), (2, 2, 48000))
                self.assertEqual(array("h", file.readframes(file.getnframes())), self.sounds[written[0].stem])


if __name__ == "__main__":
    unittest.main()
