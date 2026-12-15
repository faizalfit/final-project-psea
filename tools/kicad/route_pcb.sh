#!/bin/sh
# Bangun ulang PCB dari pcb_layout.py (posisi komponen + semua jalur, digambar tangan):
#   gen_pcb.py      footprint, net, posisi, jalur
#   add_pours.py    copper pour GND dan GNDPWR di B.Cu
#   silkfix.py      rapikan label + nama sinyal di titik ukur
#   DRC + parity skematik, lalu check_layout.py (decoupling, loop daya, ujung F.Cu)
# Hasilnya selalu sama; tidak perlu autorouter.
#
# PERINGATAN: menimpa <folder>/inverting_buck_boost_kel2.kicad_pcb. Setelah PCB diedit
# manual di KiCad, file KiCad-lah sumber utamanya; jangan jalankan ini ke folder kicad/.
#
# Pakai (Git Bash, dari folder repo):
#   cp -r kicad /tmp/pcb_baru
#   sh tools/kicad/route_pcb.sh /tmp/pcb_baru
#   sh tools/kicad/export_fab.sh /tmp/pcb_baru
set -e
W="$(cd "$1" && (pwd -W 2>/dev/null || pwd))"; G="$(cd "$(dirname "$0")" && (pwd -W 2>/dev/null || pwd))"
K="/d/Program Files/KiCad/10.0/bin/kicad-cli.exe"; KP="/d/Program Files/KiCad/10.0/bin/python.exe"
N=inverting_buck_boost_kel2; B="$W/$N.kicad_pcb"; T="$W/route"
rm -rf "$T"; mkdir -p "$T"
# pcbnew (Python) menimpa .kicad_pro dengan aturan bawaan (clearance 0,2 mm) saat menyimpan.
# Simpan aturan asli, pakai juga untuk file sementara, dan kembalikan sebelum tiap DRC.
cp "$W/$N.kicad_pro" "$T/asli.pro"
aturan() { cp "$T/asli.pro" "$W/$N.kicad_pro"; cp "$T/asli.pro" "$T/pour.kicad_pro"; }
"$K" sch export netlist --format kicadsexpr -o "$T/kicad.net" "$W/$N.kicad_sch" > /dev/null
"$KP" "$G/gen_pcb.py" "$W" "$T/kicad.net" "$G/pcb_layout.py"
aturan
echo "--- sebelum pour"
"$K" pcb drc --severity-error -o "$T/drc_jalur.rpt" "$B" | grep -i found
"$KP" "$G/add_pours.py" "$B" "$T/pour.kicad_pcb" "$G/pcb_layout.py"
aturan
"$KP" "$G/silkfix.py" "$T/pour.kicad_pcb" "$B"
aturan
echo "--- akhir"
"$K" pcb drc --severity-all --schematic-parity -o "$T/drc.rpt" "$B" | grep -i found
"$KP" "$G/check_layout.py" "$B"
