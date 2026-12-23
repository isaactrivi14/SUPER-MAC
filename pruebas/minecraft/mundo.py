# SPDX-License-Identifier: GPL-3.0-or-later
"""Starts the game for the mod to make the world of the tests: mundo.py CARPETA PARTIDA.

CARPETA has the game ready (preparar.py), and PARTIDA is where it plays. It is done once, in Linux.
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from comun import minecraft, programs  # noqa: E402
from comun.store import read_json  # noqa: E402

LIMIT_S = 2400


def main() -> None:
    root, folder = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    folder.mkdir(parents=True)
    shutil.copytree(root / "mods", folder / "mods")
    minecraft.write_order(folder, orden="crear")
    command = minecraft.fill(read_json(root / "listo.json")["ordenes"]["linux"], root, folder)
    # There is no world to enter yet.
    del command[command.index("--quickPlaySingleplayer"):]
    game = minecraft.Game()
    try:
        programs.run(command, LIMIT_S, on_line=lambda line: (game.line(line), print(line, flush=True)), folder=folder)
    finally:
        print("\n".join(game.words))
    game.check()


if __name__ == "__main__":
    main()
