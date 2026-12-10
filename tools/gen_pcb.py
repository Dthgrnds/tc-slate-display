"""Builds hw/tc_slate.kicad_pcb from hw/design.py (parts, nets) and hw/layout.py (placement).

Places footprints, assigns nets, draws the outline, adds GND zones on both layers and
JLC-friendly design rules. Does NOT route: routing is a separate step.
Overwrites the PCB file - any routing in it is lost.

Run with KiCad's Python (it has the pcbnew module):
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 tools/gen_pcb.py
"""
import json
import sys
import uuid
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "hw"))
sys.path.insert(0, str(ROOT / "tools"))
import design  # noqa: E402
import layout  # noqa: E402
import sexpr  # noqa: E402

FP_DIR = Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints")
OUT = ROOT / "hw" / "tc_slate.kicad_pcb"
PRO = ROOT / "hw" / "tc_slate.kicad_pro"
NETLIST = ROOT / "build" / "tc_slate.net"     # exported from the schematic, checked by check_netlist.py

# Design rules. KiCad keeps them in the .kicad_pro file, not in the board.
# JLCPCB standard 2-layer process has margin over these.
RULES = {"min_clearance": 0.2, "min_copper_edge_clearance": 0.3, "min_track_width": 0.2,
         "min_via_diameter": 0.6, "min_via_annular_width": 0.13, "min_through_hole_diameter": 0.3,
         "min_hole_clearance": 0.25, "min_hole_to_hole": 0.25, "min_silk_clearance": 0.0}
NETCLASSES = [
    {"name": "Default", "clearance": 0.2, "track_width": 0.25, "via_diameter": 0.6, "via_drill": 0.3,
     "priority": 2147483647},
    # The LED matrices can draw about 1 A on +5V.
    {"name": "Power", "clearance": 0.2, "track_width": 0.6, "via_diameter": 0.8, "via_drill": 0.4, "priority": 0},
]
NETCLASS_PATTERNS = [{"netclass": "Power", "pattern": n} for n in ("VBUS", "+5V", "GND")]


# THT pads joined solid to the GND plane instead of with spokes: the display traces
# run right past J3 pad 2 on B.Cu and leave room for only one spoke (DRC starved_thermal).
# A small header pin solders fine with a solid joint.
SOLID_PADS = {("J3", "2")}


def write_project_rules():
    pro = json.loads(PRO.read_text()) if PRO.exists() else {}
    pro.setdefault("meta", {"filename": PRO.name, "version": 3})
    pro.setdefault("board", {}).setdefault("design_settings", {}).setdefault("rules", {}).update(RULES)
    pro.setdefault("net_settings", {})["classes"] = NETCLASSES
    pro["net_settings"]["netclass_patterns"] = NETCLASS_PATTERNS
    PRO.write_text(json.dumps(pro, indent=2) + "\n")


def netlist_pads():
    """(ref, pad) -> net name, for every pad in KiCad's exported netlist (incl. unconnected-* nets)."""
    if not NETLIST.exists():
        raise SystemExit(f"{NETLIST} missing - export the netlist first (see CLAUDE.md)")
    n = sexpr.parse(NETLIST.read_text())
    out = {}
    for net in sexpr.find(sexpr.find1(n, "nets"), "net"):
        name = sexpr.find1(net, "name")[1]
        for nd in sexpr.find(net, "node"):
            out[(sexpr.find1(nd, "ref")[1], sexpr.find1(nd, "pin")[1])] = name
    return out
NS = uuid.UUID("6f1c2a52-6a8e-4c1e-9a64-1f6e1b1d7c00")     # same as gen_schematic.py


def uid(*parts):
    return str(uuid.uuid5(NS, "/".join(str(p) for p in parts)))


def mm(v):
    return pcbnew.FromMM(v)


def pt(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def edge_line(board, x1, y1, x2, y2):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pt(x1, y1))
    s.SetEnd(pt(x2, y2))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(mm(0.1))
    board.Add(s)


def edge_arc(board, cx, cy, sx, sy):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC)
    s.SetCenter(pt(cx, cy))
    s.SetStart(pt(sx, sy))
    s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T), True)
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(mm(0.1))
    board.Add(s)


def outline(board):
    x1, y1, x2, y2 = layout.BOARD
    r = layout.CORNER_RADIUS
    # Left edge with gaps (top to bottom)
    y = y1 + r
    for g1, g2 in sorted(layout.EDGE_GAPS_LEFT):
        edge_line(board, x1, y, x1, g1)
        y = g2
    edge_line(board, x1, y, x1, y2 - r)
    edge_line(board, x1 + r, y2, x2 - r, y2)
    edge_line(board, x2, y2 - r, x2, y1 + r)
    edge_line(board, x2 - r, y1, x1 + r, y1)
    # Corners, arcs counter-clockwise on screen = clockwise in KiCad's y-down coordinates
    edge_arc(board, x1 + r, y1 + r, x1, y1 + r)       # top-left: from left edge to top edge
    edge_arc(board, x2 - r, y1 + r, x2 - r, y1)       # top-right
    edge_arc(board, x2 - r, y2 - r, x2, y2 - r)       # bottom-right
    edge_arc(board, x1 + r, y2 - r, x1 + r, y2)       # bottom-left


def zone(board, net, layer, prio):
    x1, y1, x2, y2 = layout.BOARD
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(net)
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(mm(0.3))
    z.SetMinThickness(mm(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)   # solid for SMD (reflowed), spokes for THT (hand soldered)
    z.SetThermalReliefGap(mm(0.3))
    z.SetThermalReliefSpokeWidth(mm(0.4))
    ol = z.Outline()
    ol.NewOutline()
    for x, y in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)):
        ol.Append(mm(x), mm(y))
    z.SetIsFilled(False)
    board.Add(z)
    return z


def main():
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(2)

    ds = board.GetDesignSettings()
    ds.m_MinClearance = mm(RULES["min_clearance"])
    ds.m_TrackMinWidth = mm(RULES["min_track_width"])
    ds.m_ViasMinSize = mm(RULES["min_via_diameter"])
    ds.m_MinThroughDrill = mm(RULES["min_through_hole_diameter"])
    ds.m_CopperEdgeClearance = mm(RULES["min_copper_edge_clearance"])

    write_project_rules()
    pad_net = netlist_pads()
    for (r, p), name in pad_net.items():          # the netlist must agree with design.py
        if name in design.NETS and (r, p) not in design.NETS[name]:
            raise SystemExit(f"netlist and design.py disagree on {r}.{p} - run check_netlist.py")
    nets = {}
    for name in sorted(set(pad_net.values())):
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
        nets[name] = n

    missing_place = set(design.PARTS) - set(layout.PLACE)
    if missing_place:
        raise SystemExit(f"No placement for {sorted(missing_place)}")

    for ref, (lib_id, value, fp_id, assembly, _pos) in design.PARTS.items():
        lib, name = fp_id.split(":")
        fp = pcbnew.FootprintLoad(str(FP_DIR / f"{lib}.pretty"), name)
        if fp is None:
            raise SystemExit(f"{ref}: footprint {fp_id} not found")
        fp.SetFPIDAsString(fp_id)
        fp.SetReference(ref)
        fp.SetValue(value)
        fp.Value().SetVisible(False)
        if ref.startswith("H"):                    # mounting holes need no label
            fp.Reference().SetVisible(False)
        fp.SetPath(pcbnew.KIID_PATH(f"/{uid('sym', ref, 1)}"))
        x, y, rot = layout.PLACE[ref]
        board.Add(fp)
        fp.SetPosition(pt(x, y))
        fp.SetOrientationDegrees(rot)
        fp.SetField("Assembly", assembly)
        fp.SetField("LCSC", design.LCSC.get(ref, ""))
        for f in fp.GetFields():
            if f.GetName() in ("Assembly", "LCSC"):
                f.SetVisible(False)
        fp.SetExcludedFromBOM(assembly == "none")
        fp.SetExcludedFromPosFiles(assembly == "none")
        for pad in fp.Pads():
            n = pad_net.get((ref, pad.GetNumber()))
            if n:
                pad.SetNet(nets[n])
            if (ref, pad.GetNumber()) in SOLID_PADS:
                pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)

    outline(board)
    zone(board, nets["GND"], pcbnew.B_Cu, 0)
    zone(board, nets["GND"], pcbnew.F_Cu, 0)

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(str(OUT))
    print(f"wrote {OUT.relative_to(ROOT)}: {len(design.PARTS)} footprints, {len(design.NETS)} nets")


if __name__ == "__main__":
    main()
