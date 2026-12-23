# A second correction for the same day must not look like a duplicate: approvers see what was already approved and what changes (Jiji, 21 Dec)
import sys; sys.path.insert(0,'tests')
from harness import *
ok=True
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME); pg=b.new_page()
    pg.goto(URL); pg.wait_for_timeout(4800); pg.evaluate(setup%'staff')
    h=pg.evaluate("""()=>{S.fxPrev=[{employee_id:'e3',day:'2026-12-21',kind:'fix',in_time:'09:27:00',out_time:null,decided_at:'2026-12-21T10:00:00Z'}];
      return fxAgain({employee_id:'e3',day:'2026-12-21',kind:'fix',in_time:'09:27:00',out_time:'18:09:00'})}""")
    if '2nd request' not in h or '6:09' not in h or 'adds' not in h: ok=False; print('FAIL', h)
    if pg.evaluate("fxAgain({employee_id:'e3',day:'2026-12-20',kind:'fix',in_time:'09:27:00'})"): ok=False; print('FAIL shown for a first request')
    b.close()
print('FX-AGAIN: ALL PASSED' if ok else 'FX-AGAIN: FAILED'); sys.exit(0 if ok else 1)
