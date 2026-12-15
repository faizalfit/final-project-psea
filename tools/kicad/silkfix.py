"""Move footprint reference texts so they do not overlap silk, pads, other refs or the edge.
Usage (KiCad python): silkfix.py <in.kicad_pcb> <out.kicad_pcb>"""
import sys
import pcbnew

MM = 1_000_000
b = pcbnew.LoadBoard(sys.argv[1])
edge = b.GetBoardEdgesBoundingBox()
EDGE_M = int(1.0 * MM)
fps = list(b.GetFootprints())

# fixed obstacles: all silk shapes/texts except reference fields, and all pads
silk_items, pads = [], []
for fp in fps:
    for it in fp.GraphicalItems():
        if it.GetLayer() == pcbnew.F_SilkS and it.IsVisible() if hasattr(it, "IsVisible") else it.GetLayer() == pcbnew.F_SilkS:
            silk_items.append(it)
    v = fp.Value()
    if v.GetLayer() == pcbnew.F_SilkS and v.IsVisible():
        silk_items.append(v)
    for p in fp.Pads():
        pads.append(p)
for it in b.GetDrawings():
    if it.GetLayer() == pcbnew.F_SilkS:
        silk_items.append(it)


def inflate(bb, m):
    r = pcbnew.BOX2I(bb.GetPosition(), bb.GetSize())
    r.Inflate(int(m * MM))
    return r


bodies = [fp.GetCourtyard(pcbnew.F_CrtYd) for fp in fps]


def clashes(tb, placed, own=None):
    # text under another part is invisible after assembly
    if any(cy.OutlineCount() and cy.Contains(tb.GetCenter()) for cy, fp in zip(bodies, fps) if fp is not own):
        return True
    if (tb.GetLeft() < edge.GetLeft() + EDGE_M or tb.GetRight() > edge.GetRight() - EDGE_M or
            tb.GetTop() < edge.GetTop() + EDGE_M or tb.GetBottom() > edge.GetBottom() - EDGE_M):
        return True
    t2 = inflate(tb, 0.25)
    for it in silk_items:
        if it.HitTest(t2, False, 0):
            return True
    t3 = inflate(tb, 0.35)
    for p in pads:
        if p.HitTest(t3, False, 0):
            return True
    for q in placed:
        if q.Intersects(t2):
            return True
    return False


placed = []
# test points: print the signal name (the value field) next to the pad as well
for fp in fps:
    if not fp.GetReference().startswith("TP"):
        continue
    v = fp.Value()
    v.SetLayer(pcbnew.F_SilkS)
    v.SetVisible(True)
    v.SetTextSize(pcbnew.VECTOR2I(MM, MM))
    v.SetTextThickness(int(0.15 * MM))
    v.SetTextAngle(pcbnew.EDA_ANGLE(0, pcbnew.DEGREES_T))
    c, rad = fp.GetPosition(), int(1.6 * MM)
    ok = False
    for d in (0.4, 0.9, 1.6, 2.4, 3.2):
        for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, 1), (1, -1), (-1, -1)):
            v.SetPosition(c)
            bb = v.GetBoundingBox()
            g = rad + int(d * MM)
            v.SetPosition(pcbnew.VECTOR2I(c.x + dx * (g + bb.GetWidth() // 2), c.y + dy * (g + bb.GetHeight() // 2)))
            if not clashes(v.GetBoundingBox(), placed, fp):
                ok = True
                break
        if ok:
            break
    placed.append(v.GetBoundingBox())
    if not ok:
        print("no free spot for value of", fp.GetReference())
moved = failed = 0
# big parts first (fewer options), mounting holes: hide the reference
order = sorted(fps, key=lambda f: -f.GetCourtyard(pcbnew.F_CrtYd).BBox().GetArea() if f.GetCourtyard(pcbnew.F_CrtYd).OutlineCount() else 0)
for fp in order:
    ref = fp.Reference()
    if fp.GetReference().startswith("H"):
        ref.SetVisible(False)
        continue
    if not ref.IsVisible():
        continue
    cy = fp.GetCourtyard(pcbnew.F_CrtYd)
    cb = cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False)
    cx, cyy = cb.GetCenter().x, cb.GetCenter().y
    l, r, t, btm = cb.GetLeft(), cb.GetRight(), cb.GetTop(), cb.GetBottom()
    orig_pos, orig_ang = ref.GetPosition(), ref.GetTextAngle()
    ok = False
    for size in (1.0, 0.8):
        ref.SetTextSize(pcbnew.VECTOR2I(int(size * MM), int(size * MM)))
        ref.SetTextThickness(int(size * 0.15 * MM))
        cands = []
        for d in (0.6, 1.2, 2.0, 3.0):
            g = int(d * MM)
            cands += [((cx, t - g), 0), ((cx, btm + g), 0), ((l - g, cyy), 90), ((r + g, cyy), 90),
                      ((l, t - g), 0), ((r, t - g), 0), ((l, btm + g), 0), ((r, btm + g), 0)]
        # inside the body only as a last resort (hidden once the part is mounted)
        cands += [((cx, cyy), 0), ((cx, cyy), 90)]
        for (px, py), ang in cands:
            ref.SetTextAngle(pcbnew.EDA_ANGLE(ang, pcbnew.DEGREES_T))
            ref.SetPosition(pcbnew.VECTOR2I(int(px), int(py)))
            tb = ref.GetBoundingBox()
            # keep anchor-centred text fully on the requested side
            if ang == 0 and py < t:
                ref.SetPosition(pcbnew.VECTOR2I(int(px), int(py - tb.GetHeight() / 2)))
            elif ang == 0 and py > btm:
                ref.SetPosition(pcbnew.VECTOR2I(int(px), int(py + tb.GetHeight() / 2)))
            elif ang == 90 and px < l:
                ref.SetPosition(pcbnew.VECTOR2I(int(px - tb.GetWidth() / 2), int(py)))
            elif ang == 90 and px > r:
                ref.SetPosition(pcbnew.VECTOR2I(int(px + tb.GetWidth() / 2), int(py)))
            tb = ref.GetBoundingBox()
            if not clashes(tb, placed, fp):
                ok = True
                break
        if ok:
            break
    if ok:
        placed.append(ref.GetBoundingBox())
        moved += 1
    else:
        ref.SetPosition(orig_pos)
        ref.SetTextAngle(orig_ang)
        ref.SetTextSize(pcbnew.VECTOR2I(int(0.8 * MM), int(0.8 * MM)))
        placed.append(ref.GetBoundingBox())
        failed += 1
        print("no free spot for", fp.GetReference())
pcbnew.SaveBoard(sys.argv[2], b)
print("refs placed: %d, not placed: %d" % (moved, failed))
