#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Draws the letters of the text test in one picture and writes it as a C header.

Usage: atlas.py FONT.ttf OUTPUT.h
The letters from space to ~ go in 16 columns and 6 rows, in the order of ASCII.
"""
import sys

from PIL import Image, ImageDraw, ImageFont

CELL = (24, 48)
COLUMNS, ROWS = 16, 6


def main() -> None:
    font = ImageFont.truetype(sys.argv[1], 38)
    atlas = Image.new("L", (CELL[0] * COLUMNS, CELL[1] * ROWS))
    draw = ImageDraw.Draw(atlas)
    for index in range(95):
        column, row = index % COLUMNS, index // COLUMNS
        draw.text((column * CELL[0] + CELL[0] / 2, row * CELL[1] + 36), chr(32 + index), font=font, fill=255, anchor="ms")
    with open(sys.argv[2], "w", encoding="ascii") as header:
        header.write(f"enum {{ ATLAS_WIDTH = {atlas.width}, ATLAS_HEIGHT = {atlas.height} }};\n"
                     "static const unsigned char atlas[] = {")
        header.write(",".join(map(str, atlas.tobytes())))
        header.write("};\n")


if __name__ == "__main__":
    main()
