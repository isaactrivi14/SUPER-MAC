# SPDX-License-Identifier: GPL-3.0-or-later
"""Gets the game ready for the tests, from the servers of its maker: it cannot be given away with them.

    preparar.py [--version 26.4.1]

It leaves in this folder the files of Windows and of Linux, checked with the sums that Mojang
publishes, and the command that starts each one in listo.json. What was already right is not
downloaded again. It is for whoever has bought Minecraft: Java Edition.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, Iterable, List, NamedTuple, Optional, Tuple

HERE = Path(__file__).resolve().parent
MANIFEST = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"
RESOURCES = "https://resources.download.minecraft.net"
HOSTS = (".mojang.com", ".minecraft.net")
READY = "listo.json"
MEMORY = ("-Xms4G", "-Xmx4G")
AT_ONCE = 16
SYSTEMS = {"windows": "windows", "linux": "linux"}
WINDOWS_11 = (10, 0, 22000)  # some options of the game depend on the version of Windows


class Piece(NamedTuple):
    """A file of the game: where it goes, where it comes from and how to know that it is right."""

    path: str
    url: str
    sha1: str
    size: int


class Trouble(Exception):
    """The text is for the person."""


# ------------------------------------------------------------------- downloading
def sha1(path: Path) -> str:
    digest = hashlib.sha1()  # noqa: S324 (it is the sum that Mojang publishes)
    with open(path, "rb") as file:
        while chunk := file.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def fetch(url: str) -> bytes:
    host = re.match(r"https://([^/]+)/", url)
    if not host or not host[1].endswith(HOSTS):
        raise Trouble(f"esa dirección no es de Mojang: {url}")
    wait = 1.0
    for attempt in range(5):
        try:
            with urllib.request.urlopen(url, timeout=60) as answer:  # noqa: S310 (https, and checked above)
                return answer.read()
        except (urllib.error.URLError, OSError) as error:
            if attempt == 4 or (isinstance(error, urllib.error.HTTPError) and error.code in (403, 404)):
                raise Trouble(f"no puedo descargar {url}: {error}") from error
            time.sleep(wait)
            wait *= 2
    raise AssertionError


def ready(root: Path, piece: Piece) -> bool:
    path = root / piece.path
    return path.exists() and path.stat().st_size == piece.size and sha1(path) == piece.sha1


def get(root: Path, piece: Piece) -> int:
    """Leaves the file in its place, and returns how much was downloaded."""
    if ready(root, piece):
        return 0
    data = fetch(piece.url)
    if hashlib.sha1(data).hexdigest() != piece.sha1:  # noqa: S324
        raise Trouble(f"{piece.path} no es el archivo que publica Mojang")
    path = root / piece.path
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".nuevo")
    temporary.write_bytes(data)
    os.replace(temporary, path)
    return len(data)


def get_all(root: Path, pieces: Iterable[Piece], say=print) -> int:
    wanted = {piece.path: piece for piece in pieces}
    total = sum(piece.size for piece in wanted.values())
    done = downloaded = 0
    told = time.monotonic()
    with ThreadPoolExecutor(AT_ONCE) as pool:
        for piece, got in zip(wanted.values(), pool.map(lambda piece: get(root, piece), wanted.values())):
            done += piece.size
            downloaded += got
            if time.monotonic() - told > 5:
                told = time.monotonic()
                say(f"  {done / 1e6:.0f} de {total / 1e6:.0f} MB")
    return downloaded


# --------------------------------------------------------------- what the game says of itself
def allowed(rules: Optional[List[Dict[str, Any]]], system: str) -> bool:
    """Whether something of the game is for this system, a computer of 64 bits with nothing special."""
    if not rules:
        return True
    allow = False
    for rule in rules:
        wanted = rule.get("os", {})
        fits = (wanted.get("name", system) == system and wanted.get("arch", "x86_64") in ("x86_64", "amd64")
                and not rule.get("features") and "version" not in wanted and in_range(wanted.get("versionRange", {})))
        if fits:
            allow = rule["action"] == "allow"
    return allow


def in_range(limits: Dict[str, str]) -> bool:
    """Whether Windows 11 is between these versions. Only the rules of Windows have them."""
    def numbers(text: str) -> Tuple[int, ...]:
        return tuple(int(part) for part in text.split("."))

    return numbers(limits.get("min", "0")) <= WINDOWS_11 < numbers(limits.get("max", "99"))


def libraries(version: Dict[str, Any], system: str) -> List[Piece]:
    found = []
    for library in version["libraries"]:
        artifact = library.get("downloads", {}).get("artifact")
        if artifact and allowed(library.get("rules"), system) and fits_the_processor(library["name"]):
            found.append(Piece(f"juego/bibliotecas/{artifact['path']}", artifact["url"], artifact["sha1"], artifact["size"]))
    return found


def fits_the_processor(name: str) -> bool:
    return not re.search(r"natives-[a-z]+-(arm64|x86|aarch64)|aarch_?64|aarch-64", name)


def words(items: Iterable[Any], system: str) -> List[str]:
    """The arguments of the game for this system."""
    found: List[str] = []
    for item in items:
        if isinstance(item, str):
            found.append(item)
        elif allowed(item.get("rules"), system):
            value = item["value"]
            found.extend([value] if isinstance(value, str) else value)
    return found


def command(version: Dict[str, Any], fabric: Dict[str, Any], system: str) -> List[str]:
    """What starts the game, as its own launcher does it: with the names in {} still to be filled.

    {raiz} is this folder, and {partida} the folder of the game in the system that plays it.
    """
    separator = ";" if system == "windows" else ":"
    java = "java/windows/bin/java.exe" if system == "windows" else "java/linux/bin/java"
    jars = [f"fabric/{path}" for path in fabric["bibliotecas"]] + [piece.path for piece in libraries(version, system)] + [client(version).path]
    names = {
        "auth_player_name": "Pruebas", "version_name": version["id"], "game_directory": "{partida}",
        "assets_root": "{raiz}/juego/recursos", "assets_index_name": version["assetIndex"]["id"],
        "auth_uuid": "00000000000000000000000000000000", "auth_access_token": "0", "clientid": "", "auth_xuid": "",
        "user_type": "legacy", "version_type": version["type"], "natives_directory": "{partida}/nativas",
        "launcher_name": "lucius-pruebas", "launcher_version": "1", "classpath": separator.join("{raiz}/" + jar for jar in jars),
    }
    options = version["arguments"]
    # What the launcher adds by itself for the player, but the memory, that the tests choose.
    usual = [word for word in words(options.get("default-user-jvm", []), system) if not word.startswith(("-Xms", "-Xmx"))]
    line = [*MEMORY, *usual, *words(options["jvm"], system), "-Dstdout.encoding=UTF-8", "-Dstderr.encoding=UTF-8", "-Dlucius.pruebas={partida}",
            fabric["principal"], *words(options["game"], system), "--quickPlaySingleplayer", "pruebas"]
    return ["{raiz}/" + java, *(fill(word, names) for word in line)]


def fill(word: str, names: Dict[str, str]) -> str:
    def value(found: "re.Match[str]") -> str:
        if found[1] not in names:
            raise Trouble(f"el juego pide «{found[1]}», y no sé qué es")
        return names[found[1]]

    return re.sub(r"\$\{(\w+)\}", value, word)


def client(version: Dict[str, Any]) -> Piece:
    download = version["downloads"]["client"]
    return Piece(f"juego/{version['id']}.jar", download["url"], download["sha1"], download["size"])


def resources(index: Dict[str, Any]) -> List[Piece]:
    return [Piece(f"juego/recursos/objects/{item['hash'][:2]}/{item['hash']}", f"{RESOURCES}/{item['hash'][:2]}/{item['hash']}", item["hash"], item["size"])
            for item in index["objects"].values()]


# ----------------------------------------------------------------------- all together
def prepare(root: Path, wanted: str, say=print) -> Dict[str, Any]:
    fabric = json.loads((root / "fabric" / "fabric.json").read_text(encoding="utf-8"))
    entry = next((item for item in json.loads(fetch(MANIFEST))["versions"] if item["id"] == wanted), None)
    if entry is None:
        raise Trouble(f"Mojang no tiene la versión {wanted}")
    text = fetch(entry["url"])
    if hashlib.sha1(text).hexdigest() != entry["sha1"]:  # noqa: S324
        raise Trouble("la descripción de la versión no es la que publica Mojang")
    version = json.loads(text)
    about = version["assetIndex"]
    index = Piece(f"juego/recursos/indexes/{about['id']}.json", about["url"], about["sha1"], about["size"])
    get(root, index)
    pieces = [client(version), *libraries(version, "windows"), *libraries(version, "linux"),
              *resources(json.loads((root / index.path).read_text(encoding="utf-8")))]
    say(f"Minecraft {wanted}: {sum(piece.size for piece in set(pieces)) / 1e6:.0f} MB, de los servidores de Mojang")
    downloaded = get_all(root, pieces, say)
    found = {"version": wanted, "java": version["javaVersion"]["majorVersion"], "fabric": fabric["version"],
             "ordenes": {system: command(version, fabric, system) for system in SYSTEMS}}
    temporary = root / (READY + ".nuevo")
    temporary.write_text(json.dumps(found, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, root / READY)
    say(f"  listo: {downloaded / 1e6:.0f} MB descargados")
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--version", default="26.4.1")
    parser.add_argument("--carpeta", type=Path, default=HERE)
    options = parser.parse_args()
    try:
        prepare(options.carpeta, options.version)
    except Trouble as trouble:
        print(f"No he podido preparar el juego: {trouble}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
