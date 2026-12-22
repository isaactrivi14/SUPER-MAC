#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
# SPDX-License-Identifier: GPL-3.0-or-later
"""Check the whole bar inside a Plasma session: what the unit tests cannot see.

It starts uriel-bar and uses it as people and programs do (the command, D-Bus and the call of
the shortcut), counts the frames that it sends to the compositor in each state, and checks
that hidden it does nothing at all: no frames, no processor time and no loop.

Usage, in a Wayland session of KDE with no other uriel-bar running (standard library only):

    python3 session_check.py [--software] [path of uriel-bar]

--software is for a computer without a graphics card, such as a virtual machine: how fast it
draws says nothing about the bar there, so only the upper limits count.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

NAME = "io.github.isaactrivi14.UrielBar1"
OBJECT = "/" + NAME.replace(".", "/")
failures = 0


def check(what: str, passed: bool, detail: object = "") -> None:
    global failures
    failures += not passed
    print(f"{'ok  ' if passed else 'FAIL'} {what}{f' ({detail})' if detail != '' else ''}", flush=True)


def busctl(*arguments: str) -> subprocess.CompletedProcess:
    return subprocess.run(["busctl", f"--address={os.environ['DBUS_SESSION_BUS_ADDRESS']}", *arguments],
                          capture_output=True, text=True, timeout=10)


def look(name: str) -> str:
    """A property of the bar. D-Bus starts the bar when somebody calls it: this only looks."""
    return busctl("--auto-start=no", "call", NAME, OBJECT, "org.freedesktop.DBus.Properties", "Get", "ss",
                  NAME, name).stdout.strip().removeprefix("v ")


def state() -> str:
    return look("State").removeprefix("s ").strip('"')


def level() -> str:
    return look("Level")


def wait_for(wanted: str, seconds: float = 5) -> bool:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if state() == wanted:
            return True
        time.sleep(0.05)
    return False


class Bar:
    """The process of the bar, with everything that it says to the compositor in a file."""

    def __init__(self, command: str) -> None:
        self.command = command
        self.log = tempfile.NamedTemporaryFile(prefix="uriel-bar-", suffix=".log", delete=False)
        self.process = subprocess.Popen([command, "--hidden"], stderr=self.log, stdout=self.log,
                                        env={**os.environ, "WAYLAND_DEBUG": "client"})

    def run(self, *arguments: str) -> int:
        """The command, as somebody would type it while the bar is already there."""
        return subprocess.run([self.command, *arguments], capture_output=True, timeout=10).returncode

    def opening(self) -> float:
        """Milliseconds from the order to the first picture."""
        size = os.path.getsize(self.log.name)
        start = time.monotonic()
        busctl("call", NAME, OBJECT, NAME, "SetState", "s", "idle")
        with open(self.log.name, "rb") as log:
            log.seek(size)
            seen = b""
            while not re.search(rb"wl_surface[@#]\d+\.attach\(wl_buffer", seen) and time.monotonic() < start + 5:
                seen += log.read()
                time.sleep(0.002)
        return (time.monotonic() - start) * 1000

    def usage(self) -> tuple:
        """Processor time, in ticks, and times that any of its threads has woken up."""
        root = Path(f"/proc/{self.process.pid}")
        fields = (root / "stat").read_text().rsplit(")", 1)[1].split()
        wakeups = sum(int(count) for task in (root / "task").iterdir()
                      for count in re.findall(r"^voluntary_ctxt_switches:\s+(\d+)", (task / "status").read_text(), re.M))
        return int(fields[11]) + int(fields[12]), wakeups

    def frames(self, seconds: float) -> float:
        """Frames per second: how many times it gives the compositor a new picture."""
        start = os.path.getsize(self.log.name)
        time.sleep(seconds)
        with open(self.log.name, "rb") as log:
            log.seek(start)
            return len(re.findall(rb"wl_surface[@#]\d+\.attach\(", log.read())) / seconds


def main(arguments: list) -> int:
    software = "--software" in arguments
    paths = [argument for argument in arguments if argument != "--software"]
    command = paths[0] if paths else "uriel-bar"
    smooth, resting, opening = (0, 0, 5000) if software else (25, 5, 1000)
    alone = subprocess.run([command, "--level", "0.5"], capture_output=True, text=True, timeout=10)
    check("a level without a bar is an error, not a bar", alone.returncode == 1, alone.stderr.strip())
    bar = Bar(command)
    try:
        check("it starts hidden", wait_for("hidden", 15), state())
        delay = bar.opening()
        check(f"it opens in less than {opening / 1000:.0f} s", delay < opening, f"{delay:.0f} ms")

        check("the command changes the state", bar.run("--state", "idle") == 0 and wait_for("idle"), state())
        time.sleep(1)
        rate = bar.frames(3)
        check("idle: slow, to save battery", resting < rate <= 25, f"{rate:.0f} frames per second")

        check("the command sets the state and the level", bar.run("--state", "listening", "--level", "0.4") == 0)
        check("the level arrives", level() == "d 0.4", level())
        bar.run("--level", "0.8")
        check("and changes alone", level() == "d 0.8", level())
        time.sleep(1)
        rate = bar.frames(3)
        check("listening: 60 frames per second at most", smooth < rate <= 60.5, f"{rate:.0f} frames per second")

        bar.run("--state", "thinking")
        time.sleep(1)
        rate = bar.frames(3)
        check("thinking: 60 frames per second at most", smooth < rate <= 60.5, f"{rate:.0f} frames per second")
        bar.run("--toggle")
        check("the shortcut does not hide it while it thinks", state() == "thinking", state())

        check("the test mode needs a bar of its own", bar.run("--demo") == 1)
        check("an unknown state is an error", bar.run("--state", "dormida") == 1)
        check("a level out of range is an error", bar.run("--level", "2") == 1)
        wrong = busctl("call", NAME, OBJECT, NAME, "SetState", "s", "dormida")
        check("and over D-Bus too", wrong.returncode != 0, wrong.stderr.strip()[:80])

        bar.run("--state", "hidden")
        time.sleep(2)  # the closing animation of the compositor
        before = bar.usage()
        rate = bar.frames(10)
        ticks, wakeups = (after - then for after, then in zip(bar.usage(), before))
        check("hidden: nothing to draw", rate == 0, f"{rate:.0f} frames per second")
        check("hidden: no processor time in 10 s", ticks == 0, f"{ticks} ticks")
        # A message of the system can wake it up; a loop, even of one turn a second, would do it ten times.
        check("hidden: no loop in 10 s", wakeups < 5, f"{wakeups} wake-ups")

        said = Path(bar.log.name).read_text(errors="replace")
        blurs = re.findall(r"ext_background_effect_manager_v1[@#]\d+\.capabilities\((\d+)\)", said)
        if blurs and int(blurs[-1]) & 1:
            check("the compositor blurs behind the glass", ".set_blur_region(wl_region" in said)
        else:
            print("     (the compositor has no blur here)")

        # What KDE calls when somebody presses the shortcut.
        for wanted in ("idle", "hidden"):
            called = busctl("call", NAME, OBJECT, "org.freedesktop.Application", "Activate", "a{sv}", "0")
            check(f"the shortcut: {wanted}", called.returncode == 0 and wait_for(wanted), called.stderr.strip())

        write = ["kwriteconfig6", "--notify", "--file", "kdeglobals", "--group", "KDE", "--key", "AnimationDurationFactor"]
        subprocess.run([*write, "0"], check=True)
        bar.run("--state", "thinking")
        time.sleep(3)
        rate = bar.frames(3)
        check("reduced motion: the light stays still", rate == 0, f"{rate:.0f} frames per second")
        subprocess.run([*write, "--delete", ""], check=True)
        time.sleep(0.5)
        rate = bar.frames(2)
        check("and it moves again without restarting", rate > smooth, f"{rate:.0f} frames per second")
        return 1 if failures else 0
    finally:
        bar.process.terminate()
        bar.process.wait(10)
        if failures:
            print(f"log: {bar.log.name}")
        else:
            os.unlink(bar.log.name)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
