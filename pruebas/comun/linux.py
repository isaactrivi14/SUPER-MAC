# SPDX-License-Identifier: GPL-3.0-or-later
"""What the tests do in LUCIUS its own way."""
from __future__ import annotations

import contextlib
import json
import os
import platform
import re
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, Iterator, Optional, Tuple

from .measure import Bench, Machine, Reading

FPDT = Path("/sys/firmware/acpi/fpdt/boot")
MOVER = Path(__file__).resolve().parents[1] / "so" / "mover-ventana.js"


def read(path: str) -> str:
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace").strip("\n\0 ")
    except OSError:
        return ""


def output(*command: str) -> str:
    """What a program of the system says, or nothing if it is not there or complains."""
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=30, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return done.stdout.strip() if done.returncode == 0 else ""


class Linux(Machine):
    system = "so"
    programs_folder = "linux"
    fio_engine = ("--ioengine=io_uring",)

    def __init__(self) -> None:
        self.thermometer = self._find_thermometer()
        self.profile_before = ""

    def clock_ns(self) -> int:
        return time.monotonic_ns()

    # ------------------------------------------------------------- performance
    def prepare(self) -> None:
        self.profile_before = output("powerprofilesctl", "get")
        output("powerprofilesctl", "set", "performance")

    def restore(self) -> None:
        if self.profile_before:
            output("powerprofilesctl", "set", self.profile_before)

    # ------------------------------------------------------------- temperature
    @staticmethod
    def _find_thermometer() -> Optional[Path]:
        for folder in sorted(Path("/sys/class/hwmon").glob("hwmon*")):
            if read(f"{folder}/name") in ("coretemp", "k10temp", "zenpower"):
                sensor = folder / "temp1_input"
                if sensor.exists():
                    return sensor
        for zone in sorted(Path("/sys/class/thermal").glob("thermal_zone*")):
            if read(f"{zone}/type") in ("x86_pkg_temp", "TCPU"):
                return zone / "temp"
        return None

    def temperature(self) -> Optional[float]:
        text = read(str(self.thermometer)) if self.thermometer else ""
        return int(text) / 1000 if text.lstrip("-").isdigit() else None

    # -------------------------------------------------------------------- boot
    def boot(self, bench: Bench) -> Dict[str, Any]:
        """From the firmware giving way to a program that opens its window, with the CPU below 20 %.

        The clock of the system starts with the kernel. What went before it, the loader, is in a table
        of the firmware (FPDT); if this computer does not have it, the value says so.
        """
        profile = bench.profile["arranque"]
        bench.open_app()
        opened = time.monotonic()
        waited = bench.program("medir", "wait", profile["cpu"], profile["segundos"], profile["limite_s"], limit=profile["limite_s"] + 60)
        quiet = int(re.search(r"tranquilo_desde (\d+)", waited)[1]) / 1e9
        loader, reason = loader_seconds()
        return {"arranque": Reading(max(opened, quiet) + loader, True, reason),
                "arranque_escritorio": Reading(opened + loader, True, reason)}

    # ------------------------------------------------------------------ window
    @contextlib.contextmanager
    def moving_window(self) -> Iterator[None]:
        """On Wayland only the desktop moves windows, so a script of KWin does it."""
        scripting = ("--user", "call", "org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting")
        name = "lucius-pruebas-mover"
        output("busctl", *scripting, "unloadScript", "s", name)
        number = output("busctl", *scripting, "loadScript", "ss", str(MOVER), name).split()[-1:]
        if number:
            output("busctl", "--user", "call", "org.kde.KWin", f"/Scripting/Script{number[0]}", "org.kde.kwin.Script", "run")
        try:
            yield
        finally:
            output("busctl", *scripting, "unloadScript", "s", name)

    # -------------------------------------------------------------- conditions
    def conditions(self) -> Dict[str, Any]:
        release = dict(re.findall(r'(?m)^(\w+)="?([^"\n]*)"?$', read("/etc/os-release")))
        image = json.loads(read("/usr/share/lucius/image-info.json") or "{}")
        cpu = re.search(r"(?m)^model name\s*:\s*(.+)$", read("/proc/cpuinfo"))
        governors = {read(str(path)) for path in Path("/sys/devices/system/cpu").glob("cpu[0-9]*/cpufreq/scaling_governor")}
        meminfo = re.search(r"MemTotal:\s+(\d+)", read("/proc/meminfo"))
        secure_boot = list(Path("/sys/firmware/efi/efivars").glob("SecureBoot-*"))
        return {
            "sistema": release.get("PRETTY_NAME", "Linux"),
            "version": image.get("version", release.get("IMAGE_VERSION", "")),
            "revision": image.get("revision", ""),
            "nucleo": platform.release(),
            "procesador": cpu[1] if cpu else platform.processor(),
            "hilos": os.cpu_count(),
            "memoria_mb": int(meminfo[1]) // 1024 if meminfo else None,
            "maquina_virtual": output("systemd-detect-virt") or "none",
            "gobernador": ", ".join(sorted(governors)),
            "perfil_de_energia": output("powerprofilesctl", "get"),
            "cargador": [read(str(path)) for path in Path("/sys/class/power_supply").glob("A*/online")] != ["0"],
            "disco_de_arranque": boot_disk(),
            "sistema_de_archivos": output("findmnt", "--noheadings", "--output", "FSTYPE,OPTIONS", "/var"),
            "arranque_seguro": secure_boot[0].read_bytes()[-1] == 1 if secure_boot else None,
            "selinux": output("getenforce"),
            "protecciones_del_procesador": {path.name: read(str(path)) for path in
                                            sorted(Path("/sys/devices/system/cpu/vulnerabilities").glob("*"))},
            "temperatura_legible": self.temperature() is not None,
        }


def loader_seconds() -> Tuple[float, str]:
    """How long the loader took (GRUB, from the firmware to the kernel), and what to say if it is not known."""
    launched, ended = read(f"{FPDT}/bootloader_launch_ns"), read(f"{FPDT}/exitbootservice_end_ns")
    if launched.isdigit() and ended.isdigit() and 0 < int(launched) < int(ended):
        return (int(ended) - int(launched)) / 1e9, ""
    return 0.0, "sin el tiempo del cargador: este equipo no lo apunta"


def boot_disk() -> str:
    device = output("findmnt", "--noheadings", "--output", "SOURCE", "--nofsroot", "/sysroot") or "/dev/root"
    parent = output("lsblk", "--noheadings", "--output", "PKNAME", device).splitlines()[:1]
    return output("lsblk", "--nodeps", "--noheadings", "--output", "MODEL,SIZE,TRAN", f"/dev/{parent[0]}") if parent else ""


def pulse_file() -> Optional[Path]:
    """The file that the watchdog of the test mode looks at, if this is it."""
    path = Path("/run/lucius-pruebas/latido")
    return path if path.parent.is_dir() and os.access(path.parent, os.W_OK) else None
