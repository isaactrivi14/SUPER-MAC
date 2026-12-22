#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# The name of the system. Programs read it from /usr/lib/os-release: the boot menu, the
# first-boot wizard, the login on a terminal and "About this System", which has a file of
# its own because KDE lets each distribution say there what it is.
#
# ID_LIKE says that LUCIUS is made from Fedora, for the scripts that ask. What does not
# name the system, such as the version of Fedora, stays as the base image has it.
#
# LUCIUS_ROOT is only set by the tests (tests/image/).
set -euo pipefail

: "${IMAGE_NAME:?}"
export LUCIUS_ROOT="${LUCIUS_ROOT:-}"

python3 - <<'PYTHON'
import os
import re
import shlex
from pathlib import Path

root = os.environ["LUCIUS_ROOT"]
path = Path(f"{root}/usr/lib/os-release")
base = {}
for word in shlex.split(path.read_text(encoding="utf-8"), comments=True):
    key, _, value = word.partition("=")
    base[key] = value
print("The base image is", base["PRETTY_NAME"])

release = base["VERSION_ID"]
home = "https://github.com/isaactrivi14/super-mac"
ours = {
    "NAME": "LUCIUS",
    "VERSION": f"{release} (Alba)",
    "VERSION_CODENAME": "alba",
    "ID": "lucius",
    "ID_LIKE": "fedora",
    "PRETTY_NAME": f"LUCIUS {release} (Alba)",
    "ANSI_COLOR": "0;38;2;36;89;214",  # accent.fill of the day theme
    "LOGO": "lucius-logo",
    "DEFAULT_HOSTNAME": "lucius",
    "HOME_URL": home,
    "DOCUMENTATION_URL": f"{home}#readme",
    "SUPPORT_URL": f"{home}/issues",
    "BUG_REPORT_URL": f"{home}/issues",
    "IMAGE_ID": os.environ["IMAGE_NAME"],
    "IMAGE_VERSION": os.environ.get("IMAGE_VERSION", "dev"),
}
theirs = ("REDHAT_", "VARIANT", "CPE_NAME", "PRIVACY_POLICY_URL", "VENDOR_")
kept = {key: value for key, value in base.items() if not key.startswith(theirs)}


def written(value):
    if re.fullmatch(r"[A-Za-z0-9._-]+", value):
        return value  # like Fedora: simple scripts look for ID=fedora
    return '"' + re.sub(r'([\\"$`])', r"\\\1", value) + '"'


path.write_text("".join(f"{key}={written(value)}\n" for key, value in {**kept, **ours}.items()), encoding="utf-8")
print(path.read_text(encoding="utf-8"))

about = Path(f"{root}/etc/xdg/kcm-about-distrorc")
about.parent.mkdir(parents=True, exist_ok=True)
about.write_text(
    f"""# SPDX-License-Identifier: GPL-3.0-or-later
[General]
Name=LUCIUS
Version={release}
Variant=Alba · basado en Fedora Linux {release} y KDE Plasma
Website={home}
LogoPath=lucius-logo
""",
    encoding="utf-8",
)
PYTHON
