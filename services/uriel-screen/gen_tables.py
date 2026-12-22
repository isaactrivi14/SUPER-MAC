# SPDX-License-Identifier: GPL-3.0-or-later
"""Writes src/tables.rs from atspi-constants.h (at-spi2-core): python3 gen_tables.py > src/tables.rs"""
import re, sys
src = open("/usr/include/at-spi-2.0/atspi/atspi-constants.h").read()
src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
def enum(name):
    m = re.search(r"typedef\s+enum\s*\{([^}]*)\}\s*" + name + r"\s*;", src)
    body = m.group(1)
    out, val = [], -1
    for item in body.split(","):
        item = item.strip()
        if not item: continue
        if "=" in item:
            k, v = [x.strip() for x in item.split("=", 1)]
            try: val = int(v, 0)
            except ValueError: continue  # aliases such as LAST_DEFINED = X
        else:
            k = item; val += 1
        out.append((k, val))
    return out
roles = [(k[len("ATSPI_ROLE_"):].lower(), v) for k, v in enum("AtspiRole") if k != "ATSPI_ROLE_LAST_DEFINED"]
states = [(k[len("ATSPI_STATE_"):].lower(), v) for k, v in enum("AtspiStateType") if k != "ATSPI_STATE_LAST_DEFINED"]
print("roles", len(roles), roles[:3], roles[-3:], file=sys.stderr)
print("states", len(states), states[:3], states[-3:], file=sys.stderr)
assert [v for _, v in roles] == list(range(len(roles))), "roles not dense"
assert [v for _, v in states] == list(range(len(states))), "states not dense"
def table(name, items):
    lines = [f"pub(crate) const {name}: [&str; {len(items)}] = ["]
    lines += [f'    "{k}",' for k, _ in items]
    lines.append("];")
    return "\n".join(lines)
print("// SPDX-License-Identifier: GPL-3.0-or-later")
print("//")
print("// Generated from atspi-constants.h of at-spi2-core 2.52.0 (AtspiRole and")
print("// AtspiStateType): the index of each name is its value on the bus.")
print("// Regenerate with: python3 gen_tables.py > src/tables.rs")
print()
print("/// Role names, indexed by the value of `GetRole`.")
print(table("ROLES", roles))
print()
print("/// State names, indexed by the bit number in the `GetState` bit set.")
print("#[cfg_attr(not(test), allow(dead_code))] // Checked by the tests.")
print(table("STATES", states))
