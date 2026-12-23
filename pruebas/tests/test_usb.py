# SPDX-License-Identifier: GPL-3.0-or-later
"""The files that are downloaded for the USB: from them, the same disk has to come out."""
from __future__ import annotations

import hashlib
import json
import random
import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "usb"))

import partir  # noqa: E402

BLOCK = partir.BLOCK


def false_disk(path: Path, blocks: int, ends: List[int]) -> bytearray:
    """A disk with a partition table, whose partitions end in these blocks, and data here and there."""
    entries = b"".join(bytes(32) + struct.pack("<QQ", 1, end * BLOCK // 512 - 1) + bytes(80) for end in ends)
    header = b"EFI PART" + bytes(64) + struct.pack("<QII", 2, 128, 128) + bytes(4)
    data = bytearray(blocks * BLOCK)
    data[512:512 + len(header)] = header
    data[1024:1024 + len(entries)] = entries
    noise = random.Random(7)
    with open(path, "wb") as file:
        file.truncate(len(data))
        file.write(data[:1 << 20])
        for block, length in ((1, 5000), (4, BLOCK), (5, 100), (9, BLOCK // 2)):
            text = noise.randbytes(length)
            data[block * BLOCK:block * BLOCK + length] = text
            file.seek(block * BLOCK)
            file.write(text)
        file.seek(7 * BLOCK)
        file.write(bytes(8192))  # zeros that somebody wrote count too: the USB may have something else there
    return data


class PartsTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.disk = self.folder / "disco.raw"
        self.data = false_disk(self.disk, 12, [1, 2, 3, 12])

    def cut(self, most: int) -> Dict:
        partir.cut(self.disk, self.folder / "partes", most)
        return json.loads((self.folder / "partes" / "lucius-usb.json").read_text())

    def test_the_disk_comes_out_of_its_parts(self) -> None:
        made = self.cut(BLOCK + 5000)
        self.assertGreater(len(made["partes"]), 1)
        parts = [(self.folder / "partes" / part["nombre"]).read_bytes() for part in made["partes"]]
        for part, data in zip(made["partes"], parts):
            self.assertEqual((part["bytes"], part["sha256"]), (len(data), hashlib.sha256(data).hexdigest()))
        # The USB had something before: what is not written stays, and it must be only what nobody wrote.
        usb = bytearray(b"\xaa" * made["tamano"])
        for number, part, place, length, total in made["bloques"]:
            block = zlib.decompress(parts[part][place:place + length], -15)
            self.assertEqual(hashlib.sha256(block).hexdigest(), total)
            usb[number * BLOCK:(number + 1) * BLOCK] = block
        self.assertEqual([block[0] for block in made["bloques"]], [0, 1, 2, 4, 5, 7, 9])
        for number in (0, 1, 2, 4, 5, 7, 9):
            self.assertEqual(usb[number * BLOCK:(number + 1) * BLOCK], self.data[number * BLOCK:(number + 1) * BLOCK], number)

    def test_the_program_that_writes_it_goes_with_the_parts(self) -> None:
        self.cut(partir.PART)
        self.assertEqual({path.name for path in (self.folder / "partes").iterdir()},
                         {"lucius-usb.json", "lucius-usb.001", "PREPARAR-USB.cmd", "preparar-usb.ps1"})

    def test_a_disk_without_partitions_is_refused(self) -> None:
        self.disk.write_bytes(bytes(BLOCK))
        with self.assertRaises(SystemExit):
            self.cut(partir.PART)


class PowerShellTest(unittest.TestCase):
    def test_windows_reads_the_accents_of_every_script(self) -> None:
        scripts = [path for path in ROOT.rglob("*.ps1")]
        self.assertGreater(len(scripts), 5)
        for path in scripts:
            data = path.read_bytes()
            self.assertTrue(data.isascii() or data.startswith(b"\xef\xbb\xbf"), f"{path.name} has accents and no mark of UTF-8")


if __name__ == "__main__":
    unittest.main()
