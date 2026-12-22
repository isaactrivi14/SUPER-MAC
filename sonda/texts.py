# SPDX-License-Identifier: GPL-3.0-or-later
"""Prints the pictures and names that some programs of the base image carry inside."""
import re
import subprocess

WANTED = re.compile(r"wallpaper|\.png|\.webp|\.jxl|Plasma Desktop|Fedora|images_dark|background", re.I)
PACKAGES = "plasma-setup plasma-login-manager plasma-welcome"

names = subprocess.run(f"rpm -ql {PACKAGES}", shell=True, capture_output=True, text=True).stdout.split()
for name in names:
    try:
        with open(name, "rb") as file:
            data = file.read()
    except OSError:
        continue
    if data[:4] != b"\x7fELF":
        continue
    found = {m.decode() for m in re.findall(rb"[\x20-\x7e]{6,}", data)}
    found |= {m.decode("utf-16-le") for m in re.findall(rb"(?:[\x20-\x7e]\x00){6,}", data)}
    for text in sorted(t for t in found if WANTED.search(t) and len(t) < 260):
        print(f"{name.rsplit('/', 1)[-1]}: {text}")
