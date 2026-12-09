"""Minimal S-expression reader/writer for KiCad files, plus symbol library helpers."""
import re
from pathlib import Path

KICAD_SHARE = Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport")

_TOKEN = re.compile(r'\s*(?:(\()|(\))|("(?:[^"\\]|\\.)*")|([^\s()"]+))')


class Sym(str):
    """An unquoted atom (keyword or number)."""


def parse(text):
    stack, cur = [], []
    pos = 0
    while True:
        m = _TOKEN.match(text, pos)
        if not m or m.end() == pos:
            break
        pos = m.end()
        lp, rp, qs, atom = m.groups()
        if lp:
            stack.append(cur)
            cur = []
        elif rp:
            done = cur
            cur = stack.pop()
            cur.append(done)
        elif qs is not None:
            cur.append(qs[1:-1].replace('\\"', '"').replace("\\\\", "\\"))
        else:
            cur.append(Sym(atom))
    return cur[0]


def dump(node, indent=0):
    if isinstance(node, list):
        if not node:
            return "()"
        simple = all(not isinstance(x, list) for x in node)
        if simple:
            return "(" + " ".join(dump(x) for x in node) + ")"
        out = "(" + dump(node[0])
        for x in node[1:]:
            if isinstance(x, list):
                out += "\n" + "\t" * (indent + 1) + dump(x, indent + 1)
            else:
                out += " " + dump(x)
        return out + "\n" + "\t" * indent + ")"
    if isinstance(node, Sym):
        return str(node)
    if isinstance(node, bool):
        return "yes" if node else "no"
    if isinstance(node, (int, float)):
        s = f"{node:.4f}".rstrip("0").rstrip(".")
        return s if s not in ("-0", "") else "0"
    s = str(node).replace("\\", "\\\\").replace('"', '\\"')
    return f'"{s}"'


def find(node, key):
    return [x for x in node if isinstance(x, list) and x and x[0] == key]


def find1(node, key):
    r = find(node, key)
    return r[0] if r else None


_lib_cache = {}


def lib(name):
    if name not in _lib_cache:
        _lib_cache[name] = parse((KICAD_SHARE / "symbols" / f"{name}.kicad_sym").read_text())
    return _lib_cache[name]


def symbol_def(lib_id):
    """Returns the symbol definition with 'extends' resolved, renamed to lib_id (as embedded in a schematic)."""
    libname, symname = lib_id.split(":")
    L = lib(libname)
    syms = {s[1]: s for s in find(L, "symbol")}
    s = syms[symname]
    ext = find1(s, "extends")
    if ext:
        parent = syms[ext[1]]
        # Take the parent's graphics/pins, the child's properties.
        props = find(s, "property")
        prop_names = {p[1] for p in props}
        body = [x for x in parent[2:] if not (isinstance(x, list) and x[0] == "property" and x[1] in prop_names)]
        body = [x for x in body if not (isinstance(x, list) and x[0] == "symbol")]
        units = []
        for u in find(parent, "symbol"):
            u = list(u)
            u[1] = u[1].replace(ext[1], symname, 1)
            units.append(u)
        s = [Sym("symbol"), symname] + [x for x in body if not (isinstance(x, list) and x[0] == "property")] \
            + props + [x for x in body if isinstance(x, list) and x[0] == "property" and x[1] not in prop_names] + units
    s = list(s)
    s[1] = lib_id
    return s


def pins(lib_id):
    """[(unit, number, name, x, y, type, angle)] - x, y = connection point in symbol coordinates (y up),
    angle = direction from the connection point towards the body."""
    s = symbol_def(lib_id)
    out = []
    for u in find(s, "symbol"):
        unit = int(u[1].rsplit("_", 2)[-2])
        for p in find(u, "pin"):
            at = find1(p, "at")
            out.append((unit, find1(p, "number")[1], find1(p, "name")[1], float(at[1]), float(at[2]), str(p[1]),
                        float(at[3]) if len(at) > 3 else 0.0))
    return out


if __name__ == "__main__":
    import sys
    for lid in sys.argv[1:]:
        print(lid)
        s = symbol_def(lid)
        for p in find(s, "property"):
            if p[1] in ("Footprint", "Datasheet", "Description"):
                print(f"   {p[1]}: {p[2]}")
        for u, n, name, x, y, t, _a in sorted(pins(lid), key=lambda r: (r[0], r[1].zfill(3))):
            print(f"   unit {u}  pin {n:>3} {name:<10} {t:<14} ({x:g}, {y:g})")
