"""Compare the KiCad netlist against the LTspice netlist of 02_komponen_nyata.asc.
Usage: python check_net.py <ltspice .net> <kicad netlist (kicadsexpr)>"""
import sys
from collections import defaultdict

from sexpr import parse, find, findall

LT, KN = sys.argv[1], sys.argv[2]

# ------------------------------------------------------------------ LTspice
lt = {}
for line in open(LT, encoding="utf-8", errors="replace"):
    line = line.strip()
    if not line or line[0] in "*.;+":
        continue
    tok = line.split()
    name = tok[0].replace("X§", "").replace("X\xa7", "")
    nports = {"R": 2, "C": 2, "L": 2, "D": 2, "V": 2, "S": 4, "Q": 4, "M": 4}
    if name.startswith("U") and tok[0].startswith("X"):
        n = 6 if "LM311" in line else 5
    else:
        n = nports[name[0]]
    lt[name] = tok[1:1 + n]

# --------------------------------------------------- mapping LTspice -> KiCad
# fixed: LTspice (element, port index) -> KiCad (ref, pin)
OPA = {"U1": ("3", "2", "1"), "U2": ("5", "6", "7"), "U3": ("10", "9", "8"), "U4": ("12", "13", "14")}
fixed = {}        # (ref, pin) -> LTspice node
pairs = []        # symmetric two-terminal: ((ref,'1'),(ref,'2'), {nodeA,nodeB})
removed = {"Vin", "Rsrc", "V1", "V2", "V3", "Rload", "Rstep", "S1", "Vref_TL431"}

for el, nodes in lt.items():
    if el in removed:
        continue
    if el in OPA:
        inp, inn, out = OPA[el]
        fixed[("U1", inp)] = nodes[0]
        fixed[("U1", inn)] = nodes[1]
        fixed[("U1", "4")] = nodes[2]
        fixed[("U1", "11")] = nodes[3]
        fixed[("U1", out)] = nodes[4]
    elif el == "U5":
        for port, pin in zip(nodes, ("2", "3", "8", "4", "7", "1")):
            fixed[("U5", pin)] = port
    elif el in ("D1", "D3", "D4"):           # SPICE: anode cathode ; 1N4148: 1=K 2=A
        fixed[(el, "2")], fixed[(el, "1")] = nodes
    elif el == "D2":                         # dual common cathode: 1,3 = A, 2 = K
        fixed[("D2", "1")] = fixed[("D2", "3")] = nodes[0]
        fixed[("D2", "2")] = nodes[1]
    elif el in ("Q1", "Q2"):                 # C B E ; footprint 1=E 2=B 3=C
        fixed[(el, "3")], fixed[(el, "2")], fixed[(el, "1")] = nodes[:3]
    elif el == "M1":                         # D G S ; IRF9540N 1=G 2=D 3=S
        fixed[("M1", "2")], fixed[("M1", "1")], fixed[("M1", "3")] = nodes[:3]
        assert nodes[3] == nodes[2], "body must equal source"
    elif el == "C4":                         # vout 0 -> polarised: + (1) to GND, - (2) to vout
        fixed[("C4", "2")], fixed[("C4", "1")] = nodes
    elif el in ("C5", "C6"):                 # +12V ss / +12P 0 -> + (1) first node
        fixed[(el, "1")], fixed[(el, "2")] = nodes
    elif el == "Rpot":                       # Rpot N008 sum -> RV1 1 / 3 (wiper 2 tied to 3)
        fixed[("RV1", "1")], fixed[("RV1", "3")] = nodes
    else:                                    # R*, C1-C3, L1
        pairs.append(((el, "1"), (el, "2"), set(nodes)))

# KiCad-only parts, in LTspice node names (new nodes: vin, bal, snub)
extra_fixed = {
    ("C7", "1"): "0", ("C7", "2"): "vout",
    ("C9", "1"): "+12P", ("C9", "2"): "0",
    ("C15", "1"): "+12V", ("C15", "2"): "0",
    ("C16", "1"): "0", ("C16", "2"): "-12V",
    ("C17", "1"): "+12P", ("C17", "2"): "0",
    ("U6", "1"): "+2V5", ("U6", "2"): "0", ("U6", "3"): "+2V5",
    ("RV1", "2"): "sum",
    ("J1", "1"): "vin", ("J1", "2"): "0",
    ("J2", "1"): "+12V", ("J2", "2"): "0", ("J2", "3"): "-12V",
    ("J3", "1"): "vout", ("J3", "2"): "0",
    ("NT1", "1"): "0", ("NT1", "2"): "0",
    ("U5", "5"): "bal", ("U5", "6"): "bal",
    ("TP1", "1"): "ramp", ("TP2", "1"): "vc", ("TP3", "1"): "ss", ("TP4", "1"): "gate",
    ("TP5", "1"): "sw", ("TP6", "1"): "vout", ("TP7", "1"): "0",
}
extra_pairs = [
    ("C8", {"vout", "0"}), ("C10", {"+12P", "0"}), ("C11", {"+12V", "0"}), ("C12", {"0", "-12V"}),
    ("C13", {"+12V", "0"}), ("C14", {"0", "-12V"}), ("C18", {"+12P", "0"}),
    ("R14", {"sw", "snub"}), ("C19", {"snub", "vout"}), ("R15", {"+12V", "+2V5"}), ("F1", {"vin", "+12P"}),
]
fixed.update(extra_fixed)
pairs += [((r, "1"), (r, "2"), s) for r, s in extra_pairs]

# PGND side of the star point (design intent)
PGND = {("J1", "2"), ("J3", "2"), ("C6", "2"), ("C9", "2"), ("C10", None), ("L1", None), ("C4", "1"),
        ("C7", "1"), ("C8", None), ("Q2", "3"), ("C17", "2"), ("C18", None), ("NT1", "2")}

# ------------------------------------------------------------------ KiCad
doc = parse(open(KN, encoding="utf-8").read())[0]
kpin = {}
knet_pins = defaultdict(set)
for net in findall(find(doc, "nets"), "net"):
    name = find(net, "name")[1]
    for node in findall(net, "node"):
        key = (find(node, "ref")[1], find(node, "pin")[1])
        kpin[key] = name
        knet_pins[name].add(key)
comps = [find(c, "ref")[1] for c in findall(find(doc, "components"), "comp")]

errors = []
# star point
gnd_nets = {kpin[("NT1", "1")], kpin[("NT1", "2")]}
print("star point NT1 joins nets:", sorted(gnd_nets))
for (ref, pin), net in sorted(kpin.items()):
    if net in gnd_nets:
        on_p = net == kpin[("NT1", "2")]
        want_p = (ref, pin) in PGND or (ref, None) in PGND
        if on_p != want_p:
            errors.append("%s.%s on %s but should be on %s" % (ref, pin, net, "PGND" if want_p else "GND"))


def K(key):
    net = kpin.get(key)
    if net is None:
        errors.append("KiCad pin %s.%s missing from netlist" % key)
        return None
    return "GND*" if net in gnd_nets else net


phi = {}     # LTspice node -> KiCad net
inv = {}


def bind(node, net, why):
    if net is None:
        return
    if node in phi and phi[node] != net:
        errors.append("node %s maps to both %s and %s (%s)" % (node, phi[node], net, why))
    if net in inv and inv[net] != node:
        errors.append("KiCad net %s carries both LTspice nodes %s and %s (%s)" % (net, inv[net], node, why))
    phi.setdefault(node, net)
    inv.setdefault(net, node)


for key, node in fixed.items():
    bind(node, K(key), "%s.%s" % key)
pending = list(pairs)
for _ in range(10):
    rest = []
    for a, b, nodes in pending:
        na, nb = K(a), K(b)
        known = [n for n in nodes if n in phi]
        if len(nodes) == 1:
            (n,) = nodes
            bind(n, na, a[0]); bind(n, nb, a[0])
        elif len(known) == 2:
            if {phi[n] for n in nodes} != {na, nb}:
                errors.append("%s: KiCad nets %s vs expected %s" % (a[0], {na, nb}, {phi[n] for n in nodes}))
        elif len(known) == 1:
            k = known[0]
            other = (nodes - {k}).pop()
            if phi[k] == na:
                bind(other, nb, a[0])
            elif phi[k] == nb:
                bind(other, na, a[0])
            else:
                errors.append("%s: neither pin on %s (%s)" % (a[0], phi[k], k))
        else:
            rest.append((a, b, nodes))
    pending = rest
    if not pending:
        break
for a, b, nodes in pending:
    errors.append("could not resolve %s %s" % (a[0], nodes))

# every KiCad pin must be expected
expected_keys = set(fixed) | {p[0] for p in pairs} | {p[1] for p in pairs}
for key in kpin:
    if key not in expected_keys:
        errors.append("unexpected KiCad pin %s.%s on %s" % (key[0], key[1], kpin[key]))
for key in expected_keys:
    if key not in kpin:
        errors.append("expected pin %s.%s not in KiCad netlist" % key)

lt_nodes = {n for el, ns in lt.items() if el not in removed for n in ns}
print("LTspice node -> KiCad net:")
for n in sorted(phi, key=str.lower):
    tag = "" if n in lt_nodes else "   (baru, tidak ada di LTspice)"
    print("   %-6s -> %-14s %d pin%s" % (n, phi[n], len([k for k, v in kpin.items()
                                                          if (("GND*" if v in gnd_nets else v) == phi[n])]), tag))
missing = lt_nodes - set(phi) - {"N005", "N007", "stp"}
for n in missing:
    errors.append("LTspice node %s not found in KiCad" % n)
print("components in KiCad netlist:", len(comps))
if errors:
    print("\nERRORS (%d):" % len(errors))
    for e in errors:
        print("  -", e)
    sys.exit(1)
print("\nOK: every LTspice connection is present in KiCad, and nothing else.")
