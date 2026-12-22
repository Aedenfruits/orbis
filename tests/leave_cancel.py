# Approved leave can be cancelled: staff before it starts (manager told), manager/HR any time with a reason
import sys; sys.path.insert(0,'tests')
from harness import *
ok=True
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME); pg=b.new_page(viewport={'width':420,'height':1000})
    pg.goto(URL); pg.wait_for_timeout(4800); pg.evaluate(setup%'staff')
    pg.evaluate("""()=>{window.__calls=[]; const o=sb.rpc.bind(sb); sb.rpc=(n,a)=>{ if(n==='cancel_leave'){__calls.push(a); const r=(__T.leave_requests||[]).find(x=>x.id===a.p_id); if(r) r.status='cancelled'; return Promise.resolve({data:{ok:true},error:null});} return o(n,a); };
      const t=todayStr(); __T.leave_requests=(__T.leave_requests||[]).concat([
        {id:'fut',employee_id:S.me.id,type:'CL',from_date:addDays(t,5),to_date:addDays(t,5),days:1,status:'approved',created_at:new Date().toISOString()},
        {id:'past',employee_id:S.me.id,type:'CL',from_date:addDays(t,-3),to_date:addDays(t,-3),days:1,status:'approved',created_at:new Date().toISOString()}]);
      S.view='leave'; return render();}""")
    pg.wait_for_timeout(1500)
    if pg.evaluate("!!document.querySelector('[data-lcancel=\"past\"]')"): ok=False; print('FAIL started leave shows Cancel for staff')
    if not pg.evaluate("!!document.querySelector('[data-lcancel=\"fut\"][data-lcap]')"): ok=False; print('FAIL future approved leave has no Cancel')
    else:
        pg.click('[data-lcancel="fut"]'); pg.wait_for_timeout(600)
        if not pg.evaluate("!!document.querySelector('#lc_ok')"): ok=False; print('FAIL no confirm window')
        pg.fill('#lc_r','Plan changed'); pg.click('#lc_ok'); pg.wait_for_timeout(1000)
        c=pg.evaluate("__calls")
        if not c or c[0].get('p_id')!='fut' or c[0].get('p_reason')!='Plan changed': ok=False; print('FAIL wrong call', c)
    b.close()
print('LEAVE-CANCEL: ALL PASSED' if ok else 'LEAVE-CANCEL: FAILED'); sys.exit(0 if ok else 1)
