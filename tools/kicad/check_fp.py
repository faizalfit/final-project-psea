"""Check footprints of a KiCad netlist (run with KiCad's python).
1. footprint exists; 2. pad numbers == symbol pin numbers;
3. build a DRC test board (each pad its own net, clearance 1.0 mm).
Usage: python check_fp.py <netlist> <project dir> <test board out>"""
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(__file__))
from sexpr import parse, find, findall

NET, PROJ, BOARD = sys.argv[1:4]
STD = r"D:\Program Files\KiCad\10.0\share\kicad\footprints"
MM = 1_000_000

doc = parse(open(NET, encoding="utf-8").read())[0]
pins_of = {}
for lp in findall(find(doc, "libparts"), "libpart"):
    key = (find(lp, "lib")[1], find(lp, "part")[1])
    pins_of[key] = sorted({find(p, "num")[1] for p in findall(find(lp, "pins") or [], "pin")})

errors = []
used = {}
for c in findall(find(doc, "components"), "comp"):
    ref = find(c, "ref")[1]
    fpn = find(c, "footprint")
    fpn = fpn[1] if fpn else ""
    ls = find(c, "libsource")
    key = (find(ls, "lib")[1], find(ls, "part")[1])
    if not fpn:
        errors.append("%s has no footprint" % ref)
        continue
    lib, name = fpn.split(":")
    path = os.path.join(PROJ, lib + ".pretty") if lib == "PSEA_Kel2" else os.path.join(STD, lib + ".pretty")
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        errors.append("%s: footprint %s not found" % (ref, fpn))
        continue
    pads = sorted({p.GetNumber() for p in fp.Pads() if p.GetNumber()})
    pins = pins_of.get(key, [])
    if pads != pins:
        errors.append("%s (%s): pins %s vs pads %s" % (ref, fpn, pins, pads))
    used.setdefault(fpn, []).append(ref)
    print("%-5s %-58s pins=%s" % (ref, fpn, ",".join(pins) if pins else "-"))

# ---------------------------------------------------------------- DRC test board
board = pcbnew.BOARD()
ds = board.GetDesignSettings()
nc = ds.m_NetSettings.GetDefaultNetclass()
nc.SetClearance(int(1.0 * MM))
nc.SetTrackWidth(int(0.8 * MM))
x, y, rowh = 10.0, 10.0, 0.0
netcode = 1
for fpn in sorted(used):
    lib, name = fpn.split(":")
    path = os.path.join(PROJ, lib + ".pretty") if lib == "PSEA_Kel2" else os.path.join(STD, lib + ".pretty")
    fp = pcbnew.FootprintLoad(path, name)
    bb = fp.GetBoundingBox(False)
    w, h = bb.GetWidth() / MM, bb.GetHeight() / MM
    if x + w > 280:
        x, y, rowh = 10.0, y + rowh + 6, 0.0
    fp.SetPosition(pcbnew.VECTOR2I(int((x - bb.GetLeft() / MM) * MM), int((y - bb.GetTop() / MM) * MM)))
    fp.SetReference(used[fpn][0])
    board.Add(fp)
    for p in fp.Pads():
        if p.GetNumber():
            ni = pcbnew.NETINFO_ITEM(board, "N%d" % netcode)
            board.Add(ni)
            # pads of a net-tie may share copper -> same net for the whole footprint group
            p.SetNet(ni)
            netcode += 1
    x += w + 6
    rowh = max(rowh, h)
# board outline
edge = [(0, 0), (300, 0), (300, y + rowh + 10), (0, y + rowh + 10)]
for a, b in zip(edge, edge[1:] + edge[:1]):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pcbnew.VECTOR2I(int(a[0] * MM), int(a[1] * MM)))
    s.SetEnd(pcbnew.VECTOR2I(int(b[0] * MM), int(b[1] * MM)))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(int(0.1 * MM))
    board.Add(s)
board.Save(BOARD)
print("\ntest board:", BOARD, "-", len(used), "footprints")
if errors:
    print("\nERRORS:")
    for e in errors:
        print("  -", e)
    sys.exit(1)
print("OK: all footprints exist and pad numbers match symbol pins")
