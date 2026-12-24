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
    b.close()
print('KIOSK-FRESH: ALL PASSED' if ok else 'KIOSK-FRESH: FAILED'); sys.exit(0 if ok else 1)
