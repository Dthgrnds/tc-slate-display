"""PCB v1 placement - first proposal, all values in mm, KiCad coordinates (y down).

Board 95 x 55 mm, top-left corner at (100, 100). Assumed, not from the slate:
change BOARD and the positions when the real outline from Fusion is known.
Rotation in degrees, counter-clockwise as in KiCad. All SMD parts on the top side.
"""

BOARD = (100.0, 100.0, 195.0, 155.0)      # x1, y1, x2, y2
CORNER_RADIUS = 2.0

# ref: (x, y, rotation)
PLACE = {
    # Left edge: power in (USB-C) and TC in (jack), both opening to the left.
    "J2": (102.825, 113.0, 270),   # footprint "PCB Edge" at +2.825 mm -> on x = 100
    "J1": (104.5, 135.0, 270),     # footprint has its own Edge.Cuts notch at +4.5 mm -> on x = 100
    "F1": (112.0, 110.0, 0),
    "R7": (112.0, 114.5, 0),
    "R8": (112.0, 118.5, 0),
    "C4": (119.5, 112.0, 0),
    # Analog chain, left to right: jumper, series R, coupling C, bias/clamp, comparator.
    "JP1": (116.5, 135.0, 90),     # pad 1 (tip) towards J1 T, pad 3 (ring) towards J1 R
    "R6": (120.5, 135.0, 0),
    "C1": (124.5, 135.0, 0),
    "R3": (128.0, 138.5, 90),
    "D1": (128.0, 143.5, 0),
    "R1": (131.0, 125.0, 90),
    "R2": (131.0, 129.5, 90),
    "C2": (127.5, 129.5, 90),
    "U1": (138.0, 134.0, 0),
    "R4": (138.0, 140.0, 0),
    "R5": (145.0, 128.0, 90),
    "C3": (144.5, 132.5, 90),      # next to U1 pin 8
    # Nano top right, USB to the right edge for programming.
    "A1": (153.8, 125.0, 90),
    "J3": (188.0, 131.0, 0),
    "RV1": (165.0, 136.0, 0),
    # Clapper Hall sensor at the top edge, middle (the board edge that faces the clapper stick).
    # The sensor reacts to a magnet in front of or behind the board, over the U2 mark.
    "U2": (150.0, 103.5, 180),
    "C5": (154.0, 104.5, 90),      # VCC bypass next to U2
    "R9": (157.5, 104.5, 90),      # pull-up on OUT
    # Test points along the bottom, mounting holes in the corners.
    "TP1": (118.0, 150.0, 0),
    "TP2": (124.0, 150.0, 0),
    "TP3": (130.0, 150.0, 0),
    "TP4": (136.0, 150.0, 0),
    "TP5": (142.0, 150.0, 0),
    "H1": (104.0, 104.0, 0),
    "H2": (191.0, 104.0, 0),
    "H3": (104.0, 151.0, 0),
    "H4": (191.0, 151.0, 0),
}

# Gaps in the straight outline where a footprint brings its own Edge.Cuts (J1's notch).
EDGE_GAPS_LEFT = [(128.5, 141.5)]          # y ranges on x = BOARD[0]
