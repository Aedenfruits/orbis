# Manager taps a team member on My team → that person's month (days, late, leave) opens
import sys; sys.path.insert(0,'tests')
from harness import *
ok=True
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME); pg=b.new_page(viewport={'width':1300,'height':1000})
    pg.goto(URL); pg.wait_for_timeout(4800); pg.evaluate(setup%'staff'); pg.evaluate(seedA)
    pg.evaluate("S.view='team'; S.tmTab='today'; render()"); pg.wait_for_timeout(1500)
    pg.click('#main tr[data-tmp] >> nth=0'); pg.wait_for_timeout(1500)
    t=pg.evaluate("document.querySelector('#tmpBox')?.innerText||''")
    for w in ['Present','Late','Leave','Weekly off']:
        if w not in t: ok=False; print('FAIL missing', w)
    pg.click('[data-tmpm] >> nth=0'); pg.wait_for_timeout(1200)
    if not pg.evaluate("!!document.querySelector('#tmpBox')"): ok=False; print('FAIL month switch')
    b.close()
print('TEAM-PERSON: ALL PASSED' if ok else 'TEAM-PERSON: FAILED'); sys.exit(0 if ok else 1)
