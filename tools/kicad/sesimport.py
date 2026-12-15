"""Import a Freerouting SES into a board and save it under a new name.
Usage (KiCad python): sesimport.py <board.kicad_pcb> <in.ses> <out.kicad_pcb> [--lock]"""
import sys
import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
before = len(b.GetTracks())
locked_before = sum(1 for t in b.GetTracks() if t.IsLocked())
ok = pcbnew.ImportSpecctraSES(b, sys.argv[2])

tr = list(b.GetTracks())
vias = [t for t in tr if t.Type() == pcbnew.PCB_VIA_T]
fcu = [t for t in tr if t.Type() != pcbnew.PCB_VIA_T and t.GetLayer() == pcbnew.F_Cu]
narrow = [t for t in tr if t.Type() != pcbnew.PCB_VIA_T and t.GetWidth() < 800000]
if "--lock" in sys.argv:
    for t in tr:
        t.SetLocked(True)
flen = sum(t.GetLength() for t in fcu) / 1e6
fnets = sorted(set(t.GetNetname() for t in fcu))
print("import ok=%s tracks %d (locked %d) -> %d | vias %d | F.Cu segs %d, %.0f mm, nets %s | narrow<0.8 %d"
      % (ok, before, locked_before, len(tr), len(vias), len(fcu), flen, fnets, len(narrow)))
pcbnew.SaveBoard(sys.argv[3], b)
