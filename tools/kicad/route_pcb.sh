#!/bin/sh
# Bangun ulang PCB dari pcb_layout.py (posisi komponen + jalur daya yang digambar tangan),
# lalu autoroute sisanya dengan Freerouting dalam 2 tahap:
#   1) semua net di B.Cu saja, kecuali -12V dan /vcl (topologinya tidak bisa 1 layer)
#   2) -12V dan /vcl boleh di F.Cu; jalur tahap 1 dikunci.
# Lalu label komponen dirapikan (silkfix.py) dan DRC + parity skematik dijalankan.
#
# PERINGATAN: menimpa <folder>/inverting_buck_boost_kel2.kicad_pcb. Setelah PCB diedit
# manual di KiCad, file KiCad-lah sumber utamanya; jangan jalankan ini ke folder kicad/.
#
# Pakai (Git Bash, dari folder repo):
#   cp -r kicad /tmp/pcb_baru
#   FREEROUTING=/path/freerouting-cli.exe sh tools/kicad/route_pcb.sh /tmp/pcb_baru
#   sh tools/kicad/export_fab.sh /tmp/pcb_baru
set -e
# path gaya Windows (pwd -W) karena MSYS2_ARG_CONV_EXCL di bawah mematikan konversi path Git Bash
W="$(cd "$1" && (pwd -W 2>/dev/null || pwd))"; G="$(cd "$(dirname "$0")" && (pwd -W 2>/dev/null || pwd))"
K="/d/Program Files/KiCad/10.0/bin/kicad-cli.exe"; KP="/d/Program Files/KiCad/10.0/bin/python.exe"
N=inverting_buck_boost_kel2; B="$W/$N.kicad_pcb"; T="$W/route"
mkdir -p "$T"
"$K" sch export netlist --format kicadsexpr -o "$T/kicad.net" "$W/$N.kicad_sch" > /dev/null
"$KP" "$G/gen_pcb.py" "$W" "$T/kicad.net" "$G/pcb_layout.py"
"$KP" "$G/dsnexport.py" "$B" "$T/all.dsn" > /dev/null
MSYS2_ARG_CONV_EXCL="*" python "$G/dsn1layer.py" "$T/all.dsn" "$T/p1.dsn" --drop-net -12V --drop-net /vcl
echo "--- tahap 1: B.Cu saja"
sh "$G/freerouting.sh" "$T/p1.dsn" "$T/p1.ses" 40
"$KP" "$G/sesimport.py" "$B" "$T/p1.ses" "$T/p1.kicad_pcb" --lock
"$KP" "$G/dsnexport.py" "$T/p1.kicad_pcb" "$T/p2r.dsn" > /dev/null
python "$G/dsncost.py" "$T/p2r.dsn" "$T/p2.dsn" 5.0 3000 > /dev/null
echo "--- tahap 2: -12V dan /vcl boleh F.Cu"
sh "$G/freerouting.sh" "$T/p2.dsn" "$T/p2.ses" 30 --router.scoring.via_costs=2000
"$KP" "$G/sesimport.py" "$T/p1.kicad_pcb" "$T/p2.ses" "$T/p2.kicad_pcb"
# kadang Freerouting meninggalkan potongan jalur pendek yang ujungnya menggantung: buang
"$K" pcb drc --severity-all --format json -o "$T/p2.drc.json" "$T/p2.kicad_pcb" > /dev/null
"$KP" "$G/dropstubs.py" "$T/p2.kicad_pcb" "$T/p2.drc.json" "$T/p3.kicad_pcb"
"$KP" "$G/silkfix.py" "$T/p3.kicad_pcb" "$B"
"$K" pcb drc --severity-all --schematic-parity -o "$T/drc.rpt" "$B" | grep -i found
