"""Layout quality checks that DRC does not cover (run with KiCad's python):
decoupling distance, power loop area, length of the PWM comparator input, and F.Cu
links that end on a part which cannot be soldered from the top side.
Usage: check_layout.py <board.kicad_pcb>      exit code 1 if a target is missed
Distances are shortest paths inside the copper (tracks + pads + pours), 0.5 mm grid."""
import heapq
import json
import math
import re
import sys

import pcbnew

MM = 1_000_000
OX, OY = 40.0, 40.0
STEP = 0.5
b = pcbnew.LoadBoard(sys.argv[1])
P = lambda v: (v.x / MM - OX, v.y / MM - OY)
pads = {f.GetReference() + "." + p.GetNumber(): p for f in b.GetFootprints() for p in f.Pads() if p.GetNumber()}
tracks = list(b.GetTracks())
bad = []
_cache = {}


def cells(net):
    """{layer: set of grid cells covered by copper of the net}"""
    if net in _cache:
        return _cache[net]
    res = {}
    for lay in (pcbnew.B_Cu, pcbnew.F_Cu):
        ps = pcbnew.SHAPE_POLY_SET()
        items = [t for t in tracks if t.GetNetname() == net and t.IsOnLayer(lay)]
        items += [p for p in pads.values() if p.GetNetname() == net]
        for it in items:
            it.TransformShapeToPolygon(ps, lay, 0, 5000, pcbnew.ERROR_INSIDE)
        for z in b.Zones():
            if not z.GetIsRuleArea() and z.GetNetname() == net and z.IsOnLayer(lay):
                ps.Append(z.GetFilledPolysList(lay))
        ps.Simplify()
        s = set()
        for k in range(ps.OutlineCount()):
            one = pcbnew.SHAPE_POLY_SET(ps.Outline(k))
            for h in range(ps.HoleCount(k)):
                one.AddHole(ps.Hole(k, h))
            bb = one.BBox()
            x0, y0 = P(bb.GetPosition())
            x1, y1 = P(bb.GetEnd())
            for i in range(int(x0 / STEP) - 1, int(x1 / STEP) + 2):
                for j in range(int(y0 / STEP) - 1, int(y1 / STEP) + 2):
                    if one.Contains(pcbnew.VECTOR2I(int((i * STEP + OX) * MM), int((j * STEP + OY) * MM))):
                        s.add((i, j))
        res[lay] = s
    _cache[net] = res
    return res


def path(a, c):
    """(length mm, points, uses F.Cu) of the shortest copper path between two pads"""
    net = pads[a].GetNetname()
    assert net == pads[c].GetNetname(), (a, c)
    G = cells(net)
    centre = {(round(P(p.GetPosition())[0] / STEP), round(P(p.GetPosition())[1] / STEP))
              for p in pads.values() if p.GetNetname() == net}
    near = lambda q: min(G[pcbnew.B_Cu], key=lambda g: math.dist((g[0] * STEP, g[1] * STEP), q))
    s, e = near(P(pads[a].GetPosition())), near(P(pads[c].GetPosition()))
    src = (s, pcbnew.B_Cu)
    D, prev, h = {src: 0.0}, {}, [(0.0, src)]
    while h:
        d, u = heapq.heappop(h)
        if d > D[u]:
            continue
        (i, j), lay = u
        if (i, j) == e:
            r = [u]
            while r[-1] in prev:
                r.append(prev[r[-1]])
            return d, [(x * STEP, y * STEP) for (x, y), _ in r[::-1]], any(l == pcbnew.F_Cu for _, l in r)
        nb = [(((i + dx, j + dy), lay), STEP * math.hypot(dx, dy))
              for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]
        if (i, j) in centre:
            nb.append((((i, j), pcbnew.F_Cu if lay == pcbnew.B_Cu else pcbnew.B_Cu), 0.01))
        for v, w in nb:
            if v[0] in G[v[1]] and d + w < D.get(v, 1e9):
                D[v] = d + w
                prev[v] = u
                heapq.heappush(h, (d + w, v))
    return 1e9, [], False


def report(ok, text):
    print(("OK    " if ok else "GAGAL ") + text)
    if not ok:
        bad.append(text)


# DRC is only meaningful with the shop rules in the project file
pro = json.load(open(re.sub(r"\.kicad_pcb$", ".kicad_pro", sys.argv[1]), encoding="utf-8"))
rules = pro["board"]["design_settings"]["rules"]
clr = [rules["min_clearance"]] + [c["clearance"] for c in pro["net_settings"]["classes"]]
report(min(clr) >= 1.0 and rules["min_track_width"] >= 0.8 and rules["min_copper_edge_clearance"] >= 1.0,
       "aturan DRC di .kicad_pro: clearance %.1f, jalur %.1f, tepi %.1f mm"
       % (min(clr), rules["min_track_width"], rules["min_copper_edge_clearance"]))

LIMITS = [  # pad, pad, max mm, must stay on B.Cu
    ("C11.1", "U1.4", 15, True), ("C11.2", "U1.5", 15, True),
    ("C12.2", "U1.11", 15, True), ("C12.1", "U1.10", 15, True),
    ("C13.1", "U5.8", 15, True), ("C13.2", "U5.1", 15, True),
    ("C14.2", "U5.4", 15, True), ("C14.1", "U5.1", 25, True),
    ("R13.2", "U5.2", 30, True), ("D4.1", "U5.2", 30, True),
    ("J2.3", "C14.2", 40, True),
]
for a, c, lim, bcu in LIMITS:
    d, _, f = path(a, c)
    report(d <= lim and not (bcu and f), "%-5s -> %-5s %-5s %5.1f mm (maks %d)%s"
           % (a, c, pads[a].GetNetname(), d, lim, " lewat F.Cu" if f else ""))


def loop(name, limit, legs):
    pts = []
    for a, c in legs:
        pts += path(a, c)[1]
    area = abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]))) / 2
    report(area <= limit, "loop %-18s %5.0f mm2 (maks %d)" % (name, area, limit))


loop("C6-M1-D2-C4", 1200, [("C6.1", "M1.3"), ("M1.2", "D2.2"), ("D2.1", "C4.2"), ("C4.1", "C6.2")])
loop("C10-M1-D2-C8", 700, [("C10.1", "M1.3"), ("M1.2", "D2.2"), ("D2.1", "C8.1"), ("C8.2", "C10.2")])

# F.Cu links: which pads need solder on the top side when the holes are not plated
top = set()
for t in tracks:
    if t.GetLayer() == pcbnew.F_Cu and t.Type() == pcbnew.PCB_TRACE_T:
        for k, p in pads.items():
            if p.GetNetname() == t.GetNetname() and (p.HitTest(t.GetStart()) or p.HitTest(t.GetEnd())):
                top.add(k)
elco = {"C4", "C5", "C6", "C7", "C9", "C15", "C16", "C17"}
hard = sorted(k for k in top if k.split(".")[0] in elco or not re.match(r"(R|D|C|TP)\d", k) or k.startswith("D2."))
report(not hard, "ujung F.Cu: " + ", ".join(sorted(top)) + ("  -> sulit disolder dari atas: " + ", ".join(hard) if hard else ""))
vias = sum(1 for t in tracks if t.Type() == pcbnew.PCB_VIA_T)
wmin = min(t.GetWidth() for t in tracks) / MM
report(vias == 0 and wmin >= 0.8, "via %d, jalur tersempit %.2f mm" % (vias, wmin))
print("SEMUA TARGET TERCAPAI" if not bad else "%d TARGET GAGAL" % len(bad))
sys.exit(1 if bad else 0)
