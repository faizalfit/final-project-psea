"""Build the project footprint library PSEA_Kel2.pretty (KiCad 10 python).

Rules from the local PCB shop: track 0.8 mm, clearance 1 mm, single layer.
Pads are enlarged (>= 2 mm where pitch allows) and narrowed to <= 1.5 mm where
the pin pitch is 2.54 mm, so that pad-to-pad gaps stay >= 1 mm.
Usage: python gen_fp.py <output .pretty dir>
"""
import math
import os
import sys

import pcbnew

KLIB = r"D:\Program Files\KiCad\10.0\share\kicad\footprints"
OUT = sys.argv[1]
LIBNAME = "PSEA_Kel2"
MM = 1_000_000
L = pcbnew.F_Cu


def V(x, y):
    return pcbnew.VECTOR2I(int(round(x * MM)), int(round(y * MM)))


def load(lib, name):
    fp = pcbnew.FootprintLoad(os.path.join(KLIB, lib + ".pretty"), name)
    assert fp is not None, (lib, name)
    return fp


def set_pad(p, w, h=None, drill=None, shape=None):
    h = w if h is None else h
    p.SetSize(L, V(w, h))
    if shape is not None:
        p.SetShape(L, shape)
    if drill is not None:
        p.SetDrillSize(V(drill, drill))


def new_pad(fp, num, x, y, w, h, drill, shape):
    p = pcbnew.PAD(fp)
    p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
    p.SetLayerSet(p.PTHMask())
    p.SetNumber(num)
    p.SetPosition(V(x, y))
    set_pad(p, w, h, drill, shape)
    if shape == pcbnew.PAD_SHAPE_ROUNDRECT:
        p.SetRoundRectRadiusRatio(L, 0.25)
    fp.Add(p)
    return p


def npth(fp, x, y, d):
    p = pcbnew.PAD(fp)
    p.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
    p.SetLayerSet(p.UnplatedHoleMask())
    p.SetNumber("")
    p.SetPosition(V(x, y))
    set_pad(p, d, d, d, pcbnew.PAD_SHAPE_CIRCLE)
    fp.Add(p)


def line(fp, layer, a, b, w):
    s = pcbnew.PCB_SHAPE(fp)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(V(*a))
    s.SetEnd(V(*b))
    s.SetLayer(layer)
    s.SetWidth(int(w * MM))
    fp.Add(s)


def circle(fp, layer, c, r, w):
    s = pcbnew.PCB_SHAPE(fp)
    s.SetShape(pcbnew.SHAPE_T_CIRCLE)
    s.SetCenter(V(*c))
    s.SetEnd(V(c[0] + r, c[1]))
    s.SetLayer(layer)
    s.SetWidth(int(w * MM))
    fp.Add(s)


def text(fp, layer, s, x, y, size=1.0):
    t = pcbnew.PCB_TEXT(fp)
    t.SetText(s)
    t.SetLayer(layer)
    t.SetPosition(V(x, y))
    t.SetTextSize(V(size, size))
    t.SetTextThickness(int(0.15 * MM * size))
    fp.Add(t)


# ---------------------------------------------------------------- silk clip
def pad_dist(px, py, pad):
    """Distance from point to pad copper outline (mm, negative inside)."""
    pos = pad.GetPosition()
    sz = pad.GetSize(L)
    cx, cy = pos.x / MM, pos.y / MM
    w, h = sz.x / MM, sz.y / MM
    shp = pad.GetShape(L)
    if shp in (pcbnew.PAD_SHAPE_CIRCLE, pcbnew.PAD_SHAPE_OVAL):
        r = min(w, h) / 2
    elif shp == pcbnew.PAD_SHAPE_ROUNDRECT:
        r = min(w, h) * pad.GetRoundRectRadiusRatio(L)
    else:
        r = 0
    dx = max(abs(px - cx) - (w / 2 - r), 0)
    dy = max(abs(py - cy) - (h / 2 - r), 0)
    return math.hypot(dx, dy) - r


def shape_points(s):
    """Polyline approximation of a silk shape."""
    k = s.GetShape()
    if k == pcbnew.SHAPE_T_SEGMENT:
        a, b = s.GetStart(), s.GetEnd()
        n = max(2, int(math.hypot(b.x - a.x, b.y - a.y) / MM / 0.05))
        return [(a.x / MM + (b.x - a.x) / MM * i / n, a.y / MM + (b.y - a.y) / MM * i / n) for i in range(n + 1)]
    if k in (pcbnew.SHAPE_T_ARC, pcbnew.SHAPE_T_CIRCLE):
        c = s.GetCenter()
        cx, cy = c.x / MM, c.y / MM
        r = s.GetRadius() / MM
        if k == pcbnew.SHAPE_T_CIRCLE:
            a0, sweep = 0.0, 2 * math.pi
        else:
            st = s.GetStart()
            a0 = math.atan2(st.y / MM - cy, st.x / MM - cx)
            sweep = math.radians(s.GetArcAngle().AsDegrees())
        n = max(8, int(abs(sweep) * r / 0.05))
        return [(cx + r * math.cos(a0 + sweep * i / n), cy + r * math.sin(a0 + sweep * i / n)) for i in range(n + 1)]
    if k == pcbnew.SHAPE_T_RECTANGLE:
        a, b = s.GetStart(), s.GetEnd()
        x0, y0, x1, y1 = a.x / MM, a.y / MM, b.x / MM, b.y / MM
        pts = []
        for (p, q) in [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]:
            n = max(2, int(math.hypot(q[0] - p[0], q[1] - p[1]) / 0.05))
            pts += [(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) for i in range(n + 1)]
        return pts
    return None


def clip_silk(fp, gap=0.2):
    """Remove silkscreen within `gap` of any pad copper (DRC silk-over-copper clean)."""
    pads = list(fp.Pads())
    todo = [g for g in fp.GraphicalItems()
            if g.GetClass() == "PCB_SHAPE" and g.GetLayer() == pcbnew.F_SilkS]
    for s in todo:
        pts = shape_points(s)
        if pts is None:
            continue
        w = s.GetWidth() / MM
        keep = [min(pad_dist(x, y, p) for p in pads) > gap + w / 2 for x, y in pts] if pads else [True] * len(pts)
        if all(keep):
            continue
        kind = s.GetShape()
        if kind == pcbnew.SHAPE_T_CIRCLE:
            # closed curve: start the walk at a removed point so no kept run wraps around
            pts, keep = pts[:-1], keep[:-1]
            i0 = keep.index(False)
            pts, keep = pts[i0:] + pts[:i0], keep[i0:] + keep[:i0]
        emit = _emit_arc if kind in (pcbnew.SHAPE_T_ARC, pcbnew.SHAPE_T_CIRCLE) else _emit
        fp.Remove(s)
        run = []
        for (x, y), k in zip(pts, keep):
            if k:
                run.append((x, y))
            else:
                emit(fp, run, w)
                run = []
        emit(fp, run, w)


def _emit_arc(fp, run, w):
    """Kept part of an arc/circle -> one true arc (start, mid, end)."""
    if len(run) < 3:
        return
    s = pcbnew.PCB_SHAPE(fp)
    s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetArcGeometry(V(*run[0]), V(*run[len(run) // 2]), V(*run[-1]))
    s.SetLayer(pcbnew.F_SilkS)
    s.SetWidth(int(w * MM))
    fp.Add(s)


def _emit(fp, run, w):
    if len(run) < 2:
        return
    # merge collinear points
    out = [run[0]]
    for i in range(1, len(run) - 1):
        (x0, y0), (x1, y1), (x2, y2) = out[-1], run[i], run[i + 1]
        if abs((x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0)) > 1e-4:
            out.append(run[i])
    out.append(run[-1])
    for a, b in zip(out, out[1:]):
        if math.hypot(b[0] - a[0], b[1] - a[1]) > 0.02:
            line(fp, pcbnew.F_SilkS, a, b, w)


def redo_courtyard(fp, margin=0.25, extra=None):
    """Replace courtyard with a rectangle around pads + old courtyard + extra boxes."""
    xs, ys = [], []
    for g in list(fp.GraphicalItems()):
        if g.GetClass() == "PCB_SHAPE" and g.GetLayer() == pcbnew.F_CrtYd:
            bb = g.GetBoundingBox()
            xs += [bb.GetLeft() / MM, bb.GetRight() / MM]
            ys += [bb.GetTop() / MM, bb.GetBottom() / MM]
            fp.Remove(g)
    for p in fp.Pads():
        bb = p.GetBoundingBox()
        xs += [bb.GetLeft() / MM - margin, bb.GetRight() / MM + margin]
        ys += [bb.GetTop() / MM - margin, bb.GetBottom() / MM + margin]
    for (x0, y0, x1, y1) in (extra or []):
        xs += [x0, x1]
        ys += [y0, y1]
    x0, x1 = math.floor(min(xs) * 20) / 20, math.ceil(max(xs) * 20) / 20
    y0, y1 = math.floor(min(ys) * 20) / 20, math.ceil(max(ys) * 20) / 20
    for a, b in [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]:
        line(fp, pcbnew.F_CrtYd, a, b, 0.05)


def finish(fp, name, descr, keywords=None):
    fp.SetFPID(pcbnew.LIB_ID(LIBNAME, name))
    fp.SetValue(name)
    fp.SetLibDescription(descr)
    if keywords:
        fp.SetKeywords(keywords)
    clip_silk(fp)
    IO.FootprintSave(OUT, fp)
    print("saved", name)


# ---------------------------------------------------------------- footprints
os.makedirs(OUT, exist_ok=True)
IO = pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.KICAD_SEXP)
CIRCLE, OVAL, RECT, RR = (pcbnew.PAD_SHAPE_CIRCLE, pcbnew.PAD_SHAPE_OVAL,
                          pcbnew.PAD_SHAPE_RECT, pcbnew.PAD_SHAPE_ROUNDRECT)
SHOP = " Aturan cetak: pad besar, celah antar-pad >= 1 mm."

# Axial resistors / diode: 2.2 mm pads
for lib, base, name, drill, descr in [
    ("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal",
     "R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal_Pad2.2mm", 0.9, "Resistor 1/4 W, jarak kaki 10,16 mm."),
    ("Resistor_THT", "R_Axial_DIN0309_L9.0mm_D3.2mm_P12.70mm_Horizontal",
     "R_Axial_DIN0309_L9.0mm_D3.2mm_P12.70mm_Horizontal_Pad2.2mm", 0.9, "Resistor 1/2 W, jarak kaki 12,7 mm."),
    ("Diode_THT", "D_DO-35_SOD27_P7.62mm_Horizontal",
     "D_DO-35_SOD27_P7.62mm_Horizontal_Pad2.2mm", 0.9, "Dioda DO-35 (1N4148), pad 1 = katoda."),
]:
    fp = load(lib, base)
    for p in fp.Pads():
        set_pad(p, 2.2, 2.2, drill)
    redo_courtyard(fp)
    finish(fp, name, descr + SHOP)

# DIP: pads 2.4 x 1.5 (gap 1.04 mm along the 2.54 pitch); body silk moved inward
for n in (8, 14):
    fp = load("Package_DIP", "DIP-%d_W7.62mm" % n)
    for p in fp.Pads():
        shape = RR if p.GetNumber() == "1" else OVAL
        set_pad(p, 2.4, 1.5, 0.8, shape)
        if shape == RR:
            p.SetRoundRectRadiusRatio(L, 0.25)
    for g in fp.GraphicalItems():
        if g.GetClass() == "PCB_SHAPE" and g.GetLayer() == pcbnew.F_SilkS:
            for get, setf in ((g.GetStart, g.SetStart), (g.GetEnd, g.SetEnd)):
                v = get()
                x = v.x / MM
                if abs(x - 1.16) < 0.01:
                    setf(V(1.55, v.y / MM))
                elif abs(x - 6.46) < 0.01:
                    setf(V(6.07, v.y / MM))
    redo_courtyard(fp)
    finish(fp, "DIP-%d_W7.62mm_Pad1.5x2.4mm" % n,
           "DIP-%d 300 mil, pad oval 2,4 x 1,5 mm, bor 0,8 mm (pakai soket IC)." % n + SHOP)

# TO-92 inline wide (legs bent to 2.54 mm): oval 1.5 x 2.4
fp = load("Package_TO_SOT_THT", "TO-92_Inline_Wide")
for p in fp.Pads():
    shape = RR if p.GetNumber() == "1" else OVAL
    set_pad(p, 1.5, 2.4, 0.8, shape)
    if shape == RR:
        p.SetRoundRectRadiusRatio(L, 0.25)
redo_courtyard(fp)
finish(fp, "TO-92_Inline_Wide_Pad1.5x2.4mm",
       "TO-92, kaki dilebarkan ke 2,54 mm. Urutan pad 1-2-3 mengikuti simbol (E-B-C / REF-A-K)." + SHOP)

# TO-220 vertical, middle leg bent 3.81 mm to the front (away from the tab/heatsink)
fp = load("Package_TO_SOT_THT", "TO-220-3_Vertical")
for p in fp.Pads():
    num = p.GetNumber()
    if num == "2":
        p.SetPosition(V(2.54, 3.81))
    shape = RR if num == "1" else CIRCLE
    set_pad(p, 3.0, 3.0, 1.3, shape)
    if shape == RR:
        p.SetRoundRectRadiusRatio(L, 0.25)
text(fp, pcbnew.F_SilkS, "kaki 2 ditekuk", 2.54, 6.6, 0.8)
redo_courtyard(fp, extra=[(-2.71, -3.40, 7.79, 1.50)])
finish(fp, "TO-220-3_Vertical_Staggered_Pad3.0mm",
       "TO-220 tegak + heatsink, kaki tengah (pad 2) ditekuk 3,81 mm ke depan. Tab = pad 2." + SHOP)

# Electrolytics
for d, base in ((10.0, "CP_Radial_D10.0mm_P5.00mm"), (12.5, "CP_Radial_D12.5mm_P5.00mm")):
    fp = load("Capacitor_THT", base)
    for p in fp.Pads():
        set_pad(p, 2.4, 2.4, 1.0)
    redo_courtyard(fp)
    finish(fp, base + "_Pad2.4mm", "Elco radial D%.1f mm, jarak kaki 5 mm, pad 1 = kaki +." % d + SHOP)

# 5 mm electrolytic with legs bent out to 5 mm pitch (built from scratch)
fp = pcbnew.FOOTPRINT(None)
fp.SetAttributes(pcbnew.FP_THROUGH_HOLE)
new_pad(fp, "1", 0, 0, 2.2, 2.2, 0.9, RR)
new_pad(fp, "2", 5.0, 0, 2.2, 2.2, 0.9, CIRCLE)
circle(fp, pcbnew.F_SilkS, (2.5, 0), 2.62, 0.12)
circle(fp, pcbnew.F_Fab, (2.5, 0), 2.5, 0.1)
line(fp, pcbnew.F_SilkS, (-0.4, -2.3), (0.6, -2.3), 0.12)   # "+" mark
line(fp, pcbnew.F_SilkS, (0.1, -2.8), (0.1, -1.8), 0.12)
fp.Reference().SetPosition(V(2.5, -3.8))
fp.Value().SetPosition(V(2.5, 3.8))
fp.Value().SetLayer(pcbnew.F_Fab)
redo_courtyard(fp, extra=[(-0.25, -2.9, 5.25, 2.9)])
m3d = pcbnew.FP_3DMODEL()
m3d.m_Filename = "${KICAD10_3DMODEL_DIR}/Capacitor_THT.3dshapes/CP_Radial_D5.0mm_P2.50mm.step"
m3d.m_Offset = pcbnew.VECTOR3D(1.25, 0, 0)        # body centred between the spread legs
fp.Models().push_back(m3d)
finish(fp, "CP_Radial_D5.0mm_P5.00mm_Pad2.2mm",
       "Elco radial D5 mm (10 uF, 2,2 uF), kaki dibengkokkan ke jarak 5 mm, pad 1 = kaki +." + SHOP)

# Film / ceramic capacitors
for lib, base in (("Capacitor_THT", "C_Rect_L7.2mm_W4.5mm_P5.00mm"),
                  ("Capacitor_THT", "C_Disc_D5.0mm_W2.5mm_P5.00mm")):
    fp = load(lib, base)
    for p in fp.Pads():
        set_pad(p, 2.2, 2.2, 0.9)
    redo_courtyard(fp)
    short = base
    finish(fp, short + "_Pad2.2mm", "Kapasitor jarak kaki 5 mm." + SHOP)

# Ready-made 100 uH 3 A toroid lying flat (outline sized for a T106 core)
fp = pcbnew.FOOTPRINT(None)
fp.SetAttributes(pcbnew.FP_THROUGH_HOLE)
new_pad(fp, "1", -5.08, 9.0, 3.2, 3.2, 1.4, RR)
new_pad(fp, "2", 5.08, 9.0, 3.2, 3.2, 1.4, CIRCLE)
npth(fp, 0, 0, 3.5)
circle(fp, pcbnew.F_SilkS, (0, 0), 15.0, 0.12)
circle(fp, pcbnew.F_SilkS, (0, 0), 6.9, 0.12)
circle(fp, pcbnew.F_Fab, (0, 0), 13.5, 0.1)
circle(fp, pcbnew.F_Fab, (0, 0), 7.25, 0.1)
circle(fp, pcbnew.F_CrtYd, (0, 0), 15.5, 0.05)
text(fp, pcbnew.F_SilkS, "100uH 3A", 0, -10.5, 1.0)
fp.Reference().SetPosition(V(0, -16.5))
fp.Value().SetPosition(V(0, 16.5))
fp.Value().SetLayer(pcbnew.F_Fab)
finish(fp, "L_Toroid_T106_Horizontal_P10.16mm",
       "Toroid jadi 100 uH 3 A, posisi tidur, D badan maks 30 mm (seukuran T106). "
       "Lubang tengah 3,5 mm untuk baut nilon / cable tie." + SHOP)

# 16 mm potentiometer (PCB legs at 5 mm pitch, or wires to a panel pot)
fp = pcbnew.FOOTPRINT(None)
fp.SetAttributes(pcbnew.FP_THROUGH_HOLE)
new_pad(fp, "1", -5.0, 0, 2.6, 2.6, 1.3, RR)
new_pad(fp, "2", 0, 0, 2.6, 2.6, 1.3, CIRCLE)
new_pad(fp, "3", 5.0, 0, 2.6, 2.6, 1.3, CIRCLE)
circle(fp, pcbnew.F_SilkS, (0, -9.0), 8.1, 0.12)
circle(fp, pcbnew.F_Fab, (0, -9.0), 8.0, 0.1)
text(fp, pcbnew.F_SilkS, "1  W  3", 0, 2.6, 0.8)
fp.Reference().SetPosition(V(0, -18.5))
fp.Value().SetPosition(V(0, -9.0))
fp.Value().SetLayer(pcbnew.F_Fab)
redo_courtyard(fp, extra=[(-8.35, -17.35, 8.35, 1.55)])
finish(fp, "Potentiometer_16mm_Single_P5.00mm",
       "Potensiometer 16 mm, 3 kaki jarak 5 mm (pad 2 = wiper). Bisa juga disambung kabel ke potensio panel." + SHOP)

# Net tie for the GND / PGND star point, larger pads
fp = load("NetTie", "NetTie-2_THT_Pad1.0mm")
for p in fp.Pads():
    set_pad(p, 2.0, 2.0, 0.8)
redo_courtyard(fp)
finish(fp, "NetTie-2_THT_Pad2.0mm", "Net tie titik bintang GND kontrol - GND daya (PGND), pad 2 mm, bor 0,8 mm.")
