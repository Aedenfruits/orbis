# Task weight (form + detail) and HR "Mark outing" in the register (28 Dec)
import sys; sys.path.insert(0,'tests')
from harness import *
ok=True
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME); pg=b.new_page(viewport={'width':1300,'height':1000})
    pg.goto(URL); pg.wait_for_timeout(4800); pg.evaluate(setup%'hr')
    r=pg.evaluate("""async()=>{ const o={}; o.opts=TKW.map(x=>x[0]);
      const x={id:'tw1',title:'T',assigned_by:S.me.id,assigned_to:'zz',weight:3,status:'open',created_at:new Date().toISOString()};
      o.edit=tkWChip(x,true).includes('data-tkw'); const acc=S.me.access, ca=S.coAdm; S.me.access=''; S.coAdm=[]; o.view=tkWChip({...x,assigned_by:'other'},true); S.me.access=acc; S.coAdm=ca; return o; }""")
    if r['opts']!=[1,2,3,5] or not r['edit'] or 'Big' not in r['view'] or 'data-tkw' in r['view']: ok=False; print('FAIL weight chip', r)
    pg.evaluate("document.querySelector('[data-tk=\"new\"]')||0; S.view='tasks'; render();"); pg.wait_for_timeout(1500)
    pg.evaluate("document.querySelector('[data-tk=\"new\"]').click()"); pg.wait_for_timeout(800)
    if not pg.evaluate("!!document.querySelector('#tk_w')"): ok=False; print('FAIL no weight in new task form')
    pg.evaluate("closeDlg()")
    # HR mark outing button in register day view
    pg.evaluate("""()=>{ const o=(S.emps||[]).find(e=>e.id!==S.me.id&&e.active!==false); window.__o=o.id; const t=todayStr();
      __T.attendance=[{employee_id:o.id,day:t,in_at:new Date(Date.now()-3*3600e3).toISOString()}]; window.__c=[];
      const r0=sb.rpc.bind(sb); sb.rpc=(n,a)=>{ if(n==='hr_mark_outing'){ __c.push(a); return Promise.resolve({data:{ok:true},error:null}); } return r0(n,a); };
      S.regMode='day'; S.regDay=t; S.view='register'; render(); }""")
    pg.wait_for_timeout(2500)
    n=pg.evaluate("document.querySelectorAll('[data-hrout]').length")
    if n<1: ok=False; print('FAIL no Mark outing button')
    else:
        pg.evaluate("document.querySelector('[data-hrout]').click()"); pg.wait_for_timeout(600)
        if pg.evaluate("location.hash").find('emp')>=0 and not pg.evaluate("!!document.querySelector('#ho_f')"): ok=False; print('FAIL row opened instead of dialog')
        pg.evaluate("document.querySelector('#ho_f').value='11:00'; document.querySelector('#ho_t').value='11:30'; document.querySelector('#ho_r').value='bank'; document.querySelector('#ho_ok').click()"); pg.wait_for_timeout(800)
        c=pg.evaluate("__c")
        if not c or c[0]['p_from']!='11:00' or c[0]['p_to']!='11:30': ok=False; print('FAIL rpc call', c)
    # a running HR-marked outing shows "Mark back", which closes it
    pg.evaluate("""()=>{ const t=todayStr(); __T.breaks=[{employee_id:__o,day:t,kind:'out',start_at:new Date(Date.now()-3600e3).toISOString(),end_at:null}]; window.__e=[];
      const r1=sb.rpc; sb.rpc=(n,a)=>{ if(n==='hr_end_outing'){ __e.push(a); return Promise.resolve({data:{ok:true,minutes:60},error:null}); } return r1(n,a); }; render(); }""")
    pg.wait_for_timeout(2000)
    if not pg.evaluate("!!document.querySelector('[data-hrback]')"): ok=False; print('FAIL no Mark back for running outing')
    else:
        pg.evaluate("document.querySelector('[data-hrback]').click()"); pg.wait_for_timeout(500)
        pg.evaluate("document.querySelector('#hb_ok').click()"); pg.wait_for_timeout(800)
        if not pg.evaluate("__e.length"): ok=False; print('FAIL Mark back did not call the server')
    b.close()
print('WEIGHT-HROUT: ALL PASSED' if ok else 'WEIGHT-HROUT: FAILED'); sys.exit(0 if ok else 1)
