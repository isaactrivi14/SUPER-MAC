# SPDX-License-Identifier: GPL-3.0-or-later
"""The journey between the two systems, in an invented laptop whose restarts take an instant.

The real programs of both systems decide; what is invented is the firmware, BitLocker, what Windows
answers and how each start of LUCIUS goes.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any, Callable, Dict, List, Optional
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from comun import windows  # noqa: E402
from comun.catalogue import BY_NUMBER, ORDER  # noqa: E402
from comun.journey import DONE, OURS, REHEARSAL, STOPPED, Journey  # noqa: E402
from comun.store import Run, read_json, read_records, write_json  # noqa: E402


def load(system: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(f"empezar_{system}", ROOT / system / "empezar.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


in_windows, in_lucius = load("windows"), load("so")

COMPLETE, DEAD, OPEN_DISK = "completa", "no arranca", "un disco sin proteger"


class Restart(Exception):
    """The computer restarts here."""


class Laptop:
    """`starts` says what each start of LUCIUS does: COMPLETE (all its tests), DEAD, OPEN_DISK, or the
    number of the test where it hangs. Those after the last one are COMPLETE."""

    def __init__(self, folder: Path, starts: List[Any], shows_usb: bool = True, takes_usb: bool = True, obeys: bool = True, usb_first: bool = False,
                 encrypted: bool = False, accepts: bool = True, answers: str = "", cancels: bool = False) -> None:
        self.root = folder / "usb"
        self.protected = folder / "Program Files" / "LUCIUS Pruebas"
        self.starts = starts
        self.shows_usb, self.takes_usb, self.obeys, self.usb_first = shows_usb, takes_usb, obeys, usb_first
        self.encrypted, self.accepts, self.answers, self.cancels = encrypted, accepts, list(answers), cancels
        self.next = ""  # the next start, only that one
        self.suspended = False
        self.asked: List[str] = []  # to the tasks with privileges
        self.said: List[str] = []  # to the person
        self.claude: List[str] = []  # what Claude is opened with, if it is in the laptop
        self.menus = self.restarts = 0
        self.downloads: List[int] = []  # how each try of downloading the game ends
        write_json(self.root / "usb.json", {"disco": "d", "datos": "p", "ntfs": "n"})

    # ------------------------------------------------------------------ Windows
    def ask_protected(self, action: str, limit: float = 120) -> Optional[Dict[str, Any]]:
        if not self.protected.exists():
            return None
        self.asked.append(action)
        if action == "mirar":
            return {"ok": True, "entrada": "UEFI: USB de pruebas" if self.shows_usb else None}
        if action in ("usb", "a-mano"):
            self.suspended = self.encrypted
            taken = action == "usb" and self.takes_usb
            self.next = "usb" if taken and self.obeys else ""
            return {"ok": True, "aceptado": taken}
        assert action == "fin", action
        shutil.rmtree(self.protected)
        self.suspended = False
        return {"ok": True, "bitlocker": self.encrypted}

    def install(self) -> Dict[str, Any]:
        if not self.accepts:
            raise in_windows.Stop("La ventana del permiso se cerró sin aceptar: no he cambiado nada.")
        found = {"nombre": "USB de pruebas", "tamano": 64e9, "disco": "d", "bitlocker": self.encrypted}
        write_json(self.protected / "instalado.json", found)
        return found

    def command(self, words: List[Any], **_options: Any) -> SimpleNamespace:
        """In place of subprocess.run, for both systems."""
        if words[0] == "shutdown":
            self.restarts += 1
            if "/o" in words:  # the menu of Windows, where the person picks the USB
                self.menus += 1
                self.next = "usb"
            raise Restart
        if Path(words[1]).name == "correr.py":
            self.measure(Path(words[words.index("--carpeta") + 1]))
        if Path(words[1]).name == "preparar.py":
            status = self.downloads.pop(0)
            if status == 0:
                write_json(self.root / "minecraft" / "listo.json", {})
            return SimpleNamespace(returncode=status)
        return SimpleNamespace(returncode=0)

    def ask(self, question: str) -> str:
        self.said.append(question)
        return self.answers.pop(0) if self.answers and "Pulsa Intro" not in question else "s"

    def sleep(self, _seconds: float) -> None:
        if self.cancels:  # Ctrl+C in the countdown
            self.cancels = False
            raise KeyboardInterrupt

    # ----------------------------------------------------------- the two systems
    def measure(self, folder: Path) -> None:
        """What correr.py leaves in the folder of the run."""
        run = Run(folder, self.system)
        run.update_state(perfil="completo")
        for number in ORDER:
            if number in run.done:
                continue
            test = BY_NUMBER[number]
            run.start_test(test)
            run.say(f"Prueba {number}")
            if self.system == "so" and number == self.how:
                raise Restart  # the watchdog, or a finger on the power button
            for metric in test.metrics:
                run.add(test, metric, 100.0)
            run.finish_test(test)
        run.update_state(**{f"terminado_{self.system}": True})

    def use(self, system: str, action: Callable[[], Any]) -> bool:
        """Lets a system do what it wants. True if it ends in a restart."""
        self.system = system
        lucius = in_lucius.system
        changes = [
            (windows, "ask_protected", self.ask_protected), (windows, "PROTECTED", self.protected), (windows, "PowerPlan", mock.MagicMock()),
            (windows, "letter_of", lambda name: self.root), (in_windows, "ROOT", self.root), (in_windows, "install", self.install),
            (in_windows, "check", lambda usb: []), (in_windows, "ask", self.ask), (in_windows, "say", lambda text="": self.said.append(text)),
            (in_windows, "registry", lambda *path: None), (in_windows.time, "sleep", self.sleep), (subprocess, "run", self.command),
            (in_windows, "open_claude", lambda journey, options, request: self.claude.append(request)),
            (in_lucius, "ROOT", self.root), (lucius, "other_disks", lambda ours: {"nvme0n1": self.how == OPEN_DISK}),
            (lucius, "start_facts", dict), (lucius, "notify", lambda *words: None)]
        with contextlib.ExitStack() as stack, contextlib.redirect_stdout(io.StringIO()):
            for owner, name, value in changes:
                stack.enter_context(mock.patch.object(owner, name, value))
            try:
                order = action()
            except Restart:
                return True
        if system == "windows" or order == in_lucius.STAY:
            return False
        self.next = "windows" if order == in_lucius.TO_WINDOWS else self.next
        return True

    def open(self, *words: str) -> None:
        """The person opens EMPEZAR.cmd, and signs in to Windows after each restart until all ends."""
        now, arguments = "windows", list(words)
        for _turn in range(12):
            if now == "windows":
                options = in_windows.arguments().parse_args(arguments)
                restarted = self.use("windows", lambda: in_windows.run(Journey(self.root), options))
                arguments = ["--seguir"]
            else:
                self.how = self.starts.pop(0) if self.starts else COMPLETE
                if self.how == DEAD:
                    self.next, restarted = "windows", True  # the firmware goes on with the next one
                else:
                    restarted = self.use("so", lambda: in_lucius.turn(Journey(self.root)))
            if not restarted:
                return
            now, self.next = self.next or ("usb" if self.usb_first else "windows"), ""
            if now == "windows":
                self.suspended = False  # the only start that it was suspended for
        raise AssertionError("it does not end")

    # ----------------------------------------------------------------- questions
    @property
    def journey(self) -> Journey:
        return Journey(self.root)

    @property
    def text(self) -> str:
        return "\n".join(self.said)

    def missing(self) -> Dict[int, str]:
        """The tests of LUCIUS without result, and why."""
        return {record["prueba"]: record["motivo"] for record in read_records(self.journey.folder / "so.jsonl") if record["valor"] is None}


class JourneyTest(unittest.TestCase):
    def laptop(self, *starts: Any, **options: Any) -> Laptop:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        return Laptop(Path(temporary.name), list(starts), **options)

    def assert_clean(self, laptop: Laptop) -> None:
        self.assertFalse(laptop.protected.exists(), "the tasks are still in Windows")
        self.assertFalse(laptop.suspended, "BitLocker is still suspended")
        self.assertFalse(laptop.journey.active)

    def assert_both(self, laptop: Laptop) -> None:
        self.assertEqual(laptop.journey.phase, DONE)
        state = Run(laptop.journey.folder, "so").state()
        self.assertEqual({system: sorted(numbers) for system, numbers in state["hechas"].items()}["windows"], sorted(ORDER))
        self.assertTrue(state["terminado_so"] and state["terminado_windows"])
        self.assert_clean(laptop)

    # ---------------------------------------------------------------- it goes well
    def test_the_first_time_there_is_a_rehearsal(self) -> None:
        laptop = self.laptop(encrypted=True)
        laptop.open()
        self.assert_both(laptop)
        self.assertEqual(laptop.restarts, 2)
        self.assertEqual(laptop.menus, 0)
        self.assertEqual(laptop.missing(), {})
        self.assertEqual(laptop.asked, ["mirar", "usb", "mirar", "usb", "fin"])
        self.assertIn("BitLocker vuelve a estar activo", laptop.text)

    def test_the_second_time_there_is_not(self) -> None:
        laptop = self.laptop()
        laptop.open()
        first, laptop.restarts = laptop.journey.folder, 0
        laptop.open()
        self.assert_both(laptop)
        self.assertEqual(laptop.restarts, 1)
        self.assertNotEqual(laptop.journey.folder, first)

    def test_only_lucius_uses_the_numbers_of_the_last_time(self) -> None:
        laptop = self.laptop()
        laptop.open()
        first = laptop.journey.folder
        laptop.open("-SoloSO")
        folder = laptop.journey.folder
        self.assertEqual((folder / "windows.jsonl").read_bytes(), (first / "windows.jsonl").read_bytes())
        state = read_json(folder / "estado.json")
        self.assertEqual(state["windows_de"], first.name)
        self.assertNotIn("windows", state["hechas"])
        self.assertNotEqual(folder, first)
        self.assertEqual(laptop.missing(), {})
        self.assert_clean(laptop)

    # --------------------------------------------------------- how the USB is chosen
    def test_a_firmware_that_does_not_show_the_usb(self) -> None:
        laptop = self.laptop(shows_usb=False, encrypted=True)
        laptop.open()
        self.assert_both(laptop)
        self.assertEqual((laptop.restarts, laptop.menus), (2, 2))
        self.assertNotIn("usb", laptop.asked)
        self.assertIn("Usar un dispositivo", laptop.text)

    def test_a_firmware_that_shows_the_usb_and_does_not_take_it(self) -> None:
        laptop = self.laptop(takes_usb=False, encrypted=True)
        laptop.open()
        self.assert_both(laptop)
        self.assertEqual((laptop.restarts, laptop.menus), (2, 2))
        self.assertEqual(laptop.asked, ["mirar", "usb", "a-mano", "mirar", "a-mano", "fin"])
        self.assertIn("Usar un dispositivo", laptop.text)

    def test_a_firmware_that_forgets_the_next_start(self) -> None:
        laptop = self.laptop(obeys=False)
        laptop.open()
        self.assert_both(laptop)
        self.assertEqual((laptop.restarts, laptop.menus), (3, 2))
        self.assertIn("sin pasar por LUCIUS", laptop.text)

    def test_a_firmware_that_prefers_a_usb(self) -> None:
        # LUCIUS starts again after its part, and asks for Windows by name.
        laptop = self.laptop(usb_first=True)
        laptop.open()
        self.assert_both(laptop)
        self.assertEqual((laptop.restarts, laptop.missing()), (2, {}))

    # ------------------------------------------------------------- it goes wrong
    def test_lucius_never_starts(self) -> None:
        laptop = self.laptop(DEAD, DEAD, DEAD)
        laptop.open()
        self.assertEqual(laptop.journey.phase, STOPPED)
        self.assertEqual((laptop.restarts, laptop.menus), (2, 1))
        self.assertIn("arranque seguro", laptop.text)
        self.assert_clean(laptop)

    def test_a_disk_of_the_computer_without_protection(self) -> None:
        laptop = self.laptop(OPEN_DISK)
        laptop.open()
        self.assertEqual(laptop.journey.phase, STOPPED)
        self.assertIn("nvme0n1", laptop.text)
        self.assertFalse((laptop.journey.folder / "so.jsonl").exists(), "it measured with that disk within reach")
        self.assert_clean(laptop)

    def test_lucius_hangs(self) -> None:
        laptop = self.laptop(COMPLETE, 9)
        laptop.open()
        self.assert_both(laptop)
        missing = laptop.missing()
        self.assertEqual(set(missing), {9, 8, 1, 10})
        self.assertIn("colgado; lo último", missing[9])
        self.assertIn("se quedó colgado en la prueba 9", missing[10])

    def test_lucius_hangs_and_starts_again(self) -> None:
        # With a firmware that prefers a USB, LUCIUS goes on after the test that hung.
        laptop = self.laptop(COMPLETE, COMPLETE, 9, usb_first=True)
        laptop.open()
        self.assert_both(laptop)
        self.assertEqual(set(laptop.missing()), set())

    # ------------------------------------------------------------------- the game
    def with_the_game(self, *downloads: int, **options: Any) -> Laptop:
        laptop = self.laptop(**options)
        laptop.downloads = list(downloads)
        (laptop.root / "minecraft").mkdir()
        (laptop.root / "minecraft" / "preparar.py").touch()
        return laptop

    def test_the_game_is_downloaded_once_and_only_for_whoever_has_it(self) -> None:
        laptop = self.with_the_game(1, 0)  # without internet the first time
        laptop.open()
        self.assert_both(laptop)
        self.assertEqual([text for text in laptop.said if "?" in text][:3],
                         ["¿Lo tienes comprado y lo descargo? (s/n)", "¿Lo intento otra vez? Con «n» sigo sin Minecraft. (s/n)", "¿Empiezo? (s/n)"])
        laptop.said.clear()
        laptop.open()
        self.assertNotIn("descargo", laptop.text)

    def test_without_the_game_the_rest_goes_on(self) -> None:
        for downloads, answers in (((), "n"), ((1,), "sn")):
            with self.subTest(answers):
                laptop = self.with_the_game(*downloads, answers=answers)
                laptop.open()
                self.assert_both(laptop)
                self.assertFalse((laptop.root / "minecraft" / "listo.json").exists())

    # ----------------------------------------------------------------- the person
    def test_nothing_changes_without_permission(self) -> None:
        for options in ({"answers": "n"}, {"accepts": False}, {"encrypted": True, "answers": "sn"}):
            with self.subTest(options):
                laptop = self.laptop(**options)
                laptop.open()
                self.assertEqual(laptop.restarts, 0)
                self.assertFalse(laptop.journey.data)
                self.assertNotIn("usb", laptop.asked)
                self.assert_clean(laptop)

    def test_the_countdown_can_be_stopped(self) -> None:
        laptop = self.laptop(cancels=True, encrypted=True)
        laptop.open()
        self.assertEqual((laptop.restarts, laptop.next, laptop.suspended), (0, "", False))
        self.assertEqual(laptop.journey.phase, REHEARSAL)
        laptop.open()  # it goes on where it was, without asking for permission again
        self.assert_both(laptop)
        self.assertEqual((laptop.restarts, laptop.menus), (2, 0))

    def test_it_can_be_left(self) -> None:
        laptop = self.laptop(cancels=True)
        laptop.open()
        laptop.open("-Quitar")
        self.assertEqual(laptop.journey.phase, STOPPED)
        self.assert_clean(laptop)

    def test_only_lucius_needs_a_whole_run_before(self) -> None:
        laptop = self.laptop()
        laptop.open("-SoloSO")
        self.assertIn("corrida completa", laptop.text)
        self.assertEqual((laptop.restarts, laptop.asked), (0, []))


class BootTimeTest(unittest.TestCase):
    """The event 100 of Windows, with and without the wait for the password inside."""

    def test_the_wait_is_never_counted(self) -> None:
        event = {"BootTime": "40000", "MainPathBootTime": "15000", "OSLoaderDuration": "2000", "UserLogonWaitDuration": "8000"}
        self.assertEqual(windows.boot_seconds({**event, "reloj_s": "48.1"}), (42.0, 17.0))
        self.assertEqual(windows.boot_seconds({**event, "reloj_s": "40.0"}), (34.0, 9.0))
        self.assertEqual(windows.boot_seconds({"BootTime": "40000", "MainPathBootTime": "15000"}), (40.0, 15.0))


if __name__ == "__main__":
    unittest.main()
