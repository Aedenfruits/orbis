# On-duty "To time" becomes the check-out: filling it in advance must warn and need a second tap (Aswin Pradeep, 21 Dec: 11 PM check-out filled at 11 AM)
import sys; sys.path.insert(0,'tests')
from harness import *
ok=True
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME); pg=b.new_page(viewport={'width':420,'height':900})
    pg.goto(URL); pg.wait_for_timeout(4800); pg.evaluate(setup%'staff')
    pg.evaluate("odDlg()"); pg.wait_for_timeout(500)
    pg.evaluate("""()=>{const o=document.querySelector('#od_o'); o.value='23:59'; o.dispatchEvent(new Event('change',{bubbles:true}));}""")
    pg.fill('#od_p','Port'); pg.fill('#od_r','Clearance')
    w=pg.evaluate("document.querySelector('#od_warn').innerText")
    if 'check-out' not in w: ok=False; print('FAIL no warning')
    pg.click('#od_send'); pg.wait_for_timeout(400)
    if not pg.evaluate("!!document.querySelector('#od_send')?.dataset.ok"): ok=False; print('FAIL first tap should only warn')
    c=pg.evaluate("odAdvChip({kind:'od',out_time:'23:00:00',created_at:new Date(new Date().setHours(11,0,0,0)).toISOString(),day:todayStr()})")
    if 'in advance' not in c: ok=False; print('FAIL manager chip')
    b.close()
print('OD-WARN: ALL PASSED' if ok else 'OD-WARN: FAILED'); sys.exit(0 if ok else 1)
