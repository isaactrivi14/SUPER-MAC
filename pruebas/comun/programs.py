# SPDX-License-Identifier: GPL-3.0-or-later
"""Runs the programs that measure: with a time limit, and telling the watchdog that things go on."""
from __future__ import annotations

import contextlib
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence


class Unavailable(Exception):
    """This system cannot do it: the test is left out, with the reason."""


class Failed(Exception):
    """It had to work and it did not."""


UNAVAILABLE_STATUS = 3  # what our programs return when the system lacks something
TRACE = re.compile(r"\s+at |\s*\.\.\. \d+ ")  # where a Java program was: what went wrong is in the lines before


def run(command: Sequence[object], limit: float, on_line: Callable[[str], None] = lambda line: None,
        trouble: Callable[[], Optional[str]] = lambda: None, environment: Optional[Dict[str, str]] = None,
        folder: Optional[Path] = None, on_start: Callable[[int], None] = lambda number: None) -> str:
    """The output of a program. on_line gets each line as soon as it is written, and on_start its process number.

    It is stopped when it goes over the limit of seconds, or when trouble() returns a reason.
    """
    options: Dict[str, object] = {}
    if sys.platform == "win32":
        options["creationflags"] = subprocess.CREATE_NO_WINDOW
    words = [str(word) for word in command]
    name = Path(words[0]).stem
    try:
        process = subprocess.Popen(words, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   text=True, encoding="utf-8", errors="replace", env=environment, cwd=folder, **options)
    except OSError as error:
        raise Unavailable(f"no se puede ejecutar {name}: {error}") from error
    on_start(process.pid)
    stopped: List[str] = []
    ended = threading.Event()

    def guard() -> None:
        start = time.monotonic()
        while not ended.wait(0.5):
            reason = trouble()
            if reason is None and time.monotonic() - start > limit:
                reason = f"no terminó en {limit:.0f} s"
            if reason is not None:
                stopped.append(reason)
                process.kill()
                return

    watcher = threading.Thread(target=guard, daemon=True)
    watcher.start()
    lines: List[str] = []
    try:
        assert process.stdout is not None
        for line in process.stdout:
            lines.append(line.rstrip("\r\n"))
            on_line(lines[-1])
        status = process.wait()
    finally:
        ended.set()
        if process.poll() is None:
            process.kill()
            process.wait()
        if process.stdout is not None:
            process.stdout.close()
    watcher.join()
    if stopped:
        raise Failed(f"{name}: {stopped[0]}")
    if status != 0:
        reason = next((line for line in reversed(lines) if line.strip() and not TRACE.match(line)), f"estado {status}")
        reason = reason.replace("ERROR: ", "").strip()
        raise (Unavailable if status == UNAVAILABLE_STATUS else Failed)(f"{name}: {reason}")
    return "\n".join(lines)


def values(output: str) -> Dict[str, float]:
    """The «metric value» lines of our programs."""
    found: Dict[str, float] = {}
    for line in output.splitlines():
        words = line.split()
        if len(words) == 2 and not line.startswith("#"):
            try:
                found[words[0]] = float(words[1])
            except ValueError:
                pass
    return found


def facts(output: str) -> Dict[str, str]:
    """The «name whatever it is» lines. What the graphics driver says by itself comes in among them, with other kinds of names."""
    return dict(re.findall(r"(?m)^([a-z_]+) (.*\S)", output))


class Pulse:
    """Tells the watchdog of LUCIUS that there is progress: it restarts the computer without news."""

    def __init__(self, pipe: Optional[Path]) -> None:
        self.pipe = pipe
        self.last = -60.0

    def beat(self, _line: str = "") -> None:
        if self.pipe and time.monotonic() - self.last > 20:
            self.last = time.monotonic()
            write_pipe(self.pipe, "latido")


def write_pipe(pipe: Path, word: str) -> None:
    """One line for whoever reads the pipe. If nobody does, it is not waited for."""
    with contextlib.suppress(OSError):
        handle = os.open(pipe, os.O_WRONLY | getattr(os, "O_NONBLOCK", 0))
        try:
            os.write(handle, f"{word}\n".encode("ascii"))
        finally:
            os.close(handle)
