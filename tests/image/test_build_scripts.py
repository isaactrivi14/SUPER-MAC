#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for the image build scripts in image/build/.

The scripts normally run inside the Containerfile build and write to /etc and /usr.
Here they run against a temporary root (LUCIUS_ROOT) and a temporary build context
(LUCIUS_CTX), so they can be checked on any Linux or macOS machine with bash and
Python 3.9 or newer.

Usage (from the repository root):

    python3 -m unittest discover -s tests/image -v
"""
from __future__ import annotations

import configparser
import fnmatch
import json
import os
import re
import shlex
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import setup_texts  # noqa: E402

BUILD = ROOT / "image" / "build"
CONTAINERFILE = ROOT / "image" / "Containerfile"
# The files of Uriel that 40-uriel.sh installs, relative to the repository root.
URIEL_DATA = (
    "services/urield/data/urield.service",
    "services/urield/data/io.github.isaactrivi14.Uriel1.service",
    "services/uriel-core/data/uriel.toml",
)
URIEL_BUS_NAME = "io.github.isaactrivi14.Uriel1"
BAR_NAME = "io.github.isaactrivi14.UrielBar1"
STYLES = "usr/lib64/qt6/plugins/styles"
# The folders of the repository that 50-aurea.sh reads.
LOOK_SOURCES = ("theme", "design", "tools", "LICENSES", "image/system_files")
# What the build context of the image leaves out.
IGNORED = [line.strip() for line in (ROOT / ".containerignore").read_text(encoding="utf-8").splitlines()
           if line.strip() and not line.startswith("#")]
# What the look needs from the packages of the image.
PLUGINS = ("org.kde.kdecoration3/org.kde.kwin.aurorae.v2.so", "styles/UnionWidgetsStyle.so",
           "imageformats/libqwebp.so")
FONTS = "Inter,Inter Medium\nInter\nJetBrains Mono,JetBrains Mono ExtraBold\nNoto Sans\n"
FONT = "/usr/share/fonts/rsms-inter-fonts/Inter-Regular.ttf"
# What the boot screen needs, and an initramfs: an archive that the kernel can read, and more.
PLYMOUTH = "usr/share/plymouth"
INITRAMFS = "usr/lib/modules/7.3.9-300.fc45.x86_64/initramfs.img"
BASE_INITRAMFS = b"070701 what Fedora has tested"
# The page of KDE's first-boot wizard that is changed, the picture of the last one, and where its texts are.
WIZARD_PAGE = "usr/share/plasma/packages/org.kde.plasmasetup.prepare/contents/ui/main.qml"
WIZARD_FAREWELL = "usr/share/plasma/packages/org.kde.plasmasetup.finished/contents/ui/konqi-calling.png"
WIZARD_TEXTS = "usr/share/locale/es/LC_MESSAGES/org.kde.plasmasetup.mo"
GREETER = "usr/libexec/kscreenlocker_greet"  # what draws the lock screen
REGISTRY = "ghcr.io/example"
VARIANTS = ("lucius", "lucius-nvidia", "lucius-nvidia-legacy")
TEST_KEY = "-----BEGIN PUBLIC KEY-----\nTEST-ONLY-NOT-A-REAL-KEY\n-----END PUBLIC KEY-----\n"

# What a Fedora system says that it is, quotes and all.
BASE_OS_RELEASE = '''NAME="Fedora Remix"
VERSION="45.20261221.0 (KDE)"
RELEASE_TYPE=stable
ID=fedora
VERSION_ID=45
VERSION_CODENAME=""
PLATFORM_ID="platform:f45"
PRETTY_NAME="Fedora Remix KDE (45.20261221.0)"
ANSI_COLOR="0;38;2;60;110;180"
LOGO=fedora-logo-icon
CPE_NAME="cpe:/o:fedoraproject:fedora:45"
DEFAULT_HOSTNAME="fedora-remix"
HOME_URL="https://fedoraproject.org/"
BUG_REPORT_URL="https://bugzilla.redhat.com/"
REDHAT_BUGZILLA_PRODUCT="Fedora"
REDHAT_BUGZILLA_PRODUCT_VERSION=45
SUPPORT_END=2027-12-01
VARIANT="KDE"
VARIANT_ID=kde
OSTREE_VERSION='45.20261221.0'
'''

# A policy like the one in the base image: other registries keep their own rules.
BASE_POLICY = {
    "default": [{"type": "insecureAcceptAnything"}],
    "transports": {
        "docker": {
            "ghcr.io/ublue-os": [{
                "type": "sigstoreSigned",
                "keyPath": "/etc/pki/containers/ublue-os.pub",
                "signedIdentity": {"type": "matchRepository"},
            }],
        },
    },
}


def in_the_context(path: Path) -> bool:
    """Whether the build of the image has this file of the repository (a path relative to it)."""
    for place in (path, *path.parents):
        for pattern in IGNORED:
            anywhere = pattern.startswith("**/")
            if fnmatch.fnmatch(place.name if anywhere else place.as_posix(), pattern[3:] if anywhere else pattern):
                return False
    return True


def build_context(target: Path, folders: tuple = LOOK_SOURCES) -> None:
    """Copies the folders as the build of the image gets them: without what .containerignore says."""
    for folder in folders:
        for path in (ROOT / folder).rglob("*"):
            relative = path.relative_to(ROOT)
            if path.is_file() and in_the_context(relative):
                (target / relative).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, target / relative)


class BuildScriptsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.sources = Path(tmp.name)
        build_context(cls.sources)

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.root = base / "root"
        self.ctx = base / "ctx"
        (self.root / "etc" / "containers").mkdir(parents=True)
        (self.root / "usr" / "lib").mkdir(parents=True)
        (self.ctx / "image").mkdir(parents=True)
        self.policy_file = self.root / "etc" / "containers" / "policy.json"
        self.policy_file.write_text(json.dumps(BASE_POLICY), encoding="utf-8")
        (self.root / "usr" / "lib" / "os-release").write_text(BASE_OS_RELEASE, encoding="utf-8")
        shutil.copy2(CONTAINERFILE, self.ctx / "image" / "Containerfile")
        for relative in URIEL_DATA:
            (self.ctx / relative).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / relative, self.ctx / relative)
        for relative in LOOK_SOURCES:
            (self.ctx / relative).symlink_to(self.sources / relative, target_is_directory=True)
        # Stand-ins for the packages of the image and for the programs of Fedora.
        self.plugins = self.root / "usr" / "lib64" / "qt6" / "plugins"
        for name in PLUGINS:
            (self.plugins / name).parent.mkdir(parents=True, exist_ok=True)
            (self.plugins / name).touch()
        self.commands = base / "commands"
        self.commands.mkdir()
        self.dnf_log = base / "dnf.log"
        self.command("dnf5", f'echo "$@" >> "{self.dnf_log}"')
        self.command("fc-list", f"printf '{FONTS}'".replace("\n", "\\n"))
        self.command("fc-match", f"printf '{FONT}'")
        self.command("locale", "printf 'C.utf8\\nen_US.utf8\\nes_ES.utf8\\nes_MX.utf8\\n'")
        spinner = f"{PLYMOUTH}/themes/spinner"
        for name, data in ((FONT[1:], b"a font"), (INITRAMFS, BASE_INITRAMFS), ("usr/lib64/plymouth/two-step.so", b""),
                           (f"{PLYMOUTH}/plymouthd.defaults", b"[Daemon]\nTheme=bgrt\nShowDelay=0\n"),
                           ("etc/plymouth/plymouthd.conf", b"# Administrator customizations go in this file\n"),
                           (f"{spinner}/keyboard.png", b""), (f"{spinner}/capslock.png", b""), (WIZARD_PAGE, b"// KDE\n"),
                           (WIZARD_FAREWELL, b"dragons"),
                           (WIZARD_TEXTS, setup_texts.write({setup_texts.GREETING.encode(): b"Bienvenido al"})),
                           (GREETER, b'#!/bin/sh\necho "KDE: $XDG_CONFIG_DIRS: $*"\n')):
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_bytes(data)
        (self.root / GREETER).chmod(0o755)
        # Stand-ins for what the shell-build stage installs.
        self.bar = base / "uriel-bar"
        for relative, text in (("usr/bin/uriel-bar", "#!/bin/sh\necho 'uriel-bar 0.1.0'\n"),
                               (f"usr/share/kglobalaccel/{BAR_NAME}.desktop", "[Desktop Entry]\n"),
                               (f"usr/share/dbus-1/services/{BAR_NAME}.service", "[D-BUS Service]\n")):
            (self.bar / relative).parent.mkdir(parents=True, exist_ok=True)
            (self.bar / relative).write_text(text, encoding="utf-8")
        (self.bar / "usr/bin/uriel-bar").chmod(0o755)
        self.cristal = base / "cristal"
        for relative, text in ((f"{STYLES}/LuciusCristalStyle.so", "the glass"),
                               ("usr/libexec/cristal-check",
                                "#!/bin/sh\nmkdir -p \"$HOME/.cache/union\" || exit 134\n"
                                "echo \"$QT_STYLE_OVERRIDE: CristalStyle over UnionStyle\" | cut -c8-\n")):
            (self.cristal / relative).parent.mkdir(parents=True, exist_ok=True)
            (self.cristal / relative).write_text(text, encoding="utf-8")
        (self.cristal / "usr/libexec/cristal-check").chmod(0o755)
        # Stand-ins for the binaries of the uriel-build stage.
        self.uriel_bin = base / "uriel-bin"
        self.uriel_bin.mkdir()
        for name in ("urield", "uriel"):
            fake = self.uriel_bin / name
            fake.write_text(f"#!/bin/sh\necho '{name} 0.1.0'\n", encoding="utf-8")
            fake.chmod(0o755)

    def command(self, name: str, body: str) -> None:
        path = self.commands / name
        path.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
        path.chmod(0o755)

    def run_script(self, name: str, check: bool = True,
                   **extra: str) -> subprocess.CompletedProcess:
        env = dict(os.environ, IMAGE_NAME="lucius", IMAGE_REGISTRY=REGISTRY,
                   IMAGE_VERSION="45-20261221-abc1234", IMAGE_REVISION="abc1234def",
                   LUCIUS_ROOT=str(self.root), LUCIUS_CTX=str(self.ctx),
                   URIEL_BIN=str(self.uriel_bin), URIEL_BAR=str(self.bar), CRISTAL=str(self.cristal),
                   PATH=f"{self.commands}{os.pathsep}{os.environ['PATH']}")
        env.update(extra)
        result = subprocess.run(["bash", str(BUILD / name)], env=env,
                                capture_output=True, text=True, encoding="utf-8")
        if check:
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def policy(self) -> dict:
        return json.loads(self.policy_file.read_text(encoding="utf-8"))

    # ------------------------------------------------------------ signatures

    def test_policy_requires_the_lucius_key_for_every_variant(self) -> None:
        (self.ctx / "cosign.pub").write_text(TEST_KEY, encoding="utf-8")
        self.run_script("10-signature-policy.sh")

        installed = self.root / "etc" / "pki" / "containers" / "lucius.pub"
        self.assertEqual(installed.read_text(encoding="utf-8"), TEST_KEY)

        docker = self.policy()["transports"]["docker"]
        for variant in VARIANTS:
            self.assertEqual(docker[f"{REGISTRY}/{variant}"], [{
                "type": "sigstoreSigned",
                "keyPath": "/etc/pki/containers/lucius.pub",
                "signedIdentity": {"type": "matchRepository"},
            }])

        registries = (self.root / "etc" / "containers" / "registries.d" / "lucius.yaml")
        text = registries.read_text(encoding="utf-8")
        for variant in VARIANTS:
            self.assertIn(f"  {REGISTRY}/{variant}:\n    use-sigstore-attachments: true\n", text)

    def test_policy_keeps_the_rules_of_the_base_image(self) -> None:
        (self.ctx / "cosign.pub").write_text(TEST_KEY, encoding="utf-8")
        self.run_script("10-signature-policy.sh")
        policy = self.policy()
        self.assertEqual(policy["default"], BASE_POLICY["default"])
        self.assertEqual(policy["transports"]["docker"]["ghcr.io/ublue-os"],
                         BASE_POLICY["transports"]["docker"]["ghcr.io/ublue-os"])

    def test_without_a_public_key_nothing_changes(self) -> None:
        result = self.run_script("10-signature-policy.sh")
        self.assertIn("cosign.pub is missing", result.stderr)
        self.assertEqual(self.policy(), BASE_POLICY)
        self.assertFalse((self.root / "etc" / "pki").exists())

    # ------------------------------------------------------------ image info

    def test_image_info_describes_the_image(self) -> None:
        self.run_script("20-image-info.sh")
        info = json.loads((self.root / "usr" / "share" / "lucius" / "image-info.json")
                          .read_text(encoding="utf-8"))
        from_line = re.search(r"^FROM (ghcr\.io/ublue-os/\S+)", CONTAINERFILE.read_text(
            encoding="utf-8"), re.M)
        self.assertIsNotNone(from_line)
        self.assertEqual(info, {
            "name": "lucius",
            "image": f"{REGISTRY}/lucius",
            "version": "45-20261221-abc1234",
            "revision": "abc1234def",
            "fedora": "45",
            "base": from_line.group(1),
        })

    def os_release(self) -> dict:
        words = shlex.split((self.root / "usr/lib/os-release").read_text(encoding="utf-8"), comments=True)
        return dict(word.split("=", 1) for word in words)

    def test_the_system_is_called_lucius(self) -> None:
        self.run_script("22-os-release.sh")
        system = self.os_release()
        self.assertEqual(system["NAME"], "LUCIUS")
        self.assertEqual(system["PRETTY_NAME"], "LUCIUS 45 (Alba)")
        self.assertEqual((system["ID"], system["ID_LIKE"]), ("lucius", "fedora"))
        self.assertIn("\nID=lucius\n", (self.root / "usr/lib/os-release").read_text(encoding="utf-8"))
        self.assertEqual((system["IMAGE_ID"], system["IMAGE_VERSION"]), ("lucius", "45-20261221-abc1234"))
        # What Fedora says about its version stays; what names Fedora does not.
        for key in ("VERSION_ID", "PLATFORM_ID", "SUPPORT_END", "OSTREE_VERSION"):
            self.assertEqual(system[key], self.base_os_release()[key])
        ours = {key: value for key, value in system.items() if key not in ("ID_LIKE", "OSTREE_VERSION")}
        for value in ours.values():
            self.assertNotRegex(value.lower(), "fedora|red ?hat")

        about = self.config("etc/xdg/kcm-about-distrorc")["General"]
        self.assertEqual((about["Name"], about["Version"]), ("LUCIUS", "45"))
        self.assertIn("basado en Fedora Linux 45", about["Variant"])

    def base_os_release(self) -> dict:
        return dict(word.split("=", 1) for word in shlex.split(BASE_OS_RELEASE))

    def test_the_logo_that_the_system_names_exists(self) -> None:
        self.run_script("22-os-release.sh")
        self.run_script("50-aurea.sh")
        logo = self.os_release()["LOGO"]
        self.assertEqual(self.config("etc/xdg/kcm-about-distrorc")["General"]["LogoPath"], logo)
        icons = self.root / "usr/share/icons"
        self.assertTrue((icons / f"hicolor/scalable/apps/{logo}.svg").is_file())
        self.assertTrue(list((icons / "aurea").rglob(f"{logo}.png")))

    def test_the_icon_cache_of_the_base_image_is_not_left_behind(self) -> None:
        cache = self.root / "usr/share/icons/hicolor/icon-theme.cache"
        cache.parent.mkdir(parents=True)
        for command, left in (("echo new > \"$3/icon-theme.cache\"", "new\n"), ("exit 1", None)):
            cache.write_text("old", encoding="utf-8")
            self.command("gtk-update-icon-cache", command)
            self.run_script("50-aurea.sh")
            self.assertEqual(cache.read_text(encoding="utf-8") if cache.exists() else None, left)

    def test_build_runs_every_numbered_script(self) -> None:
        (self.ctx / "cosign.pub").write_text(TEST_KEY, encoding="utf-8")
        result = self.run_script("build.sh")
        steps = re.findall(r"^==> (\S+)$", result.stdout, re.M)
        expected = sorted(p.name for p in BUILD.glob("[0-9][0-9]-*.sh"))
        self.assertEqual(steps, expected)
        self.assertTrue((self.root / "usr" / "share" / "lucius" / "image-info.json").exists())

    # -------------------------------------------------------- hardware quirks

    def test_mcelog_runs_only_on_intel_outside_a_vm(self) -> None:
        units = self.root / "usr" / "lib" / "systemd" / "system"
        units.mkdir(parents=True)
        (units / "mcelog.service").write_text("[Unit]\nDescription=mcelog\n", encoding="utf-8")
        self.run_script("30-hardware-quirks.sh")
        dropin = units / "mcelog.service.d" / "50-lucius-intel-only.conf"
        text = dropin.read_text(encoding="utf-8")
        self.assertIn("[Unit]\nConditionVirtualization=no\n", text)
        self.assertIn("[Service]\nExecCondition=/usr/bin/grep -q -m 1 -w GenuineIntel "
                      "/proc/cpuinfo\n", text)
        self.assertEqual(dropin.stat().st_mode & 0o777, 0o644)

    def test_grub_does_not_leave_a_failed_unit_in_every_session(self) -> None:
        timer = self.root / "usr/lib/systemd/user/grub-boot-success.timer"
        timer.parent.mkdir(parents=True)
        timer.write_text("[Timer]\nOnActiveSec=2min\n", encoding="utf-8")
        self.run_script("30-hardware-quirks.sh")
        self.assertEqual(os.readlink(self.root / "etc/systemd/user/grub-boot-success.timer"), "/dev/null")

    def test_without_those_units_nothing_is_written(self) -> None:
        result = self.run_script("30-hardware-quirks.sh")
        self.assertEqual(result.stdout.count("nothing to change"), 2)
        for folder in ("usr/lib/systemd", "etc/systemd"):
            self.assertFalse((self.root / folder).exists())

    # ------------------------------------------------------------------ Uriel

    def test_uriel_is_installed(self) -> None:
        result = self.run_script("40-uriel.sh")
        self.assertIn("Uriel installed: uriel 0.1.0", result.stdout)
        expected = {
            "usr/libexec/urield": 0o755,
            "usr/bin/uriel": 0o755,
            "usr/lib/systemd/user/urield.service": 0o644,
            f"usr/share/dbus-1/services/{URIEL_BUS_NAME}.service": 0o644,
            "usr/share/uriel/uriel.toml": 0o644,
        }
        for relative, mode in expected.items():
            path = self.root / relative
            self.assertTrue(path.is_file(), relative)
            self.assertEqual(path.stat().st_mode & 0o777, mode, relative)
        self.assertEqual(
            (self.root / "usr/share/uriel/uriel.toml").read_bytes(),
            (ROOT / "services/uriel-core/data/uriel.toml").read_bytes())
        wants = self.root / "usr/lib/systemd/user/default.target.wants/urield.service"
        self.assertTrue(wants.is_symlink())
        self.assertEqual(os.readlink(wants), "../urield.service")
        self.assertTrue(wants.resolve().samefile(self.root / "usr/lib/systemd/user/urield.service"))

    def test_uriel_needs_its_binaries(self) -> None:
        (self.uriel_bin / "urield").unlink()
        result = self.run_script("40-uriel.sh", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("urield is missing", result.stderr)
        self.assertFalse((self.root / "usr" / "bin" / "uriel").exists())

    def test_uriel_files_agree_on_the_bus_name(self) -> None:
        unit = (ROOT / "services/urield/data/urield.service").read_text(encoding="utf-8")
        self.assertIn(f"\nType=dbus\nBusName={URIEL_BUS_NAME}\n", unit)
        self.assertIn("\nExecStart=/usr/libexec/urield\n", unit)
        self.assertIn("\nWantedBy=default.target\n", unit)
        activation = (ROOT / "services/urield/data" / f"{URIEL_BUS_NAME}.service").read_text(
            encoding="utf-8")
        self.assertIn(f"\nName={URIEL_BUS_NAME}\n", activation)
        self.assertIn("\nSystemdService=urield.service\n", activation)
        code = (ROOT / "services/uriel-core/src/lib.rs").read_text(encoding="utf-8")
        self.assertIn(f'pub const NAME: &str = "{URIEL_BUS_NAME}";', code)
        cli = (ROOT / "services/uriel-cli/src/main.rs").read_text(encoding="utf-8")
        self.assertIn(f'interface = "{URIEL_BUS_NAME}"', cli)

    # --------------------------------------------------------------- the look

    def config(self, path: str) -> configparser.RawConfigParser:
        """A KDE settings file; like KDE, the last value of a repeated key wins."""
        parser = configparser.RawConfigParser(strict=False)
        parser.optionxform = str  # type: ignore[assignment,method-assign]
        # KConfig nests groups as [a][b]: Python 3.9 ends the name at the first bracket.
        parser.SECTCRE = re.compile(r"^\[(?P<header>.+)\]$")
        parser.read(self.root / path, encoding="utf-8")
        return parser

    def test_the_look_is_installed(self) -> None:
        result = self.run_script("50-aurea.sh")
        self.assertIn("Look installed", result.stdout)
        self.run_script("55-system-files.sh")
        install = self.dnf_log.read_text(encoding="utf-8").split()
        packages = [word for word in install[install.index("install"):] if not word.startswith("-")][1:]
        self.assertEqual(packages, ["rsms-inter-fonts.noarch", "jetbrains-mono-fonts.noarch"])

        share = self.root / "usr" / "share"
        chosen = self.config("etc/xdg/kdeglobals")["KDE"]
        self.assertEqual(chosen["LookAndFeelPackage"], chosen["DefaultLightLookAndFeel"])
        self.assertTrue((share / "union/styles" / chosen["unionStyle"] / "metadata.json").is_file())
        for key in ("DefaultLightLookAndFeel", "DefaultDarkLookAndFeel"):
            package = share / "plasma/look-and-feel" / chosen[key]
            self.assertTrue((package / "metadata.json").is_file(), package)
            theme = self.config(str((package / "contents/defaults").relative_to(self.root)))
            parts = (
                f"color-schemes/{theme['kdeglobals][General']['ColorScheme']}.colors",
                f"icons/{theme['kdeglobals][Icons']['Theme']}/index.theme",
                f"plasma/desktoptheme/{theme['plasmarc][Theme']['name']}/metadata.json",
                "aurorae/themes/" + theme["kwinrc][org.kde.kdecoration2"]["theme"].replace(
                    "__aurorae__svg__", "") + "/decoration.svg",
                f"wallpapers/{theme['Wallpaper']['Image']}/contents/images/3840x2160.webp",
                f"wallpapers/{theme['Wallpaper']['Image']}/contents/images_dark/3840x2160.webp",
            )
            for picture in ("preview.png", "fullscreenpreview.jpg"):
                parts += (f"plasma/look-and-feel/{chosen[key]}/contents/previews/{picture}",)
            for part in parts:
                self.assertTrue((share / part).is_file(), part)
                self.assertEqual((share / part).stat().st_mode & 0o777, 0o644, part)
        # Whoever wants noon and sunset finds them in the list, and no package is without its two pictures.
        skies = sorted((share / "wallpapers").glob("*/metadata.json"))
        self.assertEqual([path.parent.name for path in skies], ["Lucius", "LuciusTarde"])
        pictures = {(path.parent / "contents" / kind / "3840x2160.webp").read_bytes() for path in skies for kind in ("images", "images_dark")}
        self.assertEqual(len(pictures), 4)
        self.assertTrue((share / "kxmlgui5/dolphin/dolphinui.rc").is_file())
        for applet in ("org.lucius.appname", "org.lucius.clock", "org.lucius.separator"):
            self.assertTrue((share / "plasma/plasmoids" / applet / "metadata.json").is_file(), applet)
        self.assertTrue((share / "licenses/lucius/CC-BY-SA-4.0.txt").is_file())
        self.assertEqual(self.config("etc/xdg/dolphinrc")["PlacesPanel"]["IconSize"], "16")
        profile = self.config("etc/xdg/konsolerc")["Desktop Entry"]["DefaultProfile"]
        colours = self.config(f"usr/share/konsole/{profile}")["Appearance"]["ColorScheme"]
        self.assertTrue((share / f"konsole/{colours}.colorscheme").is_file(), colours)
        self.assertEqual({path.name for path in (share / "org.kde.syntax-highlighting/themes").iterdir()},
                         {"aurea-dia.theme", "aurea-noche.theme"})

    def test_the_first_session_shows_the_desktop(self) -> None:
        """KDE's Welcome Center opens by itself while the version that it saw last is empty."""
        self.run_script("55-system-files.sh")
        welcome = self.config("etc/xdg/plasma-welcomerc")["General"]
        self.assertRegex(welcome["LastSeenVersion"], r"\A6\.\d+\.\d+\Z")
        self.assertEqual(welcome["ShowUpdatePage"], "false")

    def test_dolphin_can_read_our_tool_bar(self) -> None:
        # KXMLGUI takes the first "version" after the first "gui", comments included, and leaves
        # the file out unless it is the attribute, with its number.
        text = (ROOT / "theme/apps/kxmlgui5/dolphin/dolphinui.rc").read_text(encoding="utf-8")
        after = text.lower().partition("gui")[2].partition("version")[2]
        self.assertRegex(after, r'\A="\d+"')

    def test_our_defaults_win_over_the_base_image(self) -> None:
        kwinrc = self.root / "etc" / "xdg" / "kwinrc"
        kwinrc.parent.mkdir(parents=True)
        base = "[org.kde.kdecoration2]\nBorderSizeAuto=true\n\n[Windows]\nPlacement=Centered\n"
        kwinrc.write_text(base, encoding="utf-8")
        result = self.run_script("55-system-files.sh")
        self.assertIn("/etc/xdg/kwinrc is also in the base image", result.stdout)
        self.assertTrue(kwinrc.read_text(encoding="utf-8").startswith(base))
        config = self.config("etc/xdg/kwinrc")
        self.assertEqual(config["org.kde.kdecoration2"]["BorderSizeAuto"], "false")
        self.assertEqual(config["Windows"]["Placement"], "Centered")

    def test_a_file_of_the_base_image_is_not_overwritten(self) -> None:
        rules = self.root / "usr/lib/udev/rules.d/90-lucius-disks.rules"
        rules.parent.mkdir(parents=True)
        rules.write_text("somebody else's\n", encoding="utf-8")
        result = self.run_script("55-system-files.sh", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("/usr/lib/udev/rules.d/90-lucius-disks.rules is also in the base image", result.stderr)
        self.assertEqual(rules.read_text(encoding="utf-8"), "somebody else's\n")

    def test_login_and_lock_show_the_night(self) -> None:
        self.run_script("50-aurea.sh")
        self.run_script("55-system-files.sh")
        for path in ("usr/lib/plasmalogin/plasmalogin.conf.d/10-lucius.conf", "etc/xdg/kscreenlockerrc"):
            config = self.config(path)
            self.assertEqual(config["Greeter"]["WallpaperPlugin"], "org.kde.image", path)
            choice = config["Greeter][Wallpaper][org.kde.image][General"]
            self.assertEqual(choice["Image"], choice["PreviewImage"], path)
            picture = self.root / choice["Image"].replace("file:///", "")
            self.assertEqual(picture.read_bytes(), (ROOT / "theme/login/noche.webp").read_bytes(), path)
        # Fedora's /usr/lib/plasmalogin/defaults.conf wins over what is in this folder.
        self.assertFalse((self.root / "etc/plasmalogin.conf.d").exists())

    def test_login_and_lock_have_the_theme_of_the_night(self) -> None:
        self.run_script("50-aurea.sh")
        self.run_script("55-system-files.sh")
        folder = "/usr/share/lucius/noche"
        config = self.config(f"{folder[1:]}/plasmarc")
        self.assertEqual(config["Theme][$i"]["name"], "aurea-noche")
        self.assertTrue((self.root / "usr/share/plasma/desktoptheme/aurea-noche/widgets/lineedit.svg").is_file())
        login = self.config("usr/lib/systemd/user/plasma-login.service.d/10-lucius.conf")
        self.assertEqual(login["Service"]["Environment"], f"XDG_CONFIG_DIRS={folder}:%E/kdedefaults:/etc/xdg")

        greeter = self.root / GREETER
        self.run_script("57-lock-screen.sh")
        self.assertEqual(greeter.stat().st_mode & 0o777, 0o755)
        # What is in its place gives KDE's program the folder of the night first, and all its orders.
        text = greeter.read_text(encoding="utf-8").replace("exec /usr", f"exec {self.root}/usr")
        for dirs, expected in (({}, "/etc/xdg"), ({"XDG_CONFIG_DIRS": "/a:/b"}, "/a:/b")):
            said = subprocess.run(["sh", "-c", text, "greeter", "--graceTime", "5"], capture_output=True, text=True,
                                  env={"PATH": os.environ["PATH"], **dirs}).stdout
            self.assertEqual(said, f"KDE: {folder}:{expected}: --graceTime 5\n")
        greeter.unlink()
        self.assertIn(f"/{GREETER} is not in the image", self.run_script("57-lock-screen.sh", check=False).stderr)

    def test_the_disk_of_the_system_is_hidden_and_the_places_are_not(self) -> None:
        self.run_script("55-system-files.sh")
        path = self.root / "etc/skel/.local/share/user-places.xbel"
        self.assertEqual(path.stat().st_mode & 0o777, 0o644)
        places = ElementTree.parse(path).getroot()
        self.assertEqual([child.tag for child in places], ["separator"])
        data = {item.tag: item.text for item in places.iter() if item.text and item.text.strip()}
        self.assertEqual(data, {"UDI": "/org/kde/fstab/overlay/", "isSystemItem": "true", "IsHidden": "true"})
        # With the number of its version KDE would take the list for complete, and add nothing. A
        # comment before the list would leave the file with two XML declarations when KDE saves it.
        text = path.read_text(encoding="utf-8")
        self.assertNotIn("kde_places_version", text)
        self.assertNotIn("<!--", text)

    # --------------------------------------------------------------- first boot

    def test_the_wizard_is_ours(self) -> None:
        wallpapers = self.root / "usr/share/wallpapers"
        (wallpapers / "F45/contents/images").mkdir(parents=True)
        (wallpapers / "F45/contents/images/5120x2880.jxl").write_bytes(b"gears")
        (wallpapers / "Default").symlink_to("F45")
        (wallpapers / "Fedora").symlink_to("Default")
        self.run_script("50-aurea.sh")
        self.run_script("56-first-boot.sh")
        # The wizard looks for its picture with this name; without metadata nobody can choose it.
        sky = wallpapers / "Default/contents/images/5120x2880.jxl"
        self.assertRegex(sky.read_bytes()[:12], rb"\A(\xff\x0a|\0\0\0\x0cJXL )")
        self.assertFalse((wallpapers / "Default/metadata.json").exists())
        self.assertEqual((wallpapers / "F45/contents/images/5120x2880.jxl").read_bytes(), b"gears")
        self.assertTrue((wallpapers / "Fedora/contents/images_dark/3840x2160.webp").is_file())
        texts = setup_texts.read((self.root / WIZARD_TEXTS).read_bytes())
        self.assertIn(b"LUCIUS", texts[setup_texts.GREETING.encode()])
        # The logo, and not the dragons of KDE, is in the last page: at its size, and at double.
        farewell = self.root / WIZARD_FAREWELL
        sides = {name: struct.unpack(">II", farewell.with_name(name).read_bytes()[16:24])
                 for name in (farewell.name, f"{farewell.stem}@2x.png")}
        self.assertEqual(sides, {"konqi-calling.png": (256, 256), "konqi-calling@2x.png": (512, 512)})
        self.assertIn("LUCIUS", farewell.with_name(f"{farewell.name}.license").read_text(encoding="utf-8"))
        # The page applies our themes, and shows the pictures that come with them.
        page = (self.root / WIZARD_PAGE).read_text(encoding="utf-8")
        themes = set(re.findall(r'theme: "([^"]+)"', page))
        self.assertEqual(len(themes), 2)
        picture = re.search(r"file://(/usr/share/\S+?)`", page).group(1)
        for theme in themes:
            self.assertTrue((self.root / picture[1:].replace("${card.theme}", theme)).is_file(), theme)

    def test_the_wizard_has_to_be_the_one_that_we_know(self) -> None:
        for part in (WIZARD_PAGE, WIZARD_FAREWELL):
            (self.root / part).unlink()
            result = self.run_script("56-first-boot.sh", check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(f"the wizard has no {part.removeprefix('usr/share/')}", result.stderr)
            (self.root / part).touch()

    # -------------------------------------------------------------- boot screen

    def test_the_boot_screen_is_in_the_image_and_in_its_initramfs(self) -> None:
        self.run_script("55-system-files.sh")
        result = self.run_script("70-boot-screen.sh")
        self.assertIn("in 1 initramfs", result.stdout)
        theme = self.root / PLYMOUTH / "themes/lucius"
        settings = self.config(f"{PLYMOUTH}/themes/lucius/lucius.plymouth")
        self.assertEqual(self.root / settings["two-step"]["ImageDir"][1:], theme)
        self.assertEqual(self.config(f"{PLYMOUTH}/plymouthd.defaults")["Daemon"], {"Theme": "lucius", "ShowDelay": "0"})
        self.assertEqual(os.readlink(theme / "keyboard.png"), "../spinner/keyboard.png")
        self.assertFalse((theme / "keymap-render.png").is_symlink())  # this base has none
        for picture in theme.glob("*.png"):
            self.assertTrue(picture.exists(), picture)

        image = (self.root / INITRAMFS).read_bytes()
        self.assertTrue(image.startswith(BASE_INITRAMFS))
        for name in (f"{PLYMOUTH}/plymouthd.defaults", f"{PLYMOUTH}/themes/lucius/lucius.plymouth", "usr/share/fonts/Plymouth.ttf"):
            self.assertIn(name.encode() + b"\0", image, name)
        self.assertIn(b"Theme=lucius\n", image)
        self.assertIn('kargs = ["rhgb", "quiet"]', (self.root / "usr/lib/bootc/kargs.d/10-lucius.toml").read_text(encoding="utf-8"))

    def test_the_boot_screen_says_what_it_misses(self) -> None:
        for missing, said in ((f"{PLYMOUTH}/plymouthd.defaults", "which theme it uses"), (FONT[1:], "Inter is not in the image"),
                              (INITRAMFS, "no initramfs"), ("usr/lib64/plymouth/two-step.so", "two-step plugin")):
            (self.root / missing).unlink()
            result = self.run_script("70-boot-screen.sh", check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(said, result.stderr)
            self.assertFalse((self.root / PLYMOUTH / "themes/lucius").exists())
            (self.root / missing).write_bytes(b"Theme=bgrt\n")

    # ----------------------------------------------------------- the build itself

    def test_the_look_says_everything_that_it_misses(self) -> None:
        (self.plugins / PLUGINS[1]).unlink()
        self.command("fc-list", "echo 'Noto Sans'")
        result = self.run_script("50-aurea.sh", check=False)
        self.assertNotEqual(result.returncode, 0)
        for name in ("Inter", "JetBrains Mono", "Union"):
            self.assertIn(name, result.stderr)
        self.assertNotIn("Aurorae", result.stderr)
        self.assertFalse((self.root / "usr/share/icons").exists())

    def parts_of_the_image(self) -> list:
        """The files of the repository that the image is made of."""
        parts = [path for folder in ("theme", "LICENSES", "image", "shell/uriel", "services", "design/aurea/tokens",
                                     "design/aurea/v1/cielos") for path in (ROOT / folder).rglob("*")]
        parts += [ROOT / "tools" / name for name in ("aurea_icons.py", "aurea_glyphs.py", "check_contrast.py", "lucius_logo.py",
                                                     "aurea_boot.py", "aurea_build.py", "initramfs_add.py", "setup_texts.py")]
        parts.append(ROOT / "design/marca/icono.svg")
        names = [path.relative_to(ROOT) for path in parts if path.is_file()]
        names = [name.as_posix() for name in names if not {"__pycache__", "target"} & set(name.parts)]
        self.assertGreater(len(names), 100)
        return names

    def test_the_build_context_has_what_the_scripts_read(self) -> None:
        """A file that .containerignore leaves out would only be missed after building for minutes."""
        for path in self.parts_of_the_image():
            self.assertTrue(in_the_context(Path(path)), path)

    def test_the_image_is_built_when_one_of_its_parts_changes(self) -> None:
        workflow = (ROOT / ".github/workflows/build.yml").read_text(encoding="utf-8")
        push, pull_request = re.findall(r"^    paths-ignore:\n((?:^      .*\n)+)", workflow, re.MULTILINE)
        self.assertEqual(push, pull_request)
        ignored = re.findall(r'- "([^"]+)"', push)
        self.assertGreater(len(ignored), 5)
        for path in self.parts_of_the_image():
            for pattern in ignored:
                if not path.endswith(".md"):
                    self.assertFalse(fnmatch.fnmatch(path, pattern.replace("**", "*")), f"{path}: {pattern}")

    # ------------------------------------------------------------------- language

    def test_the_system_starts_in_spanish(self) -> None:
        self.run_script("25-language.sh")
        self.assertEqual((self.root / "etc/locale.conf").read_text(encoding="utf-8"), "LANG=es_ES.UTF-8\n")

    def test_the_language_has_to_be_in_the_image(self) -> None:
        self.command("locale", "printf 'C.utf8\\nen_US.utf8\\n'")
        result = self.run_script("25-language.sh", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("es_ES.UTF-8", result.stderr)
        self.assertFalse((self.root / "etc/locale.conf").exists())

    # -------------------------------------------------------------- Uriel's bar

    def test_the_bar_is_installed(self) -> None:
        result = self.run_script("60-uriel-bar.sh")
        self.assertIn("Uriel's bar installed: uriel-bar 0.1.0", result.stdout)
        for relative, mode in (("usr/bin/uriel-bar", 0o755),
                               (f"usr/share/kglobalaccel/{BAR_NAME}.desktop", 0o644),
                               (f"usr/share/dbus-1/services/{BAR_NAME}.service", 0o644)):
            self.assertEqual((self.root / relative).stat().st_mode & 0o777, mode, relative)

    def test_the_bar_needs_its_files(self) -> None:
        (self.bar / f"usr/share/kglobalaccel/{BAR_NAME}.desktop").unlink()
        result = self.run_script("60-uriel-bar.sh", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"{BAR_NAME}.desktop is missing", result.stderr)
        self.assertFalse((self.root / "usr/bin/uriel-bar").exists())

    def test_kde_registers_the_shortcut_of_the_bar(self) -> None:
        # KDE's shortcut service leaves out what a menu would hide.
        text = (ROOT / f"shell/uriel/data/{BAR_NAME}.desktop.in").read_text(encoding="utf-8")
        keys = dict(line.split("=", 1) for line in text.splitlines() if "=" in line and line[0] != "#")
        self.assertEqual(keys["X-KDE-Shortcuts"], "Meta+U")
        self.assertFalse({"NoDisplay", "Hidden", "OnlyShowIn", "NotShowIn", "TryExec"} & set(keys))

    # ------------------------------------------------- glass of the applications

    def test_the_glass_takes_the_place_of_the_style_of_kde(self) -> None:
        (self.root / STYLES / "UnionWidgetsStyle.so").write_text("of KDE", encoding="utf-8")
        result = self.run_script("65-cristal.sh")
        self.assertIn("Style of the applications: CristalStyle over UnionStyle", result.stdout)
        self.assertEqual([path.name for path in (self.root / STYLES).iterdir()], ["LuciusCristalStyle.so"])
        self.assertEqual((self.root / "usr/lib64/lucius/UnionWidgetsStyle.so").read_text(encoding="utf-8"), "of KDE")

    def test_the_glass_is_checked_without_the_home_of_root(self) -> None:
        """While the image is built, /root leads to a folder of /var that is not there yet."""
        home = self.root / "root"
        home.symlink_to(self.root / "var" / "roothome")
        result = self.run_script("65-cristal.sh", HOME=str(home))
        self.assertIn("Style of the applications: CristalStyle over UnionStyle", result.stdout)

    def test_the_glass_needs_the_style_of_kde(self) -> None:
        (self.root / STYLES / "UnionWidgetsStyle.so").unlink()
        result = self.run_script("65-cristal.sh", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("UnionWidgetsStyle.so is missing", result.stderr)

    def test_the_image_does_not_build_without_the_glass(self) -> None:
        (self.cristal / "usr/libexec/cristal-check").write_text("#!/bin/sh\necho QFusionStyle\n", encoding="utf-8")
        result = self.run_script("65-cristal.sh", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("the applications get the style 'QFusionStyle'", result.stderr)

    def test_the_glass_answers_to_the_name_of_the_style_of_kde(self) -> None:
        plugin = json.loads((ROOT / "shell/cristal/src/cristal.json").read_text(encoding="utf-8"))
        theme = (ROOT / "theme/plasma/look-and-feel/org.lucius.aurea/contents/defaults").read_text(encoding="utf-8")
        self.assertEqual(plugin["Keys"], ["Union"])
        self.assertIn("widgetStyle=Union", theme)

    # ------------------------------------------------------------- base image

    def test_base_image_is_pinned_by_digest(self) -> None:
        """ADR-001, rule 1: a Fedora major version and an exact digest."""
        text = CONTAINERFILE.read_text(encoding="utf-8")
        self.assertRegex(
            text, r"(?m)^FROM ghcr\.io/ublue-os/kinoite-main:\d+@sha256:[0-9a-f]{64}$")

    def test_uriel_is_built_on_the_same_base(self) -> None:
        """What the build stages compile needs the libraries of the image."""
        text = CONTAINERFILE.read_text(encoding="utf-8")
        bases = re.findall(r"(?m)^FROM (ghcr\.io/ublue-os/\S+)( AS (\S+))?$", text)
        self.assertEqual([stage for _, _, stage in bases], ["uriel-build", "shell-build", ""])
        self.assertEqual(len({base for base, _, _ in bases}), 1)
        self.assertIn("--mount=type=bind,from=uriel-build,source=/out,target=/uriel ", text)
        self.assertIn("cargo build --manifest-path /src/Cargo.toml", text)
        self.assertIn("--locked --release", text)
        self.assertIn("--mount=type=bind,from=shell-build,source=/out,target=/shell ", text)
        self.assertIn("for part in uriel cristal; do", text)
        self.assertIn('ctest --test-dir "/build/$part"', text)


if __name__ == "__main__":
    unittest.main()
