# run.sh tag file sed-expr
cd "$(dirname "$0")"; rm -rf "sim_$1"; cp -r "$(dirname "$0")/../ltspice" "sim_$1"; cd "sim_$1"; sed -i "$3" $2.asc
timeout 560 "/d/Program Files/LTSpice/LTspice.exe" -b $2.asc; echo "=== $1 rc=$?"
python -c "
b=open('$2.log','rb').read();t=b.decode('utf-16-le' if b[1:2]==b'\0' else 'utf8','replace')
import re
for l in t.splitlines():
  if re.search(r':.*=|rror|elapsed|FAIL|step',l): print(l[:160].encode('ascii','replace').decode())"
