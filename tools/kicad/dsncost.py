"""Add Freerouting autoroute_settings to a DSN so the top layer (F.Cu) is expensive.
Usage: python dsncost.py in.dsn out.dsn [fcu_cost=4.0] [via_cost=2000]"""
import re
import sys

src = open(sys.argv[1], encoding="utf-8").read()
fc = float(sys.argv[3]) if len(sys.argv) > 3 else 4.0
vc = int(sys.argv[4]) if len(sys.argv) > 4 else 2000
blk = """    (autoroute_settings
      (fanout off)
      (autoroute on)
      (postroute on)
      (vias on)
      (via_costs %d)
      (plane_via_costs %d)
      (start_ripup_costs 100)
      (start_pass_no 1)
      (layer_rule F.Cu
        (active on)
        (preferred_direction horizontal)
        (preferred_direction_trace_costs %.1f)
        (against_preferred_direction_trace_costs %.1f)
      )
      (layer_rule B.Cu
        (active on)
        (preferred_direction vertical)
        (preferred_direction_trace_costs 1.0)
        (against_preferred_direction_trace_costs 1.0)
      )
    )
""" % (vc, vc, fc, fc)
m = re.search(r"\n(\s*)\(via \"[^\"]+\"\)\n", src)
assert m, "no via line in structure"
out = src[:m.end()] + blk + src[m.end():]
open(sys.argv[2], "w", encoding="utf-8").write(out)
print("autoroute_settings added (F.Cu cost %.1f, via cost %d)" % (fc, vc))
