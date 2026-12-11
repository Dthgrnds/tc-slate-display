# TC slate display

A display for a film slate that shows SMPTE timecode (LTC) from a **Deity TC-1** mounted on the slate.
The TC-1 syncs wirelessly from a master box. This board only reads its timecode and displays it.
It does not generate timecode.

Arduino Nano + LM393 comparator input stage + 2 × MAX7219 LED matrix modules (FC-16, 8 × 32 px total).
A Hall sensor on the board (top edge, under the clapper stick) freezes the timecode at the clap; the display turns off after the clapper has been closed for 5 s.

![Top of the board](review/pcb_top_3d.png)

## Status

| Part | State |
|---|---|
| Firmware | Compiles. The decoder passes a host test (24 / 25 / 29.97 DF / 30 fps, jitter, ±10 % speed, noise). **Not yet run on hardware.** |
| Schematic | Done. KiCad ERC clean, netlist checked pin by pin against the datasheets. |
| PCB v1 | Placed and autorouted, KiCad DRC clean. **Board size (95 × 55 mm) and connector positions are placeholders.** |
| Parts (LCSC/JLC numbers), Gerbers | Not done yet. |

## For reviewers: start here

Everything is in [`review/`](review/), no KiCad needed. A short explanation of the circuit in Swedish: [`review/KRETSEN.md`](review/KRETSEN.md).

- [`tc_slate_schematic.pdf`](review/tc_slate_schematic.pdf): the circuit
- [`tc_slate_pcb_layers.pdf`](review/tc_slate_pcb_layers.pdf): top copper, top silkscreen, bottom copper
- [`pcb_top_3d.png`](review/pcb_top_3d.png), [`pcb_bottom_3d.png`](review/pcb_bottom_3d.png): 3D views
- [`netlist.md`](review/netlist.md): every connection, pin by pin
- [`drc_report.txt`](review/drc_report.txt): KiCad design rule check (only expected silkscreen-at-edge warnings)

Questions I'd especially like checked:

1. **Input stage** (J1 → JP1 → R6 → C1 → comparator U1): AC coupling, 2.5 V bias, BAV99 clamp after C1, hysteresis with R4 = 2.2 MΩ. The TC-1's output level and whether timecode is on the tip or the ring are **not verified**, so JP1 selects tip or ring.
2. **Power**: USB-C power only (5.1 kΩ on CC1/CC2), PTC fuse, 470 µF bulk capacitor. The displays can draw about 1 A, so VBUS and +5V are 0.6 mm traces. Is anything missing?
3. **Layout**: placement and grounding (GND pour on both layers), anything that would cause trouble at JLCPCB.

Open an issue or comment directly on a file or commit.

## Layout of the repo

| Path | What |
|---|---|
| `firmware/tc_display/` | Arduino sketch. `ltc_decoder.h` is the LTC decoder (Timer1 input capture on D8). |
| `firmware/test/ltc_test.cpp` | Host test for the decoder: `c++ -std=c++17 ltc_test.cpp && ./a.out` |
| `hw/design.py` | **Source of the schematic**: parts, footprints and the netlist pin by pin |
| `hw/layout.py` | Placement of the parts on the board |
| `hw/tc_slate.kicad_*` | KiCad 10 project (generated, so don't edit by hand) |
| `tools/` | Scripts that generate the schematic and board, route them with Freerouting and check the netlist |
| `CLAUDE.md` | Full project notes (in Swedish): design decisions, rules, open questions |

The schematic and board are generated from `design.py` and `layout.py`. Edits made in KiCad are overwritten on the next build. The build steps are in `CLAUDE.md`.

## Firmware

```
arduino-cli lib install MD_MAX72XX
arduino-cli compile --fqbn arduino:avr:nano:cpu=atmega328old firmware/tc_display
```

When programming: plug the power bank into the board's USB-C **before** connecting USB to the Nano.
Otherwise the Nano tries to power the displays over USB.
