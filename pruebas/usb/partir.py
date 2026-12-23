#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Cuts the disk of the performance tests into files that can be downloaded, for PREPARAR-USB.cmd.

    partir.py DISCO DESTINO

DISCO is what hacer.sh makes: 27 GiB, of which about seven are in use. Only the blocks that somebody
wrote are kept: the rest is room that the file systems of the big partitions give as free. The small
ones at the start go whole, because FAT and ext4 trust that what they did not write is zeros.

DESTINO gets the parts, lucius-usb.json with where each block goes and its sum, and the program that
writes them on the USB.
"""
from __future__ import annotations

import argparse
import errno
import hashlib
import json
import os
import shutil
import struct
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import BinaryIO, Dict, Iterator, List, Tuple

HERE = Path(__file__).resolve().parent
WRITER = ("PREPARAR-USB.cmd", "preparar-usb.ps1")
BLOCK = 4 << 20
PART = 1900 * 1000 * 1000  # GitHub takes files of less than 2 GiB
WHOLE_PARTITIONS = 3
AT_ONCE = os.cpu_count() or 2


def end_of_partition(disk: BinaryIO, number: int) -> int:
    """Where a partition of a GPT disk ends, in bytes."""
    disk.seek(512)
    header = disk.read(92)
    if header[:8] != b"EFI PART":
        raise SystemExit("ERROR: this disk has no partition table")
    table, count, size = struct.unpack("<QII", header[72:88])
    disk.seek(table * 512 + (number - 1) * size)
    last = struct.unpack("<Q", disk.read(size)[40:48])[0]
    if number > count or not last:
        raise SystemExit(f"ERROR: this disk has no partition {number}")
    return (last + 1) * 512


def written(disk: BinaryIO, size: int, whole: int) -> List[int]:
    """The numbers of the blocks that count."""
    found = set(range((whole + BLOCK - 1) // BLOCK))
    place = 0
    while place < size:
        try:
            start = os.lseek(disk.fileno(), place, os.SEEK_DATA)
        except OSError as error:
            if error.errno == errno.ENXIO:  # nothing else until the end
                break
            raise
        place = os.lseek(disk.fileno(), start, os.SEEK_HOLE)
        found.update(range(start // BLOCK, (place + BLOCK - 1) // BLOCK))
    return sorted(found)


def pack(disk: BinaryIO, number: int) -> Tuple[int, bytes, str]:
    block = os.pread(disk.fileno(), BLOCK, number * BLOCK)
    packer = zlib.compressobj(6, zlib.DEFLATED, -15)  # without a header: what DeflateStream reads in Windows
    return number, packer.compress(block) + packer.flush(), hashlib.sha256(block).hexdigest()


def packed(disk: BinaryIO, numbers: List[int]) -> Iterator[Tuple[int, bytes, str]]:
    """The blocks, in order. A few at a time: all of them do not fit in memory."""
    with ThreadPoolExecutor(AT_ONCE) as pool:
        for start in range(0, len(numbers), 64):
            yield from pool.map(lambda number: pack(disk, number), numbers[start:start + 64])


def cut(path: Path, target: Path, most: int = PART) -> Dict[str, object]:
    size = path.stat().st_size
    if size % BLOCK:
        raise SystemExit("ERROR: the size of the disk is not a whole number of blocks")
    target.mkdir(parents=True, exist_ok=True)
    parts: List[Dict[str, object]] = []
    blocks: List[List[object]] = []
    file, digest, place = None, hashlib.sha256(), 0

    def close() -> None:
        if file:
            file.close()
            parts.append({"nombre": Path(file.name).name, "bytes": place, "sha256": digest.hexdigest()})

    with open(path, "rb") as disk:
        for number, data, total in packed(disk, written(disk, size, end_of_partition(disk, WHOLE_PARTITIONS))):
            if file is None or place + len(data) > most:
                close()
                file, digest, place = open(target / f"lucius-usb.{len(parts) + 1:03}", "wb"), hashlib.sha256(), 0
            file.write(data)
            digest.update(data)
            blocks.append([number, len(parts), place, len(data), total])
            place += len(data)
    close()
    found = {"tamano": size, "bloque": BLOCK, "partes": parts, "bloques": blocks}
    (target / "lucius-usb.json").write_text(json.dumps(found, separators=(",", ":")) + "\n", encoding="ascii")
    for name in WRITER:
        shutil.copyfile(HERE / name, target / name)
    return found


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("disk", type=Path, metavar="DISCO")
    parser.add_argument("target", type=Path, metavar="DESTINO")
    options = parser.parse_args()
    found = cut(options.disk, options.target)
    for part in found["partes"]:
        print(f"{part['nombre']}: {part['bytes'] / 1e6:.0f} MB, SHA-256 {part['sha256']}")
    print(f"{len(found['bloques']) * BLOCK / 1e9:.1f} GB que escribir en el USB, "
          f"{sum(part['bytes'] for part in found['partes']) / 1e9:.1f} GB que descargar")


if __name__ == "__main__":
    main()
