"""Project symbol library PSEA_Kel2 (copies of KiCad library symbols with small fixes)."""
import copy

import kilib
from sexpr import Sym as S, dumps, find, findall

LIB = "PSEA_Kel2"


def _rename(node, newname):
    old = node[1].split(":", 1)[-1]
    node = copy.deepcopy(node)
    node[1] = newname
    for sub in findall(node, "symbol"):
        assert sub[1].startswith(old + "_"), sub[1]
        sub[1] = newname + sub[1][len(old):]
    return node


def _setprop(node, key, val):
    for p in findall(node, "property"):
        if p[1] == key:
            p[2] = val
            return
    raise KeyError(key)


def build(fp):
    """Return {name: node} with names without library prefix."""
    out = {}

    # LM311: BAL (5) and STRB (6) as passive so they may be tied together (README: "5 & 6 disambung")
    n = _rename(kilib.load("Comparator:LM311"), "LM311")
    for sub in findall(n, "symbol"):
        for p in findall(sub, "pin"):
            if find(p, "number")[1] in ("5", "6"):
                p[1] = S("passive")
    _setprop(n, "Footprint", fp["DIP8"])
    _setprop(n, "Description", "LM311 comparator, open collector. Pin BAL (5) dan STRB (6) dibuat passive "
                               "agar boleh disambung satu sama lain (anti-osilasi).")
    out["LM311"] = n

    n = _rename(kilib.load("Transistor_BJT:PN2222A"), "2N2222A")
    _setprop(n, "Value", "2N2222A")
    _setprop(n, "Footprint", fp["TO92"])
    _setprop(n, "Description", "NPN 2N2222A, TO-92, urutan kaki 1=E 2=B 3=C (cek datasheet part yang dibeli)")
    out["2N2222A"] = n

    n = _rename(kilib.load("Transistor_BJT:2N3906"), "2N2907A")
    _setprop(n, "Value", "2N2907A")
    _setprop(n, "Footprint", fp["TO92"])
    _setprop(n, "Datasheet", "https://www.onsemi.com/pdf/datasheet/pn2907a-d.pdf")
    _setprop(n, "Description", "PNP 2N2907A, TO-92, urutan kaki 1=E 2=B 3=C (cek datasheet part yang dibeli)")
    out["2N2907A"] = n
    return out


def write_lib(path, syms):
    doc = [S("kicad_symbol_lib"), [S("version"), 20251024], [S("generator"), "kicad_symbol_editor"],
           [S("generator_version"), "10.0"]]
    for name in sorted(syms):
        doc.append(syms[name])
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(dumps(doc) + "\n")
