#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compares what LUCIUS and Windows measured, and writes the report of a run.

    comparar.py resultados/2027-01-05 [--abrir]

It leaves informe.html, informe.md and grafica.svg in that folder, and adds the run to
resultados/historial.csv. If the folder has an interpretacion.json, the report includes it.
"""
from __future__ import annotations

import argparse
import sys
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from comun import report  # noqa: E402
from comun.compare import compare, write_history  # noqa: E402
from comun.store import write_safely  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("carpeta", type=Path, help="la carpeta de una corrida")
    parser.add_argument("--abrir", action="store_true", help="abre el informe al terminar")
    options = parser.parse_args()
    folder = options.carpeta
    comparison = compare(folder)
    write_safely(folder / "grafica.svg", report.picture(comparison))
    write_safely(folder / "informe.html", report.page(comparison))
    write_safely(folder / "informe.md", report.short(comparison))
    if not comparison.rehearsal:
        write_history(folder.parent / "historial.csv", comparison)
    print("\n".join(report.sentences(comparison)))
    if options.abrir:
        webbrowser.open((folder / "informe.html").resolve().as_uri())
    return 0


if __name__ == "__main__":
    sys.exit(main())
