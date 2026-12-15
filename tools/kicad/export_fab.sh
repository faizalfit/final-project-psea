#!/bin/sh
# export_fab.sh <folder_proyek> : Gerber + drill (+ zip), PDF per layer (1:1, hitam-putih),
# versi cermin F.Cu/B.Cu, peta bor 1:1, PDF gabungan siap kirim, dan render 3D, semua ke <folder_proyek>/fab
K="/d/Program Files/KiCad/10.0/bin/kicad-cli.exe"
N=inverting_buck_boost_kel2
T=$(cd "$(dirname "$0")" && pwd -W)
cd "$1" || exit 1
rm -rf fab; mkdir -p fab/gerber fab/pdf fab/3d
"$K" pcb export gerbers -o fab/gerber/ -l F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,Edge.Cuts --subtract-soldermask $N.kicad_pcb > /dev/null
"$K" pcb export drill -o fab/gerber/ --excellon-separate-th $N.kicad_pcb > /dev/null
"$K" pcb export pdf -o fab/pdf/ -l F.Cu,B.Cu,F.Silkscreen,F.Mask,B.Mask --cl Edge.Cuts --mode-separate --black-and-white --drill-shape-opt 1 $N.kicad_pcb > /dev/null
"$K" pcb export pdf -o fab/pdf/${N}-F_Cu_mirror.pdf -l F.Cu,Edge.Cuts --mode-single --mirror --black-and-white --drill-shape-opt 1 $N.kicad_pcb > /dev/null
"$K" pcb export pdf -o fab/pdf/${N}-B_Cu_mirror.pdf -l B.Cu,Edge.Cuts --mode-single --mirror --black-and-white --drill-shape-opt 1 $N.kicad_pcb > /dev/null
"$K" pcb export pdf -o fab/pdf/${N}-overview.pdf -l F.Cu,B.Cu,F.Silkscreen,Edge.Cuts --mode-single --ibt $N.kicad_pcb > /dev/null
"$K" pcb render -o fab/3d/${N}-top.png -w 1800 -h 1200 --side top --quality high --background opaque $N.kicad_pcb > /dev/null
"$K" pcb render -o fab/3d/${N}-bottom.png -w 1800 -h 1200 --side bottom --quality high --background opaque $N.kicad_pcb > /dev/null
"$K" pcb render -o fab/3d/${N}-iso.png -w 1800 -h 1200 --side top --rotate "-40,0,-25" --zoom 0.9 --quality high --background opaque --perspective $N.kicad_pcb > /dev/null
(cd fab/gerber && python -c "
import zipfile, glob
with zipfile.ZipFile('../${N}-gerber.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for f in sorted(glob.glob('*')):
        if not f.endswith('.pdf'):
            z.write(f)
")
python "$T/make_fab_pdf.py" .
find fab -type f | sort
