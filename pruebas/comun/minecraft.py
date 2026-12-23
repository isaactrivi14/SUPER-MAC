# SPDX-License-Identifier: GPL-3.0-or-later
"""Test 1. The game goes through its world by itself (minecraft/mod); here it is started, and its frames become numbers."""
from __future__ import annotations

import array
import re
import shutil
import sys
import time
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Sequence

from . import programs
from .programs import Failed, Unavailable
from .store import read_json, write_json

if TYPE_CHECKING:
    from .measure import Bench

# The game writes what the mod says in its log, with the time and the thread before.
SAID = re.compile(r"(?:^|\[STDOUT\]: )PRUEBAS (.+)")
NO_GRAPHICS = "Failed to create backend "  # the game says it once for each way of drawing that it tries
NO_OPENGL = "FATAL ERROR in native method: [LWJGL]"  # and in a Windows with no graphics card, OpenGL ends it instead
STUTTER_NS = 50_000_000
FEWEST_FRAMES = 20  # below this, the flight was not seen
SEEN = ("api", "gpu", "ventana", "pantalla_completa", "wayland", "vista", "simulacion", "graficos")  # what the game really used


class Game:
    """What the mod says while the game runs."""

    def __init__(self) -> None:
        self.output: List[str] = []
        self.words: List[str] = []
        self.start = time.monotonic()
        self.entered: Optional[float] = None
        self.memory: Optional[float] = None
        self.look = lambda: None  # how much memory the game has
        self.failed: List[str] = []

    def line(self, line: str) -> None:
        self.output.append(line)
        if NO_GRAPHICS in line:
            self.failed.append(line.split(NO_GRAPHICS)[1].strip())
        elif self.failed and NO_OPENGL in line:
            self.failed.append("OpenGL")
        if len(self.failed) == 2:
            # It would wait forever for somebody to close its message.
            raise Unavailable(f"el juego no puede dibujar ni con {self.failed[0]} ni con {self.failed[1]}")
        said = SAID.search(line)
        if not said:
            return
        word = said[1].strip()
        self.words.append(word)
        if word == "mundo":
            self.entered = time.monotonic() - self.start
        elif word == "volado":
            self.memory = self.look()

    def check(self) -> None:
        trouble = next((word for word in self.words if word.startswith("error ")), None)
        if trouble:
            raise Failed(f"el juego: {trouble[len('error '):]}")
        if "fin" not in self.words:
            raise Failed(f"el juego se cerró antes de tiempo; lo último: {self.words[-1] if self.words else 'nada'}")


def frame_values(moments: Sequence[int]) -> Dict[str, float]:
    """The frames as numbers. The slowest 1 % is as fast as if all of them had been like those."""
    times = [after - before for before, after in zip(moments, moments[1:])]
    if len(moments) < FEWEST_FRAMES:
        raise Failed(f"el juego solo dibujó {len(moments)} cuadros")
    slowest = sorted(times, reverse=True)

    def lowest(part: float) -> float:
        count = max(1, round(len(times) * part))
        return count * 1e9 / sum(slowest[:count])

    return {"fps_promedio": len(times) * 1e9 / (moments[-1] - moments[0]), "fps_1_bajo": lowest(0.01), "fps_01_bajo": lowest(0.001),
            "tirones": float(sum(time_ > STUTTER_NS for time_ in times))}


def read_frames(path: Path) -> List[int]:
    moments = array.array("q")
    moments.frombytes(path.read_bytes())
    if sys.byteorder == "little":  # Java writes them the other way round
        moments.byteswap()
    return moments.tolist()


def fill(command: Sequence[str], root: Path, folder: Path) -> List[str]:
    """The command of listo.json, in this system and in this folder."""
    return [word.replace("{raiz}", root.as_posix()).replace("{partida}", folder.as_posix()) for word in command]


def write_order(folder: Path, **settings: object) -> None:
    (folder / "recorrido.properties").write_text("".join(f"{name}={value}\n" for name, value in settings.items()), encoding="ascii")


def fresh_game(root: Path, folder: Path) -> None:
    """The same world, the same options and nothing from the time before."""
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    shutil.copytree(root / "mundo", folder / "saves")
    shutil.copytree(root / "mods", folder / "mods")
    shutil.copyfile(root / "opciones.txt", folder / "options.txt")


def measure(bench: "Bench") -> Dict[str, Any]:
    root = bench.root / "minecraft"
    ready = read_json(root / "listo.json", {})
    if "ordenes" not in ready:
        raise Unavailable("el juego no está descargado")
    profile = bench.profile["minecraft"]
    if not bench.thermometer:
        profile = {**profile, **profile["sin_temperatura"]}
    folder = bench.own / "minecraft"
    fresh_game(root, folder)
    write_order(folder, orden="medir", **{name: profile[name] for name in ("vuelo_s", "terreno_s", "pasos")})
    command = fill(ready["ordenes"][bench.machine.programs_folder], root, folder)
    game = Game()

    def started(number: int) -> None:
        game.start = time.monotonic()
        game.look = lambda: bench.machine.memory_of(number)

    def line(text: str) -> None:
        bench.pulse.beat()
        game.line(text)

    try:
        programs.run(command, profile["limite_s"], line, bench.trouble, folder=folder, on_start=started)
        game.check()
    finally:
        keep(bench, folder, game)
    said = dict(text.split(" ", 1) for text in (folder / "resultado.txt").read_text(encoding="utf-8").splitlines())
    write_seen(bench, {name: said[name] for name in SEEN if name in said})
    found: Dict[str, Any] = frame_values(read_frames(folder / "cuadros.bin"))
    found.update({name: float(said[name]) for name in ("terreno_nuevo", "ms_tick")})
    if game.entered is not None:
        found["carga"] = game.entered
    if game.memory is not None:
        found["ram_juego"] = game.memory
    return found


def keep(bench: "Bench", folder: Path, game: Game) -> None:
    """The moment of each frame, what the mod left and all that the game said, with the results: every number comes from there."""
    target = bench.run.folder / "minecraft"
    target.mkdir(exist_ok=True)
    name = f"{bench.run.system}-{time.strftime('%H%M%S')}"
    for source, ending in ((folder / "cuadros.bin", ".bin"), (folder / "resultado.txt", ".txt")):
        if source.exists():
            shutil.copyfile(source, target / (name + ending))
    # And not its own log, that ends before Java says why it could not go on.
    (target / (name + ".log")).write_text("\n".join(game.output) + "\n", encoding="utf-8")


def write_seen(bench: "Bench", seen: Dict[str, str]) -> None:
    path = bench.run.folder / f"condiciones-{bench.run.system}.json"
    conditions = read_json(path, {})
    conditions.update({f"minecraft_{name}": value for name, value in seen.items()})
    write_json(path, conditions)
