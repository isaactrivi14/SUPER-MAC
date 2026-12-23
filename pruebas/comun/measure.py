# SPDX-License-Identifier: GPL-3.0-or-later
"""How each test is measured. The same steps for both systems; what each does its own way is in its Machine."""
from __future__ import annotations

import json
import re
import statistics
import threading
import time
from contextlib import AbstractContextManager
from pathlib import Path
from typing import Any, Callable, Dict, List, NamedTuple, Optional, Tuple

from . import programs
from .catalogue import ORDER
from .programs import Failed, Pulse, Unavailable
from .store import Run


class Reading(NamedTuple):
    """A value that needs an explanation: it cannot be compared, or it was not measured the same way."""

    value: float
    comparable: bool = True
    reason: str = ""


class Machine:
    """What each system does its own way: see linux.py and windows.py."""

    system = ""
    programs_folder = ""  # inside programas/listo/
    suffix = ""
    fio_engine: Tuple[str, ...] = ()
    order: Tuple[int, ...] = ORDER  # of the tests

    def clock_ns(self) -> int:
        """The clock of now_ns() in our programs."""
        raise NotImplementedError

    def prepare(self) -> None:
        """All the performance, and nothing that turns off the screen or sleeps."""

    def restore(self) -> None:
        """As it was before prepare()."""

    def temperature(self) -> Optional[float]:
        """Of the processor, in °C, or None if this system does not let see it."""
        return None

    def memory_of(self, process: int) -> Optional[float]:
        """What a process has in memory, in MiB."""
        return None

    def boot(self, bench: "Bench") -> Dict[str, Any]:
        raise NotImplementedError

    def moving_window(self) -> AbstractContextManager:
        """While it lasts, the window of the tests moves, if the program cannot do it by itself."""
        raise NotImplementedError

    def conditions(self) -> Dict[str, Any]:
        raise NotImplementedError


class Bench:
    def __init__(self, run: Run, machine: Machine, root: Path, own: Path, profile: Dict[str, Any], pulse: Pulse) -> None:
        self.run = run
        self.machine = machine
        self.root = root  # the folder of the tests on the USB, that both systems read
        self.data = root / "datos"
        self.own = own  # a folder in the file system of the system itself
        self.profile = profile
        self.pulse = pulse
        self.started = time.monotonic()
        self.readable_temperature = machine.temperature() is not None

    @property
    def thermometer(self) -> bool:
        """What LUCIUS can read counts for both: without a thermometer, the heavy tests are short."""
        return self.run.state().get("temperatura", self.readable_temperature)

    # ----------------------------------------------------------------- programs
    def path_of(self, name: str) -> Path:
        return self.root / "programas" / "listo" / self.machine.programs_folder / (name + self.machine.suffix)

    def trouble(self) -> Optional[str]:
        degrees = self.machine.temperature()
        if degrees is not None and degrees >= self.profile["temperatura_maxima"]:
            return f"parado a los {degrees:.0f} °C"
        return None

    def program(self, name: str, *arguments: object, limit: float) -> str:
        self.pulse.beat()
        return programs.run([self.path_of(name), *arguments], limit, self.pulse.beat, self.trouble)

    def values(self, name: str, *arguments: object, limit: float) -> Dict[str, float]:
        return programs.values(self.program(name, *arguments, limit=limit))

    def rest(self, seconds: float) -> None:
        end = time.monotonic() + seconds
        while (left := end - time.monotonic()) > 0:
            self.pulse.beat()
            time.sleep(min(left, 5))

    # ------------------------------------------------------------ the ten tests
    def arranque(self) -> Dict[str, Any]:
        return self.machine.boot(self)

    def reposo(self) -> Dict[str, Any]:
        profile = self.profile["reposo"]
        self.rest(self.started + profile["espera_s"] - time.monotonic())
        seconds = profile["segundos"]
        return self.values("medir", "idle", seconds, limit=seconds + 60)

    def nucleo(self) -> Dict[str, Any]:
        return self.values("medir", "kernel", limit=180)

    def archivos(self) -> Dict[str, Any]:
        folder = self.own / "archivos-de-prueba"
        if folder.exists():
            _remove_tree(folder)
        return self.values("medir", "files", folder.as_posix(), self.profile["archivos"], limit=900)

    def cpu_memoria(self) -> Dict[str, Any]:
        found: Dict[str, Any] = {}
        for metric, threads in (("mips_1", ["-mmt1"]), ("mips_todos", [])):
            output = self.program("7zz", "b", *threads, *self.profile["siete_zip"], limit=600)
            found[metric] = seven_zip_mips(output)
        found.update(self.values("medir", "memory", limit=180))
        return found

    def disco(self) -> Dict[str, Any]:
        profile = self.profile["disco"]
        self.data.mkdir(parents=True, exist_ok=True)
        file = self.data / "disco.dat"
        found: Dict[str, Any] = {}
        for depth in (1, 32):
            for access, block in (("seguida", "1M"), ("azar", "4k")):
                for way in ("lectura", "escritura"):
                    result = self._fio(file, profile["tamano_mb"], way, access, block, depth, profile["segundos"])
                    name = f"{way}_{access}_{depth}"
                    found[name] = result["bw_bytes"] / 1e6 if access == "seguida" else result["iops"]
                    if access == "azar" and depth == 1:
                        found[f"{way}_azar_p99"] = result["clat_ns"]["percentile"]["99.000000"] / 1000
        self._check_disk(profile["comprobar_mb"])
        return found

    def _fio_words(self, file: Path) -> List[str]:
        # fio reads ":" as the end of a name.
        name = file.as_posix().replace(":", "\\:")
        return ["--name=disco", f"--filename={name}", "--direct=1", "--output-format=json", *self.machine.fio_engine]

    def _fio(self, file: Path, megabytes: int, way: str, access: str, block: str, depth: int, seconds: float) -> Dict[str, Any]:
        order = {("lectura", "seguida"): "read", ("lectura", "azar"): "randread",
                 ("escritura", "seguida"): "write", ("escritura", "azar"): "randwrite"}[way, access]
        words = [*self._fio_words(file), f"--size={megabytes}M", f"--rw={order}", f"--bs={block}", f"--iodepth={depth}",
                 "--time_based", f"--runtime={seconds}", "--randrepeat=1"]
        if way == "escritura":
            words.append("--end_fsync=1")  # what has been written counts when it is on the disk
        output = self.program("fio", *words, limit=600 + seconds)
        return fio_job(output)["read" if way == "lectura" else "write"]

    def _check_disk(self, megabytes: int) -> None:
        """Out of the time: what is written on this disk is what is read from it afterwards."""
        file = self.data / "comprobar.dat"
        words = [*self._fio_words(file), f"--size={megabytes}M", "--rw=write", "--bs=1M", "--iodepth=1", "--verify=crc32c",
                 "--do_verify=1", "--verify_fatal=1", "--verify_state_save=0", "--end_fsync=1"]
        try:
            if fio_job(self.program("fio", *words, limit=600)).get("error"):
                raise Failed("fio: lo leído no es lo que se escribió")
        finally:
            file.unlink(missing_ok=True)

    def video(self) -> Dict[str, Any]:
        profile = self.profile["video"]
        clip = self.data / profile["clip"]
        if not clip.exists():
            raise Unavailable(f"falta el clip {clip.name}")
        common = ["-hide_banner", "-nostdin", "-benchmark", "-i", clip.as_posix(), "-frames:v", profile["cuadros"]]
        found = {}
        for metric, words in (("video_leer", []), ("video_crear", ["-vf", "scale=1920:1080", "-c:v", "libx264", "-preset", "medium"])):
            output = self.program("ffmpeg", *common, *words, "-f", "null", "-", limit=900)
            found[metric] = profile["cuadros"] / ffmpeg_seconds(output)
        return found

    def graficos(self) -> Dict[str, Any]:
        profile = self.profile["graficos"]
        found: Dict[str, Any] = self.values("ver", "scene", profile["escena_s"], limit=profile["escena_s"] + 120)
        with self.machine.moving_window():
            found.update(self.values("ver", "window", profile["ventana_s"], limit=profile["ventana_s"] + 120))
        found.update(self.values("ver", "text", profile["texto_s"], limit=profile["texto_s"] + 120))
        return found

    def minecraft(self) -> Dict[str, Any]:
        from . import minecraft  # it is long, and it is only needed here
        return minecraft.measure(self)

    def multitarea(self) -> Dict[str, Any]:
        profile = self.profile["multitarea"]
        seconds, slice_ = profile["segundos"], profile["tramo_s"]
        notes = []
        if not self.thermometer and seconds > profile["segundos_sin_temperatura"]:
            seconds = profile["segundos_sin_temperatura"]
            notes.append(f"{seconds} s en vez de {profile['segundos']}: LUCIUS no puede leer la temperatura")
        result: Dict[str, float] = {}
        errors: List[Exception] = []

        def load() -> None:
            try:
                result.update(self.values("medir", "load", seconds, slice_, limit=seconds + 120))
            except (Failed, Unavailable) as error:
                errors.append(error)

        start = time.monotonic()
        worker = threading.Thread(target=load)
        worker.start()
        opened: List[float] = []
        while worker.is_alive() and time.monotonic() - start < seconds - 5:
            turn = time.monotonic()
            try:
                opened.append(self.open_app())
            except (Failed, Unavailable) as error:
                notes.append(f"sin abrir más apps: {error}")
                break
            while worker.is_alive() and time.monotonic() - turn < profile["abrir_cada_s"]:
                time.sleep(0.5)
        worker.join()
        if errors:
            raise errors[0]
        if opened:
            result["abrir_app"] = statistics.median(opened)
        return {name: Reading(value, True, "; ".join(notes)) for name, value in result.items()}

    def open_app(self) -> float:
        """Milliseconds from asking for a program to seeing its window."""
        start = self.machine.clock_ns()
        return (self.values("ver", "open", limit=60)["abierta"] - start) / 1e6

    # ------------------------------------------------------------- before the tests
    def wait_for_quiet(self) -> bool:
        profile = self.profile["tranquilo"]
        try:
            self.program("medir", "wait", profile["cpu"], profile["segundos"], profile["limite_s"], limit=profile["limite_s"] + 60)
            return True
        except Unavailable:  # the status 3 of our programs
            return False


MEASURES: Dict[str, Callable[[Bench], Dict[str, Any]]] = {
    name: getattr(Bench, name) for name in ("arranque", "reposo", "nucleo", "archivos", "cpu_memoria", "disco", "video",
                                           "graficos", "minecraft", "multitarea")}


def _remove_tree(folder: Path) -> None:
    """What a test that was cut left behind: only the folder of that test, that we made."""
    import shutil
    shutil.rmtree(folder)


def seven_zip_mips(output: str) -> float:
    """The last number of the line «Tot:», the rating of the whole benchmark."""
    for line in output.splitlines():
        if line.startswith("Tot:"):
            return float(line.split()[-1])
    raise Failed("7zz: no dio la línea «Tot:»")


def fio_job(output: str) -> Dict[str, Any]:
    # There may be warnings before the JSON.
    start = output.find("{")
    try:
        return json.loads(output[start:output.rindex("}") + 1])["jobs"][0]
    except (ValueError, LookupError) as error:
        raise Failed(f"fio: no se entiende lo que dijo ({error})") from error


def ffmpeg_seconds(output: str) -> float:
    found = re.search(r"rtime=([\d.]+)s", output)
    if not found or float(found[1]) <= 0:
        raise Failed("ffmpeg: no dijo cuánto tardó")
    return float(found[1])
