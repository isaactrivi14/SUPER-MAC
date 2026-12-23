# SPDX-License-Identifier: GPL-3.0-or-later
"""The compact screen format v2 (docs/asistente/FORMATO-PANTALLA.md) in Python.

It mirrors services/uriel-screen/src/compact.rs line by line, so the lab
writes screens exactly as Uriel does: ia/tests/test_parity.py checks that
both give the same text for the same snapshots. A snapshot is the JSON that
`uriel screen --json` prints: windows, and the tree of the active one.

The builder at the end makes synthetic snapshots numbered as the reader
numbers a real screen: windows first, then the active tree level by level.
"""

import decimal
import math
import unicodedata

VERSION = 2

STRUCTURE = {
    "filler", "panel", "section", "grouping", "unknown", "invalid",
    "redundant_object", "scroll_pane", "viewport", "layered_pane",
    "root_pane", "glass_pane", "split_pane", "option_pane",
}
TEXT_FIELDS = {"textbox", "password", "spinbutton"}
STATIC_TEXT = {"label", "static", "heading", "paragraph", "caption"}
ACTIONABLE = {
    "button", "toggle", "checkbox", "radio", "menuitem", "menuitemcheckbox",
    "menuitemradio", "link", "tab", "textbox", "password", "spinbutton",
    "combobox", "slider", "scrollbar", "listitem", "treeitem", "cell",
}
IMPLIED = {"click", "press", "activate", "toggle", "jump", "increase", "decrease"}
ROLES = {
    "push_button": "button", "push_button_menu": "button",
    "toggle_button": "toggle", "check_box": "checkbox",
    "radio_button": "radio", "menu_item": "menuitem",
    "check_menu_item": "menuitemcheckbox", "radio_menu_item": "menuitemradio",
    "menu_bar": "menubar", "popup_menu": "menu", "tool_bar": "toolbar",
    "status_bar": "statusbar", "page_tab": "tab", "page_tab_list": "tablist",
    "combo_box": "combobox", "spin_button": "spinbutton",
    "scroll_bar": "scrollbar", "text": "textbox", "entry": "textbox",
    "password_text": "password", "list_item": "listitem",
    "list_box": "listbox", "table_cell": "cell", "table_row": "row",
    "column_header": "columnheader", "table_column_header": "columnheader",
    "row_header": "rowheader", "table_row_header": "rowheader",
    "tree_item": "treeitem", "tree_table": "treegrid",
    "document_web": "document", "document_frame": "document",
    "document_text": "document", "document_spreadsheet": "document",
    "document_presentation": "document", "document_email": "document",
    "progress_bar": "progressbar", "tool_tip": "tooltip",
    "image": "image", "icon": "image", "desktop_icon": "image",
    "file_chooser": "dialog", "color_chooser": "dialog",
    "font_chooser": "dialog",
}
# char::is_whitespace in Rust: the White_Space property of Unicode.
RUST_WHITESPACE = set(
    "\t\n\x0b\x0c\r \x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004\u2005"
    "\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000"
)


def role(atspi):
    """The role in the compact vocabulary."""
    return ROLES.get(atspi, atspi)


def implied_action(role_name, action):
    return (
        action in ("setfocus", "focus")
        or (role_name in ACTIONABLE and action in IMPLIED)
        or (role_name in ("cell", "treeitem", "listitem", "row")
            and action == "expandorcontract")
    )


def action_key(action):
    """An action as the format writes it: lower case, without spaces, hyphens
    or underscores (`SetFocus`, `set focus` and `set_focus` are `setfocus`)."""
    return action.replace(" ", "").replace("-", "").replace("_", "").lower()


def shown_state(role_name, state, focus_below):
    """`focused` only on the deepest element that says it has the focus."""
    if state == "focused":
        return not focus_below
    if state == "editable":
        return role_name not in TEXT_FIELDS
    if state == "read_only":
        return role_name not in STATIC_TEXT
    return True


def holds_focus(node):
    return "focused" in node.get("states", []) or any(
        holds_focus(child) for child in node.get("children", []))


def number(value):
    """Like `format!("{}", ...)` in Rust after rounding to two decimals, half
    away from zero: the shortest digits, no exponent and no '.0'."""
    value = float(value)
    if math.isnan(value):
        return "NaN"
    if math.isinf(value):
        return "inf" if value > 0 else "-inf"
    scaled = decimal.Decimal(value * 100.0).quantize(decimal.Decimal(1), rounding=decimal.ROUND_HALF_UP)
    rounded = float(scaled) / 100.0 + 0.0
    text = format(decimal.Decimal(repr(rounded)), "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def _lines(text):
    # str::lines in Rust: split at \n, drop one \r before it, no last empty line.
    if not text:
        return []
    parts = text.split("\n")
    if parts[-1] == "":
        parts.pop()
    return [part[:-1] if part.endswith("\r") else part for part in parts]


def _trim_end(text):
    end = len(text)
    while end and text[end - 1] in RUST_WHITESPACE:
        end -= 1
    return text[:end]


def _invisible(c):
    code = ord(c)
    return (
        0x200B <= code <= 0x200F
        or 0x202A <= code <= 0x202E
        or 0x2060 <= code <= 0x2069
        or code == 0xFEFF
    )


def quote(text):
    """Screen text in double quotes, escaped so it stays inside its line."""
    text = text.replace("\u2028", "\n").replace("\u2029", "\n")
    lines = [_trim_end(line) for line in _lines(text)]
    used = 0
    for index, line in enumerate(lines):
        if line:
            used = index + 1
    out = ['"']
    for index, line in enumerate(lines[:used]):
        if index:
            out.append("\\n")
        for c in line:
            if c == '"':
                out.append('\\"')
            elif c == "\\":
                out.append("\\\\")
            elif c == "\t":
                out.append("\\t")
            elif unicodedata.category(c) == "Cc" or _invisible(c):
                continue
            else:
                out.append(c)
    out.append('"')
    return "".join(out)


def compact(snapshot):
    """Writes a snapshot (a dict, as in `uriel screen --json`) in v2."""
    out = []
    windows = snapshot.get("windows", [])
    active = next((i for i, w in enumerate(windows) if w.get("active")), None)
    if active is not None:
        root = snapshot.get("active")
        states = []
        if root:
            focus_below = any(holds_focus(child) for child in root.get("children", []))
            states = [s for s in root.get("states", []) if s != "focused" or not focus_below]
        _window_line(windows[active], True, states, out)
        if root:
            for child in root.get("children", []):
                _node_lines(child, 1, out)
            _unread_line(root.get("unread", 0), 1, out)
    for index, window in enumerate(windows):
        if index != active:
            _window_line(window, False, [], out)
    if not windows:
        out.append("no windows\n")
    elif active is None:
        out.append("no window is active\n")
    if snapshot.get("unresponsive", 0) > 0:
        out.append("note: %d apps did not answer\n" % snapshot["unresponsive"])
    return "".join(out)


def changes(before, after):
    """What changed from one snapshot to the next: `+` and a line that is new,
    `~` and a line that is different, and `-` and the numbers that are gone.
    When another window comes to the front, the elements of the one before are
    still there, so they are not told as gone."""
    old, new = _by_subject(before), _by_subject(after)
    out = []
    for about, line in new.items():
        if about not in old:
            out.append("+ %s\n" % line)
        elif old[about] != line:
            out.append("~ %s\n" % line)
    gone = [about for about in old if about not in new]
    elements = [number for kind, number in gone if kind == "element"]
    if elements and _in_front(before) == _in_front(after):
        out.append("- %s\n" % ranges(elements))
    out += ["- win %d\n" % number for kind, number in gone if kind == "win"]
    return "".join(out)


def _by_subject(snapshot):
    """The lines about windows and elements, without indent, by what they are about."""
    found = {}
    for line in compact(snapshot).splitlines():
        line = line.lstrip(" ")
        head = line.split(" ", 2)
        if head[0] == "win":
            found["win", int(head[1])] = line
        elif head[0].isdigit():
            found["element", int(head[0])] = line
    return found


def _in_front(snapshot):
    return next((w["id"] for w in snapshot.get("windows", []) if w.get("active")), None)


def ranges(numbers):
    """Numbers in order, with the ones in a row together: `26-28, 31`."""
    runs = []
    for number in sorted(numbers):
        if runs and number - runs[-1][1] <= 1:
            runs[-1][1] = number
        else:
            runs.append([number, number])
    return ", ".join("%d" % first if first == last else "%d-%d" % (first, last) for first, last in runs)


def _window_line(window, active, states, out):
    line = "win %d %s app=%s" % (
        window.get("id", 0), quote(window.get("title", "")), quote(window.get("app", "")),
    )
    if window.get("role", "frame") != "frame":
        line += " " + role(window["role"])
    for state in states:
        if state != "active":
            line += " " + state
    if active:
        line += " active"
    out.append(line + "\n")


def _node_lines(node, depth, out):
    role_name = role(node["role"])
    actions = [action_key(a) for a in node.get("actions", [])]
    actions = [a for a in actions if not implied_action(role_name, a)]
    name = node.get("name", "")
    text = node.get("text")
    value = node.get("value")
    focus_below = any(holds_focus(child) for child in node.get("children", []))
    states = [s for s in node.get("states", []) if shown_state(role_name, s, focus_below)]
    plain = not name and text is None and value is None and not states and not actions
    if plain and role_name == "separator":
        return
    if plain and role_name in STRUCTURE:
        for child in node.get("children", []):
            _node_lines(child, depth, out)
        _unread_line(node.get("unread", 0), depth, out)
        return
    line = "%s%d %s" % (" " * depth, node.get("id", 0), role_name)
    if name:
        line += " " + quote(name)
    if value is not None and text is not None:
        line += " = %s %s" % (number(value), quote(text))
    elif value is not None:
        line += " = " + number(value)
    elif text is not None:
        line += " = " + quote(text)
    for state in states:
        line += " " + state
    if actions:
        line += " [%s]" % ", ".join(actions)
    out.append(line + "\n")
    for child in node.get("children", []):
        _node_lines(child, depth + 1, out)
    _unread_line(node.get("unread", 0), depth + 1, out)


def _unread_line(unread, depth, out):
    if unread > 0:
        out.append("%s… %d more\n" % (" " * depth, unread))


# --------------------------------------------------------------------------
# Building synthetic snapshots.


def node(role_name, name="", text=None, value=None, states=(), actions=(), children=(),
         unread=0, key=None):
    """An element with an AT-SPI role, as the reader gives it. `key` keeps its
    number in a later snapshot even if its place in the tree changes."""
    item = {"role": role_name}
    if key is not None:
        item["key"] = key
    if name:
        item["name"] = name
    if text is not None:
        item["text"] = text
    if value is not None:
        item["value"] = float(value)
    if states:
        item["states"] = list(states)
    if actions:
        item["actions"] = list(actions)
    if children:
        item["children"] = list(children)
    if unread:
        item["unread"] = unread
    return item


def window(title, app, role_name="frame", active=False, key=None):
    item = {"title": title, "app": app, "role": role_name, "active": active}
    if key is not None:
        item["key"] = key
    return item


class Numbers:
    """Hands out numbers as the reader does, and keeps them for the same
    element from one snapshot to the next (for the changes of a step)."""

    def __init__(self):
        self.next = 0
        self.known = {}

    def of(self, key):
        if key not in self.known:
            self.next += 1
            self.known[key] = self.next
        return self.known[key]


def snapshot(windows, tree=None, numbers=None, keys=None):
    """A numbered snapshot: `windows` in registry order, `tree` the root of the
    active one. `keys` names elements that must keep their number in a later
    snapshot made with the same `numbers` (by default, their position)."""
    numbers = numbers or Numbers()
    keys = keys or {}
    windows = [dict(w) for w in windows]
    for index, item in enumerate(windows):
        item["id"] = numbers.of(("win", item.get("key", item["title"]), item["app"]))
        item.pop("key", None)
    result = {"windows": windows, "nodes": 0, "truncated": False, "elapsed_ms": 0}
    active = next((w for w in windows if w.get("active")), None)
    if tree is not None and active is not None:
        tree = _copy(tree)
        tree["id"] = active["id"]
        level = [(tree, ("tree", active["id"]))]
        count = 1
        while level:
            following = []
            for item, path in level:
                for position, child in enumerate(item.get("children", [])):
                    child_path = path + (child.get("key", position),)
                    child["id"] = numbers.of(child_path)
                    following.append((child, child_path))
                    count += 1
            level = following
        _strip_keys(tree)
        result["active"] = tree
        result["nodes"] = count
    return result


def _copy(item):
    copied = dict(item)
    if "children" in copied:
        copied["children"] = [_copy(child) for child in copied["children"]]
    return copied


def _strip_keys(item):
    item.pop("key", None)
    for child in item.get("children", []):
        _strip_keys(child)


def find(snap, role_name=None, name=None):
    """The number of the first element of the active tree with this role (AT-SPI
    or compact) and name."""
    def walk(item):
        if ((role_name is None or role_name in (item["role"], role(item["role"])))
                and (name is None or item.get("name") == name)):
            return item["id"]
        for child in item.get("children", []):
            found = walk(child)
            if found is not None:
                return found
        return None
    root = snap.get("active")
    found = walk(root) if root else None
    if found is None:
        raise KeyError("%s %r" % (role_name, name))
    return found
