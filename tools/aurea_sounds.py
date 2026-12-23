#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Makes the sounds of LUCIUS out of nothing: sums of sines, a little noise and a small room.

There are no recordings of anybody, so the sounds are ours (CC BY-SA 4.0, like the rest of the
design), and the same score gives always the same file.

    aurea_sounds.py CARPETA    writes a sound theme of freedesktop.org in CARPETA/lucius
    aurea_sounds.py --medir    says how long and how loud each sound is

What sounds: a celesta (soft bells), a harp, a choir with its mouth almost closed, and air. The
chord is B flat over E flat, with its A: open, bright and without a sad side. It rises when
something arrives, falls when something leaves, and stays low when something went wrong.
"""
from __future__ import annotations

import argparse
import math
import random
import wave
from array import array
from pathlib import Path
from typing import Callable, Dict, List, Sequence, Tuple

RATE = 48000
SILENCE = 10 ** (-60 / 20)  # what nobody hears

# Equal temperament, A4 = 440 Hz.
STEPS = {"C": -9, "D": -7, "Eb": -6, "E": -5, "F": -4, "G": -2, "A": 0, "Bb": 1, "B": 2}


def hertz(note: str) -> float:
    """"Bb5" -> 932.3"""
    return 440.0 * 2 ** (STEPS[note[:-1]] / 12 + int(note[-1]) - 4)


# How each instrument is made: (times the note, how strong, seconds until it falls to a third).
Partials = Sequence[Tuple[float, float, float]]
CELESTA: Partials = ((1, 1.0, 0.42), (2.003, 0.34, 0.26), (3.01, 0.13, 0.15), (4.17, 0.09, 0.09), (6.9, 0.035, 0.04))
HARP: Partials = ((1, 1.0, 0.30), (2, 0.52, 0.19), (3, 0.24, 0.12), (4, 0.12, 0.08), (5, 0.06, 0.05), (6, 0.03, 0.04))
MUTED: Partials = ((1, 1.0, 0.16), (2, 0.30, 0.08), (3, 0.08, 0.05))


class Room:
    """Two channels where the notes are left, and the echo of a small room."""

    def __init__(self, seconds: float) -> None:
        self.size = round(seconds * RATE)
        self.left, self.right = [0.0] * self.size, [0.0] * self.size

    def add(self, start: float, samples: Sequence[float], gain: float, place: float) -> None:
        """place: -1 is the left and 1 the right, with the same energy everywhere."""
        first = round(start * RATE)
        angle = (place + 1) * math.pi / 4
        for channel, share in ((self.left, math.cos(angle)), (self.right, math.sin(angle))):
            share *= gain
            for index, value in enumerate(samples[: self.size - first], first):
                channel[index] += value * share

    def pluck(self, start: float, note: str, partials: Partials, gain: float, place: float = 0.0, attack: float = 0.003) -> None:
        """A string or a bar that is hit once: each partial is a sine that dies away."""
        count = min(round(max(life for _, _, life in partials) * 7 * RATE), self.size - round(start * RATE))
        total = [0.0] * count
        for times, strong, life in partials:
            turn = 2 * math.pi * hertz(note) * times / RATE
            fall = math.exp(-1 / (life * RATE))
            step, back = 2 * fall * math.cos(turn), fall * fall
            before, now = 0.0, fall * math.sin(turn) * strong
            for index in range(1, count):
                total[index] += now
                before, now = now, step * now - back * before
        ramp = round(attack * RATE)
        for index in range(min(ramp, count)):
            total[index] *= 0.5 - 0.5 * math.cos(math.pi * index / ramp)
        self.add(start, total, gain, place)

    def choir(self, start: float, note: str, seconds: float, gain: float, place: float = 0.0) -> None:
        """Three voices almost in tune, with the colour of a closed «u» that opens a little."""
        count = min(round(seconds * RATE), self.size - round(start * RATE))
        total = [0.0] * count
        base = hertz(note)
        colours = [math.exp(-(((base * harmonic - 380) / 420) ** 2)) + 0.22 * math.exp(-(((base * harmonic - 1150) / 380) ** 2))
                   for harmonic in range(1, 7)]
        for detune, phase in ((-0.0021, 0.0), (0.0, 2.1), (0.0026, 4.2)):
            for harmonic, colour in enumerate(colours, 1):
                turn = 2 * math.pi * base * (1 + detune) * harmonic / RATE
                share = colour / sum(colours) / 3
                for index in range(count):
                    total[index] += share * math.sin(turn * index + phase * harmonic + 0.5 * math.sin(2 * math.pi * 5.1 * index / RATE + phase))
        for index in range(count):  # it comes in slowly and leaves as slowly
            total[index] *= math.sin(math.pi * index / count) ** 1.5
        self.add(start, total, gain, place)

    def air(self, start: float, seconds: float, gain: float, high: float, low: float, seed: int) -> None:
        """A breath of noise whose colour goes from high to low, in hertz."""
        count = min(round(seconds * RATE), self.size - round(start * RATE))
        for place, chance in ((-0.7, random.Random(seed)), (0.7, random.Random(seed + 1))):
            total, one, two = [0.0] * count, 0.0, 0.0
            for index in range(count):
                share = index / count
                cut = 1 - math.exp(-2 * math.pi * high * (low / high) ** share / RATE)
                one += cut * (chance.uniform(-1, 1) - one)
                two += cut / 6 * (one - two)  # without the lowest part, that would sound like wind
                total[index] = (one - two) * math.sin(math.pi * share ** 0.6) ** 2
            self.add(start, total, gain, place)

    def echo(self, amount: float, life: float) -> None:
        """Four echoes that repeat and two that blur them, after Schroeder (1962)."""
        for channel, shift in ((self.left, 0), (self.right, 37)):
            wet = [0.0] * self.size
            for delay in (1687, 1871, 2053, 2251):
                delay += shift
                again = 10 ** (-3 * delay / RATE / life)
                line, place, dark = [0.0] * delay, 0, 0.0
                for index in range(self.size):
                    out = line[place]
                    dark += 0.55 * (out - dark)  # each time it comes back with less treble
                    line[place] = channel[index] + dark * again
                    place = place + 1 if place + 1 < delay else 0
                    wet[index] += out / 4
            for delay in (347, 113):
                delay += shift
                line, place = [0.0] * delay, 0
                for index in range(self.size):
                    out, new = line[place], wet[index]
                    line[place] = new + 0.6 * out
                    wet[index] = out - 0.6 * line[place]
                    place = place + 1 if place + 1 < delay else 0
            for index in range(self.size):
                channel[index] += amount * wet[index]

    def finish(self, loudest: float) -> array:
        """The two channels in 16 bits, with the loudest sample at this level (in dB) and an end without a click."""
        most = max(max(map(abs, self.left)), max(map(abs, self.right)))
        gain = 10 ** (loudest / 20) / most * 32767
        tail = round(0.12 * RATE)
        samples = array("h")
        for index, pair in enumerate(zip(self.left, self.right)):
            fade = min(1.0, (self.size - 1 - index) / tail) ** 2
            samples.extend(round(value * gain * fade) for value in pair)
        return samples


# ------------------------------------------------------------------------ the scores
def light() -> array:
    """«Acorde de Luz»: something opens underneath and the notes go up over it, as in our boot screen."""
    room = Room(1.95)
    room.choir(0.0, "Eb3", 1.80, 0.95, -0.3)
    room.choir(0.05, "Bb3", 1.75, 0.80, 0.3)
    room.choir(0.30, "F4", 1.55, 0.50)
    for number, (note, gain) in enumerate((("Bb4", 0.50), ("D5", 0.46), ("F5", 0.42), ("A5", 0.36), ("D6", 0.30))):
        room.pluck(0.16 + 0.085 * number, note, CELESTA, gain, -0.5 + 0.25 * number, 0.005)
    room.pluck(0.16, "Bb3", HARP, 0.30, -0.4, 0.004)
    room.pluck(0.62, "A6", CELESTA, 0.10, 0.5, 0.012)
    room.echo(0.38, 1.1)
    return room.finish(-7)


def notice() -> array:
    """Two bells that rise a fourth: it asks to be looked at, and does not insist."""
    room = Room(0.95)
    room.pluck(0.0, "F5", CELESTA, 0.50, -0.2)
    room.pluck(0.095, "Bb5", CELESTA, 0.46, 0.2)
    room.pluck(0.095, "Bb4", HARP, 0.14, 0.0)
    room.echo(0.26, 0.7)
    return room.finish(-12)


def trouble() -> array:
    """Two muted strings that go down half a step. Low and short: it says it without scolding."""
    room = Room(0.70)
    room.pluck(0.0, "Bb3", MUTED, 0.60, -0.1, 0.004)
    room.pluck(0.0, "F4", MUTED, 0.24, 0.1, 0.004)
    room.pluck(0.13, "A3", MUTED, 0.62, 0.1, 0.004)
    room.pluck(0.13, "Eb4", MUTED, 0.22, -0.1, 0.004)
    room.echo(0.16, 0.5)
    return room.finish(-10)


def emptied() -> array:
    """A breath that goes down and three strings that let go."""
    room = Room(0.85)
    room.air(0.0, 0.46, 0.85, 5200, 500, 7)
    for number, note in enumerate(("A5", "F5", "D5")):
        room.pluck(0.10 + 0.07 * number, note, HARP, 0.20 - 0.03 * number, 0.4 - 0.4 * number, 0.004)
    room.echo(0.22, 0.6)
    return room.finish(-14)


# The names are the ones of the sound naming specification, that Plasma asks for. The rest of the
# sounds are KDE's, until ours are approved and there are more.
SOUNDS: Dict[str, Tuple[Callable[[], array], List[str]]] = {
    "desktop-login": (light, ["theme-demo"]),
    "message-new-instant": (notice, ["dialog-information", "message-attention"]),
    "dialog-error": (trouble, ["dialog-error-serious", "completion-fail", "outcome-failure"]),
    "trash-empty": (emptied, []),
}
INDEX = "# SPDX" + """-License-Identifier: CC-BY-SA-4.0
[Sound Theme]
Name=LUCIUS
Comment=Celesta, arpa y coro, hechos por código
Inherits=ocean,freedesktop
Directories=stereo

[stereo]
OutputProfile=stereo
"""


def write(folder: Path) -> List[Path]:
    theme = folder / "lucius"
    (theme / "stereo").mkdir(parents=True, exist_ok=True)
    (theme / "index.theme").write_text(INDEX, encoding="utf-8")
    written = []
    for name, (score, others) in SOUNDS.items():
        path = theme / "stereo" / f"{name}.wav"
        with wave.open(str(path), "wb") as file:
            file.setnchannels(2)
            file.setsampwidth(2)
            file.setframerate(RATE)
            file.writeframes(score().tobytes())
        written.append(path)
        for other in others:
            link = theme / "stereo" / f"{other}.wav"
            link.unlink(missing_ok=True)
            link.symlink_to(path.name)
    return written


def measure(samples: array) -> Dict[str, float]:
    """In seconds and dB: how long it lasts until nobody hears it, its loudest sample and its mean energy."""
    most = max(map(abs, samples)) / 32768
    last = max(index for index, value in enumerate(samples) if abs(value) > 32768 * SILENCE)
    energy = math.sqrt(sum(value * value for value in samples) / len(samples)) / 32768
    return {"dura": last / 2 / RATE, "pico": 20 * math.log10(most), "media": 20 * math.log10(energy)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path, nargs="?", metavar="CARPETA")
    parser.add_argument("--medir", action="store_true")
    options = parser.parse_args()
    if options.medir:
        for name, (score, _) in SOUNDS.items():
            found = measure(score())
            print(f"{name}: {found['dura']:.2f} s, pico {found['pico']:.1f} dB, media {found['media']:.1f} dB")
    elif options.folder:
        for path in write(options.folder):
            print(path)
    else:
        parser.error("hace falta una CARPETA o --medir")


if __name__ == "__main__":
    main()
