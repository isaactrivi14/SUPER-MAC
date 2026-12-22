#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""A KWin without a screen, for the tests of Uriel (phase A2.3).

It owns org.kde.KWin on the session bus and answers what urield asks of KWin's
scripting. Instead of running urield's script, it reads in it who to tell and
sends the list of windows of the file given, in the way `kwin.js` does.

    fake_kwin.py WINDOWS.json [--same-number]

WINDOWS.json is read again for each list. SIGUSR1 sends a new list. With
--same-number, running the script by its number reaches another script, as it
happens in KWin after one of its scripts leaves, and only `start` runs it.
After it says that a script leaves, it takes a moment to let it go, as KWin does.
It prints what it is asked, one word per line.
"""

import json
import re
import signal
import sys

import gi

gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib  # noqa: E402

SCRIPTING = """<node>
  <interface name="org.kde.kwin.Scripting">
    <method name="loadScript"><arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="i" direction="out"/></method>
    <method name="unloadScript"><arg type="s" direction="in"/><arg type="b" direction="out"/></method>
    <method name="start"/>
  </interface>
  <interface name="org.kde.kwin.Script">
    <method name="run"/>
  </interface>
</node>"""

windows_file = sys.argv[1]
same_number = "--same-number" in sys.argv[2:]
bus = Gio.bus_get_sync(Gio.BusType.SESSION)
loop = GLib.MainLoop()
# The scripts loaded, by their name: the file, and the text once it runs.
scripts = {}
serial = 0


def say(word):
    print(word, flush=True)


def tell(text):
    """Sends the windows to whoever wrote the script."""
    global serial
    serial += 1

    def constant(name):
        return re.search(r'^const %s = (?:Number\()?"([^"]*)"' % name, text, re.M).group(1)

    with open(windows_file, encoding="utf-8") as file:
        windows = json.load(file)
    message = json.dumps({"visit": int(constant("VISIT")), "serial": serial, "windows": windows})
    bus.call(
        constant("TARGET"), constant("PATH"), constant("INTERFACE"), "Update",
        GLib.Variant("(s)", (message,)), None, Gio.DBusCallFlags.NONE, 2000, None, None,
    )


def run(script):
    # As KWin does, the file is read when the script runs, and not later.
    if script["text"] is None:
        with open(script["file"], encoding="utf-8") as file:
            script["text"] = file.read()
        tell(script["text"])


def on_call(_bus, _sender, path, _interface, method, arguments, invocation):
    say(method)
    answer = None
    if method == "loadScript":
        file, name = arguments.unpack()
        number = -1 if name in scripts else 0
        scripts.setdefault(name, {"file": file, "text": None})
        answer = GLib.Variant("(i)", (number,))
    elif method == "unloadScript":
        name = arguments.unpack()[0]
        answer = GLib.Variant("(b)", (name in scripts,))
        if name in scripts:
            GLib.timeout_add(30, lambda: scripts.pop(name, None) and False)
    elif method == "start" or (method == "run" and not same_number):
        for script in scripts.values():
            run(script)
    invocation.return_value(answer)


def on_signal():
    for script in scripts.values():
        if script["text"] is not None:
            tell(script["text"])
    return GLib.SOURCE_CONTINUE


scripting, script = Gio.DBusNodeInfo.new_for_xml(SCRIPTING).interfaces
bus.register_object("/Scripting", scripting, on_call, None, None)
bus.register_object("/Scripting/Script0", script, on_call, None, None)
Gio.bus_own_name_on_connection(
    bus, "org.kde.KWin", Gio.BusNameOwnerFlags.NONE, lambda *_: say("ready"), lambda *_: loop.quit()
)
GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGUSR1, on_signal)
GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, loop.quit)
loop.run()
