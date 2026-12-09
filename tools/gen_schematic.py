"""Generates hw/tc_slate.kicad_sch from hw/design.py.

Every connected pin gets a short wire stub with a net label (or a power symbol for
power nets) at its end, so nothing depends on wire routing on the sheet: you can
move symbols around in KiCad afterwards. Unused pins get a no-connect flag.
UUIDs are derived from names, so regenerating gives a stable file (clean git diffs,
and the PCB keeps its link to the symbols).

Run: python3 tools/gen_schematic.py
"""
import json
import math
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "hw"))
import sexpr  # noqa: E402
from sexpr import Sym as S  # noqa: E402
import design  # noqa: E402

PROJECT = "tc_slate"
OUT = ROOT / "hw" / f"{PROJECT}.kicad_sch"
NS = uuid.UUID("6f1c2a52-6a8e-4c1e-9a64-1f6e1b1d7c00")
STUB = 2.54


def uid(*parts):
    return str(uuid.uuid5(NS, "/".join(str(p) for p in parts)))


ROOT_UUID = uid("root")


def r2(v):
    return round(v + 0.0, 2)


def effects(hide=False, justify=None, size=1.27):
    e = [S("effects"), [S("font"), [S("size"), size, size]]]
    if justify:
        e.append([S("justify")] + [S(j) for j in justify])
    if hide:
        e.append([S("hide"), S("yes")])
    return e


def prop(name, value, x, y, hide=False, justify=None, angle=0):
    return [S("property"), name, value, [S("at"), r2(x), r2(y), angle], effects(hide, justify)]


def net_of():
    m = {}
    for net, nodes in design.NETS.items():
        for ref, pad in nodes:
            if (ref, pad) in m:
                raise SystemExit(f"{ref}.{pad} is in two nets")
            m[(ref, pad)] = net
    return m


def main():
    pin_net = net_of()
    items = []
    lib_ids = set()
    pwr_count = [0]

    def power_symbol(net, x, y, direction):
        """direction: visual angle (0 right, 90 up, 180 left, 270 down) the symbol body should point."""
        lib_id = f"power:{net}"
        lib_ids.add(lib_id)
        body_down = net == "GND"
        rot = (direction - (270 if body_down else 90)) % 360
        pwr_count[0] += 1
        ref = f"#PWR{pwr_count[0]:03d}"
        # Text a little beyond the symbol body, in the body direction.
        tx = x + 5.08 * math.cos(math.radians(direction))
        ty = y - 5.08 * math.sin(math.radians(direction))
        items.append([
            S("symbol"), [S("lib_id"), lib_id], [S("at"), r2(x), r2(y), rot], [S("unit"), 1],
            [S("exclude_from_sim"), S("no")], [S("in_bom"), S("yes")], [S("on_board"), S("yes")], [S("dnp"), S("no")],
            [S("uuid"), uid("pwr", ref)],
            prop("Reference", ref, x, y, hide=True),
            prop("Value", net, tx, ty),
            prop("Footprint", "", x, y, hide=True),
            prop("Datasheet", "", x, y, hide=True),
            [S("pin"), "1", [S("uuid"), uid("pwr", ref, "1")]],
            [S("instances"), [S("project"), PROJECT, [S("path"), f"/{ROOT_UUID}", [S("reference"), ref], [S("unit"), 1]]]],
        ])
        return ref

    def wire(x1, y1, x2, y2):
        items.append([S("wire"), [S("pts"), [S("xy"), r2(x1), r2(y1)], [S("xy"), r2(x2), r2(y2)]],
                      [S("stroke"), [S("width"), 0], [S("type"), S("default")]], [S("uuid"), uid("w", x1, y1, x2, y2)]])

    def global_label(net, x, y, direction):
        just = ["left"] if direction in (0, 90) else ["right"]
        items.append([S("global_label"), net, [S("shape"), S("passive")], [S("at"), r2(x), r2(y), direction],
                      [S("fields_autoplaced"), S("yes")], effects(justify=just), [S("uuid"), uid("glbl", net, x, y)],
                      [S("property"), "Intersheetrefs", "${INTERSHEET_REFS}", [S("at"), r2(x), r2(y), 0],
                       effects(hide=True)]])

    def label(net, x, y, direction):
        just = ["left", "bottom"] if direction in (0, 90) else ["right", "bottom"]
        ang = {0: 0, 90: 90, 180: 180, 270: 270}[direction]
        items.append([S("label"), net, [S("at"), r2(x), r2(y), ang], [S("fields_autoplaced"), S("yes")],
                      effects(justify=just), [S("uuid"), uid("lbl", net, x, y)]])

    used_pins = set()
    for ref, (lib_id, value, fp, assembly, pos) in design.PARTS.items():
        lib_ids.add(lib_id)
        pins = sexpr.pins(lib_id)
        units = sorted({p[0] for p in pins if p[0] != 0}) or [1]
        positions = pos if isinstance(pos, dict) else {1: pos}
        if set(positions) != set(units):
            raise SystemExit(f"{ref}: positions for units {sorted(positions)}, symbol has units {units}")
        for unit, (X, Y) in positions.items():
            upins = [p for p in pins if p[0] in (0, unit)]
            maxx = max([abs(p[3]) for p in upins] + [1.27])
            maxy = max([abs(p[4]) for p in upins] + [2.54])
            dirs = {int((p[6] + 180) % 360) for p in upins}
            # Put reference/value on a side without pins: right, above, left; else top-right corner.
            if 0 not in dirs:
                refpos = (X + maxx + 2.54, Y - 1.27, ["left"])
                valpos = (X + maxx + 2.54, Y + 1.27, ["left"])
            elif 90 not in dirs:
                refpos = (X, Y - maxy - 6.35, None)
                valpos = (X, Y - maxy - 3.81, None)
            elif 180 not in dirs:
                refpos = (X - maxx - 2.54, Y - 1.27, ["right"])
                valpos = (X - maxx - 2.54, Y + 1.27, ["right"])
            else:
                refpos = (X + maxx + 1.27, Y - maxy - 3.81, ["left"])
                valpos = (X + maxx + 1.27, Y - maxy - 1.27, ["left"])
            sym = [
                S("symbol"), [S("lib_id"), lib_id], [S("at"), r2(X), r2(Y), 0], [S("unit"), unit],
                [S("exclude_from_sim"), S("no")],
                [S("in_bom"), S("no") if assembly == "none" else S("yes")],
                [S("on_board"), S("yes")], [S("dnp"), S("no")],
                [S("uuid"), uid("sym", ref, unit)],
                prop("Reference", ref, refpos[0], refpos[1], justify=refpos[2]),
                prop("Value", value, valpos[0], valpos[1], justify=valpos[2]),
                prop("Footprint", fp, X, Y, hide=True),
                prop("Datasheet", "", X, Y, hide=True),
                prop("Assembly", assembly, X, Y, hide=True),
                prop("LCSC", design.LCSC.get(ref, ""), X, Y, hide=True),
            ]
            for p in upins:
                sym.append([S("pin"), p[1], [S("uuid"), uid("pin", ref, p[1])]])
            sym.append([S("instances"), [S("project"), PROJECT,
                        [S("path"), f"/{ROOT_UUID}", [S("reference"), ref], [S("unit"), unit]]]])
            items.append(sym)

            done_points = set()
            for unit_, num, name, px, py, ptype, ang in upins:
                x, y = X + px, Y - py
                key = (ref, num)
                used_pins.add(key)
                net = pin_net.get(key)
                if (r2(x), r2(y)) in done_points:
                    continue                 # stacked pins (USB-C VBUS/GND): one stub is enough
                if net is None:
                    if key not in design.INTENTIONAL_NC:
                        raise SystemExit(f"{ref}.{num} ({name}) is not connected and not in INTENTIONAL_NC")
                    items.append([S("no_connect"), [S("at"), r2(x), r2(y)], [S("uuid"), uid("nc", ref, num)]])
                    done_points.add((r2(x), r2(y)))
                    continue
                out = int((ang + 180) % 360)
                ex = x + STUB * math.cos(math.radians(out))
                ey = y - STUB * math.sin(math.radians(out))
                wire(x, y, ex, ey)
                packed = out in (0, 180) and any(
                    abs(q[3] - px) < 0.01 and abs(abs(q[4] - py) - 2.54) < 0.01 and (ref, q[1]) in pin_net
                    for q in upins)
                if net in design.POWER_NETS and packed:
                    global_label(net, ex, ey, out)
                elif net in design.POWER_NETS:
                    power_symbol(net, ex, ey, out)
                else:
                    label(net, ex, ey, out)
                done_points.add((r2(x), r2(y)))

    missing = set(pin_net) - used_pins
    if missing:
        raise SystemExit(f"Pins in NETS that the symbols do not have: {sorted(missing)}")

    # PWR_FLAGs: power symbol at P pointing away, flag 2.54 mm away pointing the other way.
    lib_ids.add("power:PWR_FLAG")
    for i, (net, (x, y)) in enumerate(design.PWR_FLAGS.items(), 1):
        down = net == "GND"
        fy = y - STUB if down else y + STUB
        wire(x, y, x, fy)
        power_symbol(net, x, y, 270 if down else 90)
        ref = f"#FLG{i:02d}"
        items.append([
            S("symbol"), [S("lib_id"), "power:PWR_FLAG"], [S("at"), r2(x), r2(fy), 0 if down else 180], [S("unit"), 1],
            [S("exclude_from_sim"), S("no")], [S("in_bom"), S("yes")], [S("on_board"), S("yes")], [S("dnp"), S("no")],
            [S("uuid"), uid("flag", ref)],
            prop("Reference", ref, x, fy, hide=True),
            prop("Value", "PWR_FLAG", x + 1.27, fy - 3.81 if down else fy + 3.81, justify=["left"]),
            prop("Footprint", "", x, fy, hide=True),
            prop("Datasheet", "", x, fy, hide=True),
            [S("pin"), "1", [S("uuid"), uid("flag", ref, "1")]],
            [S("instances"), [S("project"), PROJECT, [S("path"), f"/{ROOT_UUID}", [S("reference"), ref], [S("unit"), 1]]]],
        ])

    notes = [
        "TC slate display - PCB v1 carrier board. GENERATED by tools/gen_schematic.py from hw/design.py:",
        "edit design.py and regenerate; edits made here are overwritten. Moving symbols is fine but is lost too.",
    ]
    for i, t in enumerate(notes):
        items.append([S("text"), t, [S("exclude_from_sim"), S("no")], [S("at"), 25.4, r2(20.32 + i * 3.81), 0],
                      effects(justify=["left", "bottom"], size=1.524), [S("uuid"), uid("note", i)]])

    sch = [
        S("kicad_sch"), [S("version"), 20250114], [S("generator"), "tcslate_gen"], [S("generator_version"), "9.0"],
        [S("uuid"), ROOT_UUID], [S("paper"), "A3"],
        [S("title_block"), [S("title"), "TC slate display - carrier board"], [S("rev"), "v1"]],
        [S("lib_symbols")] + [sexpr.symbol_def(l) for l in sorted(lib_ids)],
    ] + items + [
        [S("sheet_instances"), [S("path"), "/", [S("page"), "1"]]],
        [S("embedded_fonts"), S("no")],
    ]
    OUT.write_text(sexpr.dump(sch) + "\n")

    pro = OUT.with_suffix(".kicad_pro")
    if not pro.exists():
        pro.write_text(json.dumps({"meta": {"filename": pro.name, "version": 3}}, indent=2) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}  ({len(design.PARTS)} parts, {len(design.NETS)} nets)")


if __name__ == "__main__":
    main()
