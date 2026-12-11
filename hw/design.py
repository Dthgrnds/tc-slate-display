"""PCB v1 (carrier board) - the single source for parts and connections.

Transcribed pin by pin from CLAUDE.md "Nätlista (avsedd)". Pin numbers are the
footprint pad numbers, checked against the datasheets:
  LM393 (TI SLCS005): 1=1OUT 2=1IN- 3=1IN+ 4=GND 5=2IN+ 6=2IN- 7=2OUT 8=VCC
  BAV99 (onsemi BAV99LT1/D): 1=anode, 2=cathode, 3=cathode/anode (middle)
  USB-C 6P (GCT USB4125): A5=CC1 B5=CC2 A9/B9=VBUS A12/B12=GND SHELL=GND
  3.5 mm jack (CUI/Same Sky SJ1-3523N): pads S=sleeve T=tip R=ring
  DRV5033 SOT-23 (TI SLIS152): 1=VCC 2=OUT 3=GND, senses the field through the package top
  Arduino Nano (KiCad symbol/footprint Module:Arduino_Nano):
    4,29=GND 5=D2 11=D8 13=D10 14=D11 16=D13 19=A0 27=+5V

gen_schematic.py draws the schematic from this file, check_netlist.py checks
KiCad's exported netlist against it.
"""

R0805 = "Resistor_SMD:R_0805_2012Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"

# ref: (lib_id, value, footprint, assembly, position (x, y) in mm on the A3 sheet)
# assembly: "JLC" = JLC Economic PCBA (top side), "hand" = soldered by you, "none" = not a part
PARTS = {
    # --- Power in -----------------------------------------------------------------
    "J2":  ("Connector:USB_C_Receptacle_PowerOnly_6P", "USB-C power only",
            "Connector_USB:USB_C_Receptacle_GCT_USB4125-xx-x_6P_TopMnt_Horizontal", "JLC", (40.64, 71.12)),
    "F1":  ("Device:Polyfuse", "PTC 1.5A hold", "Fuse:Fuse_1206_3216Metric", "JLC", (86.36, 55.88)),
    "R7":  ("Device:R", "5.1k", R0805, "JLC", (76.2, 88.9)),
    "R8":  ("Device:R", "5.1k", R0805, "JLC", (88.9, 88.9)),
    "C4":  ("Device:C_Polarized", "470uF >=10V", "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", "hand", (114.3, 66.04)),
    # --- TC input + comparator ---------------------------------------------------------
    "J1":  ("Connector_Audio:AudioJack3", "TC in 3.5mm TRS",
            "Connector_Audio:Jack_3.5mm_CUI_SJ1-3523N_Horizontal", "hand", (38.1, 147.32)),
    "JP1": ("Jumper:SolderJumper_3_Open", "TC tip/ring",
            "Jumper:SolderJumper-3_P1.3mm_Open_RoundedPad1.0x1.5mm", "none", (78.74, 147.32)),
    "R6":  ("Device:R", "1k", R0805, "JLC", (99.06, 139.7)),
    "C1":  ("Device:C", "1uF X7R", C0805, "JLC", (116.84, 139.7)),
    "R1":  ("Device:R", "10k", R0805, "JLC", (137.16, 116.84)),
    "R2":  ("Device:R", "10k", R0805, "JLC", (137.16, 134.62)),
    "C2":  ("Device:C", "10uF", C0805, "JLC", (152.4, 134.62)),
    "R3":  ("Device:R", "100k", R0805, "JLC", (127.0, 157.48)),
    "D1":  ("Diode:BAV99", "BAV99", "Package_TO_SOT_SMD:SOT-23", "JLC", (137.16, 180.34)),
    "R4":  ("Device:R", "2.2M", R0805, "JLC", (190.5, 172.72)),
    "R5":  ("Device:R", "10k", R0805, "JLC", (205.74, 134.62)),
    "C3":  ("Device:C", "100nF", C0805, "JLC", (231.14, 205.74)),
    "U1":  ("Comparator:LM393", "LM393", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "JLC",
            {1: (180.34, 149.86), 2: (180.34, 205.74), 3: (210.82, 205.74)}),
    # --- MCU, display, brightness ----------------------------------------------------------
    "A1":  ("MCU_Module:Arduino_Nano_v3.x", "Arduino Nano", "Module:Arduino_Nano", "hand", (299.72, 129.54)),
    "J3":  ("Connector_Generic:Conn_01x05", "DISP1 VCC GND DIN CS CLK",
            "Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical", "hand", (373.38, 116.84)),
    "RV1": ("Device:R_Potentiometer", "10k lin", "Potentiometer_THT:Potentiometer_Alps_RK09K_Single_Vertical",
            "hand", (373.38, 162.56)),
    # --- Clapper sensor: Hall switch on the board, at the top edge. Omnipolar, open drain,
    #     output low while a magnet (either pole) faces the top of the package. ----------------
    "U2":  ("Sensor_Magnetic:DRV5033FAxDBZ", "DRV5033FAQDBZR",
            "Package_TO_SOT_SMD:SOT-23", "JLC", (373.38, 203.2)),
    "R9":  ("Device:R", "10k", R0805, "JLC", (350.52, 187.96)),
    "C5":  ("Device:C", "100nF", C0805, "JLC", (350.52, 223.52)),
    # --- Test points, mounting -------------------------------------------------------------
    "TP1": ("Connector:TestPoint", "+5V", "TestPoint:TestPoint_Pad_D1.5mm", "none", (264.16, 218.44)),
    "TP2": ("Connector:TestPoint", "REF", "TestPoint:TestPoint_Pad_D1.5mm", "none", (281.94, 218.44)),
    "TP3": ("Connector:TestPoint", "CMP_IN", "TestPoint:TestPoint_Pad_D1.5mm", "none", (299.72, 218.44)),
    "TP4": ("Connector:TestPoint", "LTC_DIG", "TestPoint:TestPoint_Pad_D1.5mm", "none", (317.5, 218.44)),
    "TP5": ("Connector:TestPoint", "GND", "TestPoint:TestPoint_Pad_D1.5mm", "none", (335.28, 218.44)),
    "H1":  ("Mechanical:MountingHole", "M3", "MountingHole:MountingHole_3.2mm_M3", "none", (264.16, 248.92)),
    "H2":  ("Mechanical:MountingHole", "M3", "MountingHole:MountingHole_3.2mm_M3", "none", (281.94, 248.92)),
    "H3":  ("Mechanical:MountingHole", "M3", "MountingHole:MountingHole_3.2mm_M3", "none", (299.72, 248.92)),
    "H4":  ("Mechanical:MountingHole", "M3", "MountingHole:MountingHole_3.2mm_M3", "none", (317.5, 248.92)),
}

# net: [(ref, pad)]
NETS = {
    "VBUS":     [("J2", "A9"), ("J2", "B9"), ("F1", "1")],
    "+5V":      [("F1", "2"), ("A1", "27"), ("U1", "8"), ("R1", "1"), ("R5", "1"), ("C3", "1"),
                 ("C4", "1"), ("D1", "2"), ("RV1", "1"), ("J3", "1"), ("TP1", "1"),
                 ("U2", "1"), ("R9", "1"), ("C5", "1")],
    "GND":      [("J2", "A12"), ("J2", "B12"), ("J2", "SH"), ("R7", "2"), ("R8", "2"), ("J1", "S"),
                 ("U1", "4"), ("U1", "5"), ("U1", "6"), ("R2", "2"), ("C2", "2"), ("C3", "2"),
                 ("C4", "2"), ("D1", "1"), ("RV1", "3"), ("A1", "4"), ("A1", "29"), ("J3", "2"),
                 ("TP5", "1"), ("U2", "3"), ("C5", "2")],
    "CC1":      [("J2", "A5"), ("R7", "1")],
    "CC2":      [("J2", "B5"), ("R8", "1")],
    "TC_SEL":   [("JP1", "2"), ("R6", "1")],
    "J1_TIP":   [("J1", "T"), ("JP1", "1")],
    "J1_RING":  [("J1", "R"), ("JP1", "3")],
    "TC_SER":   [("R6", "2"), ("C1", "1")],
    "REF":      [("R1", "2"), ("R2", "1"), ("C2", "1"), ("U1", "2"), ("R3", "1"), ("TP2", "1")],
    "CMP_IN":   [("C1", "2"), ("R3", "2"), ("R4", "1"), ("U1", "3"), ("D1", "3"), ("TP3", "1")],
    "LTC_DIG":  [("U1", "1"), ("R4", "2"), ("R5", "2"), ("A1", "11"), ("TP4", "1")],
    "DISP_DIN": [("A1", "14"), ("J3", "3")],
    "DISP_CLK": [("A1", "16"), ("J3", "5")],
    "DISP_CS":  [("A1", "13"), ("J3", "4")],
    "BRIGHT":   [("RV1", "2"), ("A1", "19")],
    "CLAP":     [("U2", "2"), ("R9", "2"), ("A1", "5")],      # A1 pad 5 = D2 (INT0)

}

POWER_NETS = {"VBUS", "+5V", "GND"}       # drawn with power symbols
PWR_FLAGS = {"VBUS": (152.4, 38.1), "GND": (172.72, 38.1)}   # ERC: these nets are driven from outside

# Every pin not in NETS gets a no-connect flag. These are intentional (checked by check_netlist.py).
INTENTIONAL_NC = {("U1", "7")} | {("A1", str(n)) for n in range(1, 31)} - {
    ("A1", p) for net in NETS.values() for r, p in net if r == "A1"}

# LCSC part numbers for the parts JLC assembles (Assembly "JLC"). Checked 2026-12-09 against
# JLC's part pages and the jlcparts catalogue mirror (basic/extended class, stock).
# Basic = no extra fee. Preferred = extended with the fee waived in Economic assembly.
# Extended = about 3 USD setup fee per unique part.
LCSC = {
    "R1": "C17414", "R2": "C17414", "R5": "C17414",   # 10k 1% 0805 UNI-ROYAL           Basic
    "R3": "C149504",                                 # 100k 1% 0805 UNI-ROYAL          Basic
    "R4": "C26113",                                  # 2.2M 1% 0805 UNI-ROYAL          Preferred
    "R6": "C17513",                                  # 1k 1% 0805 UNI-ROYAL            Basic
    "R9": "C17414",                                  # 10k 1% 0805 UNI-ROYAL           Basic
    "R7": "C27834", "R8": "C27834",                  # 5.1k 1% 0805 UNI-ROYAL          Basic
    "C1": "C28323",                                  # 1uF 50V X7R 0805 Samsung        Basic
    "C2": "C15850",                                  # 10uF 25V X5R 0805 Samsung       Basic
    "C3": "C49678", "C5": "C49678",                  # 100nF 50V X7R 0805 Yageo        Basic
    "D1": "C2500",                                   # BAV99,215 Nexperia SOT-23       Basic
    "U1": "C7955",                                   # LM393DR2G onsemi SOIC-8         Basic
    "F1": "C883133",                                 # BSMD1206-150-16V, 1.5A hold     Extended
    "U2": "C2869057",                                # DRV5033FAQDBZR TI SOT-23        Extended
    "J2": "C3151650",                                # GCT USB4125-GF-A                Extended (low stock)
}
