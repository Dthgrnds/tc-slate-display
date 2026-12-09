"""Makes the JLCPCB order files in fab/ from the routed board:

  fab/tc_slate_gerbers.zip  - Gerbers + drill files (upload first, "Add gerber file")
  fab/tc_slate_bom.csv      - parts JLC solders, with LCSC numbers (PCB Assembly -> BOM)
  fab/tc_slate_cpl.csv      - position and rotation of those parts (PCB Assembly -> CPL)

Only parts with Assembly "JLC" in hw/design.py go into BOM and CPL. Everything else is
soldered by hand. Run after gen_pcb.py + route_pcb.py + DRC:
  python3 tools/make_jlc.py
"""
import csv
import io
import subprocess
import sys
import zipfile
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "hw"))
import design  # noqa: E402

KICAD_CLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
PCB = ROOT / "hw" / "tc_slate.kicad_pcb"
BUILD = ROOT / "build" / "fab"
FAB = ROOT / "fab"
LAYERS = "F.Cu,B.Cu,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts,F.Paste"


def run(*args):
    r = subprocess.run([KICAD_CLI, *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"kicad-cli {args[0]} {args[1]} failed:\n{r.stdout}\n{r.stderr}")


def main():
    BUILD.mkdir(parents=True, exist_ok=True)
    FAB.mkdir(exist_ok=True)
    for f in BUILD.iterdir():
        f.unlink()

    jlc = OrderedDict((ref, v) for ref, v in design.PARTS.items() if v[3] == "JLC")
    missing = [r for r in jlc if not design.LCSC.get(r)]
    if missing:
        raise SystemExit(f"No LCSC number for {missing}")

    # Gerbers + drill
    run("pcb", "export", "gerbers", "-l", LAYERS, "--no-x2", "--subtract-soldermask", "-o", f"{BUILD}/", str(PCB))
    run("pcb", "export", "drill", "--format", "excellon", "--excellon-units", "mm", "--excellon-separate-th",
        "--excellon-zeros-format", "decimal", "-o", f"{BUILD}/", str(PCB))
    zpath = FAB / "tc_slate_gerbers.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(BUILD.iterdir()):
            if f.suffix in (".gtl", ".gbl", ".gto", ".gbo", ".gts", ".gbs", ".gm1", ".gtp", ".drl"):
                z.write(f, f.name)
    names = zipfile.ZipFile(zpath).namelist()

    # Positions from KiCad (footprint origin = part centre for these library footprints)
    pos_file = BUILD / "pos.csv"
    run("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "front", "-o", str(pos_file), str(PCB))
    pos = {row["Ref"]: row for row in csv.DictReader(io.StringIO(pos_file.read_text()))}
    not_placed = [r for r in jlc if r not in pos]
    if not_placed:
        raise SystemExit(f"Not in the position file: {not_placed}")

    with open(FAB / "tc_slate_cpl.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for ref in jlc:
            p = pos[ref]
            w.writerow([ref, f"{float(p['PosX']):.4f}mm", f"{float(p['PosY']):.4f}mm", "Top",
                        f"{float(p['Rot']) % 360:.1f}"])

    # BOM grouped by LCSC number
    groups = OrderedDict()
    for ref, (lib_id, value, fp, asm, _pos) in jlc.items():
        key = design.LCSC[ref]
        g = groups.setdefault(key, {"value": value, "fp": fp.split(":")[1], "refs": []})
        g["refs"].append(ref)
    with open(FAB / "tc_slate_bom.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for lcsc, g in groups.items():
            w.writerow([g["value"], ",".join(g["refs"]), g["fp"], lcsc])

    hand = [r for r, v in design.PARTS.items() if v[3] == "hand"]
    print(f"{zpath.relative_to(ROOT)}: {len(names)} files ({', '.join(names)})")
    print(f"fab/tc_slate_bom.csv: {len(groups)} lines, {len(jlc)} parts soldered by JLC")
    print(f"fab/tc_slate_cpl.csv: {len(jlc)} placements")
    print(f"Hand soldered (not in BOM): {', '.join(hand)}")


if __name__ == "__main__":
    main()
