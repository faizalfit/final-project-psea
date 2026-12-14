"""Minimal S-expression reader/writer for KiCad files.

Atoms are kept as `Sym` (bare word) or `str` (quoted string) so that
writing a file back keeps the original quoting.
"""
import re


class Sym(str):
    """Bare (unquoted) atom."""
    __slots__ = ()


_TOKEN = re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))', re.S)


def parse(text):
    pos = 0
    stack = [[]]
    n = len(text)
    while True:
        m = _TOKEN.match(text, pos)
        if not m:
            if text[pos:].strip():
                raise ValueError("parse error at %d: %r" % (pos, text[pos:pos + 40]))
            break
        pos = m.end()
        lp, rp, qs, at = m.groups()
        if lp:
            stack.append([])
        elif rp:
            node = stack.pop()
            stack[-1].append(node)
        elif qs is not None:
            stack[-1].append(_unescape(qs) if "\\" in qs else qs)
        else:
            stack[-1].append(Sym(at))
        if pos >= n:
            break
    assert len(stack) == 1, "unbalanced parentheses"
    return stack[0]


def _unescape(s):
    out = []
    i = 0
    while i < len(s):
        c = s[i]
        if c == "\\" and i + 1 < len(s):
            nxt = s[i + 1]
            out.append({"n": "\n", "t": "\t", "\\": "\\", '"': '"'}.get(nxt, "\\" + nxt))
            i += 2
        else:
            out.append(c)
            i += 1
    return "".join(out)


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def fmt_num(v):
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, int):
        return str(v)
    s = ("%.4f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def dumps(node, indent=0):
    """Serialize in KiCad style (one list per line, tab indented)."""
    if not isinstance(node, list):
        if isinstance(node, Sym):
            return str(node)
        if isinstance(node, (int, float)):
            return fmt_num(node)
        return q(node)
    tab = "\t" * indent
    simple = all(not isinstance(x, list) for x in node)
    if simple:
        return tab + "(" + " ".join(dumps(x) for x in node) + ")"
    out = [tab + "(" + " ".join(dumps(x) for x in node if not isinstance(x, list))]
    # keep order: atoms first on head line only if they precede lists
    head = []
    rest = []
    seen_list = False
    for x in node:
        if isinstance(x, list):
            seen_list = True
            rest.append(x)
        elif not seen_list:
            head.append(x)
        else:
            rest.append(x)
    out = [tab + "(" + " ".join(dumps(x) for x in head)]
    for x in rest:
        if isinstance(x, list):
            out.append(dumps(x, indent + 1))
        else:
            out.append("\t" * (indent + 1) + dumps(x))
    out.append(tab + ")")
    return "\n".join(out)


def find(node, key):
    """First child list whose head is key."""
    for x in node:
        if isinstance(x, list) and x and x[0] == key:
            return x
    return None


def findall(node, key):
    return [x for x in node if isinstance(x, list) and x and x[0] == key]


def walk(node):
    yield node
    for x in node:
        if isinstance(x, list):
            yield from walk(x)
