"""Load and flatten symbols from KiCad .kicad_sym libraries."""
import copy
import os

from sexpr import Sym, parse, find, findall

KICAD = r"D:\Program Files\KiCad\10.0"
SYMDIR = os.path.join(KICAD, "share", "kicad", "symbols")

_cache = {}


def _lib(path):
    if path not in _cache:
        with open(path, encoding="utf-8") as f:
            _cache[path] = parse(f.read())[0]
    return _cache[path]


def _raw(libpath, name):
    lib = _lib(libpath)
    for s in findall(lib, "symbol"):
        if s[1] == name:
            return s
    raise KeyError(name)


def flatten(libpath, name):
    """Return a symbol node with `extends` resolved, named `name` (no lib prefix)."""
    sym = copy.deepcopy(_raw(libpath, name))
    ext = find(sym, "extends")
    if not ext:
        return sym
    parent = flatten(libpath, ext[1])
    pname = parent[1]
    out = [Sym("symbol"), name]
    child_props = {p[1]: p for p in findall(sym, "property")}
    for item in parent[2:]:
        if isinstance(item, list) and item[0] == "property":
            if item[1] in child_props:
                out.append(child_props.pop(item[1]))
            else:
                out.append(item)
        elif isinstance(item, list) and item[0] == "symbol":
            sub = copy.deepcopy(item)
            assert sub[1].startswith(pname + "_")
            sub[1] = name + sub[1][len(pname):]
            out.append(sub)
        else:
            # simple flags (exclude_from_sim, in_bom, ...): child wins if present
            if isinstance(item, list):
                c = find(sym, item[0])
                out.append(copy.deepcopy(c) if c else item)
            else:
                out.append(item)
    # child-only properties (rare): insert after the last property
    if child_props:
        idx = max(i for i, x in enumerate(out) if isinstance(x, list) and x[0] == "property")
        for p in child_props.values():
            idx += 1
            out.insert(idx, p)
    # child-only flags not in parent
    for item in sym[2:]:
        if isinstance(item, list) and item[0] not in ("property", "symbol", "extends") and not find(out, item[0]):
            out.insert(2, item)
    return out


def load(lib_id):
    """lib_id like 'Device:R' -> flattened node renamed to 'Device:R'."""
    lib, name = lib_id.split(":", 1)
    node = flatten(os.path.join(SYMDIR, lib + ".kicad_sym"), name)
    node[1] = lib_id
    return node


def pins(node):
    """List of dicts: unit, number, name, type, x, y (lib coords, Y up)."""
    base = node[1].split(":", 1)[-1]
    res = []
    for sub in findall(node, "symbol"):
        tail = sub[1][len(base) + 1:]
        unit, style = (int(t) for t in tail.split("_"))
        for p in findall(sub, "pin"):
            at = find(p, "at")
            res.append(dict(unit=unit, style=style, type=str(p[1]),
                            name=find(p, "name")[1], number=find(p, "number")[1],
                            x=float(at[1]), y=float(at[2]), angle=float(at[3]),
                            length=float(find(p, "length")[1]),
                            hidden=any(isinstance(x, Sym) and x == "hide" for x in p)
                            or (find(p, "hide") is not None and find(p, "hide")[1] == "yes")))
    return res


def prop(node, key):
    for p in findall(node, "property"):
        if p[1] == key:
            return p[2]
    return None
