#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Puts together the folder that both systems read: what goes on the partition PRUEBAS of the USB.

    carpeta.py DESTINO --programas CARPETA [--obra CARPETA]

CARPETA is what programas/construir.sh leaves, with the clip. Python for Windows is the package of
the Python Software Foundation in NuGet, checked with its SHA-256 and without what is not used here.
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OURS = ("EMPEZAR.cmd", "correr.py", "comparar.py", "config.json", "comun", "so", "windows")
CLIP = "clip-4k.mp4"

PYTHON = "3.14.11"
PYTHON_SHA256 = "8a4fa1ea5416120d30b6488ac4757cd0ccca3f132e3b7da22d696ccad30090ae"
PYTHON_URL = f"https://api.nuget.org/v3-flatcontainer/python/{PYTHON}/python.{PYTHON}.nupkg"
NOT_USED = ("include/", "libs/", "Lib/site-packages/", "Lib/ensurepip/", "Lib/venv/", "Lib/pydoc_data/", "Lib/_pyrepl/")

README = """PRUEBAS DE RENDIMIENTO DE LUCIUS

1. Conecta el cargador y abre EMPEZAR.cmd.
2. Lo demás se hace solo. Cuando el equipo vuelva a Windows, entra con tu contraseña.
3. Al terminar se abre el informe. Mándale a Claude por el chat el archivo .zip de «resultados».

EMPEZAR.cmd -SoloSO repite solo LUCIUS. EMPEZAR.cmd -Quitar deja Windows como estaba.
Si la pantalla se queda congelada, mantén el botón de encendido diez segundos y vuelve a encender.
"""

LICENCES = """De quién es lo que hay aquí. Los textos de las licencias están en «licencias».

medir, ver y los programas en Python de estas carpetas: LUCIUS, GPL-3.0-or-later.
python: Python Software Foundation License (python\\LICENSE.txt).
7zz: 7-Zip, de Igor Pavlov, LGPL-2.1-or-later. Sin la parte de RAR.
fio: Jens Axboe y otros, GPL-2.0.
ffmpeg: los autores de FFmpeg, con x264 de VideoLAN dentro, GPL-2.0-or-later.

El código fuente de 7-Zip, fio, FFmpeg y x264 es el que publica Ubuntu 24.04, sin cambios:
{sources}
"""


def download_python(work: Path) -> Path:
    package = work / f"python-{PYTHON}.nupkg"
    if not package.exists():
        work.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(PYTHON_URL, timeout=120) as answer:  # noqa: S310 (a fixed address)
            package.write_bytes(answer.read())
    if hashlib.sha256(package.read_bytes()).hexdigest() != PYTHON_SHA256:
        raise SystemExit(f"ERROR: {package} is not the Python that was expected")
    return package


def unpack_python(package: Path, target: Path) -> None:
    with zipfile.ZipFile(package) as archive:
        for entry in archive.infolist():
            name = entry.filename[len("tools/"):] if entry.filename.startswith("tools/") else ""
            if not name or entry.is_dir() or name.startswith(NOT_USED):
                continue
            path = target / name
            if target.resolve() not in path.resolve().parents:
                raise SystemExit(f"ERROR: {entry.filename} goes out of its folder")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(archive.read(entry))


def windows_text(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8-sig", newline="\r\n")


def make(target: Path, programs: Path, work: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    unused = shutil.ignore_patterns("__pycache__")
    for name in OURS:
        source = ROOT / name
        if source.is_dir():
            shutil.copytree(source, target / name, ignore=unused, dirs_exist_ok=True)
        else:
            shutil.copyfile(source, target / name)
    ready = target / "programas" / "listo"
    for system in ("linux", "windows"):
        shutil.copytree(programs / system, ready / system, dirs_exist_ok=True)
    shutil.copyfile(programs / "programas.json", ready / "programas.json")
    (target / "datos").mkdir(exist_ok=True)
    shutil.copyfile(programs / CLIP, target / "datos" / CLIP)
    shutil.copytree(programs / "licencias", target / "licencias", dirs_exist_ok=True)
    shutil.copyfile(ROOT.parent / "LICENSES" / "GPL-3.0-or-later.txt", target / "licencias" / "GPL-3.0-or-later.txt")
    (target / "resultados").mkdir(exist_ok=True)
    unpack_python(download_python(work), target / "python")
    windows_text(target / "LEEME.txt", README)
    lines = (ROOT / "programas" / "fuentes.txt").read_text(encoding="utf-8").splitlines()
    sources = "\n".join("http://archive.ubuntu.com/ubuntu/pool/universe/" + line.split()[1] for line in lines if line and not line.startswith("#"))
    windows_text(target / "LICENCIAS.txt", LICENCES.format(sources=sources))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("target", type=Path, metavar="DESTINO")
    parser.add_argument("--programas", type=Path, required=True, metavar="CARPETA")
    parser.add_argument("--obra", type=Path, default=Path("obra"), help="donde queda lo descargado")
    options = parser.parse_args()
    make(options.target, options.programas, options.obra)
    size = sum(path.stat().st_size for path in options.target.rglob("*") if path.is_file())
    print(f"{options.target}: {size / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
