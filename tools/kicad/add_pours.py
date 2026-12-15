"""Add the copper pours of pcb_layout.py (ZONES, NOPOUR) on B.Cu and fill them.
Usage (KiCad python): add_pours.py <in.kicad_pcb> <out.kicad_pcb> <layout.py>"""
import importlib.util
import math
import sys

import pcbnew

MM = 1_000_000
OX, OY = 40.0, 40.0
spec = importlib.util.spec_from_file_location("layout", sys.argv[3])
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)
b = pcbnew.LoadBoard(sys.argv[1])


def outline(z, pts):
    z.SetLayer(pcbnew.B_Cu)
    o = z.Outline()
    o.NewOutline()
    for x, y in pts:
        o.Append(int(round((x + OX) * MM)), int(round((y + OY) * MM)))
    b.Add(z)


for x, y, r in L.NOPOUR:
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowTracks(False)
    z.SetDoNotAllowVias(False)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    z.SetDoNotAllowZoneFills(True)
    z.SetZoneName("SEKRUP")
    outline(z, [(x + r * math.cos(k * math.pi / 12), y + r * math.sin(k * math.pi / 12)) for k in range(24)])
for net, pts in L.ZONES:
    z = pcbnew.ZONE(b)
    z.SetLocalClearance(1 * MM)
    z.SetMinThickness(int(0.8 * MM))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(int(0.8 * MM))
    z.SetThermalReliefSpokeWidth(int(1.2 * MM))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetZoneName(net)
    outline(z, pts)
    z.SetNet(b.FindNet(net))          # after Add(), otherwise the zone keeps net 0
    assert z.GetNetname() == net
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
for z in b.Zones():
    if not z.GetIsRuleArea():
        p = z.GetFilledPolysList(pcbnew.B_Cu)
        print("pour %-7s %5.0f mm2, %d bagian" % (z.GetNetname(), p.Area() / 1e12, p.OutlineCount()))
pcbnew.SaveBoard(sys.argv[2], b)
