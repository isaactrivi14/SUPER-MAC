#!/usr/bin/env python3
"""ShellCheck coverage for scripts outside the CI workflow list.

The "Scripts y workflows" job in .github/workflows/checks.yml runs ShellCheck
over an explicit list of globs. Scripts that are not matched by that list
would escape ShellCheck entirely, so this test runs ShellCheck over them
instead. When a script joins the workflow list, remove it from EXTRA_SCRIPTS
here so it is checked exactly once.

Usage (from the repository root, Python 3.9 or newer, standard library only):

    python3 -m unittest discover -s tools -v
"""
from __future__ import annotations

import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Shell scripts not covered by the ShellCheck globs in checks.yml yet.
# blood/ci.sh joins that list when the Blood CI job lands (it needs workflow
# permission); until then it is checked here. image/iso/build-iso.sh is
# outside the image/build/*.sh glob for the same reason.
EXTRA_SCRIPTS = ["blood/ci.sh", "image/iso/build-iso.sh"]


class ShellcheckCoverageTest(unittest.TestCase):
    def test_extra_scripts_pass_shellcheck(self) -> None:
        shellcheck = shutil.which("shellcheck")
        if shellcheck is None:
            self.fail("shellcheck not found in PATH; cannot verify coverage")
        scripts = [str(ROOT / relative) for relative in EXTRA_SCRIPTS]
        for script in scripts:
            self.assertTrue(Path(script).is_file(), f"missing script: {script}")
        result = subprocess.run(
            [shellcheck, *scripts],
            capture_output=True,
            text=True,
            encoding="utf-8",
            cwd=ROOT,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
