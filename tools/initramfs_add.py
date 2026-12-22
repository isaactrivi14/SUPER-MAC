#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Add files to the end of an initramfs, instead of making it again.

An initramfs is a series of cpio archives, each of them compressed or not. The kernel unpacks
them one after another, and what a later one brings takes the place of what was there with the
same name. So this writes one more archive at the end, and the ones that the base image made
stay as they were tested.

Each file is named like in the system, without the first bar; a folder goes with everything
that it holds. NAME=OTHER puts in the place of NAME what the system has in OTHER.

Usage (from the repository root, Python 3.9 or newer, standard library only):

    python3 tools/initramfs_add.py /usr/lib/modules/VERSION/initramfs.img usr/share/plymouth/themes/lucius
"""
from __future__ import annotations

import argparse
import os
import stat
import sys
from pathlib import Path, PurePosixPath

# How an archive starts: cpio, or what the kernel can decompress.
STARTS = (b"070701", b"070702", b"\x1f\x8b", b"\x28\xb5\x2f\xfd", b"\xfd7zXZ\x00", b"\x02\x21\x4c\x18", b"BZh")


def padding(size: int, block: int = 4) -> bytes:
    return bytes(-size % block)


def entry(number: int, name: str, mode: int, data: bytes = b"") -> bytes:
    """A file in the "newc" format of cpio, of the root user and without a date."""
    path = name.encode() + b"\0"
    fields = (number, mode, 0, 0, 1, 0, len(data), 0, 0, 0, 0, len(path), 0)
    head = b"070701" + b"".join(b"%08X" % field for field in fields) + path
    return head + padding(len(head)) + data + padding(len(data))


def archive(root: Path, names: list) -> bytes:
    """What the names say, each file after the folders where it goes."""
    entries, seen = [], set()

    def add(name: PurePosixPath, source: Path) -> None:
        for place in reversed(name.parents):
            if place.name and place not in seen:
                seen.add(place)
                entries.append((str(place), stat.S_IFDIR | 0o755, b""))
        if name in seen:
            return
        info = source.lstat()
        if stat.S_ISDIR(info.st_mode):
            seen.add(name)
            entries.append((str(name), stat.S_IFDIR | 0o755, b""))
            for child in sorted(os.listdir(source)):
                add(name / child, source / child)
        elif stat.S_ISLNK(info.st_mode):
            seen.add(name)
            entries.append((str(name), stat.S_IFLNK | 0o777, os.readlink(source).encode()))
        elif stat.S_ISREG(info.st_mode):
            seen.add(name)
            entries.append((str(name), stat.S_IFREG | stat.S_IMODE(info.st_mode), source.read_bytes()))
        else:
            raise ValueError(f"{source} is not a file, a link or a folder")

    for text in names:
        name, _, other = text.partition("=")
        path = PurePosixPath(name)
        if path.is_absolute() or ".." in path.parts or not path.name:
            raise ValueError(f"{name!r} has to be the path of a file, without the first bar")
        add(path, (root / other).resolve() if other else root / name)
    files = b"".join(entry(number, *what) for number, what in enumerate(entries, 1))
    return files + entry(0, "TRAILER!!!", 0)


def add(image: Path, root: Path, names: list) -> int:
    """Writes the files at the end of the image and says how much it grew."""
    with image.open("r+b") as file:
        if not file.read(6).startswith(STARTS):
            raise ValueError(f"{image} does not look like an initramfs")
        extra = archive(root, names)
        # The kernel only takes for an archive what starts at a multiple of four bytes.
        size = file.seek(0, os.SEEK_END)
        return file.write(padding(size) + extra)


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description="Add files to the end of an initramfs.")
    parser.add_argument("image", type=Path, help="the initramfs, which is changed in place")
    parser.add_argument("names", nargs="+", metavar="NAME[=OTHER]", help="what to add, without the first bar")
    parser.add_argument("--root", type=Path, default=Path("/"), help="folder of the system that has the files")
    args = parser.parse_args(argv)
    try:
        grown = add(args.image, args.root, args.names)
    except (OSError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"{args.image}: {grown / 1024:.0f} KB more")
    return 0


if __name__ == "__main__":
    sys.exit(main())
