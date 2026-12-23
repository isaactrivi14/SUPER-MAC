# SPDX-License-Identifier: GPL-3.0-or-later
"""The Windows side of the journey: EMPEZAR.cmd starts it, and a task goes on with it after each restart.

    EMPEZAR.cmd              starts, or goes on where it was
    EMPEZAR.cmd -SoloSO      only LUCIUS, compared with what Windows measured the last time
    EMPEZAR.cmd -Quitar      leaves Windows as it was

It runs as an ordinary user. What needs an administrator is in privilegios.ps1.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from comun import windows as system  # noqa: E402
from comun.journey import DONE, OURS, REHEARSAL, REPORT, WINDOWS, Journey  # noqa: E402
from comun.store import read_json  # noqa: E402

HERE = Path(__file__).resolve().parent
FREE_GB = 8  # the game, the file of the disk test, the world and the results
FREE_OWN_MB = 600
YES = ("s", "si", "sí", "y", "yes")


def say(text: str = "") -> None:
    print(text, flush=True)


def ask(question: str) -> str:
    try:
        return input(f"{question} ").strip().lower()
    except EOFError:
        return ""


class Stop(Exception):
    """Nothing else can be done without a person. The text is for that person."""


# ------------------------------------------------------------- before starting
def registry(path: str, name: Optional[str] = None) -> Any:
    import winreg  # only Windows has it, and the rest of this file is tested in Linux
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path) as key:
            return winreg.QueryValueEx(key, name)[0] if name else True
    except OSError:
        return None


def restart_pending() -> bool:
    base = r"SOFTWARE\Microsoft\Windows\CurrentVersion"
    return bool(registry(base + r"\WindowsUpdate\Auto Update\RebootRequired") or registry(base + r"\Component Based Servicing\RebootPending"))


def programs_run() -> str:
    """Nothing if Windows lets run our programs, that nobody has signed; otherwise, what it says."""
    for name, arguments in (("medir.exe", ["nothing"]), ("7zz.exe", [])):
        path = ROOT / "programas" / "listo" / "windows" / name
        try:
            subprocess.run([str(path), *arguments], capture_output=True, timeout=60, check=False, creationflags=subprocess.CREATE_NO_WINDOW)
        except (OSError, subprocess.TimeoutExpired) as error:
            return f"{name}: {error}"
    return ""


def check(usb: Dict[str, str]) -> List[Tuple[str, bool, str]]:
    """What has to be right: its name, whether it is, and what the person can do if it is not."""
    if not usb:
        return [("Este es el USB de las pruebas", False, "Abre el EMPEZAR.cmd que está en el USB, no una copia.")]
    free = shutil.disk_usage(ROOT).free / 1e9
    own = system.letter_of(usb["ntfs"])
    blocked = programs_run()
    return [
        ("El cargador está conectado", system.on_mains() is not False, "Conecta el cargador."),
        (f"Hay sitio en el USB ({free:.0f} GB libres)", free > FREE_GB, f"Hacen falta {FREE_GB} GB: borra corridas antiguas de «resultados»."),
        ("La partición para los archivos pequeños está lista", own is None or shutil.disk_usage(own).free > FREE_OWN_MB * 1e6,
         "Vacía la partición LUCIUS-NTFS del USB."),
        ("Windows no espera un reinicio", not restart_pending(), "Reinicia Windows para que termine de actualizarse."),
        ("Windows deja abrir los programas de las pruebas", not blocked, f"Windows los bloquea, y eso no lo cambio yo. Lo que dice: {blocked}"),
    ]


def get_game(options: argparse.Namespace) -> None:
    """Minecraft, from the servers of its maker and only for whoever has it. Without it there are nine tests."""
    folder = ROOT / "minecraft"
    if (folder / "listo.json").exists() or not (folder / "preparar.py").exists():
        return
    say("\nPara la prueba de Minecraft hace falta el juego, y el USB no puede traerlo: es de Mojang.")
    say("Lo descargo de sus servidores (unos 620 MB, solo esta vez). Es para quien ya ha comprado Minecraft: Java Edition.")
    if not options.si and ask("¿Lo tienes comprado y lo descargo? (s/n)") not in YES:
        say("De acuerdo: la prueba de Minecraft saldrá como «no corre» en los dos sistemas.")
        return
    while subprocess.run([sys.executable, str(folder / "preparar.py")], check=False).returncode:
        if options.si or ask("¿Lo intento otra vez? Con «n» sigo sin Minecraft. (s/n)") not in YES:
            say("De acuerdo: la prueba de Minecraft saldrá como «no corre» en los dos sistemas.")
            return


def install() -> Dict[str, Any]:
    """The only window that asks for permission. Returns what the installer found."""
    sid = re.search(r"S-1-[0-9-]+", system.output("whoami", "/user", "/fo", "csv", "/nh"))
    if not sid:
        raise Stop("No sé con qué usuario has entrado en Windows.")
    said = ROOT / "resultados" / "instalar.json"
    said.unlink(missing_ok=True)
    order = (f"$p = Start-Process -FilePath '{system.POWERSHELL}' -Verb RunAs -Wait -PassThru -WindowStyle Hidden -ArgumentList "
             f"'-NoProfile -NonInteractive -ExecutionPolicy Bypass -File \"{HERE / 'instalar.ps1'}\" -UserSid {sid[0]}'; exit $p.ExitCode")
    done = subprocess.run([str(system.POWERSHELL), "-NoProfile", "-NonInteractive", "-Command", order], capture_output=True, check=False,
                          creationflags=subprocess.CREATE_NO_WINDOW)
    installed = read_json(system.PROTECTED / "instalado.json")
    if done.returncode or not installed:
        error = (read_json(said, {}) or {}).get("error")
        raise Stop(f"No se ha podido preparar Windows: {error}" if error else "La ventana del permiso se cerró sin aceptar: no he cambiado nada.")
    return installed


# ---------------------------------------------------------------- to the other system
def protected(action: str, trouble: str) -> Dict[str, Any]:
    answer = system.ask_protected(action)
    if not answer or not answer.get("ok"):
        raise Stop(f"{trouble}: {(answer or {}).get('error', 'la tarea no contestó')}")
    return answer


def count_down(options: argparse.Namespace) -> None:
    try:
        for left in range(0 if options.sin_reiniciar else 20, 0, -1):
            print(f"\rReinicio en {left:2} s. Ctrl+C para parar. ", end="", flush=True)
            time.sleep(1)
    except KeyboardInterrupt:
        raise Stop("Parado antes de reiniciar. EMPEZAR.cmd sigue donde estaba, y EMPEZAR.cmd -Quitar lo deja.") from None


def restart(journey: Journey, options: argparse.Namespace) -> None:
    """Restarts in LUCIUS, only this time. Nothing changes until the countdown ends."""
    trouble = "No puedo preparar el reinicio en LUCIUS"
    entry = protected("mirar", trouble).get("entrada")
    by_hand = entry is None or bool(journey.data.get("a_mano"))
    if not by_hand:
        say(f"\nEl próximo arranque será en LUCIUS, desde «{entry}», y el siguiente vuelve a ser en Windows.")
        count_down(options)
        by_hand = not protected("usb", trouble).get("aceptado")
    if by_hand:
        say("\nEste equipo no deja elegir el USB desde Windows, así que esta vez lo eliges tú:")
        say("  1. Al reiniciar sale un menú azul. Entra en «Usar un dispositivo».")
        say("  2. Elige el USB (suele llamarse «USB», «EFI USB Device» o como su marca).")
        count_down(options)
        protected("a-mano", trouble)
    journey.update(reinicios=journey.restarts + 1, entrada=entry, a_mano=by_hand)
    if options.sin_reiniciar:
        say("(sin reiniciar)")
        return
    subprocess.run(["shutdown", "/r", *(["/o"] if by_hand else []), "/t", "0"], check=True)
    time.sleep(60)  # Windows is closing everything


# ------------------------------------------------------------------- the phases
def came_back_without_starting(journey: Journey, options: argparse.Namespace) -> bool:
    """LUCIUS did not get to start. The first time, the person picks the USB; after that, it is over."""
    if journey.started or journey.data.get("a_mano"):
        return False
    if journey.restarts:
        say("El equipo ha vuelto a Windows sin pasar por LUCIUS. Lo intento otra vez con el menú de arranque.")
        journey.update(a_mano=True)
    restart(journey, options)
    return True


def after_rehearsal(journey: Journey, options: argparse.Namespace) -> None:
    started = journey.started
    if not started:
        reason = "no llegó a escribir nada en el USB. Si el arranque seguro está activo, puede ser eso."
    elif not started.get("ok"):
        reason = f"{started.get('motivo', 'no dijo por qué')}."
    else:
        say("LUCIUS arranca en este equipo, escribe en el USB y vuelve. Empieza la corrida completa.")
        journey.approve_start()
        restart(journey, options)
        return
    journey.stop(reason)
    open_claude(journey, options, f"Lee {journey.folder}: LUCIUS no ha podido arrancar en este portátil. Dime por qué")
    raise Stop(f"LUCIUS no ha podido arrancar en este equipo: {reason}\nMándale a Claude por el chat la carpeta {journey.folder}")


def run_windows(journey: Journey) -> None:
    own = system.letter_of(read_json(ROOT / "usb.json", {}).get("ntfs", ""))
    if own is None:
        raise Stop("No encuentro la partición LUCIUS-NTFS del USB.")
    say("\nAhora le toca a Windows. Dura de dos a tres horas: no toques el equipo ni lo desconectes del cargador.")
    done = subprocess.run([sys.executable, str(ROOT / "correr.py"), "--carpeta", str(journey.folder), "--propio", str(own / "pruebas"),
                           "--perfil", journey.profile], check=False)
    if done.returncode:
        say("El corredor de Windows se ha parado antes de tiempo: el informe lleva lo que hay.")


def report(journey: Journey, options: argparse.Namespace) -> None:
    command = [sys.executable, str(ROOT / "comparar.py"), str(journey.folder)]
    subprocess.run(command if options.sin_reiniciar else [*command, "--abrir"], check=True)
    archive = shutil.make_archive(str(journey.folder), "zip", journey.folder)
    say(f"\nEl informe está en {journey.folder / 'informe.html'}")
    say(f"Para que Claude lo interprete, mándale este archivo por el chat: {archive}")
    open_claude(journey, options, f"Lee {journey.folder} y escribe la interpretación del informe")


def open_claude(journey: Journey, options: argparse.Namespace, request: str) -> None:
    claude = shutil.which("claude")
    if claude and not options.sin_reiniciar:
        subprocess.Popen(["cmd", "/c", "start", "", claude, request], cwd=ROOT)


def leave() -> None:
    """Windows as it was: the power plan, BitLocker, the tasks and the folder in Program Files."""
    system.PowerPlan().restore()
    if system.PROTECTED.exists():
        encrypted = (read_json(system.PROTECTED / "instalado.json", {}) or {}).get("bitlocker")
        answer = system.ask_protected("fin")
        if not answer or not answer.get("ok"):
            say(f"ATENCIÓN: las tareas de las pruebas siguen en Windows ({(answer or {}).get('error', 'la última no contestó')}).")
            say("Se borran solas en una semana. Para hacerlo ahora: EMPEZAR.cmd -Quitar")
        elif encrypted:
            say("BitLocker vuelve a estar activo." if answer["bitlocker"] else
                "ATENCIÓN: BitLocker no ha vuelto a activarse. Míralo en Configuración, Privacidad y seguridad, Cifrado de dispositivo.")
    if registry(r"SYSTEM\CurrentControlSet\Control\SecureBoot\State", "UEFISecureBootEnabled") == 0:
        say("El arranque seguro está apagado. Si lo apagaste para las pruebas, vuelve a encenderlo en la BIOS.")


def go_on(journey: Journey, options: argparse.Namespace) -> None:
    if journey.phase in (REHEARSAL, OURS) and came_back_without_starting(journey, options):
        return
    if journey.phase == REHEARSAL:
        after_rehearsal(journey, options)
        return
    if journey.phase == OURS:
        missing = journey.close_ours()
        if missing:
            say(f"A LUCIUS le faltan {len(missing)} pruebas: quedan apuntadas con lo último que dijo.")
        if journey.only_ours:
            journey.borrow_windows()
        journey.update(fase=REPORT if journey.only_ours else WINDOWS)
    if journey.phase == WINDOWS:
        run_windows(journey)
        journey.update(fase=REPORT)
    if journey.phase == REPORT:
        report(journey, options)
        journey.update(fase=DONE)
    leave()


def start(journey: Journey, options: argparse.Namespace) -> None:
    say("Pruebas de rendimiento: LUCIUS frente a Windows\n")
    wrong = []
    for name, right, remedy in check(read_json(ROOT / "usb.json", {})):
        say(f"  {'bien ' if right else 'FALTA'}  {name}")
        if not right:
            wrong.append(remedy)
    if wrong:
        raise Stop("\n".join([*wrong, "Después, vuelve a abrir EMPEZAR.cmd."]))
    if options.solo_so and journey.last_windows() is None:
        raise Stop("Para repetir solo LUCIUS hace falta una corrida completa antes.")
    get_game(options)
    if not options.si:
        say("\nGuarda tu trabajo y cierra tus programas: el equipo se reinicia solo. La primera vez, dos veces; en las dos entras tú en Windows.")
        say("Durante cuatro a seis horas no podrás usarlo. LUCIUS solo escribe en este USB.")
        if ask("¿Empiezo? (s/n)") not in YES:
            raise Stop("De acuerdo: no he cambiado nada.")
    say("\nWindows pide permiso una vez, para poder elegir el próximo arranque.")
    installed = install()
    say(f"USB: {installed['nombre']}, {installed['tamano'] / 1e9:.0f} GB, identificador {installed['disco']}")
    if installed["bitlocker"] and not options.si:
        say("\nEste Windows está cifrado con BitLocker. Lo pauso solo en cada reinicio, y después vuelve solo.")
        say("Si algo fuera mal, Windows pediría la clave de recuperación. Está en aka.ms/myrecoverykey.")
        if ask("¿La tienes a mano, fuera de este equipo? (s/n)") not in YES:
            raise Stop("Búscala y vuelve a abrir EMPEZAR.cmd. No la escribas aquí ni en el chat.")
    journey.begin(only_ours=options.solo_so, profile=options.perfil)
    restart(journey, options)


def arguments() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-SoloSO", "--solo-so", action="store_true")
    parser.add_argument("-Quitar", "--quitar", action="store_true")
    parser.add_argument("--seguir", action="store_true", help="lo usa la tarea que sigue tras un reinicio")
    parser.add_argument("--perfil", default="completo", choices=["completo", "ensayo"])
    parser.add_argument("--si", action="store_true", help="sin preguntas, para los ensayos")
    parser.add_argument("--sin-reiniciar", action="store_true", help="hace todo menos reiniciar, para los ensayos")
    return parser


def run(journey: Journey, options: argparse.Namespace) -> int:
    try:
        if options.quitar:
            if journey.active:
                journey.stop("lo dejó la persona")
            leave()
            say("Windows está como estaba.")
        elif journey.active and (options.seguir or system.PROTECTED.exists()):
            go_on(journey, options)
        elif options.seguir:
            leave()
        else:
            start(journey, options)
        return 0
    except Stop as stop:
        say(f"\n{stop}")
        if not journey.active:
            leave()
        return 1


def main() -> int:
    options = arguments().parse_args()
    with system.only_one() as first:
        if first:
            status = run(Journey(ROOT), options)
        else:
            say("Las pruebas ya están en marcha en otra ventana.")
            status = 1
    if not options.si:
        ask("\nPulsa Intro para cerrar.")
    return status


if __name__ == "__main__":
    sys.exit(main())
