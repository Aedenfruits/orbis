# Common PC: the staff list must refresh even when an old copy is saved — codes change (Ganga INT002 -> INT004, 24 Dec)
import sys; sys.path.insert(0,'tests')
from harness import *
ok=True
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME); pg=b.new_page(viewport={'width':1300,'height':900})
    pg.goto(URL); pg.wait_for_timeout(4800)
    pg.evaluate("""()=>{S.me=null; lsSet('device','tok1'); lsSet('devKind','kiosk');
      lsSet('devPub',{kind:'kiosk',name:'Common PC',people:[{code:'INT002',name:'Ganga',dept:'Quality'}]});
      const o=sb.rpc.bind(sb); sb.rpc=(n,a)=>{ if(n==='device_public') return Promise.resolve({data:{kind:'kiosk',name:'Common PC',people:[{code:'INT004',name:'Ganga',dept:'Quality'},{code:'INT002',name:'Adithyan S',dept:'Quality'}]},error:null}); return o(n,a); };
      renderKiosk();}""")
    pg.wait_for_timeout(2500)
    g=pg.evaluate("[...document.querySelectorAll('.kp')].map(b=>b.dataset.kp+':'+b.querySelector('b').textContent)")
    if 'INT004:Ganga' not in g: ok=False; print('FAIL list not refreshed:', g)
    # own phone/computer: a saved old code is corrected once the server answers
    pg2=b.new_page(viewport={'width':420,'height':900}); pg2.goto(URL); pg2.wait_for_timeout(4800)
    pg2.evaluate("""()=>{S.me=null; lsSet('device','tok2'); lsSet('devKind','own'); lsSet('devPub',{kind:'own',owner_code:'INT002'});
      const o=sb.rpc.bind(sb); sb.rpc=(n,a)=>{ if(n==='device_public') return Promise.resolve({data:{kind:'own',owner_code:'INT004'},error:null}); return o(n,a); }; renderLogin();}""")
    pg2.wait_for_timeout(2000)
    v=pg2.evaluate("document.querySelector('#l_code')?.value")
    if v!='INT004': ok=False; print('FAIL own device code not corrected:', v)
    b.close()
print('KIOSK-FRESH: ALL PASSED' if ok else 'KIOSK-FRESH: FAILED'); sys.exit(0 if ok else 1)
