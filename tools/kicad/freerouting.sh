#!/bin/sh
# freerouting.sh <in.dsn> <out.ses> <passes> [opsi freerouting lain...]
# Butuh Freerouting CLI 2.x: FREEROUTING=/path/ke/freerouting-cli(.exe)
# Neckdown dimatikan agar tidak ada jalur < 0.8 mm; analytics/telemetri dimatikan.
FR="${FREEROUTING:?isi FREEROUTING=path ke freerouting-cli}"
IN="$1"; OUT="$2"; MP="$3"; shift 3
"$FR" -de "$IN" -do "$OUT" --router.max_passes="$MP" --router.automatic_neckdown=false \
  --router.copper_to_edge_clearance_um=1100 --usage_and_diagnostic_data.disable_analytics=true \
  --profile.allow_telemetry=false --router.autorouter.fallback_strategies=fanout-retry,open-escape,continue-no-neck "$@" > "$OUT.log" 2>&1
grep -E "Auto-routing stage completed|unrouted connection" "$OUT.log" | tail -1 | sed 's/.*completed: //'
