#!/bin/sh
# Run before every release. Also run tests/db_rules.sql with execute_sql (must answer RESULT: ALL OK). Needs: python3, playwright (pip install playwright), Google Chrome.
set -e
cd "$(dirname "$0")/.."
for f in index.html test/index.html; do node -e "const s=require('fs').readFileSync('$f','utf8');const re=/<script>([\\s\\S]*?)<\\/script>/g;let m;while(m=re.exec(s))new Function(m[1]);" && echo "syntax ok: $f"; done
python3 tests/smoke.py
ORBIS_TEST_PORT=9178 python3 tests/leak.py admin
ORBIS_TEST_PORT=9179 python3 tests/leak.py coadm
ORBIS_TEST_PORT=9240 python3 tests/flows.py   # real-situation tests (each one is a bug staff hit)
ORBIS_TEST_PORT=9246 python3 tests/speed.py   # pages must load in about one server round trip
ORBIS_TEST_PORT=9250 python3 tests/od_warn.py
ORBIS_TEST_PORT=9252 python3 tests/team_person.py
ORBIS_TEST_PORT=9254 python3 tests/my_avg.py
ORBIS_TEST_PORT=9255 python3 tests/pilot.py
ORBIS_TEST_PORT=9256 python3 tests/leave_cancel.py
ORBIS_TEST_PORT=9257 python3 tests/help_bubble.py
ORBIS_TEST_PORT=9259 python3 tests/register_xls.py
ORBIS_TEST_PORT=9260 python3 tests/fx_again.py
ORBIS_TEST_PORT=9261 python3 tests/notice_box.py
ORBIS_TEST_PORT=9262 python3 tests/open_update.py
ORBIS_TEST_PORT=9263 python3 tests/news_pic.py
ORBIS_TEST_PORT=9264 python3 tests/pu_done.py
ORBIS_TEST_PORT=9265 python3 tests/pu_only.py
ORBIS_TEST_PORT=9266 python3 tests/came_in.py
ORBIS_TEST_PORT=9267 python3 tests/kiosk_fresh.py
ORBIS_TEST_PORT=9268 python3 tests/pf_one.py
ORBIS_TEST_PORT=9269 python3 tests/outing.py
ORBIS_TEST_PORT=9270 python3 tests/task_lb.py
ORBIS_TEST_PORT=9271 python3 tests/weight_hrout.py
ORBIS_TEST_PORT=9272 python3 tests/early_leave.py
ORBIS_TEST_PORT=9273 python3 tests/adn_codes.py
ORBIS_TEST_PORT=9274 python3 tests/hol_offices.py
ORBIS_TEST_PORT=9275 python3 tests/dir_code.py
ORBIS_TEST_PORT=9276 python3 tests/fruit_load.py
ORBIS_TEST_PORT=9277 python3 tests/offline_dupes.py   # offline break end sent twice (30 Dec)
ORBIS_TEST_PORT=9278 python3 tests/ny_theme.py
ORBIS_TEST_PORT=9279 python3 tests/t0310.py
echo "ALL TESTS PASSED"
