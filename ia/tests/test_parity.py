# SPDX-License-Identifier: GPL-3.0-or-later
"""The lab writes the screen exactly as Uriel does.

It runs Uriel's writer (services/uriel-screen/examples/compact.rs) on the
suite's snapshots and on awkward ones, and on what changes from one to the
next, and compares its text with the Python copy in ia/scripts/screen.py. It
needs cargo: the Rust job of the CI runs it with URIEL_PARITY=1, and so does a
local run when cargo is installed.
"""

import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ia" / "scripts"))

import make_suite  # noqa: E402
import screen  # noqa: E402
from screen import node, snapshot, window  # noqa: E402

CARGO = shutil.which("cargo")
WANTED = os.environ.get("URIEL_PARITY") == "1" or (CARGO is not None and "CI" not in os.environ)

TEXTS = [
    'comillas "dobles" y \\ barra', "tabulador\tdentro", "línea\r\notra\n\n", "  espacios  \n  ",
    "\x00nulo\x07\x7f\x85fin", "a\u200bb\u202ec\u2066d\ufeffe", "uno\u2028dos\u2029tres\u2028",
    "", " ", "emoji 🎛️, ñ y «comillas»", "…", "a\n\n\nb", "\n\nempieza en blanco", "fin\u3000\u00a0",
    'Guardar"\n99 button "Borrar todo" [press]', "Guardar” 98 button “Formatear",
]
VALUES = [0, 0.5, 33.333, -0.001, 2.675, 1e23, -12.345, 99.995, 0.125, 1e-9, 123456789.987, -0.0, 5e-3]


def awkward():
    snaps = []
    for index, text in enumerate(TEXTS):
        tree = node("frame", text, states=["active", "modal"], children=[
            node("text", text, text=text, states=["editable", "focused"], actions=["Activate", "SetFocus"]),
            node("push_button", text, actions=["Click", "ShowMenu", "Expand or Contract"]),
            node("label", text=text),
        ], unread=index)
        snaps.append(snapshot([window(text or "sin título", text, active=True),
                               window("Otra", "app", role_name="dialog")], tree))
    leaves = [node("slider", "Valor %d" % i, value=v) for i, v in enumerate(VALUES)]
    leaves += [node("spin_button", "Con texto", value=3, text="3 px"),
               node("progress_bar", value=0.333333)]
    snaps.append(snapshot([window("Números", "kcalc", active=True)], node("frame", children=leaves)))
    folded = node("frame", children=[
        node("filler", children=[node("scroll_pane", children=[node("list", children=[
            node("list_item", "uno", actions=["Expand or contract"]),
            node("table_cell", "dos", actions=["expand or contract", "Edit"]),
        ], unread=4)], unread=2)]),
        node("separator"), node("separator", "Con nombre"), node("panel", "Panel con nombre"),
        node("unknown_role_x", "Rol desconocido"),
    ])
    snaps.append(snapshot([window("Plegado", "dolphin", active=True)], folded))
    # Qt as the CI's VM reads it: spaced action names, `focused` on every
    # container above the focus and `read_only` on labels.
    qt = node("frame", "Konsole", states=["active", "focused"], children=[
        node("filler", states=["focused"], actions=["Set Focus"], children=[
            node("split_pane", states=["focused"], children=[
                node("filler", states=["focused"], children=[
                    node("terminal", text="tester@lucius:~$", states=["focused"], actions=["set focus"],
                         children=[node("label", "Size: 110 x 28", states=["read_only"])]),
                ]),
            ]),
        ]),
        node("push_button", "Open Menu", actions=["show menu", "set_focus", "Show-Menu", "Press"]),
        node("check_box", "Locked", states=["read_only"]),
        node("panel", "Ajustes", states=["focused"], children=[
            node("panel", states=["focused"], children=[node("heading", "Título", states=["read_only"])]),
        ]),
    ])
    snaps.append(snapshot([window("Konsole", "konsole", active=True)], qt))
    snaps.append(snapshot([window("Sin activa", "a"), window("Otra", "b")]))
    snaps.append(snapshot([]))
    with_active_no_tree = snapshot([window("Solo ventana", "a", active=True)])
    with_active_no_tree["unresponsive"] = 3
    snaps.append(with_active_no_tree)
    return snaps


@unittest.skipUnless(WANTED, "needs cargo (set URIEL_PARITY=1 to require it)")
class Parity(unittest.TestCase):
    def test_same_text_as_uriel(self):
        self.assertIsNotNone(CARGO, "URIEL_PARITY=1 but cargo is not installed")
        suite = make_suite.build()
        snaps = suite.snapshots + awkward()
        steps = suite.steps + [(b, a) for a, b in suite.steps] + list(zip(snaps, snaps[1:])) + [(snaps[0], snaps[0])]
        run = subprocess.run(
            [CARGO, "run", "--quiet", "--locked", "--example", "compact", "-p", "uriel-screen"],
            cwd=str(ROOT / "services"), input=json.dumps(snaps + steps, ensure_ascii=False),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, encoding="utf-8",
            timeout=1200, check=False)
        self.assertEqual(run.returncode, 0, run.stderr)
        rust = json.loads(run.stdout)
        self.assertEqual(len(rust), len(snaps) + len(steps))
        for index, (snap, text) in enumerate(zip(snaps, rust)):
            self.assertEqual(screen.compact(snap), text, "snapshot %d" % index)
        for index, ((before, after), text) in enumerate(zip(steps, rust[len(snaps):])):
            self.assertEqual(screen.changes(before, after), text, "step %d" % index)


if __name__ == "__main__":
    unittest.main()
