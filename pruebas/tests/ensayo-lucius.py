# SPDX-License-Identifier: GPL-3.0-or-later
"""Rehearses the LUCIUS side of the journey with the disk of the USB, in laptops that do not exist.

    ensayo-lucius.py [--solo-arranque] DISCO OBRA

DISCO is what usb/hacer.sh makes; it is only read. It proves that LUCIUS starts from the USB with
Secure Boot, does its part and gives the computer back to Windows, also when it hangs, and that it
writes nothing on the disk inside nor in the starts of the firmware. Runs as root, with KVM.
"""
from __future__ import annotations

import argparse
import base64
import contextlib
import json
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1] / "tests" / "vm"), str(HERE)]

from comun.journey import OURS, WINDOWS, Journey  # noqa: E402
from comun.store import Run  # noqa: E402
from portatil import Laptop, false_windows, run  # noqa: E402
from qmp import Machine  # noqa: E402

BOOT_S = 420
TESTS_S = 3600
HANG_S = 90
SYSTEM, DATA = 4, 5  # the partitions of LUCIUS and PRUEBAS

wrong: List[str] = []
speaking = threading.Lock()


def say(text: str = "") -> None:
    with speaking:
        print(text, flush=True)


def check(right: object, text: str) -> bool:
    say(f"{'bien' if right else 'MAL '}   {text}")
    if not right:
        wrong.append(text)
    return bool(right)


def show(title: str, text: str) -> None:
    say(f"\n== {title}\n{text.rstrip()}\n")


@contextlib.contextmanager
def partition(laptop: Laptop, device: str, number: int, *how: str) -> Iterator[Path]:
    """A partition of a USB that is not plugged in."""
    folder = laptop.folder / f"usb-{number}"
    folder.mkdir(exist_ok=True)
    run("qemu-nbd", f"--connect={device}", "--format=qcow2", "--cache=unsafe", laptop.usb)
    try:
        for _ in range(50):
            if Path(f"{device}p{number}").exists():
                break
            time.sleep(0.2)
        run("mount", *how, f"{device}p{number}", folder)
        try:
            yield folder
        finally:
            run("umount", folder)
    finally:
        run("qemu-nbd", "--disconnect", device)
        time.sleep(1)


def usb_folder(laptop: Laptop, device: str) -> contextlib.AbstractContextManager:
    """What Windows sees of the USB: the partition of the tests."""
    return partition(laptop, device, DATA, "-t", "exfat")


def system_log(laptop: Laptop, device: str, *words: str) -> str:
    """What LUCIUS wrote in its own log, about these words. Only to understand what goes wrong."""
    try:
        with partition(laptop, device, SYSTEM, "-o", "ro") as system:
            done = subprocess.run(["journalctl", f"--directory={system}/ostree/deploy/default/var/log/journal", "--no-pager", "--lines=60",
                                   "--output=short-monotonic", f"--grep={'|'.join(words)}"], capture_output=True, text=True, check=False)
            return "\n".join(line[:300] for line in (done.stdout or done.stderr or "nada").splitlines())
    except RuntimeError as error:
        return f"no se puede leer: {error}"


def give_unit(laptop: Laptop, command: str, when: str = "After=multi-user.target") -> None:
    """Something that this rehearsal does inside LUCIUS: it says it on the serial port, and it is not on its disk."""
    text = base64.b64encode(command.encode()).decode()
    laptop.give("systemd.extra-unit.ensayo.service", f"[Unit]\n{when}\n[Service]\nType=oneshot\n"
                f"ExecStart=/bin/bash -c 'echo {text} | base64 -d | bash > /dev/ttyS0 2>&1'\n")
    laptop.give("systemd.unit-dropin.multi-user.target", "[Unit]\nWants=ensayo.service\n")


def pictures(laptop: Laptop, stop: threading.Event, every: float) -> None:
    """What its screen shows, from time to time; only the pictures that change."""
    last, number = b"", 0
    while not stop.wait(every):
        path = laptop.folder / f"pantalla-{number:02}.png"
        with contextlib.suppress(OSError, RuntimeError, ValueError):
            Machine(str(laptop.monitor)).screenshot(str(path))
            data = path.read_bytes()
            if data != last:
                last, number = data, number + 1


def print_pictures(laptop: Laptop, prefix: str, most: int = 14) -> None:
    found = sorted(laptop.folder.glob("pantalla-*.png"))
    step = max(1, len(found) / most)
    for number in range(min(most, len(found))):
        path = found[int(number * step)]
        small = path.with_suffix(".webp")
        run("cwebp", "-quiet", "-q", "70", "-resize", "960", "0", path, "-o", small)
        text = base64.encodebytes(small.read_bytes()).decode().rstrip()
        say(f"-----BEGIN {prefix}-{path.stem[-2:]}.webp-----\n{text}\n-----END {prefix}-{path.stem[-2:]}.webp-----")


def firmware_changes(laptop: Laptop, before: Dict) -> List[str]:
    after = laptop.firmware.all()
    return sorted(f"{name} {'nueva' if key not in before else 'fuera' if key not in after else 'cambiada'}"
                  for key in {*before, *after} for name in [key[1]] if before.get(key) != after.get(key))


# ------------------------------------------------------------------------ the rehearsals
class Rehearsal:
    def __init__(self, disk: Path, work: Path) -> None:
        self.disk, self.work = disk, work
        self.inside, self.windows = false_windows(work)
        self.memory_mb = int(next(line for line in Path("/proc/meminfo").read_text().splitlines() if line.startswith("MemTotal")).split()[1]) // 1024

    def laptop(self, name: str, **options: Any) -> Laptop:
        laptop = Laptop(self.work / name, self.inside, self.windows, self.disk, **options)
        laptop.look_at_usb()
        return laptop

    def first_start(self, laptop: Laptop) -> bool:
        """The phase «ensayo», with Secure Boot, and an administrator that tries to write on the disk of Windows.

        Returns whether the tests can go on."""
        with usb_folder(laptop, "/dev/nbd0") as usb:
            Journey(usb).begin(profile="ensayo")
        # Before anybody comes in, because LUCIUS restarts as soon as it has done its part.
        give_unit(laptop, """
            echo
            udevadm settle --timeout=60
            for place in /dev/nvme0n1 /dev/nvme0n1p2; do
                if dd if=/dev/zero of=$place bs=4096 count=1 oflag=direct conv=fsync,notrunc 2> /run/ensayo.txt; then echo "ESCRITO $place"
                else echo "NEGADO $place: $(head -1 /run/ensayo.txt)"; fi
            done
            mkdir -p /run/ensayo-windows
            if mount -o rw /dev/nvme0n1p2 /run/ensayo-windows && touch /run/ensayo-windows/nuevo.txt; then echo "ESCRITO un archivo"
            else echo "NEGADO un archivo: $(findmnt --noheadings --output FSTYPE,OPTIONS /run/ensayo-windows)"; fi
            umount /run/ensayo-windows""", when="Before=plasmalogin.service")
        before = laptop.firmware.all()
        laptop.firmware.next_start(laptop.firmware.number_of("USB"))
        start = time.monotonic()
        stop = threading.Event()
        camera = threading.Thread(target=pictures, args=(laptop, stop, 4), daemon=True)
        laptop.turn_on(once=True)
        camera.start()
        gone = laptop.wait(BOOT_S, None)
        stop.set()
        camera.join()
        laptop.turn_off()
        show("Lo que dijo el ensayo de escritura", "\n".join(line for line in laptop.said.splitlines() if line.startswith(("NEGADO", "ESCRITO"))))
        check(gone, f"LUCIUS arranca con el arranque seguro, escribe en el USB y pide reiniciar, en {time.monotonic() - start:.0f} s")
        with usb_folder(laptop, "/dev/nbd0") as usb:
            started = Journey(usb).started or {}
            show("arranque-de-lucius.json", json.dumps(started, ensure_ascii=False, indent=1))
        right = check(started.get("ok"), f"dice que puede correr las pruebas: {started.get('motivo') or 'ningún disco del equipo se puede escribir'}")
        check(started.get("arranque_seguro") is True, "el arranque seguro estaba activo")
        check(not started.get("servicios_fallidos"), "ningún servicio ha fallado")
        refused = "NEGADO /dev/nvme0n1:" in laptop.said and "NEGADO /dev/nvme0n1p2:" in laptop.said and "ESCRITO" not in laptop.said
        if not check(refused, "el núcleo se niega a escribir en el disco de dentro, aunque lo pida un administrador"):
            show("El registro de LUCIUS", system_log(laptop, "/dev/nbd0", "ensayo", "avc", "nvme"))
        check(laptop.untouched, "el disco de dentro está igual, byte a byte")
        show("Lo que cambia en el firmware", "\n".join(firmware_changes(laptop, before)) or "nada")
        print_pictures(laptop, "arranque", 8)
        return right

    def everything(self, laptop: Laptop) -> None:
        """The phase «so»: the ten tests, in short."""
        with usb_folder(laptop, "/dev/nbd0") as usb:
            journey = Journey(usb)
            journey.approve_start()
            check(journey.phase == OURS, "el recorrido pasa a la corrida")
        for path in laptop.folder.glob("pantalla-*.png"):
            path.unlink()
        laptop.credentials = []
        order = laptop.firmware.order()
        laptop.firmware.next_start(laptop.firmware.number_of("USB"))
        start = time.monotonic()
        stop = threading.Event()
        camera = threading.Thread(target=pictures, args=(laptop, stop, 12), daemon=True)
        laptop.turn_on(once=True)
        camera.start()
        gone = laptop.wait(TESTS_S, None)
        stop.set()
        camera.join()
        laptop.turn_off()
        check(gone, f"LUCIUS hace su parte y pide reiniciar, en {time.monotonic() - start:.0f} s")
        with usb_folder(laptop, "/dev/nbd0") as usb:
            journey = Journey(usb)
            run_ = Run(journey.folder, "so")
            for name in ("so-avance.log", "so-errores.log", "cuelgue.txt", "condiciones-so.json", "estado.json", "so.jsonl", "ficha-so.txt"):
                path = journey.folder / name if name != "cuelgue.txt" else journey.results / name
                if path.exists():
                    show(name, path.read_text(encoding="utf-8", errors="replace"))
            for path in sorted((journey.folder / "minecraft").glob("*.txt")):
                show(path.name, path.read_text(encoding="utf-8"))
            check(run_.state().get("terminado_so"), "ha pasado por todas las pruebas")
            failed = {record["prueba"]: record["motivo"] for record in run_.records() if record["valor"] is None}
            for number, reason in sorted(failed.items()):
                check(False, f"la prueba {number} no dio resultado: {reason}")
            check(len({record["prueba"] for record in run_.records()}) == 10, "hay algo escrito de las diez pruebas")
        show("Los errores del registro de LUCIUS", system_log(laptop, "/dev/nbd0", "error", "fail", "denied", "watchdog"))
        check(laptop.untouched, "el disco de dentro sigue igual, byte a byte")
        check(laptop.firmware.order() == order, "el orden de los arranques es el de antes")
        print_pictures(laptop, "pruebas")

    def prefers_usb(self) -> None:
        """A firmware that goes first to any USB: LUCIUS starts again with its part done, and asks for Windows by name."""
        laptop = self.laptop("prefiere-el-usb", memory_mb=2048)
        usb_number, windows = laptop.firmware.number_of("USB"), laptop.firmware.number_of("Windows Boot Manager")
        order = [usb_number, windows]
        laptop.firmware.set(BootOrder=b"".join(number.to_bytes(2, "little") for number in order))
        with usb_folder(laptop, "/dev/nbd1") as usb:
            journey = Journey(usb)
            journey.begin(profile="ensayo")
            journey.update(fase=WINDOWS)
        laptop.turn_on()
        start = time.monotonic()
        arrived = laptop.wait(BOOT_S)
        laptop.turn_off()
        check(arrived, f"con un firmware que prefiere el USB, LUCIUS pide Windows por su nombre ({time.monotonic() - start:.0f} s)")
        check(laptop.firmware.order()[:2] == order, "y el orden de los arranques es el de antes")
        check(laptop.untouched, "y el disco de dentro está igual")

    def hangs(self) -> None:
        """The tests stop saying anything."""
        laptop = self.laptop("se-cuelga", memory_mb=2048)
        with usb_folder(laptop, "/dev/nbd2") as usb:
            journey = Journey(usb)
            journey.begin(profile="ensayo")
            journey.update(fase=OURS)
            (usb / "correr.py").write_text(
                "import sys, time\nfrom pathlib import Path\nsys.path.insert(0, str(Path(__file__).parent))\n"
                "from comun.catalogue import BY_NUMBER\nfrom comun.store import Run\n"
                "run = Run(Path(sys.argv[sys.argv.index('--carpeta') + 1]), 'so')\nrun.start_test(BY_NUMBER[8])\n"
                "run.say('Prueba 8 · Gráficos')\ntime.sleep(100000)\n", encoding="utf-8")
        laptop.give("tmpfiles.extra", f"f+ /etc/lucius-pruebas-limite 0644 root root - {HANG_S}\n")
        laptop.firmware.next_start(laptop.firmware.number_of("USB"))
        laptop.turn_on()
        start = time.monotonic()
        arrived = laptop.wait(BOOT_S)
        laptop.turn_off()
        check(arrived, f"si las pruebas se cuelgan, el vigilante reinicia y vuelve Windows ({time.monotonic() - start:.0f} s)")
        with usb_folder(laptop, "/dev/nbd2") as usb:
            journey = Journey(usb)
            saved = journey.results / "cuelgue.txt"
            text = saved.read_text(encoding="utf-8", errors="replace") if saved.exists() else ""
            check(len(text.splitlines()) > 50, f"y deja el registro en el USB: {text.splitlines()[0] if text else 'nada'}")
            missing = journey.close_ours()
            reasons = {record["prueba"]: record["motivo"] for record in Run(journey.folder, "so").records()}
            check(8 in missing and "colgado; lo último" in reasons.get(8, ""), f"y Windows apunta la prueba 8 como colgada: {reasons.get(8)}")

    def breaks(self) -> None:
        """The kernel itself breaks."""
        laptop = self.laptop("se-rompe", memory_mb=2048)
        with usb_folder(laptop, "/dev/nbd3") as usb:
            journey = Journey(usb)
            journey.begin(profile="ensayo")
            journey.update(fase=OURS)
            (usb / "correr.py").write_text("import time\ntime.sleep(100000)\n", encoding="utf-8")
        give_unit(laptop, "sleep 20\necho rompo el nucleo\nsleep 1\necho c > /proc/sysrq-trigger")
        laptop.firmware.next_start(laptop.firmware.number_of("USB"))
        laptop.turn_on()
        start = time.monotonic()
        arrived = laptop.wait(BOOT_S)
        laptop.turn_off()
        check("rompo el nucleo" in laptop.said and arrived, f"si el núcleo se rompe, el equipo reinicia solo y vuelve Windows ({time.monotonic() - start:.0f} s)")


def guarded(work: Callable[[], None]) -> None:
    try:
        work()
    except Exception as error:  # noqa: BLE001: one that goes wrong does not hide the others
        check(False, f"{work.__name__}: {type(error).__name__}: {error}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--solo-arranque", action="store_true", help="solo el primer arranque: el disco es para una persona")
    parser.add_argument("disk", type=Path, metavar="DISCO")
    parser.add_argument("work", type=Path, metavar="OBRA")
    options = parser.parse_args()
    work = options.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    rehearsal = Rehearsal(options.disk.resolve(), work)
    laptop = rehearsal.laptop("portatil", secure=True, memory_mb=max(3072, rehearsal.memory_mb - 2000))
    if rehearsal.first_start(laptop) and not options.solo_arranque:
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(guarded, (rehearsal.prefers_usb, rehearsal.hangs, rehearsal.breaks)))
        guarded(lambda: rehearsal.everything(laptop))
    for path in sorted(work.glob("*/qemu.log")):
        if path.stat().st_size:
            show(str(path.relative_to(work)), path.read_text(encoding="utf-8", errors="replace")[-1500:])
    say(f"\n== Resultado: {len(wrong)} mal")
    for text in wrong:
        say(f"  {text}")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
