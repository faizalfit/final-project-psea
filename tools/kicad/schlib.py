"""Helpers to build a KiCad 10 schematic (.kicad_sch) programmatically."""
import copy
import uuid

import kilib
from sexpr import Sym as S, dumps, find, findall

NS = uuid.UUID("6f1c2d6e-5a8b-4c55-9a43-2f0d7b8e1a10")
EPS = 1e-6


def R(v):
    return round(v + 0.0, 4)


def pt(p):
    return (R(p[0]), R(p[1]))


def xform(lx, ly, rot, mirror):
    if rot == 0:
        X, Y = lx, -ly
    elif rot == 90:
        X, Y = -ly, -lx
    elif rot == 180:
        X, Y = -lx, ly
    elif rot == 270:
        X, Y = ly, lx
    else:
        raise ValueError(rot)
    if mirror == "x":
        Y = -Y
    elif mirror == "y":
        X = -X
    return X, Y


def font(size=1.27, bold=False):
    f = [S("font"), [S("size"), size, size]]
    if bold:
        f.append([S("bold"), S("yes")])
    return f


def effects(size=1.27, justify=None, hide=False, bold=False):
    e = [S("effects"), font(size, bold)]
    if justify:
        e.append([S("justify")] + [S(j) for j in justify.split()])
    return e


class Schematic:
    def __init__(self, project, paper="A3"):
        self.project = project
        self.paper = paper
        self._n = 0
        self.root_uuid = self.uid("root")
        self.libsyms = {}
        self.insts = []
        self.wires = []
        self.labels = []
        self.texts = []
        self.rects = []
        self.junctions = []
        self.title = {}
        self.pwr_n = 0
        self.flg_n = 0
        self.custom = {}  # lib_id -> node (project library symbols)

    # ------------------------------------------------------------------
    def uid(self, key=None):
        self._n += 1
        return str(uuid.uuid5(NS, "%s-%d" % (key or "", self._n)))

    def lib(self, lib_id):
        if lib_id not in self.libsyms:
            if lib_id in self.custom:
                node = copy.deepcopy(self.custom[lib_id])
            else:
                node = kilib.load(lib_id)
            self.libsyms[lib_id] = node
        return self.libsyms[lib_id]

    # ------------------------------------------------------------------
    def sym(self, lib_id, ref, value, at, rot=0, mirror=None, unit=1, fp=None,
            fields="auto", ref_at=None, val_at=None, ref_just=None, val_just=None,
            hide_ref=False, hide_val=False, in_bom=True, on_board=True, extra=None, dnp=False):
        node = self.lib(lib_id)
        allpins = kilib.pins(node)
        pins = {}
        for p in allpins:
            if p["unit"] in (0, unit):
                X, Y = xform(p["x"], p["y"], rot, mirror)
                pins.setdefault(p["number"], []).append(pt((at[0] + X, at[1] + Y)))
        inst = dict(lib_id=lib_id, ref=ref, value=value, at=pt(at), rot=rot, mirror=mirror,
                    unit=unit, fp=fp, pins=pins, in_bom=in_bom, on_board=on_board, dnp=dnp,
                    uuid=self.uid(ref), extra=extra or {}, hide_ref=hide_ref, hide_val=hide_val,
                    node=node)
        # field placement
        x, y = at
        if fields == "auto":
            lp = {p[1]: p for p in findall(node, "property")}

            def fpos(key):
                a = find(lp[key], "at")
                X, Y = xform(float(a[1]), float(a[2]), rot, mirror)
                return (x + X, y + Y)
            ref_at = ref_at or fpos("Reference")
            val_at = val_at or fpos("Value")
        elif fields == "R":      # text to the right of a vertical part
            ref_at = ref_at or (x + 2.54, y - 1.27)
            val_at = val_at or (x + 2.54, y + 1.27)
            ref_just = ref_just or "left"
            val_just = val_just or "left"
        elif fields == "L":
            ref_at = ref_at or (x - 2.54, y - 1.27)
            val_at = val_at or (x - 2.54, y + 1.27)
            ref_just = ref_just or "right"
            val_just = val_just or "right"
        elif fields == "H":      # horizontal part: ref above, value below
            ref_at = ref_at or (x, y - 2.54)
            val_at = val_at or (x, y + 2.54)
        elif fields == "OPAMP":
            ref_at = ref_at or (x + 3.81, y - 5.08)
            val_at = val_at or (x + 3.81, y + 5.08)
            ref_just = ref_just or "left"
            val_just = val_just or "left"
        inst.update(ref_at=pt(ref_at), val_at=pt(val_at), ref_just=ref_just, val_just=val_just)
        self.insts.append(inst)
        return inst

    def pin(self, inst, num, idx=0):
        return inst["pins"][str(num)][idx]

    def power(self, lib_id, at, rot=0, mirror=None, flag=False):
        if flag:
            self.flg_n += 1
            ref = "#FLG%02d" % self.flg_n
        else:
            self.pwr_n += 1
            ref = "#PWR%02d" % self.pwr_n
        value = lib_id.split(":")[1]
        return self.sym(lib_id, ref, value, at, rot=rot, mirror=mirror, unit=1, fp="",
                        hide_ref=True, in_bom=False, on_board=False)

    def wire(self, *pts):
        pts = [pt(p) for p in pts]
        for a, b in zip(pts, pts[1:]):
            if a == b:
                continue
            if abs(a[0] - b[0]) > EPS and abs(a[1] - b[1]) > EPS:
                raise ValueError("diagonal wire %s -> %s" % (a, b))
            self.wires.append((a, b))

    def label(self, name, at, angle=0):
        self.labels.append((name, pt(at), angle))

    def text(self, s, at, size=1.27, bold=False, justify="left bottom"):
        self.texts.append((s, pt(at), size, bold, justify))

    def rect(self, a, b):
        self.rects.append((pt(a), pt(b)))

    # ------------------------------------------------------------------
    def _connection_points(self):
        pins = []
        for inst in self.insts:
            for num, lst in inst["pins"].items():
                for p in lst:
                    pins.append((p, inst["ref"], num))
        return pins

    @staticmethod
    def _on_interior(p, a, b):
        (x, y), (x1, y1), (x2, y2) = p, a, b
        if abs(x1 - x2) < EPS:  # vertical
            return abs(x - x1) < EPS and min(y1, y2) + EPS < y < max(y1, y2) - EPS
        return abs(y - y1) < EPS and min(x1, x2) + EPS < x < max(x1, x2) - EPS

    def finalize(self):
        """Split wires at T points / labels, add junctions, sanity checks."""
        pins = self._connection_points()
        errors = []
        # pins must never sit in the middle of a wire
        for p, ref, num in pins:
            for a, b in self.wires:
                if self._on_interior(p, a, b):
                    errors.append("pin %s.%s at %s lies inside wire %s-%s" % (ref, num, p, a, b))
        # split wires at other wires' endpoints and at labels
        split_pts = set()
        for a, b in self.wires:
            split_pts.add(a)
            split_pts.add(b)
        for _, p, _ in self.labels:
            split_pts.add(p)
        changed = True
        while changed:
            changed = False
            new = []
            for a, b in self.wires:
                cut = None
                for p in split_pts:
                    if self._on_interior(p, a, b):
                        cut = p
                        break
                if cut:
                    new += [(a, cut), (cut, b)]
                    changed = True
                else:
                    new.append((a, b))
            self.wires = new
        # overlapping collinear wires are an error
        segs = self.wires
        for i in range(len(segs)):
            for j in range(i + 1, len(segs)):
                a, b = segs[i]
                c, d = segs[j]
                if {a, b} == {c, d}:
                    errors.append("duplicate wire %s-%s" % (a, b))
                elif self._on_interior(c, a, b) or self._on_interior(d, a, b):
                    errors.append("overlapping wires %s-%s / %s-%s" % (a, b, c, d))
        # degree count
        deg = {}
        for a, b in self.wires:
            deg[a] = deg.get(a, 0) + 1
            deg[b] = deg.get(b, 0) + 1
        pin_at = {}
        for p, ref, num in pins:
            pin_at.setdefault(p, []).append((ref, num))
        label_at = {p for _, p, _ in self.labels}
        for p, d in deg.items():
            n = d + len(pin_at.get(p, []))
            if n >= 3:
                self.junctions.append(p)
            if d == 1 and p not in pin_at and p not in label_at:
                errors.append("dangling wire end at %s" % (p,))
        for name, p, _ in self.labels:
            if p not in deg and p not in pin_at:
                errors.append("label %s at %s not on a wire/pin" % (name, p))
        # unconnected pins (excluding power-symbol pins handled by ERC)
        for p, ref, num in pins:
            if p not in deg and len(pin_at[p]) < 2 and p not in label_at:
                errors.append("pin %s.%s at %s unconnected" % (ref, num, p))
        return errors

    # ------------------------------------------------------------------
    def _prop(self, key, val, at, angle=0, hide=False, justify=None):
        node = [S("property"), key, val, [S("at"), at[0], at[1], angle]]
        if hide:
            node.append([S("hide"), S("yes")])
        node.append(effects(justify=justify))
        return node

    def _inst_node(self, inst):
        rot = inst["rot"]
        fang = 90 if rot in (90, 270) else 0
        n = [S("symbol"), [S("lib_id"), inst["lib_id"]],
             [S("at"), inst["at"][0], inst["at"][1], rot]]
        if inst["mirror"]:
            n.append([S("mirror"), S(inst["mirror"])])
        n += [[S("unit"), inst["unit"]],
              [S("exclude_from_sim"), S("no")],
              [S("in_bom"), S("yes" if inst["in_bom"] else "no")],
              [S("on_board"), S("yes" if inst["on_board"] else "no")],
              [S("dnp"), S("yes" if inst["dnp"] else "no")],
              [S("uuid"), inst["uuid"]]]
        node = inst["node"]
        lp = {p[1]: p for p in findall(node, "property")}
        at = inst["at"]
        n.append(self._prop("Reference", inst["ref"], inst["ref_at"], fang, inst["hide_ref"], inst["ref_just"]))
        n.append(self._prop("Value", inst["value"], inst["val_at"], fang, inst["hide_val"], inst["val_just"]))
        fp = inst["fp"] if inst["fp"] is not None else (lp["Footprint"][2] if "Footprint" in lp else "")
        n.append(self._prop("Footprint", fp, at, 0, True))
        n.append(self._prop("Datasheet", lp["Datasheet"][2] if "Datasheet" in lp else "", at, 0, True))
        n.append(self._prop("Description", lp["Description"][2] if "Description" in lp else "", at, 0, True))
        for k, v in inst["extra"].items():
            n.append(self._prop(k, v, at, 0, True))
        for num in inst["pins"]:
            n.append([S("pin"), num, [S("uuid"), self.uid(inst["ref"] + num)]])
        n.append([S("instances"), [S("project"), self.project,
                                   [S("path"), "/" + self.root_uuid,
                                    [S("reference"), inst["ref"]], [S("unit"), inst["unit"]]]]])
        return n

    def build(self):
        doc = [S("kicad_sch"), [S("version"), 20260306], [S("generator"), "eeschema"],
               [S("generator_version"), "10.0"], [S("uuid"), self.root_uuid], [S("paper"), self.paper]]
        if self.title:
            tb = [S("title_block")]
            for k in ("title", "date", "rev", "company"):
                if k in self.title:
                    tb.append([S(k), self.title[k]])
            for i, c in enumerate(self.title.get("comments", []), 1):
                tb.append([S("comment"), i, c])
            doc.append(tb)
        doc.append([S("lib_symbols")] + [self.libsyms[k] for k in sorted(self.libsyms)])
        for p in self.junctions:
            doc.append([S("junction"), [S("at"), p[0], p[1]], [S("diameter"), 0],
                        [S("color"), 0, 0, 0, 0], [S("uuid"), self.uid("j")]])
        for a, b in self.wires:
            doc.append([S("wire"), [S("pts"), [S("xy"), a[0], a[1]], [S("xy"), b[0], b[1]]],
                        [S("stroke"), [S("width"), 0], [S("type"), S("default")]],
                        [S("uuid"), self.uid("w")]])
        for a, b in self.rects:
            doc.append([S("rectangle"), [S("start"), a[0], a[1]], [S("end"), b[0], b[1]],
                        [S("stroke"), [S("width"), 0], [S("type"), S("dash")]],
                        [S("fill"), [S("type"), S("none")]], [S("uuid"), self.uid("r")]])
        for s, p, size, bold, just in self.texts:
            doc.append([S("text"), s, [S("exclude_from_sim"), S("no")], [S("at"), p[0], p[1], 0],
                        effects(size=size, justify=just, bold=bold), [S("uuid"), self.uid("t")]])
        for name, p, ang in self.labels:
            just = "left bottom" if ang in (0, 90) else "right bottom"
            doc.append([S("label"), name, [S("at"), p[0], p[1], ang],
                        [S("fields_autoplaced"), S("yes")],
                        effects(justify=just), [S("uuid"), self.uid("l")]])
        for inst in self.insts:
            doc.append(self._inst_node(inst))
        doc.append([S("sheet_instances"), [S("path"), "/", [S("page"), "1"]]])
        doc.append([S("embedded_fonts"), S("no")])
        return dumps(doc) + "\n"
