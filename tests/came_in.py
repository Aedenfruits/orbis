# Came to work on a leave day: staff can cancel TODAY's approved leave themselves (server checks they checked in) (24 Dec, Peter)
import sys; sys.path.insert(0,'tests')
from harness import *
ok=True
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME); pg=b.new_page(viewport={'width':420,'height':1000})
    pg.goto(URL); pg.wait_for_timeout(4800); pg.evaluate(setup%'staff')
    pg.evaluate("""()=>{window.__calls=[]; const o=sb.rpc.bind(sb); sb.rpc=(n,a)=>{ if(n==='cancel_leave'){__calls.push(a); const r=(__T.leave_requests||[]).find(x=>x.id===a.p_id); if(r) r.status='cancelled'; return Promise.resolve({data:{ok:true},error:null});} return o(n,a); };
      const t=todayStr(); __T.leave_requests=(__T.leave_requests||[]).concat([
        {id:'tod',employee_id:S.me.id,type:'CL',from_date:t,to_date:t,days:1,status:'approved',created_at:new Date().toISOString()},
        {id:'past',employee_id:S.me.id,type:'CL',from_date:addDays(t,-2),to_date:t,days:3,status:'approved',created_at:new Date().toISOString()}]);
      S.view='leave'; return render();}""")
    pg.wait_for_timeout(1500)
    if pg.evaluate("!!document.querySelector('[data-lcancel=\"past\"]')"): ok=False; print('FAIL leave that started earlier shows Cancel')
    if not pg.evaluate("!!document.querySelector('[data-lcancel=\"tod\"][data-lctoday]')"): ok=False; print('FAIL today leave has no came-to-work cancel')
    else:
        pg.click('[data-lcancel="tod"]'); pg.wait_for_timeout(600)
        if 'came to work' not in pg.evaluate("document.querySelector('dialog')?.innerText||''"): ok=False; print('FAIL dialog wording')
        pg.click('#lc_ok'); pg.wait_for_timeout(1000)
        c=pg.evaluate("__calls")
        if not c or c[0].get('p_id')!='tod': ok=False; print('FAIL wrong call', c)
    b.close()
print('CAME-IN: ALL PASSED' if ok else 'CAME-IN: FAILED'); sys.exit(0 if ok else 1)
