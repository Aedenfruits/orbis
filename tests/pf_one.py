# Prefetched one-row reads (maybeSingle) must return the row, not a list (28 Dec, Athul: 'Check Out' with no check-in time)
# + Home card: details already sent to HR are not asked for again
import sys; sys.path.insert(0,'tests')
from harness import *
ok=True
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME); pg=b.new_page(viewport={'width':420,'height':900})
    pg.goto(URL); pg.wait_for_timeout(4800); pg.evaluate(setup%'staff')
    r=pg.evaluate("""async()=>{ const mk=(u)=>({method:'GET',url:u,isMaybeSingle:true,then(res,rej){return Promise.resolve({data:[{in_at:'2026-12-28T03:39:33Z'}],error:null}).then(res,rej)}});
      QC.lastWrite=0; const out=[];
      const u1='https://x/rest/v1/attendance?t=1', k1=qcKey(u1); QC.mem.set(k1,{k:k1,t:Date.now(),d:[{in_at:'A'}]}); const a=await q(mk(u1)); out.push(Array.isArray(a)?'list':(a&&a.in_at));
      const u2='https://x/rest/v1/attendance?t=2', k2=qcKey(u2); QC.inf.set(k2,{pr:Promise.resolve([{in_at:'B'}]),t0:Date.now(),pv:1}); const b2=await q(mk(u2)); out.push(Array.isArray(b2)?'list':(b2&&b2.in_at));
      return out; }""")
    if r!=['A','B']: ok=False; print('FAIL one-row read gave', r)
    pg.evaluate("""()=>{ S.me.info_missing=['ephone']; C().vaultPub=C().vaultPub||{kty:'RSA'}; __T.profile_updates=[{employee_id:S.me.id,fields:['ephone'],status:'pending',created_at:'2026-12-24T06:46:00Z'}]; S.view='punch'; render(); }""")
    pg.wait_for_timeout(2500)
    t=pg.evaluate("document.querySelector('[data-pusent]')?.innerText||''")
    if 'sent to HR' not in t or pg.evaluate("!!document.querySelector('#puOpen')"): ok=False; print('FAIL card still asks:', repr(t), pg.evaluate("[...document.querySelectorAll('.phnudge')].map(x=>x.innerText.slice(0,60))"))
    b.close()
print('PF-ONE: ALL PASSED' if ok else 'PF-ONE: FAILED'); sys.exit(0 if ok else 1)
