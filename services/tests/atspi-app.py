#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""A GTK 3 window with known content, for the AT-SPI tests of Uriel (phase A2).

It shows a label, a text entry, a password entry, a checked check button, a spin
button set to 42, a button and a terminal whose last lines are under padding, plus
a label that stays hidden. The tests check
that Uriel reads what is shown, skips what is hidden and never reads the
password.

With URIEL_APP_PLACES, it writes there where it put its window and some of its
widgets, inside the window, to compare them with what Uriel says.
"""

import json
import os

import gi

gi.require_version("Atk", "1.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Atk, GLib, Gtk  # noqa: E402

window = Gtk.Window(title="Prueba de Uriel")
box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
box.add(Gtk.Label(label="Hola desde LUCIUS"))
entry = Gtk.Entry()
entry.set_text("texto visible")
box.add(entry)
password = Gtk.Entry()
password.set_visibility(False)
password.set_text("secreto-123")
password.get_accessible().set_name("Contraseña")
box.add(password)
check = Gtk.CheckButton(label="Recordarme")
check.set_active(True)
box.add(check)
spin = Gtk.SpinButton.new_with_range(0, 100, 1)
spin.set_value(42)
box.add(spin)
accept = Gtk.Button(label="Aceptar")
box.add(accept)
# As Konsole does: rows padded to 110 columns and blank rows under the prompt.
rows = ["fila-%02d" % i for i in range(1, 61)] + ["tester@lucius:~$"] + [""] * 24
terminal = Gtk.TextView(editable=False)
terminal.get_buffer().set_text("\n".join(row.ljust(110) for row in rows))
terminal.get_accessible().set_role(Atk.Role.TERMINAL)
scroll = Gtk.ScrolledWindow()
scroll.set_size_request(600, 120)
scroll.add(terminal)
box.add(scroll)
hidden = Gtk.Label(label="No debería verse")
box.add(hidden)
window.add(box)
window.connect("destroy", Gtk.main_quit)
window.show_all()
hidden.hide()
window.present()


def write_places(file):
    places = {}
    for name, widget in (("window", window), ("entry", entry), ("accept", accept)):
        x, y = widget.translate_coordinates(window, 0, 0)
        places[name] = [x, y, widget.get_allocated_width(), widget.get_allocated_height()]
    with open(file + ".new", "w", encoding="utf-8") as out:
        json.dump(places, out)
    os.replace(file + ".new", file)


if os.environ.get("URIEL_APP_PLACES"):
    GLib.idle_add(write_places, os.environ["URIEL_APP_PLACES"])
Gtk.main()
