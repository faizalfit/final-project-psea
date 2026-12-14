"""Write .kicad_pro, sym-lib-table and fp-lib-table into a project dir.
Usage: python gen_pro.py <project_dir>"""
import json
import os
import sys

D = sys.argv[1]
NAME = "inverting_buck_boost_kel2"
TEMPLATE = r"D:\Program Files\KiCad\10.0\share\kicad\template\kicad.kicad_pro"

with open(TEMPLATE, encoding="utf-8") as f:
    pro = json.load(f)


def netclass(name, track, prio, color):
    return {
        "bus_width": 12, "clearance": 1.0, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25,
        "diff_pair_width": 0.2, "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1,
        "name": name, "pcb_color": color, "priority": prio, "schematic_color": "rgba(0, 0, 0, 0.000)",
        "track_width": track, "tuning_profile": "", "via_diameter": 2.0, "via_drill": 0.8, "wire_width": 6,
    }


pro["meta"]["filename"] = NAME + ".kicad_pro"
pro["net_settings"] = {
    "classes": [
        netclass("Default", 0.8, 2147483647, "rgba(0, 0, 0, 0.000)"),
        netclass("Power", 3.0, 0, "rgb(255, 128, 0)"),
    ],
    "meta": {"version": 5},
    "net_colors": None,
    "netclass_assignments": None,
    "netclass_patterns": [{"netclass": "Power", "pattern": p}
                          for p in ("+12P", "GNDPWR", "/vin", "/sw", "/vout")],
}
pro["board"]["design_settings"]["track_widths"] = [0.0, 0.8, 1.5, 3.0]
pro["board"]["design_settings"]["via_dimensions"] = [{"diameter": 0.0, "drill": 0.0},
                                                     {"diameter": 2.0, "drill": 0.8}]
pro["text_variables"] = {"KELOMPOK": "Kelompok 2"}

with open(os.path.join(D, NAME + ".kicad_pro"), "w", encoding="utf-8", newline="\n") as f:
    json.dump(pro, f, indent=2)
    f.write("\n")

with open(os.path.join(D, "sym-lib-table"), "w", encoding="utf-8", newline="\n") as f:
    f.write('(sym_lib_table\n\t(version 7)\n\t(lib (name "PSEA_Kel2") (type "KiCad") '
            '(uri "${KIPRJMOD}/PSEA_Kel2.kicad_sym") (options "") '
            '(descr "Simbol khusus proyek: LM311, 2N2222A, 2N2907A"))\n)\n')
with open(os.path.join(D, "fp-lib-table"), "w", encoding="utf-8", newline="\n") as f:
    f.write('(fp_lib_table\n\t(version 7)\n\t(lib (name "PSEA_Kel2") (type "KiCad") '
            '(uri "${KIPRJMOD}/PSEA_Kel2.pretty") (options "") '
            '(descr "Footprint THT untuk aturan cetak lokal (clearance 1 mm)"))\n)\n')
print("project files written")
