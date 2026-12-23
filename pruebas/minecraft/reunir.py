# SPDX-License-Identifier: GPL-3.0-or-later
"""Gathers what the tests can carry with them for the game: Fabric and Java for both systems.

    reunir.py DESTINO [--obra CARPETA]

Each thing comes from its makers, and only if it is the one that fuentes.json says.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import shutil
import tarfile
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any, Dict, Iterator, Tuple

HERE = Path(__file__).resolve().parent


def fetch(piece: Dict[str, Any], work: Path) -> bytes:
    """The file of an address, from the work folder if it is already there."""
    kept = work / piece["sha256"]
    if not kept.exists():
        with urllib.request.urlopen(piece["url"], timeout=300) as answer:  # noqa: S310 (the addresses of fuentes.json)
            data = answer.read()
        if hashlib.sha256(data).hexdigest() != piece["sha256"]:
            raise SystemExit(f"ERROR: {piece['url']} is not the file that was expected")
        work.mkdir(parents=True, exist_ok=True)
        kept.write_bytes(data)
    return kept.read_bytes()


def entries(name: str, data: bytes) -> Iterator[Tuple[str, bytes, bool]]:
    """The files of an archive: name, contents and whether it is a program."""
    if name.endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for item in archive.infolist():
                if not item.is_dir():
                    yield item.filename, archive.read(item), False
        return
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        for item in archive.getmembers():
            # The links are followed: there are none on the partition of the USB.
            file = archive.extractfile(item) if item.isfile() or item.issym() else None
            if file:
                yield item.name, file.read(), bool(item.mode & 0o100) or item.issym()


def unpack(name: str, data: bytes, target: Path) -> None:
    """Without the folder that the archive has at its top."""
    for path, contents, program in entries(name, data):
        parts = PurePosixPath(path).parts[1:]
        if not parts or ".." in parts:
            continue
        file = target.joinpath(*parts)
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(contents)
        if program:
            file.chmod(0o755)


def gather(target: Path, work: Path) -> None:
    sources = json.loads((HERE / "fuentes.json").read_text(encoding="utf-8"))
    fabric = sources["fabric"]
    if target.exists():
        shutil.rmtree(target)
    for piece in fabric["bibliotecas"]:
        file = target / "fabric" / piece["ruta"]
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(fetch(piece, work))
    (target / "mods").mkdir(parents=True)
    (target / "mods" / "fabric-api.jar").write_bytes(fetch(fabric["api"], work))
    (target / "fabric" / "fabric.json").write_text(json.dumps({
        "version": fabric["version"], "principal": fabric["principal"],
        "bibliotecas": [piece["ruta"] for piece in fabric["bibliotecas"]]}, indent=2) + "\n", encoding="utf-8")
    for system, piece in sources["java"].items():
        unpack(piece["url"], fetch(piece, work), target / "java" / system)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("target", type=Path, metavar="DESTINO")
    parser.add_argument("--obra", type=Path, default=Path("obra"), help="donde queda lo descargado")
    options = parser.parse_args()
    gather(options.target, options.obra)


if __name__ == "__main__":
    main()
