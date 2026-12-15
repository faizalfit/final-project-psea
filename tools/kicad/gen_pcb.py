"""Build the PCB from the KiCad netlist: footprints, nets, placement, outline,
design rules and the hand-routed power tracks (run with KiCad's python).
Usage: python gen_pcb.py <project dir> <kicad netlist> <layout.py>
layout.py defines W, H, PLACE {ref: (x, y, rot)}, HOLES, KEEPOUT, TRACKS, TEXTS."""
import importlib.util
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexpr import parse, find, findall

PROJ, NETF, LAYOUT = sys.argv[1:4]
NAME = "inverting_buck_boost_kel2"
STD = r"D:\Program Files\KiCad\10.0\share\kicad\footprints"
OX, OY = 40.0, 40.0          # board origin on the page (mm)
MM = 1_000_000

spec = importlib.util.spec_from_file_location("layout", LAYOUT)
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)


def V(x, y):
    return pcbnew.VECTOR2I(int(round((x + OX) * MM)), int(round((y + OY) * MM)))


board_path = os.path.join(PROJ, NAME + ".kicad_pcb")
if os.path.exists(board_path):
    os.remove(board_path)
board = pcbnew.NewBoard(board_path)

# ------------------------------------------------------------------ rules
ds = board.GetDesignSettings()
ds.m_TrackMinWidth = int(0.8 * MM)
ds.m_MinClearance = int(1.0 * MM)
ds.m_ViasMinSize = int(2.0 * MM)
ds.m_MinThroughDrill = int(0.8 * MM)
ds.m_ViasMinAnnularWidth = int(0.3 * MM)  # DIP/TO-92 pads 1.5 mm wide on 0.8 drill = 0.35
ds.m_CopperEdgeClearance = int(1.0 * MM)
ds.m_HoleClearance = int(0.5 * MM)
ds.m_HoleToHoleMin = int(0.5 * MM)
ds.SetCopperLayerCount(2)
board.SetCopperLayerCount(2)

# ------------------------------------------------------------------ netlist
doc = parse(open(NETF, encoding="utf-8").read())[0]
nets = {}
for n in findall(find(doc, "nets"), "net"):
    name = find(n, "name")[1]
    ni = pcbnew.NETINFO_ITEM(board, name)
    board.Add(ni)
    for node in findall(n, "node"):
        nets[(find(node, "ref")[1], find(node, "pin")[1])] = ni

missing = []
for c in findall(find(doc, "components"), "comp"):
    ref = find(c, "ref")[1]
    lib, fname = find(c, "footprint")[1].split(":")
    path = os.path.join(PROJ, lib + ".pretty") if lib == "PSEA_Kel2" else os.path.join(STD, lib + ".pretty")
    fp = pcbnew.FootprintLoad(path, fname)
    fp.SetFPID(pcbnew.LIB_ID(lib, fname))
    fp.SetReference(ref)
    fp.SetValue(find(c, "value")[1])
    fp.SetPath(pcbnew.KIID_PATH("/" + find(c, "tstamps")[1]))
    fp.SetSheetname("/")
    fp.SetSheetfile(NAME + ".kicad_sch")
    # copy symbol fields (Datasheet, Description, user fields) as hidden footprint fields
    flds = find(c, "fields")
    for f in (findall(flds, "field") if flds else []):
        fname_ = find(f, "name")[1]
        if fname_ == "Footprint":
            continue
        fp.SetField(fname_, f[2] if len(f) > 2 and isinstance(f[2], str) else "")
        fp.GetField(fname_).SetVisible(False)
    # BOM attribute follows the symbol
    props = [find(pr, "name")[1] for pr in findall(c, "property")]
    attrs = fp.GetAttributes()
    if "exclude_from_bom" in props:
        attrs |= pcbnew.FP_EXCLUDE_FROM_BOM
    else:
        attrs &= ~pcbnew.FP_EXCLUDE_FROM_BOM
    fp.SetAttributes(attrs)
    for p in fp.Pads():
        ni = nets.get((ref, p.GetNumber()))
        if ni is not None:
            p.SetNet(ni)
    if ref not in L.PLACE:
        missing.append(ref)
        x, y, rot = -30, 0, 0
    else:
        x, y, rot = L.PLACE[ref]
    fp.SetPosition(V(x, y))
    fp.SetOrientationDegrees(rot)
    if ref in getattr(L, "REF_AT", {}):
        rx, ry, ra = L.REF_AT[ref]
        fp.Reference().SetPosition(V(rx, ry))
        fp.Reference().SetTextAngleDegrees(ra)
    board.Add(fp)
if missing:
    print("NOT PLACED:", " ".join(missing))


# ------------------------------------------------------------------ outline + drawings
def seg(layer, a, b, w=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(V(*a))
    s.SetEnd(V(*b))
    s.SetLayer(layer)
    s.SetWidth(int(w * MM))
    board.Add(s)


def rect(layer, x0, y0, x1, y1, w=0.1):
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        seg(layer, a, b, w)


def text(layer, s, x, y, size=1.5, angle=0, mirror=False):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetLayer(layer)
    t.SetPosition(V(x, y))
    t.SetTextSize(pcbnew.VECTOR2I(int(size * MM), int(size * MM)))
    t.SetTextThickness(int(size * 0.15 * MM))
    t.SetTextAngleDegrees(angle)
    t.SetMirrored(mirror)
    board.Add(t)


rect(pcbnew.Edge_Cuts, 0, 0, L.W, L.H, 0.15)
for (x0, y0, x1, y1, label) in getattr(L, "KEEPOUT", []):
    rect(pcbnew.F_SilkS, x0, y0, x1, y1, 0.15)
    text(pcbnew.F_SilkS, label, (x0 + x1) / 2, (y0 + y1) / 2, 1.0)
    # rule area: no tracks/vias on F.Cu under the heatsink
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetLayer(pcbnew.F_Cu)
    z.SetDoNotAllowTracks(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    for fn in ("SetDoNotAllowZoneFills", "SetDoNotAllowCopperPour"):
        if hasattr(z, fn):
            getattr(z, fn)(True)
    z.SetZoneName(label)
    ol = z.Outline()
    ol.NewOutline()
    for (px, py) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        v = V(px, py)
        ol.Append(v.x, v.y)
    board.Add(z)
for (layer, s, x, y, size, angle) in getattr(L, "TEXTS", []):
    lay = {"F.SilkS": pcbnew.F_SilkS, "B.Cu": pcbnew.B_Cu, "F.Cu": pcbnew.F_Cu}[layer]
    text(lay, s, x, y, size, angle, mirror=(layer == "B.Cu"))

# ------------------------------------------------------------------ hand-routed tracks
LAY = {"B": pcbnew.B_Cu, "F": pcbnew.F_Cu}
byname = {n.GetNetname(): n for n in nets.values()}
ntracks = 0
for (net, layer, width, pts) in getattr(L, "TRACKS", []):
    for a, b in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(V(*a))
        t.SetEnd(V(*b))
        t.SetWidth(int(width * MM))
        t.SetLayer(LAY[layer])
        t.SetNet(byname[net])
        t.SetLocked(True)
        board.Add(t)
        ntracks += 1

pcbnew.SaveBoard(board_path, board)
print("board saved: %d footprints, %d hand tracks" % (len(board.GetFootprints()), ntracks))
