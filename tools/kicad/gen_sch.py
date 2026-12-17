"""Generate the KiCad 10 schematic of the inverting buck-boost (Kelompok 2 PSEA)
from ltspice/02_komponen_nyata.asc.  Usage: python gen_sch.py <output_dir>"""
import os
import sys

import projlib
from schlib import Schematic

OUT = sys.argv[1]
PROJECT = "inverting_buck_boost_kel2"
L = projlib.LIB

FP = {
    "R":     L + ":R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal_Pad2.2mm",
    "R05W":  L + ":R_Axial_DIN0309_L9.0mm_D3.2mm_P12.70mm_Horizontal_Pad2.2mm",
    "D35":   L + ":D_DO-35_SOD27_P7.62mm_Horizontal_Pad2.2mm",
    "DIP14": L + ":DIP-14_W7.62mm_Pad1.5x2.4mm",
    "DIP8":  L + ":DIP-8_W7.62mm_Pad1.5x2.4mm",
    "TO92":  L + ":TO-92_Inline_Wide_Pad1.5x2.4mm",
    "TO220": L + ":TO-220-3_Vertical_Staggered_Pad3.0mm",
    "CP5":   L + ":CP_Radial_D5.0mm_P5.00mm_Pad2.2mm",
    "CP10":  L + ":CP_Radial_D10.0mm_P5.00mm_Pad2.4mm",
    "CP12":  L + ":CP_Radial_D12.5mm_P5.00mm_Pad2.4mm",
    "CFILM": L + ":C_Rect_L7.2mm_W4.5mm_P5.00mm_Pad2.2mm",
    "CDISC": L + ":C_Disc_D5.0mm_W2.5mm_P5.00mm_Pad2.2mm",
    "TOROID": L + ":L_Toroid_T106_Horizontal_P10.16mm",
    "POT":   L + ":Potentiometer_16mm_Single_P5.00mm",
    "NETTIE": L + ":NetTie-2_THT_Pad2.0mm",
    "FUSE":  "Fuse:Fuseholder_Cylinder-5x20mm_Schurter_0031_8201_Horizontal_Open",
    "TB2":   "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
    "TB3":   "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal",
    "TP":    "TestPoint:TestPoint_THTPad_D2.5mm_Drill1.2mm",
    "HOLE":  "MountingHole:MountingHole_3.2mm_M3",
}

sch = Schematic(PROJECT, "A3")
custom = projlib.build(FP)
for name, node in custom.items():
    import copy
    n = copy.deepcopy(node)
    n[1] = L + ":" + name
    sch.custom[L + ":" + name] = n

sch.title = dict(
    title="Inverting Buck-Boost +12 V ke -3 ... -18 V (0,77 A)",
    date="2026-12-15",
    rev="1",
    company="Kelompok 2 - Perancangan Sistem Elektronika Analog",
    comments=["Departemen Teknik Elektro, FTEIC - Institut Teknologi Sepuluh Nopember",
              "Dari simulasi LTspice ltspice/02_komponen_nyata.asc (netlist sudah dicocokkan)",
              "Kontrol PWM voltage mode, f_sw ~52 kHz, tanpa IC kontroler khusus",
              ""],
)

TL074 = "Amplifier_Operational:TL074"


def res(ref, val, at, rot=0, fp="R", **kw):
    fields = kw.pop("fields", "H" if rot in (90, 270) else "R")
    return sch.sym("Device:R", ref, val, at, rot=rot, fp=FP[fp], fields=fields, **kw)


def cap(ref, val, at, rot=0, fp="CFILM", **kw):
    fields = kw.pop("fields", "H" if rot in (90, 270) else "R")
    if fields == "H":
        kw.setdefault("ref_at", (at[0], at[1] - 3.81))
        kw.setdefault("val_at", (at[0], at[1] + 3.81))
    return sch.sym("Device:C", ref, val, at, rot=rot, fp=FP[fp], fields=fields, **kw)


def ecap(ref, val, at, fp="CP5", plus_down=False, **kw):
    fields = kw.pop("fields", "R")
    return sch.sym("Device:C_Polarized", ref, val, at, rot=0, mirror="x" if plus_down else None,
                   fp=FP[fp], fields=fields, **kw)


def gnd(at):
    return sch.power("power:GND", at)


def pgnd(at):
    return sch.power("power:GNDPWR", at)


def p12(at):
    return sch.power("power:+12V", at)


def m12(at):
    return sch.power("power:-12V", at, mirror="x")   # arrow points down


def p12p(at):
    return sch.power("power:+12P", at)


def flag(at, down=False):
    return sch.power("power:PWR_FLAG", at, mirror="x" if down else None, flag=True)


# =====================================================================
# A. RAMP GENERATOR (U1A Schmitt trigger, U1B integrator)
# =====================================================================
sch.rect((15.24, 22.86), (127.0, 96.52))
sch.text("A. RAMP GENERATOR ~52 kHz", (17.78, 27.94), 1.8, True)
sch.text("U1A Schmitt trigger + U1B integrator (LTspice: U1, U2)", (17.78, 31.75))

u1a = sch.sym(TL074, "U1", "TL074", (45.72, 63.5), mirror="x", unit=1, fp=FP["DIP14"], fields="OPAMP")
sch.wire(sch.pin(u1a, 2), (33.02, 60.96), (33.02, 63.5))
gnd((33.02, 63.5))
sch.wire(sch.pin(u1a, 3), (35.56, 66.04), (35.56, 76.2), (35.56, 86.36))
r1 = res("R1", "47k", (45.72, 76.2), rot=90)
sch.wire((35.56, 76.2), sch.pin(r1, 1))
sch.wire(sch.pin(r1, 2), (58.42, 76.2), (58.42, 63.5))
r4 = res("R4", "6.8k", (72.39, 63.5), rot=90)
sch.wire(sch.pin(u1a, 1), (58.42, 63.5), (60.96, 63.5), sch.pin(r4, 1))
sch.label("sq", (55.88, 63.5))
d1 = sch.sym("Diode:1N4148", "D1", "1N4148", (68.58, 50.8), rot=180, fp=FP["D35"], fields="H")
sch.wire((60.96, 63.5), (60.96, 50.8), sch.pin(d1, 2))
r3 = res("R3", "1.5k", (78.74, 50.8), rot=90)
sch.wire(sch.pin(d1, 1), sch.pin(r3, 1))
u1b = sch.sym(TL074, "U1", "TL074", (99.06, 66.04), mirror="x", unit=2, fp=FP["DIP14"], fields="OPAMP")
sch.wire(sch.pin(r4, 2), (83.82, 63.5), sch.pin(u1b, 6))
sch.wire(sch.pin(r3, 2), (83.82, 50.8))
c1 = cap("C1", "2.2n", (95.25, 40.64), rot=90)
sch.wire((83.82, 63.5), (83.82, 50.8), (83.82, 40.64), sch.pin(c1, 1))
sch.wire(sch.pin(c1, 2), (111.76, 40.64), (111.76, 66.04))
sch.wire(sch.pin(u1b, 5), (88.9, 68.58), (88.9, 71.12))
gnd((88.9, 71.12))
sch.wire(sch.pin(u1b, 7), (111.76, 66.04), (114.3, 66.04), (121.92, 66.04))
sch.label("ramp", (121.92, 66.04))
r2 = res("R2", "10k", (73.66, 86.36), rot=90)
sch.wire((114.3, 66.04), (114.3, 86.36), sch.pin(r2, 2))
sch.wire(sch.pin(r2, 1), (35.56, 86.36))

# =====================================================================
# D. SOFT-START + DUTY LIMIT (U1D)
# =====================================================================
sch.rect((15.24, 104.14), (127.0, 172.72))
sch.text("D. SOFT-START + BATAS DUTY", (17.78, 109.22), 1.8, True)
sch.text("U1D (LTspice: U4)", (38.1, 113.03))

u1d = sch.sym(TL074, "U1", "TL074", (73.66, 132.08), unit=4, fp=FP["DIP14"], fields="OPAMP")
sch.label("vc", (55.88, 129.54), 180)
sch.wire((55.88, 129.54), sch.pin(u1d, 12))
c5 = ecap("C5", "2.2u/25V", (30.48, 121.92))
p12((30.48, 115.57))
sch.wire((30.48, 115.57), sch.pin(c5, 1))
r10 = res("R10", "39k", (30.48, 142.24))
sch.wire(sch.pin(c5, 2), (30.48, 134.62), sch.pin(r10, 1))
sch.wire(sch.pin(r10, 2), (30.48, 148.59))
m12((30.48, 148.59))
sch.wire((30.48, 134.62), (40.64, 134.62), (48.26, 134.62), sch.pin(u1d, 13))
sch.label("ss", (55.88, 134.62))
r11 = res("R11", "18k", (40.64, 142.24), extra={"Catatan": "Rlim; kecilkan jika puncak bawah ramp > -3,8 V"})
sch.wire((40.64, 134.62), sch.pin(r11, 1))
sch.wire(sch.pin(r11, 2), (40.64, 148.59))
gnd((40.64, 148.59))
d4 = sch.sym("Diode:1N4148", "D4", "1N4148", (55.88, 154.94), rot=180, fp=FP["D35"], fields="H")
sch.wire((48.26, 134.62), (48.26, 154.94), sch.pin(d4, 2))
sch.wire(sch.pin(d4, 1), (68.58, 154.94), (76.2, 154.94))
sch.label("vcl", (76.2, 154.94))
r13 = res("R13", "4.7k", (55.88, 165.1), rot=90)
sch.label("vc", (43.18, 165.1), 180)
sch.wire((43.18, 165.1), sch.pin(r13, 1))
sch.wire(sch.pin(r13, 2), (68.58, 165.1), (68.58, 154.94))
d3 = sch.sym("Diode:1N4148", "D3", "1N4148", (88.9, 132.08), rot=0, fp=FP["D35"], fields="H")
sch.wire(sch.pin(u1d, 14), sch.pin(d3, 1))
r9 = res("R9", "22k", (100.33, 132.08), rot=90)
sch.wire(sch.pin(d3, 2), sch.pin(r9, 1))
sch.wire(sch.pin(r9, 2), (109.22, 132.08))
sch.label("sum", (109.22, 132.08))

# =====================================================================
# B. ERROR AMP TYPE 2 (U1C) + DIVIDER + TL431 REFERENCE
# =====================================================================
sch.rect((132.08, 22.86), (226.06, 106.68))
sch.text("B. ERROR AMP TYPE 2 + REFERENSI", (134.62, 27.94), 1.8, True)
sch.text("U1C (LTspice: U3), TL431 = Vref_TL431", (134.62, 31.75))
sch.text("Vout = -2,5 V x (R7 + RV1) / R8", (162.56, 38.1))
sch.text("RV1 = 0 -> -3,0 V ; RV1 = 50k -> -18,3 V", (162.56, 41.91))

sch.label("vout", (144.78, 36.83), 180)
r7 = res("R7", "10k", (152.4, 44.45), fields="L")
sch.wire((144.78, 36.83), (152.4, 36.83), sch.pin(r7, 1))
rv1 = sch.sym("Device:R_Potentiometer", "RV1", "B50K", (152.4, 55.88), fp=FP["POT"], fields="L",
              extra={"Catatan": "potensiometer linear 50k, atur Vout"})
sch.wire(sch.pin(r7, 2), sch.pin(rv1, 1))
sch.wire(sch.pin(rv1, 3), (152.4, 63.5), (152.4, 73.66))
sch.wire(sch.pin(rv1, 2), (158.75, 55.88), (158.75, 63.5), (152.4, 63.5))
r8 = res("R8", "8.2k", (152.4, 81.28))
sch.wire((152.4, 73.66), sch.pin(r8, 1))
u6 = sch.sym("Reference_Voltage:TL431LP", "U6", "TL431", (152.4, 96.52), rot=90, fp=FP["TO92"],
             fields="H", ref_at=(160.02, 95.25), val_at=(160.02, 97.79))
sch.wire(sch.pin(r8, 2), (152.4, 88.9), (152.4, 91.44), sch.pin(u6, 3))
sch.wire(sch.pin(u6, 1), (147.32, 96.52), (147.32, 91.44), (152.4, 91.44))
sch.wire(sch.pin(u6, 2), (152.4, 101.6))
gnd((152.4, 101.6))
r15 = res("R15", "1k", (139.7, 81.28), fields="L")
p12(sch.pin(r15, 1))
sch.wire(sch.pin(r15, 2), (139.7, 88.9), (152.4, 88.9))
sch.label("+2V5", (144.78, 88.9))

u1c = sch.sym(TL074, "U1", "TL074", (190.5, 76.2), mirror="x", unit=3, fp=FP["DIP14"], fields="OPAMP")
sch.wire((152.4, 73.66), (165.1, 73.66), (175.26, 73.66), sch.pin(u1c, 9))
sch.label("sum", (165.1, 73.66))
sch.wire(sch.pin(u1c, 10), (180.34, 78.74), (180.34, 81.28))
gnd((180.34, 81.28))
r5 = res("R5", "1k", (182.88, 63.5), rot=90)
c2 = cap("C2", "220n", (194.31, 63.5), rot=90)
c3 = cap("C3", "1n", (189.23, 53.34), rot=90)
sch.wire((175.26, 73.66), (175.26, 63.5), (175.26, 53.34), sch.pin(c3, 1))
sch.wire((175.26, 63.5), sch.pin(r5, 1))
sch.wire(sch.pin(r5, 2), sch.pin(c2, 1))
sch.wire(sch.pin(c3, 2), (203.2, 53.34), (203.2, 63.5), (203.2, 76.2))
sch.wire(sch.pin(c2, 2), (203.2, 63.5))
sch.wire(sch.pin(u1c, 8), (203.2, 76.2), (213.36, 76.2))
sch.label("vc", (213.36, 76.2))

# =====================================================================
# C. PWM COMPARATOR (U5 LM311) + TOTEM-POLE GATE DRIVER
# =====================================================================
sch.rect((233.68, 22.86), (360.68, 96.52))
sch.text("C. PWM + DRIVER GATE", (236.22, 27.94), 1.8, True)
sch.text("U5 LM311, totem-pole Q1/Q2. ramp > vcl -> gate 0 V -> M1 ON", (236.22, 31.75))

u5 = sch.sym(L + ":LM311", "U5", "LM311", (256.54, 60.96), fp=FP["DIP8"], fields="OPAMP",
             ref_at=(262.89, 66.04), val_at=(262.89, 68.58))
sch.label("vcl", (241.3, 58.42), 180)
sch.wire((241.3, 58.42), sch.pin(u5, 2))
sch.label("ramp", (241.3, 63.5), 180)
sch.wire((241.3, 63.5), sch.pin(u5, 3))
sch.wire(sch.pin(u5, 8), (254.0, 48.26))
p12((254.0, 48.26))
sch.wire(sch.pin(u5, 5), (256.54, 50.8), (259.08, 50.8), sch.pin(u5, 6))
sch.wire(sch.pin(u5, 4), (254.0, 71.12), (248.92, 71.12))
m12((248.92, 71.12))
sch.wire(sch.pin(u5, 1), (256.54, 71.12))
gnd((256.54, 71.12))
r6 = res("R6", "470 1/2W", (271.78, 50.8), fp="R05W", fields="L",
         ref_at=(269.24, 46.99), val_at=(269.24, 49.53))
sch.wire(sch.pin(u5, 7), (266.7, 60.96), (271.78, 60.96), (279.4, 60.96))
sch.label("cmp", (266.7, 60.96))
sch.wire(sch.pin(r6, 2), (271.78, 60.96))
sch.wire(sch.pin(r6, 1), (271.78, 44.45))
p12p((271.78, 44.45))
q1 = sch.sym(L + ":2N2222A", "Q1", "2N2222A", (287.02, 53.34), fp=FP["TO92"], fields="R",
             ref_at=(292.1, 52.07), val_at=(292.1, 54.61))
q2 = sch.sym(L + ":2N2907A", "Q2", "2N2907A", (287.02, 68.58), mirror="x", fp=FP["TO92"], fields="R",
             ref_at=(292.1, 67.31), val_at=(292.1, 69.85))
sch.wire(sch.pin(q1, 2), (279.4, 53.34), (279.4, 60.96), (279.4, 68.58), sch.pin(q2, 2))
sch.wire(sch.pin(q1, 1), (289.56, 60.96), sch.pin(q2, 1))
sch.wire(sch.pin(q1, 3), (289.56, 44.45))
p12p((289.56, 44.45))
sch.wire(sch.pin(q2, 3), (289.56, 76.2))
pgnd((289.56, 76.2))
r12 = res("R12", "10", (300.99, 60.96), rot=90)
sch.wire((289.56, 60.96), sch.pin(r12, 1))
sch.wire(sch.pin(r12, 2), (312.42, 60.96))
sch.label("gate", (312.42, 60.96))
c17 = ecap("C17", "10u/25V", (325.12, 60.96))
c18 = cap("C18", "100n", (337.82, 60.96), fp="CDISC")
for c in (c17, c18):
    x = sch.pin(c, 1)[0]
    sch.wire(sch.pin(c, 1), (x, 54.61))
    p12p((x, 54.61))
    sch.wire(sch.pin(c, 2), (x, 67.31))
    pgnd((x, 67.31))
sch.text("C17, C18: bypass driver,", (318.77, 74.93))
sch.text("dekat kolektor Q1", (318.77, 77.47))

# =====================================================================
# E. POWER STAGE
# =====================================================================
sch.rect((132.08, 110.49), (360.68, 172.72))
sch.text("E. TAHAP DAYA (INVERTING BUCK-BOOST)", (134.62, 115.57), 1.8, True)
sch.text("Jalur daya >= 3 mm, loop C6-M1-D2-C4 sependek mungkin", (134.62, 119.38))

j1 = sch.sym("Connector:Screw_Terminal_01x02", "J1", "+12V DAYA", (139.7, 134.62), rot=180,
             fp=FP["TB2"], fields="H", ref_at=(139.7, 127.0), val_at=(139.7, 140.97))
sch.wire(sch.pin(j1, 2), (147.32, 132.08), (156.21, 132.08))
sch.label("vin", (147.32, 132.08))
f1 = sch.sym("Device:Fuse", "F1", "5A", (160.02, 132.08), rot=90, fp=FP["FUSE"], fields="H")
sch.wire(sch.pin(j1, 1), (149.86, 134.62), (149.86, 154.94))
rail = [sch.pin(f1, 2), (167.64, 132.08), (175.26, 132.08)]
c6 = ecap("C6", "1000u/25V", (180.34, 143.51), fp="CP12")
c9 = ecap("C9", "1000u/25V", (196.85, 143.51), fp="CP12")
c10 = cap("C10", "100n", (213.36, 143.51), fp="CDISC")
m1 = sch.sym("Transistor_FET:IRF9540N", "M1", "IRF9540N", (226.06, 129.54), rot=270, fp=FP["TO220"],
             fields="R", ref_at=(229.87, 124.46), val_at=(229.87, 127.0))
for c in (c6, c9, c10):
    x = sch.pin(c, 1)[0]
    rail.append((x, 132.08))
rail.append(sch.pin(m1, 3))
sch.wire(*rail)
sch.wire((167.64, 132.08), (167.64, 127.0))
p12p((167.64, 127.0))
sch.wire((175.26, 132.08), (175.26, 127.0))
flag((175.26, 127.0))
for c in (c6, c9, c10):
    x = sch.pin(c, 1)[0]
    sch.wire((x, 132.08), sch.pin(c, 1))
    sch.wire(sch.pin(c, 2), (x, 154.94))
sch.wire(sch.pin(m1, 1), (226.06, 119.38))
sch.label("gate", (226.06, 119.38))
l1 = sch.sym("Device:L", "L1", "100u/3A", (238.76, 143.51), fp=FP["TOROID"], fields="R",
             extra={"Catatan": "Toroid jadi 100 uH 3 A (bukan lilit sendiri), DCR <= 0,1 ohm. Beban maks 2 x 47 ohm paralel di -18 V"})
d2 = sch.sym("Device:D_Schottky_Dual_CommonCathode_AKA_Parallel", "D2", "MBR20100CT", (259.08, 132.08),
             rot=180, fp=FP["TO220"], fields="H", ref_at=(259.08, 123.19), val_at=(259.08, 125.73))
sch.wire(sch.pin(m1, 2), (234.95, 132.08), (238.76, 132.08), (246.38, 132.08), sch.pin(d2, 2))
sch.label("sw", (234.95, 132.08))
sch.wire((238.76, 132.08), sch.pin(l1, 1))
sch.wire(sch.pin(l1, 2), (238.76, 154.94))
sch.wire(sch.pin(d2, 3), (266.7, 129.54), (266.7, 132.08), (266.7, 134.62), sch.pin(d2, 1))
r14 = res("R14", "10", (252.73, 142.24), rot=90)
c19 = cap("C19", "1n 100V", (262.89, 142.24), rot=90)
sch.wire((246.38, 132.08), (246.38, 142.24), sch.pin(r14, 1))
sch.wire(sch.pin(r14, 2), sch.pin(c19, 1))
sch.wire(sch.pin(c19, 2), (266.7, 142.24), (266.7, 134.62))
sch.text("R14 + C19: snubber (opsional)", (244.6, 151.13))
c4 = ecap("C4", "470u/35V", (279.4, 143.51), fp="CP10", plus_down=True)
c7 = ecap("C7", "470u/35V", (297.18, 143.51), fp="CP10", plus_down=True)
c8 = cap("C8", "100n", (314.96, 143.51), fp="CDISC")
j3 = sch.sym("Connector:Screw_Terminal_01x02", "J3", "OUTPUT", (335.28, 132.08), fp=FP["TB2"], fields="R",
             ref_at=(339.09, 130.81), val_at=(339.09, 133.35))
vrail = [(266.7, 132.08)]
for c in (c4, c7, c8):
    x = sch.pin(c, 1)[0]
    vrail.append((x, 132.08))
vrail += [(322.58, 132.08), sch.pin(j3, 1)]
sch.wire(*vrail)
sch.label("vout", (322.58, 132.08))
for c in (c4, c7):
    x = sch.pin(c, 1)[0]
    sch.wire((x, 132.08), sch.pin(c, 2))
    sch.wire(sch.pin(c, 1), (x, 154.94))
sch.wire((314.96, 132.08), sch.pin(c8, 1))
sch.wire(sch.pin(c8, 2), (314.96, 154.94))
sch.wire(sch.pin(j3, 2), (327.66, 134.62), (327.66, 154.94))
sch.text("ke beban luar", (339.09, 138.43))
sch.text("Rload 2x 47R/25W", (339.09, 140.97))
sch.text("C4, C7: kaki + ke GND,", (276.86, 125.73))
sch.text("kaki - ke Vout (negatif)!", (276.86, 128.27))
# PGND bus
bus = [(149.86, 154.94), (157.48, 154.94), (160.02, 154.94)]
bus += [(x, 154.94) for x in (180.34, 196.85, 213.36, 238.76, 279.4, 287.02, 297.18, 314.96)]
bus.append((327.66, 154.94))
sch.wire(*bus)
flag((157.48, 154.94))
sch.wire((160.02, 154.94), (160.02, 157.48))
pgnd((160.02, 157.48))
# star point GND <-> PGND
nt1 = sch.sym("Device:NetTie_2", "NT1", "NetTie", (284.48, 162.56), fp=FP["NETTIE"], fields="H",
              ref_at=(284.48, 159.385), val_at=(284.48, 165.735), hide_val=True, in_bom=False)
sch.wire(sch.pin(nt1, 2), (287.02, 154.94))
sch.wire(sch.pin(nt1, 1), (276.86, 162.56), (276.86, 165.1))
gnd((276.86, 165.1))
sch.text("NT1 = titik bintang: satu-satunya titik", (292.1, 162.56))
sch.text("GND kontrol bertemu GND daya (PGND)", (292.1, 165.1))

# =====================================================================
# F. CONTROL SUPPLY + DECOUPLING
# =====================================================================
sch.rect((15.24, 177.8), (127.0, 236.22))
sch.text("F. SUPLAI KONTROL +-12 V + DECOUPLING", (17.78, 182.88), 1.8, True)
j2 = sch.sym("Connector:Screw_Terminal_01x03", "J2", "+-12V KONTROL", (22.86, 205.74), mirror="y",
             fp=FP["TB3"], fields="H", ref_at=(22.86, 198.12), val_at=(24.13, 222.25))
sch.wire(sch.pin(j2, 1), (33.02, 203.2), (33.02, 193.04))
sch.wire(sch.pin(j2, 2), (40.64, 205.74))
sch.wire(sch.pin(j2, 3), (33.02, 208.28), (33.02, 218.44))
xs = [60.96, 78.74, 96.52]
top = [(33.02, 193.04), (40.64, 193.04), (48.26, 193.04)] + [(x, 193.04) for x in xs] + [(111.76, 193.04)]
mid = [(40.64, 205.74), (48.26, 205.74)] + [(x, 205.74) for x in xs]
bot = [(33.02, 218.44), (40.64, 218.44), (48.26, 218.44)] + [(x, 218.44) for x in xs] + [(111.76, 218.44)]
sch.wire(*top)
sch.wire(*mid)
sch.wire(*bot)
p12((40.64, 193.04))
flag((48.26, 193.04))
gnd((40.64, 205.74))
flag((48.26, 205.74))
m12((40.64, 218.44))
flag((48.26, 218.44))
c15 = ecap("C15", "10u/25V", (xs[0], 199.39))
c11 = cap("C11", "100n", (xs[1], 199.39), fp="CDISC")
c13 = cap("C13", "100n", (xs[2], 199.39), fp="CDISC")
c16 = ecap("C16", "10u/25V", (xs[0], 212.09))
c12 = cap("C12", "100n", (xs[1], 212.09), fp="CDISC")
c14 = cap("C14", "100n", (xs[2], 212.09), fp="CDISC")
for c in (c15, c11, c13):
    x = sch.pin(c, 1)[0]
    sch.wire((x, 193.04), sch.pin(c, 1))
    sch.wire(sch.pin(c, 2), (x, 205.74))
for c in (c16, c12, c14):
    x = sch.pin(c, 1)[0]
    sch.wire((x, 205.74), sch.pin(c, 1))
    sch.wire(sch.pin(c, 2), (x, 218.44))
u1e = sch.sym(TL074, "U1", "TL074", (114.3, 205.74), unit=5, fp=FP["DIP14"], fields="R",
              ref_at=(116.84, 204.47), val_at=(116.84, 207.01))
sch.wire((111.76, 193.04), sch.pin(u1e, 4))
sch.wire((111.76, 218.44), sch.pin(u1e, 11))
sch.text("C11, C12 dekat pin 4 / 11 U1 (TL074)", (17.78, 226.06))
sch.text("C13, C14 dekat pin 8 / 4 U5 (LM311)", (17.78, 228.6))
sch.text("C15, C16: 10 uF per rel kontrol", (17.78, 231.14))

# =====================================================================
# G. TEST POINTS + MOUNTING HOLES
# =====================================================================
sch.rect((132.08, 177.8), (264.16, 236.22))
sch.text("G. TITIK UKUR + LUBANG BAUT", (134.62, 182.88), 1.8, True)
tps = [("TP1", "ramp"), ("TP2", "vc"), ("TP3", "ss"), ("TP4", "gate"), ("TP5", "sw"), ("TP6", "vout"),
       ("TP7", None)]
for i, (ref, net) in enumerate(tps):
    x = 142.24 + i * 17.78
    tp = sch.sym("Connector:TestPoint", ref, net or "GND", (x, 198.12), fp=FP["TP"], fields="R",
                 ref_at=(x + 1.905, 194.31), val_at=(x + 1.905, 196.85), hide_val=True)
    sch.wire((x, 198.12), (x, 200.66))
    if net:
        sch.label(net, (x, 200.66))
    else:
        gnd((x, 200.66))
for i in range(4):
    x = 144.78 + i * 15.24
    sch.sym("Mechanical:MountingHole", "H%d" % (i + 1), "M3", (x, 222.25), fp=FP["HOLE"], fields="R",
            ref_at=(x + 3.81, 220.98), val_at=(x + 3.81, 223.52), in_bom=False)
sch.text("Lubang baut M3 di 4 sudut PCB (tidak terhubung)", (137.16, 231.14))

# =====================================================================
# NOTES
# =====================================================================
notes = [
    "CATATAN",
    "1. Nama LTspice -> KiCad: U1 -> U1A, U2 -> U1B, U3 -> U1C, U4 -> U1D (satu IC TL074, U1E = pin suplai);",
    "   U5 tetap LM311; Vref_TL431 -> U6 + R15; Rpot -> RV1; C4 (940u) -> C4 + C7; C6 (2m) -> C6 + C9.",
    "2. Hanya untuk simulasi, tidak dipasang: Vin, Rsrc, V1, V2, V3, Rstep, S1. Rload dipasang di luar lewat J3.",
    "3. C4, C7 polaritas terbalik: kaki + ke GND, kaki - ke Vout. Salah pasang bisa meledak.",
    "4. Nyalakan suplai kontrol +-12 V (J2) sebelum suplai daya +12 V (J1). Uji awal dengan current limit 0,5 A.",
    "5. Q1, Q2, U6 (TO-92): urutan kaki 1-2-3 = E-B-C / REF-A-K. Cek part yang dibeli (BC337/BC327 = C-B-E).",
    "6. M1, D2 (TO-220): kaki tengah ditekuk ~3,8 mm (footprint staggered), pakai heatsink + isolator mika.",
    "   Tab M1 = drain = sw, tab D2 = katoda = sw.",
    "7. Pastikan ramp ~ -6,8 ... +3,4 V sebelum memasang M1. Jika puncak bawah ramp > -3,8 V, kecilkan R11.",
    "8. U5 pin 5 (BAL) dan pin 6 (STRB) disambung (anti-osilasi), tidak ke mana-mana lagi.",
    "9. J1: pin 1 = GND daya, pin 2 = +12 V (sengaja dibalik agar jalur daya PCB cukup 1 layer). Ikuti tanda di PCB.",
]
for i, s in enumerate(notes):
    sch.text(s, (269.24, 182.88 + i * 3.175), 1.8 if i == 0 else 1.27, i == 0)

errs = sch.finalize()
if errs:
    print("LAYOUT ERRORS:")
    for e in errs:
        print("  ", e)
    sys.exit(1)

os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, PROJECT + ".kicad_sch"), "w", encoding="utf-8", newline="\n") as f:
    f.write(sch.build())
projlib.write_lib(os.path.join(OUT, L + ".kicad_sym"), custom)
print("ok: %d symbols, %d wires, %d junctions, %d labels" % (len(sch.insts), len(sch.wires),
                                                            len(sch.junctions), len(sch.labels)))
