"""Remove tracks that KiCad's DRC reports as dangling (short router stubs).
Usage (KiCad python): dropstubs.py <board.kicad_pcb> <drc.json> <out.kicad_pcb>
<drc.json> from: kicad-cli pcb drc --format json --severity-all"""
import json
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
d = json.load(open(sys.argv[2], encoding="utf-8"))
ids = {it["uuid"] for v in d["violations"] if v["type"] == "track_dangling" for it in v["items"]}
gone = 0
for t in list(b.GetTracks()):
    if t.Type() == pcbnew.PCB_TRACE_T and t.m_Uuid.AsString() in ids:
        print("  dangling %s %.2f mm removed" % (t.GetNetname(), pcbnew.ToMM(t.GetLength())))
        b.Delete(t)
        gone += 1
pcbnew.SaveBoard(sys.argv[3], b)
print("dangling tracks removed:", gone)
