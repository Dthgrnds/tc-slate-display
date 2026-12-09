"""Routes hw/tc_slate.kicad_pcb with Freerouting and writes the result back into the board.

Steps: load the board (with the rules and net classes from tc_slate.kicad_pro), export
Specctra DSN, run Freerouting headless (no GUI, analytics off), import the session,
refill the GND zones, save.

Run with KiCad's Python after gen_pcb.py:
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 tools/route_pcb.py
"""
import os
import subprocess
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent.parent
PCB = ROOT / "hw" / "tc_slate.kicad_pcb"
DSN = ROOT / "build" / "tc_slate.dsn"
SES = ROOT / "build" / "tc_slate.ses"
JAVA = "/opt/homebrew/opt/openjdk/bin/java"
JAR = Path.home() / ".local/share/freerouting/freerouting-2.6.0.jar"
PASSES = int(os.environ.get("ROUTE_PASSES", "100"))


def main():
    board = pcbnew.LoadBoard(str(PCB))
    DSN.parent.mkdir(exist_ok=True)
    if not pcbnew.ExportSpecctraDSN(board, str(DSN)):
        raise SystemExit("DSN export failed")
    if SES.exists():
        SES.unlink()

    env = dict(os.environ,
               FREEROUTING__USAGE_AND_DIAGNOSTIC_DATA__DISABLE_ANALYTICS="true",
               FREEROUTING__GUI__ENABLED="false")
    cmd = [JAVA, "-jar", str(JAR), "-de", str(DSN), "-do", str(SES), "-mp", str(PASSES),
           "--gui.enabled=false", "--usage_and_diagnostic_data.disable_analytics=true"]
    print(" ".join(cmd))
    r = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=1800)
    log = (r.stdout + r.stderr).splitlines()
    print("\n".join(l for l in log if any(k in l.lower() for k in
                                          ("unrouted", "incomplete", "completed", "error", "warn", "pass #", "score")))[-3000:])
    if not SES.exists():
        raise SystemExit("Freerouting wrote no session file")

    if not pcbnew.ImportSpecctraSES(board, str(SES)):
        raise SystemExit("SES import failed")
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(str(PCB))
    tracks = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK"]
    vias = [t for t in board.GetTracks() if t.GetClass() == "PCB_VIA"]
    print(f"saved {PCB.name}: {len(tracks)} track segments, {len(vias)} vias")


if __name__ == "__main__":
    main()
