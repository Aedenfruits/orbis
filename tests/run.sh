#!/bin/sh
# Run before every release. Needs: python3, playwright (pip install playwright), Google Chrome.
set -e
cd "$(dirname "$0")/.."
for f in index.html test/index.html; do node -e "const s=require('fs').readFileSync('$f','utf8');const re=/<script>([\\s\\S]*?)<\\/script>/g;let m;while(m=re.exec(s))new Function(m[1]);" && echo "syntax ok: $f"; done
python3 tests/smoke.py
ORBIS_TEST_PORT=9178 python3 tests/leak.py admin
ORBIS_TEST_PORT=9179 python3 tests/leak.py coadm
echo "ALL TESTS PASSED"
