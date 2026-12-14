#!/bin/sh
# Bangun ulang proyek KiCad dari skrip + jalankan semua cek.
# PERINGATAN: menimpa skematik di <folder_keluaran>. Setelah skematik diedit manual
# di KiCad, file KiCad-lah sumber utamanya; jangan jalankan ini ke folder kicad/ lagi.
#
# Pakai (Git Bash, dari folder repo):
#   "/d/Program Files/LTSpice/LTspice.exe" -netlist ltspice/02_komponen_nyata.asc
#   sh tools/kicad/build_all.sh /tmp/kicad_baru ltspice/02_komponen_nyata.net
set -e
OUT="$1"; LTNET="$2"
K="/d/Program Files/KiCad/10.0/bin/kicad-cli.exe"; KP="/d/Program Files/KiCad/10.0/bin/python.exe"
G="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$OUT"
python -X utf8 "$G/gen_sch.py" "$OUT"
python -X utf8 "$G/gen_pro.py" "$OUT"
"$KP" "$G/gen_fp.py" "$OUT/PSEA_Kel2.pretty" > /dev/null
cd "$OUT"
"$K" sch upgrade --force inverting_buck_boost_kel2.kicad_sch | tail -1
"$K" sch erc --severity-all -o erc.rpt inverting_buck_boost_kel2.kicad_sch | head -1
"$K" sch export netlist --format kicadsexpr -o kicad.net inverting_buck_boost_kel2.kicad_sch > /dev/null
python -X utf8 "$G/check_net.py" "$LTNET" kicad.net | tail -1
"$KP" "$G/check_fp.py" kicad.net . fptest.kicad_pcb | tail -1
"$K" pcb drc --severity-all -o drc.rpt fptest.kicad_pcb | grep -i found
