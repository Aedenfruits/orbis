# Early leave (29 Dec): before checkout time the Check Out button is locked, tapping it offers "Ask manager to leave early"
import sys; sys.path.insert(0,'tests')
from harness import *
ok=True
for vp,label in [({'width':420,'height':900},'phone'),({'width':1300,'height':900},'computer')]:
  with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME); pg=b.new_page(viewport=vp)
    pg.goto(URL); pg.wait_for_timeout(4800); pg.evaluate(setup%'staff')
    pg.evaluate("""()=>{ const t=todayStr(); C().checkoutRuleFrom='2026-12-01';
      __T.attendance=[{id:'a1',employee_id:S.me.id,day:t,in_at:new Date(Date.now()-2*3600e3).toISOString(),out_at:null}];
      const r0=sb.rpc.bind(sb); sb.rpc=(n,a)=>{ if(n==='checkout_ready') return Promise.resolve({data:new Date(Date.now()+5*3600e3).toISOString(),error:null}); return r0(n,a); };
      S.view='punch'; return loadToday().then(()=>render()); }""")
    pg.wait_for_timeout(3000)
    g=pg.evaluate("(()=>{const g=document.getElementById('pbGo'); return g? {t:g.textContent, lock:g.classList.contains('colock')} : null})()")
    hint=pg.evaluate("!!document.querySelector('.cohint')")
    print(label, g, 'hint:', hint)
    if not g or not g['lock']: ok=False; print('FAIL', label, 'check-out not locked / no early-leave path', g)
    else:
        pg.evaluate("document.getElementById('pbGo').click()"); pg.wait_for_timeout(1500)
        if not pg.evaluate("!!document.querySelector('#eoAsk')"): ok=False; print('FAIL', label, 'no Ask manager button', pg.evaluate("document.querySelector('dialog[open]')?.innerText||'(no dialog)'")[:200])
    b.close()
print('EARLY-LEAVE: ALL PASSED' if ok else 'EARLY-LEAVE: FAILED'); sys.exit(0 if ok else 1)
