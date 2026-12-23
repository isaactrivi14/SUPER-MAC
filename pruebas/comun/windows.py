# SPDX-License-Identifier: GPL-3.0-or-later
"""What the tests do in Windows its own way."""
from __future__ import annotations

import contextlib
import ctypes
import json
import os
import re
import subprocess
import time
from contextlib import AbstractContextManager
from pathlib import Path
from typing import Any, Dict, Iterator, Optional, Tuple

from .catalogue import ORDER
from .measure import Bench, Machine, Reading
from .store import read_json, write_json

HERE = Path(__file__).resolve().parents[1] / "windows"
SYSTEM = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
POWERSHELL = SYSTEM / "WindowsPowerShell" / "v1.0" / "powershell.exe"
PROTECTED = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "LUCIUS Pruebas"
SAVED = Path(os.environ.get("LOCALAPPDATA", ".")) / "LUCIUS Pruebas" / "plan-de-energia.json"
TASKS = "\\LUCIUS Pruebas\\"

HIGH_PERFORMANCE = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"
BEST_OVERLAY = "ded574b5-45a0-4f42-8737-46345c09c238"  # «Best performance» where there is only one plan
GUID = re.compile(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")

KEEP_AWAKE = 0x80000000 | 0x1 | 0x2  # until it is called again: neither the system nor the screen


def output(*command: object, limit: float = 60) -> str:
    """What a program of Windows says; without a window of its own."""
    done = subprocess.run([str(word) for word in command], capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=limit, check=False, creationflags=subprocess.CREATE_NO_WINDOW)
    return done.stdout.strip()


def powershell(script: Path, *arguments: str, limit: float = 120) -> str:
    return output(POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", script, *arguments, limit=limit)


def ask_protected(action: str, limit: float = 120) -> Optional[Dict[str, Any]]:
    """Runs one of the tasks with privileges, and returns its answer. They take no arguments."""
    path = PROTECTED / "salida" / f"{action}.json"
    before = read_json(path, {}).get("id")
    if subprocess.run([str(SYSTEM / "schtasks.exe"), "/run", "/tn", TASKS + action], capture_output=True, check=False,
                      creationflags=subprocess.CREATE_NO_WINDOW).returncode:
        return None
    end = time.monotonic() + limit
    while time.monotonic() < end:
        answer = read_json(path, {})
        if answer.get("id") not in (None, before):
            return answer
        time.sleep(0.5)
    return None


# -------------------------------------------------------------------- power plan
class PowerPlan:
    """The most performance, and the plan that there was. It is kept in a file, in case all this is cut."""

    def __init__(self) -> None:
        self.library = ctypes.WinDLL("powrprof")

    def _overlay(self) -> str:
        value = (ctypes.c_ubyte * 16)()
        try:
            if self.library.PowerGetEffectiveOverlayScheme(ctypes.byref(value)) != 0:
                return ""
        except AttributeError:
            return ""
        import uuid
        return str(uuid.UUID(bytes_le=bytes(value)))

    def _set_overlay(self, guid: str) -> None:
        import uuid
        value = (ctypes.c_ubyte * 16).from_buffer_copy(uuid.UUID(guid).bytes_le)
        with contextlib.suppress(AttributeError):
            self.library.PowerSetActiveOverlayScheme(ctypes.byref(value))

    def now(self) -> Dict[str, str]:
        found = GUID.search(output("powercfg", "/getactivescheme"))
        return {"plan": found[0] if found else "", "modo": self._overlay()}

    def best(self) -> None:
        if not SAVED.exists():
            SAVED.parent.mkdir(parents=True, exist_ok=True)
            write_json(SAVED, self.now())
        if HIGH_PERFORMANCE in output("powercfg", "/list").lower():
            output("powercfg", "/setactive", HIGH_PERFORMANCE)
        else:
            self._set_overlay(BEST_OVERLAY)

    def restore(self) -> None:
        saved = read_json(SAVED)
        if saved is None:
            return
        if saved["plan"]:
            output("powercfg", "/setactive", saved["plan"])
        if saved["modo"]:
            self._set_overlay(saved["modo"])
        SAVED.unlink()


# ------------------------------------------------------------------------- boot
def boot_seconds(event: Dict[str, str]) -> Tuple[float, float]:
    """From the loader to a quiet desktop, and to the desktop, out of the event 100 of Windows.

    Windows writes the time that the person took to sign in apart. It is out of BootTime if the whole
    start, by the clock, is longer than BootTime by that wait; otherwise it is taken out here.
    """
    def value(name: str) -> float:
        return float(event.get(name) or 0) / 1000

    whole = float(event.get("reloj_s") or 0)
    wait = value("UserLogonWaitDuration")
    inside = wait if whole and whole < value("BootTime") + wait - 1 else 0.0
    loader = value("OSLoaderDuration")
    return loader + value("BootTime") - inside, loader + value("MainPathBootTime") - inside


class Windows(Machine):
    system = "windows"
    programs_folder = "windows"
    suffix = ".exe"
    fio_engine = ("--ioengine=windowsaio", "--thread")
    # Windows writes down how long its start took some minutes later, and the rest cannot wait.
    order = (3, 2, *[number for number in ORDER if number not in (2, 3)])

    def clock_ns(self) -> int:
        return time.perf_counter_ns()

    def prepare(self) -> None:
        ctypes.windll.kernel32.SetThreadExecutionState(KEEP_AWAKE)
        PowerPlan().best()

    def restore(self) -> None:
        PowerPlan().restore()
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)

    def memory_of(self, process: int) -> Optional[float]:
        return working_set(process)

    def boot(self, bench: Bench) -> Dict[str, Any]:
        """Windows measures its own start: with the same end as in LUCIUS, the CPU below 20 %."""
        end = time.monotonic() + bench.profile["arranque"]["limite_s"]
        while True:
            event = (ask_protected("tiempos") or {}).get("suceso")
            if event:
                total, desktop = boot_seconds(event)
                return {"arranque": total, "arranque_escritorio": desktop}
            if time.monotonic() > end:
                break
            bench.rest(20)
        # From the start of the system to this program, with the wait for the password inside.
        since = ctypes.windll.kernel32.GetTickCount64
        since.restype = ctypes.c_uint64
        reason = "Windows no apuntó este arranque; el valor incluye la espera de la contraseña"
        return {"arranque": Reading(since() / 1000 - (time.monotonic() - bench.started), False, reason)}

    def moving_window(self) -> AbstractContextManager:
        return contextlib.nullcontext()  # the program moves it

    def conditions(self) -> Dict[str, Any]:
        text = powershell(HERE / "condiciones.ps1")
        try:
            found = json.loads(text)
        except ValueError:
            found = {"sin_condiciones": text[-300:]}
        found["perfil_de_energia"] = " / ".join(PowerPlan().now().values())
        found["cargador"] = on_mains()
        found["hilos"] = os.cpu_count()
        return found


class MemoryCounters(ctypes.Structure):
    _fields_ = [("size", ctypes.c_ulong), ("page_faults", ctypes.c_ulong),
                *[(name, ctypes.c_size_t) for name in ("peak_working_set", "working_set", "peak_paged", "paged", "peak_nonpaged", "nonpaged",
                                                       "pagefile", "peak_pagefile")]]


def working_set(process: int) -> Optional[float]:
    kernel = ctypes.WinDLL("kernel32")
    kernel.OpenProcess.restype = ctypes.c_void_p
    handle = kernel.OpenProcess(0x1000, False, process)  # only to ask about it
    if not handle:
        return None
    counters = MemoryCounters(size=ctypes.sizeof(MemoryCounters))
    try:
        right = kernel.K32GetProcessMemoryInfo(ctypes.c_void_p(handle), ctypes.byref(counters), counters.size)
    finally:
        kernel.CloseHandle(ctypes.c_void_p(handle))
    return counters.working_set / 2 ** 20 if right else None


@contextlib.contextmanager
def only_one() -> Iterator[bool]:
    """True for the first copy of the journey in this session: two at once would spoil the measures."""
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.restype = ctypes.c_void_p
    mutex = kernel.CreateMutexW(None, False, "Local\\LUCIUS Pruebas")
    first = ctypes.get_last_error() != 183  # it was already there
    try:
        yield first
    finally:
        kernel.CloseHandle(ctypes.c_void_p(mutex))


def on_mains() -> Optional[bool]:
    status = (ctypes.c_ubyte * 12)()
    if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(status)):
        return None
    return {0: False, 1: True}.get(status[0])


def letter_of(partition: str) -> Optional[Path]:
    """Where Windows shows a partition of the USB, by its identifier and never by its number."""
    buffer = ctypes.create_unicode_buffer(1024)
    size = ctypes.c_ulong()
    name = f"\\\\?\\Volume{{{partition.lower()}}}\\"
    if not ctypes.windll.kernel32.GetVolumePathNamesForVolumeNameW(name, buffer, len(buffer), ctypes.byref(size)) or not buffer.value:
        return None
    return Path(buffer.value)
