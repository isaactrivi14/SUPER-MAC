# SPDX-License-Identifier: GPL-3.0-or-later
"""The test of the game: what the mod says, what its frames mean, and the orders that start it."""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict, List
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "minecraft")]

import preparar  # noqa: E402
from comun import minecraft  # noqa: E402
from comun.measure import Bench, Machine  # noqa: E402
from comun.minecraft import Game, frame_values, read_frames  # noqa: E402
from comun.programs import Failed, Pulse, Unavailable  # noqa: E402
from comun.store import Run, read_json  # noqa: E402

MS = 1_000_000
IN_THE_LOG = "[11:02:04] [Render thread/INFO]: [STDOUT]: PRUEBAS "

# What stands in for the game: it reads its order, says what the mod says, and leaves the same files.
FALSE_GAME = '''
import array, pathlib, sys
folder = pathlib.Path(sys.argv[1])
order = dict(line.split("=") for line in (folder / "recorrido.properties").read_text().split())
assert order == {"orden": "medir", "vuelo_s": "90", "terreno_s": "60", "pasos": "600"}, order
assert (folder / "saves/pruebas/level.dat").exists() and (folder / "mods/uno.jar").exists() and (folder / "options.txt").exists()
frames = array.array("q", [number * 20_000_000 for number in range(201)])
if sys.byteorder == "little":
    frames.byteswap()
(folder / "cuadros.bin").write_bytes(frames.tobytes())
(folder / "resultado.txt").write_text("api Vulkan 1.4\\ngpu una gráfica (su controlador)\\nventana 1920x1080\\nterreno_nuevo 12.5\\nms_tick 3.25\\n", encoding="utf-8")
for word in ("mundo", "vuelo", "volado", "terreno", "pasos", "fin"):
    print("[10:00:00] [Render thread/INFO]: [STDOUT]: PRUEBAS " + word, flush=True)
'''


class SaidTest(unittest.TestCase):
    def game(self, *lines: str) -> Game:
        game = Game()
        for line in lines:
            game.line(line)
        return game

    def test_the_words_of_the_mod_come_inside_the_log_of_the_game(self) -> None:
        game = self.game("PRUEBAS mundo", IN_THE_LOG + "vuelo", "[10:00:00] [Server thread/INFO]: <Pruebas> PRUEBAS mentira", IN_THE_LOG + "fin")
        self.assertEqual(game.words, ["mundo", "vuelo", "fin"])
        self.assertIsNotNone(game.entered)
        game.check()

    def test_the_memory_is_read_at_the_end_of_the_flight(self) -> None:
        game = Game()
        game.look = lambda: 3000.0
        game.line(IN_THE_LOG + "volado")
        self.assertEqual(game.memory, 3000.0)

    def test_what_went_wrong_is_said(self) -> None:
        with self.assertRaisesRegex(Failed, "el juego: java.lang.IllegalStateException: el mundo no terminó"):
            self.game(IN_THE_LOG + "error java.lang.IllegalStateException: el mundo no terminó").check()
        with self.assertRaisesRegex(Failed, "antes de tiempo; lo último: terreno"):
            self.game(IN_THE_LOG + "mundo", IN_THE_LOG + "terreno").check()
        with self.assertRaisesRegex(Failed, "lo último: nada"):
            self.game().check()

    def test_a_game_that_cannot_draw_is_not_waited_for(self) -> None:
        line = "[10:00:00] [Render thread/ERROR]: Failed to create backend "
        game = self.game(line + "Vulkan")
        with self.assertRaisesRegex(Unavailable, "ni con Vulkan ni con OpenGL"):
            game.line(line + "OpenGL")
        # A Windows with no graphics card: its OpenGL is so old that Java ends the game.
        fatal = "FATAL ERROR in native method: [LWJGL] Thread[#3,Render thread,5,main]: No context is current"
        with self.assertRaisesRegex(Unavailable, "ni con Vulkan ni con OpenGL"):
            self.game(line + "Vulkan", fatal)
        self.assertEqual(self.game(fatal).failed, [])  # by itself, it can be anything else


class FramesTest(unittest.TestCase):
    def test_steady_frames(self) -> None:
        found = frame_values([number * 10 * MS for number in range(1001)])
        self.assertAlmostEqual(found["fps_promedio"], 100)
        self.assertAlmostEqual(found["fps_1_bajo"], 100)
        self.assertEqual(found["tirones"], 0)

    def test_the_slowest_one_in_a_hundred(self) -> None:
        # 990 frames of 10 ms and 10 of 100 ms: the average is 1000 frames in 10.9 s, and the slowest 1 % goes at 10 a second.
        moments, now = [0], 0
        for number in range(1000):
            now += (100 if number % 100 == 50 else 10) * MS
            moments.append(now)
        found = frame_values(moments)
        self.assertAlmostEqual(found["fps_promedio"], 1000 / 10.9)
        self.assertAlmostEqual(found["fps_1_bajo"], 10)
        self.assertAlmostEqual(found["fps_01_bajo"], 10)
        self.assertEqual(found["tirones"], 10)

    def test_a_flight_that_nobody_saw(self) -> None:
        with self.assertRaisesRegex(Failed, "solo dibujó 5 cuadros"):
            frame_values(range(5))


class MeasureTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        game = self.root / "minecraft"
        for name in ("mundo/pruebas/level.dat", "mods/uno.jar", "opciones.txt"):
            (game / name).parent.mkdir(parents=True, exist_ok=True)
            (game / name).write_text("x")
        (game / "falso.py").write_text(FALSE_GAME, encoding="utf-8")
        self.game = game
        machine = Machine()
        machine.programs_folder = "linux"
        machine.memory_of = lambda number: 2048.0
        self.bench = Bench(Run(self.root / "corrida", "so"), machine, self.root, self.root / "propio", read_json(ROOT / "config.json")["completo"], Pulse(None))
        self.bench.run.update_state(temperatura=False)

    def ready(self) -> None:
        orders = {"linux": [sys.executable, "{raiz}/falso.py", "{partida}"]}
        (self.game / "listo.json").write_text(json.dumps({"ordenes": orders}))

    def test_without_the_game_there_is_no_test(self) -> None:
        with self.assertRaisesRegex(Unavailable, "no está descargado"):
            minecraft.measure(self.bench)

    def test_a_whole_measure(self) -> None:
        self.ready()
        for _ in range(2):  # the second time, nothing of the first one is left
            found = minecraft.measure(self.bench)
        self.assertAlmostEqual(found["fps_promedio"], 50)
        self.assertEqual((found["terreno_nuevo"], found["ms_tick"], found["ram_juego"]), (12.5, 3.25, 2048.0))
        self.assertGreater(found["carga"], 0)
        seen = read_json(self.root / "corrida" / "condiciones-so.json")
        self.assertEqual(seen, {"minecraft_api": "Vulkan 1.4", "minecraft_gpu": "una gráfica (su controlador)", "minecraft_ventana": "1920x1080"})
        endings = {path.suffix for path in (self.root / "corrida" / "minecraft").iterdir()}
        self.assertEqual(endings, {".bin", ".txt", ".log"})
        kept = next((self.root / "corrida" / "minecraft").glob("*.bin"))
        self.assertEqual(read_frames(kept)[:3], [0, 20 * MS, 40 * MS])
        said = next((self.root / "corrida" / "minecraft").glob("*.log")).read_text(encoding="utf-8").splitlines()
        self.assertEqual((len(said), said[-1]), (6, "[10:00:00] [Render thread/INFO]: [STDOUT]: PRUEBAS fin"))


# ---------------------------------------------------------------- the orders that start the game
def library(name: str, system: str = "") -> Dict[str, Any]:
    path = name.replace(":", "/") + ".jar"
    found: Dict[str, Any] = {"name": name, "downloads": {"artifact": {"path": path, "url": f"https://libraries.minecraft.net/{path}", "sha1": "0", "size": 1}}}
    if system:
        found["rules"] = [{"action": "allow", "os": {"name": system}}]
    return found


VERSION: Dict[str, Any] = {
    "id": "26.4.1", "type": "release", "assetIndex": {"id": "30"},
    "downloads": {"client": {"url": "https://piston-data.mojang.com/client.jar", "sha1": "0", "size": 1}},
    "libraries": [library("a:b:1"), library("lwjgl:natives-windows:1", "windows"), library("lwjgl:natives-windows-arm64:1", "windows"),
                  library("lwjgl:natives-linux:1", "linux"), library("lwjgl:natives-macos:1", "osx")],
    "arguments": {
        "default-user-jvm": [
            {"rules": [{"action": "allow"}], "value": ["-Xmx2G"]},
            {"rules": [{"action": "allow", "os": {"name": "windows", "versionRange": {"min": "10.0.17134"}}}, {"action": "allow", "os": {"name": "linux"}}],
             "value": ["-XX:+UseZGC"]},
            {"rules": [{"action": "allow", "os": {"name": "windows", "versionRange": {"max": "10.0.17134"}}}], "value": ["-XX:+UseG1GC"]}],
        "jvm": [{"rules": [{"action": "allow", "os": {"arch": "x86"}}], "value": "-Xss1M"}, "-cp", "${classpath}"],
        "game": ["--username", "${auth_player_name}", "--gameDir", "${game_directory}",
                 {"rules": [{"action": "allow", "features": {"is_demo_user": True}}], "value": "--demo"}]}}
FABRIC = {"principal": "net.fabricmc.Knot", "bibliotecas": ["loader.jar"]}


class OrderTest(unittest.TestCase):
    def order(self, system: str) -> List[str]:
        return preparar.command(VERSION, FABRIC, system)

    def test_the_same_game_in_both_systems(self) -> None:
        windows, linux = self.order("windows"), self.order("linux")
        self.assertEqual((windows[0], linux[0]), ("{raiz}/java/windows/bin/java.exe", "{raiz}/java/linux/bin/java"))
        differ = [index for index, (one, other) in enumerate(zip(windows, linux)) if one != other]
        self.assertEqual(len(windows), len(linux))
        self.assertEqual(differ, [0, windows.index("-cp") + 1])  # only Java and its libraries
        self.assertIn("-Xmx4G", windows)
        self.assertNotIn("-Xmx2G", windows)
        self.assertIn("-XX:+UseZGC", windows)
        self.assertNotIn("-XX:+UseG1GC", windows)
        self.assertNotIn("--demo", windows)
        self.assertNotIn("-Xss1M", windows)
        self.assertEqual(windows[-2:], ["--quickPlaySingleplayer", "pruebas"])

    def test_the_libraries_of_each_system(self) -> None:
        for system, separator, other in (("windows", ";", "linux"), ("linux", ":", "windows")):
            order = self.order(system)
            jars = order[order.index("-cp") + 1].split(separator)
            self.assertEqual(jars[0], "{raiz}/fabric/loader.jar")
            self.assertTrue(any(f"natives-{system}/" in jar for jar in jars))
            self.assertFalse([jar for jar in jars if other in jar or "arm64" in jar or "macos" in jar])

    def test_something_new_in_the_game_is_not_guessed(self) -> None:
        with self.assertRaisesRegex(preparar.Trouble, "«algo_nuevo»"):
            preparar.fill("${algo_nuevo}", {})


class DownloadTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.data = b"un archivo del juego"
        self.piece = preparar.Piece("juego/uno.jar", "https://piston-data.mojang.com/uno.jar", hashlib.sha1(self.data).hexdigest(), len(self.data))

    def test_what_is_there_is_not_downloaded_again(self) -> None:
        with mock.patch.object(preparar, "fetch", return_value=self.data) as fetch, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(preparar.get_all(self.root, [self.piece, self.piece]), len(self.data))
            self.assertEqual(preparar.get_all(self.root, [self.piece]), 0)
        self.assertEqual(fetch.call_count, 1)
        self.assertEqual((self.root / "juego/uno.jar").read_bytes(), self.data)

    def test_another_file_is_refused(self) -> None:
        with mock.patch.object(preparar, "fetch", return_value=b"otra cosa"), self.assertRaisesRegex(preparar.Trouble, "no es el archivo"):
            preparar.get(self.root, self.piece)
        self.assertFalse((self.root / "juego").exists())

    def test_only_the_servers_of_its_maker(self) -> None:
        for url in ("http://piston-data.mojang.com/x", "https://example.com/x", "https://mojang.com.example.com/x"):
            with self.assertRaisesRegex(preparar.Trouble, "no es de Mojang"):
                preparar.fetch(url)


if __name__ == "__main__":
    unittest.main()
