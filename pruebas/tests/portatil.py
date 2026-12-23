# SPDX-License-Identifier: GPL-3.0-or-later
"""A laptop that does not exist: QEMU with its firmware, a disk inside with something that plays Windows, and the USB.

Needs qemu-system-x86, qemu-utils, ovmf, grub-efi-amd64-bin, python3-virt-firmware, mtools, dosfstools and ntfs-3g.
"""
from __future__ import annotations

import base64
import contextlib
import hashlib
import json
import os
import shutil
import struct
import subprocess
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

FIRMWARE = Path("/usr/share/OVMF")
GLOBAL = "8be4df61-93ca-11d2-aa0d-00e098032b8c"  # the variables that the firmware itself understands
WINDOWS = "Windows Boot Manager"
MARK = "AQUI EMPIEZA WINDOWS"
ESP_START, ESP_SECTORS = 2048, 131072
KEEP = 0x7  # non-volatile, for the firmware and for the system


def run(*command: object, **options: Any) -> str:
    done = subprocess.run([str(word) for word in command], capture_output=True, text=True, check=False, **options)
    if done.returncode:
        raise RuntimeError(f"{command[0]}: {(done.stderr or done.stdout).strip()[-600:]}")
    return done.stdout


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        while chunk := file.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def loader(path: Path, script: str) -> None:
    """A program for the firmware that does what a GRUB script says."""
    configuration = path.with_suffix(".cfg")
    configuration.write_text("serial --unit=0 --speed=115200\nterminal_output serial console\n" + script, encoding="ascii")
    run("grub-mkstandalone", "--format=x86_64-efi", f"--output={path}", "--modules=serial terminal echo sleep halt reboot",
        "--install-modules=serial terminal echo sleep halt reboot", "--locales=", "--fonts=", "--themes=", f"boot/grub/grub.cfg={configuration}")


def disk_with(path: Path, programs: Dict[str, Path], ntfs: bool = False) -> str:
    """A disk with a partition for the firmware, with these programs in it. Returns the identifier of that partition."""
    identifier = str(uuid.uuid4())
    with open(path, "wb") as file:
        file.truncate(200 << 20)
    table = f"label: gpt\nstart={ESP_START}, size={ESP_SECTORS}, type=C12A7328-F81F-11D2-BA4B-00A0C93EC93B, uuid={identifier}\n"
    start = ESP_START + ESP_SECTORS
    table += f"start={start}, size=204800, type=EBD0A0A2-B9E5-4433-87C0-68B6B72699C7, name=Windows\n" if ntfs else ""
    run("sfdisk", "--quiet", path, input=table)
    esp = path.with_suffix(".esp")
    with open(esp, "wb") as file:
        file.truncate(ESP_SECTORS * 512)
    run("mkfs.fat", "-F", "32", esp)
    for target, source in programs.items():
        folder = "::"
        for part in target.split("/")[:-1]:
            folder += f"/{part}"
            subprocess.run(["mmd", "-i", str(esp), "-D", "s", folder], capture_output=True, check=False)
        run("mcopy", "-i", esp, source, f"::/{target}")
    pieces = [(esp, ESP_START)]
    if ntfs:
        system = path.with_suffix(".ntfs")
        with open(system, "wb") as file:
            file.truncate(204800 * 512)
        run("mkfs.ntfs", "--force", "--quick", "--quiet", "--label", "Windows", "--partition-start", start, "--heads", 255, "--sectors-per-track", 63, system)
        for number in range(20):
            document = path.with_suffix(".txt")
            document.write_text(f"documento {number}\n" * 2000, encoding="ascii")
            run("ntfscp", "--force", system, document, f"documento-{number}.txt")
        pieces.append((system, start))
    for piece, sector in pieces:
        run("dd", f"if={piece}", f"of={path}", "bs=512", f"seek={sector}", "conv=notrunc,sparse", "status=none")
        piece.unlink()
    return identifier


# --------------------------------------------------------------- what the firmware remembers
def entry(name: str, partition: str, program: str) -> bytes:
    """A start of the firmware (EFI_LOAD_OPTION): a program of the partition for the firmware."""
    disk = struct.pack("<BBHIQQ16sBB", 4, 1, 42, 1, ESP_START, ESP_SECTORS, uuid.UUID(partition).bytes_le, 2, 2)
    text = (program.replace("/", "\\") + "\0").encode("utf-16-le")
    path = disk + struct.pack("<BBH", 4, 4, 4 + len(text)) + text + bytes.fromhex("7fff0400")
    return struct.pack("<IH", 1, len(path)) + (name + "\0").encode("utf-16-le") + path


def entry_name(data: bytes) -> str:
    return data[6:].decode("utf-16-le", errors="replace").split("\0")[0]


class Firmware:
    """The variables of a computer, in the file that QEMU uses."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def _read(self) -> List[Dict[str, Any]]:
        output = self.path.with_suffix(".json")
        run("virt-fw-vars", "--input", self.path, "--output-json", output)
        return json.loads(output.read_text(encoding="utf-8"))["variables"]

    def all(self) -> Dict[Tuple[str, str], str]:
        return {(item["guid"], item["name"]): item["data"] for item in self._read()}

    def get(self, name: str) -> Optional[bytes]:
        data = self.all().get((GLOBAL, name))
        return bytes.fromhex(data) if data is not None else None

    def set(self, **values: bytes) -> None:
        changes = self.path.with_suffix(".cambios.json")
        changes.write_text(json.dumps({"version": 2, "variables": [
            {"name": name, "guid": GLOBAL, "attr": KEEP, "data": data.hex()} for name, data in values.items()]}), encoding="utf-8")
        run("virt-fw-vars", "--input", self.path, "--set-json", changes, "--output", self.path)

    def entries(self) -> Dict[int, str]:
        return {int(name[4:], 16): entry_name(bytes.fromhex(data)) for (guid, name), data in self.all().items()
                if guid == GLOBAL and len(name) == 8 and name.startswith("Boot") and name[4:].isalnum() and name != "BootNext"}

    def order(self) -> List[int]:
        data = self.get("BootOrder") or b""
        return list(struct.unpack(f"<{len(data) // 2}H", data))

    def number_of(self, text: str) -> int:
        return next(number for number, name in self.entries().items() if text in name)

    def next_start(self, number: int) -> None:
        self.set(BootNext=struct.pack("<H", number))


# --------------------------------------------------------------------------- the laptop
class Laptop:
    def __init__(self, folder: Path, inside: Path, windows: str, usb: Path, secure: bool = False, processors: int = 2, memory_mb: int = 4096) -> None:
        folder.mkdir(parents=True)
        self.folder = folder
        self.secure = secure
        self.processors, self.memory_mb = processors, memory_mb
        self.inside = folder / "interno.raw"
        shutil.copyfile(inside, self.inside)
        self.before = sha256(self.inside)
        self.usb = folder / "usb.qcow2"  # what is written here never reaches the disk that is given to a person
        run("qemu-img", "create", "-q", "-f", "qcow2", "-b", usb.resolve(), "-F", "raw", self.usb)
        kind = ".ms" if secure else ""
        self.code = FIRMWARE / f"OVMF_CODE_4M{kind}.fd"
        shutil.copyfile(FIRMWARE / f"OVMF_VARS_4M{kind}.fd", folder / "variables.fd")
        self.firmware = Firmware(folder / "variables.fd")
        self.firmware.set(Boot0000=entry(WINDOWS, windows, "/EFI/Microsoft/Boot/bootmgfw.efi"), BootOrder=struct.pack("<H", 0))
        self.credentials: List[str] = []
        self.serial = folder / "serie.log"
        self.monitor = folder / "qmp.sock"
        self.process: Optional[subprocess.Popen] = None

    @property
    def untouched(self) -> bool:
        """The disk inside, byte by byte."""
        return sha256(self.inside) == self.before

    def give(self, name: str, text: str) -> None:
        """Something for the systemd of this computer that is not on its disks (systemd.system-credentials)."""
        self.credentials.append(f"io.systemd.credential.binary:{name}={base64.b64encode(text.encode()).decode()}")

    def turn_on(self, once: bool = False) -> None:
        """once: the computer goes off instead of starting again."""
        accelerator = ["-machine", "q35,accel=kvm" + (",smm=on" if self.secure else ""), "-cpu", "host"] if os.access("/dev/kvm", os.W_OK) else [
            "-machine", "q35,accel=tcg" + (",smm=on" if self.secure else ""), "-cpu", "max"]
        self.serial.unlink(missing_ok=True)
        self.monitor.unlink(missing_ok=True)
        command = [
            "qemu-system-x86_64", "-name", self.folder.name, *accelerator, "-smp", str(self.processors), "-m", str(self.memory_mb),
            *(["-global", "driver=cfi.pflash01,property=secure,value=on"] if self.secure else []),
            "-drive", f"if=pflash,format=raw,readonly=on,file={self.code}", "-drive", f"if=pflash,format=raw,file={self.firmware.path}",
            "-drive", f"if=none,id=interno,format=raw,file={self.inside}", "-device", "nvme,drive=interno,serial=interno",
            "-device", "qemu-xhci,id=xhci", "-drive", f"if=none,id=usb,format=qcow2,file={self.usb},cache=unsafe",
            "-device", "usb-storage,bus=xhci.0,drive=usb,removable=on",
            "-nic", "none", "-device", "virtio-vga,xres=1920,yres=1080", "-device", "virtio-tablet-pci", "-device", "i6300esb", "-rtc", "base=utc",
            "-display", "none", "-serial", f"file:{self.serial}", "-qmp", f"unix:{self.monitor},server=on,wait=off", *(["-no-reboot"] if once else []),
        ]
        for text in self.credentials:
            command += ["-smbios", f"type=11,value={text}"]
        self.process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=open(self.folder / "qemu.log", "wb"))

    @property
    def said(self) -> str:
        return self.serial.read_text(encoding="utf-8", errors="replace") if self.serial.exists() else ""

    def wait(self, limit: float, text: Optional[str] = MARK) -> bool:
        """Until the computer says this on its serial port, or goes off."""
        assert self.process is not None
        end = time.monotonic() + limit
        while time.monotonic() < end:
            if text and text in self.said:
                return True
            if self.process.poll() is not None:
                return text is None or text in self.said
            time.sleep(1)
        return False

    def look_at_usb(self) -> None:
        """Turns it on only until its firmware has written down all its starts, with the USB, right before starting one.

        It writes them one by one, so what it remembers is what it had when the list was whole, and not
        what was there when the computer went off."""
        self.turn_on(once=True)
        moment = Firmware(self.folder / "momento.fd")
        whole, end = b"", time.monotonic() + 60
        while time.monotonic() < end and not whole:
            now = self.firmware.path.read_bytes()
            moment.path.write_bytes(now)
            with contextlib.suppress(RuntimeError, KeyError, ValueError):  # it may be half written
                entries = moment.entries()
                if any("USB" in name for name in entries.values()) and sorted(entries) == sorted(moment.order()):
                    whole = now
            time.sleep(0.1)
        self.turn_off()
        if not whole:
            raise RuntimeError("the firmware does not show the USB")
        self.firmware.path.write_bytes(whole)

    def turn_off(self) -> None:
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
            self.process.wait(timeout=30)
        self.process = None


def false_windows(folder: Path) -> Tuple[Path, str]:
    """The disk inside: something where Windows would be, that says it on the serial port and turns off the computer."""
    program = folder / "bootmgfw.efi"
    loader(program, f'echo "{MARK}"\nsleep 1\nhalt\n')
    disk = folder / "interno.raw"
    return disk, disk_with(disk, {"EFI/Microsoft/Boot/bootmgfw.efi": program, "EFI/Boot/bootx64.efi": program}, ntfs=True)
