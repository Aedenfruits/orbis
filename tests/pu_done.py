# My details: an approved profile request must say plainly that HR saved it (23 Dec, Unni thought his details were still waiting)
import sys; sys.path.insert(0,'tests')
from harness import *
ok=True
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME); pg=b.new_page(viewport={'width':1300,'height':900})
    pg.goto(URL); pg.wait_for_timeout(4800); pg.evaluate(setup%'staff')
    pg.evaluate("""()=>{__T.profile_updates=[{id:'pu1',employee_id:S.me.id,fields:['mobile','caddr'],status:'approved',note:null,created_at:'2026-11-24T09:59:25Z',decided_at:'2026-12-14T04:07:07Z',blob:'{}'}]; S.view='profile'; render();}""")
    pg.wait_for_timeout(2500)
    t=pg.evaluate("document.querySelector('#puMine')?.innerText||''")
    if 'saved by HR on' not in t or '14 Dec' not in t: ok=False; print('FAIL no saved line:', repr(t))
    b.close()
print('PU-DONE: ALL PASSED' if ok else 'PU-DONE: FAILED'); sys.exit(0 if ok else 1)
