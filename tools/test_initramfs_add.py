#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for initramfs_add.py, which adds files to the end of an initramfs.

They read the archive back the way the kernel does: from a multiple of four bytes, each file
after its folder, until the trailer.

Usage (from the repository root, Python 3.9 or newer, standard library only):

    python3 -m unittest discover -s tools -v
"""
from __future__ import annotations

import contextlib
import io
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import initramfs_add as initramfs  # noqa: E402

BASE = b"070701 the archives of the base image, zstd and all"


def unpack(data: bytes) -> dict:
    """The files of an archive, with their mode, in the order in which the kernel makes them."""
    files, at = {}, 0
    while True:
        assert at % 4 == 0 and data[at:at + 6] == b"070701", at
        fields = [int(data[at + 6 + 8 * i:at + 14 + 8 * i], 16) for i in range(13)]
        name = data[at + 110:at + 110 + fields[11]]
        assert name.endswith(b"\0")
        at += 110 + fields[11]
        at += -at % 4
        body = data[at:at + fields[6]]
        at += fields[6]
        at += -at % 4
        if name == b"TRAILER!!!\0":
            assert at == len(data)
            return files
        parent = os.path.dirname(name[:-1].decode())
        assert not parent or stat.S_ISDIR(files[parent][0]), name
        files[name[:-1].decode()] = (fields[1], body)


class InitramfsTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "root"
        theme = self.root / "usr/share/plymouth/themes/lucius"
        (theme / "inside").mkdir(parents=True)
        (theme / "a.png").write_bytes(b"12345")
        (theme / "a.png").chmod(0o644)
        (theme / "b.png").symlink_to("a.png")
        (theme / "inside/run").write_bytes(b"")
        (theme / "inside/run").chmod(0o755)
        (self.root / "usr/share/fonts").mkdir()
        (self.root / "usr/share/fonts/Inter.ttf").write_bytes(b"font")
        (self.root / "usr/share/fonts/Inter.ttf").chmod(0o644)
        self.image = Path(tmp.name) / "initramfs.img"
        self.image.write_bytes(BASE)
        self.image.chmod(0o600)

    def run_main(self, *args: str) -> tuple:
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            code = initramfs.main([str(self.image), "--root", str(self.root), *args])
        return code, out.getvalue() + err.getvalue()

    def added(self) -> bytes:
        data = self.image.read_bytes()
        self.assertTrue(data.startswith(BASE))
        start = len(BASE) + -len(BASE) % 4
        self.assertEqual(data[len(BASE):start], bytes(start - len(BASE)))
        return data[start:]

    def test_the_kernel_can_read_it(self) -> None:
        self.assertNotEqual(len(BASE) % 4, 0)
        code, said = self.run_main("usr/share/plymouth/themes/lucius", "usr/share/fonts/Plymouth.ttf=usr/share/fonts/Inter.ttf")
        self.assertEqual(code, 0, said)
        files = unpack(self.added())
        folder, theme = stat.S_IFDIR | 0o755, "usr/share/plymouth/themes/lucius"
        self.assertEqual(files, {
            "usr": (folder, b""),
            "usr/share": (folder, b""),
            "usr/share/plymouth": (folder, b""),
            "usr/share/plymouth/themes": (folder, b""),
            theme: (folder, b""),
            f"{theme}/a.png": (stat.S_IFREG | 0o644, b"12345"),
            f"{theme}/b.png": (stat.S_IFLNK | 0o777, b"a.png"),
            f"{theme}/inside": (folder, b""),
            f"{theme}/inside/run": (stat.S_IFREG | 0o755, b""),
            "usr/share/fonts": (folder, b""),
            "usr/share/fonts/Plymouth.ttf": (stat.S_IFREG | 0o644, b"font"),
        })
        self.assertEqual(self.image.stat().st_mode & 0o777, 0o600)

    @unittest.skipUnless(shutil.which("cpio"), "cpio is not installed")
    def test_cpio_can_read_it(self) -> None:
        self.assertEqual(self.run_main("usr/share/plymouth")[0], 0)
        listed = subprocess.run(["cpio", "--list", "--quiet"], input=self.added(), capture_output=True, check=True)
        self.assertIn("usr/share/plymouth/themes/lucius/inside/run", listed.stdout.decode().splitlines())

    def test_the_same_files_make_the_same_archive(self) -> None:
        first = initramfs.archive(self.root, ["usr/share"])
        for path in self.root.rglob("*"):
            os.utime(path, (1, 1), follow_symlinks=False)
        self.assertEqual(initramfs.archive(self.root, ["usr/share"]), first)

    def test_what_cannot_be_added_leaves_the_image_as_it_was(self) -> None:
        for name in ("usr/share/missing", "/usr/share/plymouth", "../root/usr", ""):
            code, said = self.run_main(name)
            self.assertEqual(code, 1, name)
            self.assertIn("ERROR: ", said)
            self.assertEqual(self.image.read_bytes(), BASE)

    def test_the_image_has_to_be_an_initramfs(self) -> None:
        self.image.write_bytes(b"\x7fELF something else")
        code, said = self.run_main("usr/share/plymouth")
        self.assertEqual(code, 1)
        self.assertIn("does not look like an initramfs", said)


if __name__ == "__main__":
    unittest.main()
