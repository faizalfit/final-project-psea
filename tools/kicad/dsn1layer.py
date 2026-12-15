"""Make a single-layer (B.Cu only) copy of a KiCad Specctra DSN.
Usage: python dsn1layer.py in.dsn out.dsn [--drop-net NAME ...]
--drop-net removes a net from the network, so the router leaves it for pass 2."""
import re
import sys

src = open(sys.argv[1], encoding="utf-8").read()


def span_end(s, i):
    """index just past the ')' matching the '(' at s[i]; DSN strings use '"'."""
    depth, j, inq = 0, i, False
    while j < len(s):
        c = s[j]
        if inq:
            if c == '"':
                inq = False
        elif c == '"':
            inq = True
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return j + 1
        j += 1
    raise ValueError("unbalanced")


# hide the (string_quote ") line from the scanner
src = src.replace('(string_quote ")', "(string_quote QQ)")
out, i, removed = [], 0, 0
pat = re.compile(r'\((?:shape|layer|wire|keepout\s+"[^"]*")\s+(?:\(\w+\s+)?F\.Cu\b')
while True:
    m = pat.search(src, i)
    if not m:
        out.append(src[i:])
        break
    out.append(src[i:m.start()])
    i = span_end(src, m.start())
    removed += 1
drop = [sys.argv[k + 1] for k, a in enumerate(sys.argv) if a == "--drop-net"]
res = "".join(out)
for name in drop:
    m = re.search(r"\(net \"?%s\"?\s+\(pins" % re.escape(name), res)
    if not m:
        raise SystemExit("net not found: " + name)
    e = span_end(res, m.start())
    res = res[:m.start()] + res[e:]
    removed += 1
    # also drop it from the net class member lists
    def strip_member(mc, name=name):
        head = mc.group(0)
        return re.sub(r'(?<=\s)"?%s"?(?=[\s)])' % re.escape(name), "", head)
    res = re.sub(r"\(class [^(]*", strip_member, res)
res = res.replace("(index 1)", "(index 0)").replace("(string_quote QQ)", '(string_quote ")')
open(sys.argv[2], "w", encoding="utf-8").write(res)
print("removed F.Cu items:", removed, "| F.Cu left:", res.count("F.Cu"))
