# Personal outing (28 Dec): manager-approved, outside the 1 h break, taken off working hours
import sys; sys.path.insert(0,'tests')
from harness import *
ok=True
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME); pg=b.new_page(viewport={'width':1300,'height':900})
    pg.goto(URL); pg.wait_for_timeout(4800); pg.evaluate(setup%'staff')
    r=pg.evaluate("""async()=>{ const t=todayStr(), H=h=>new Date(Date.now()-h*3600e3).toISOString();
      S.breaks=[{kind:'lunch',start_at:H(3),end_at:new Date(Date.now()-3*3600e3+45*60e3).toISOString()},{kind:'out',start_at:H(2),end_at:new Date(Date.now()-2*3600e3+30*60e3).toISOString()}];
      const o={used:Math.round(breakUsedMin()), byKind:Object.keys(brkUsed(S.breaks)), out:Math.round(outMin(S.breaks))};
      S.outReq=[{day:t,kind:'out',status:'approved',minutes_req:30,minutes_ok:30}]; S.breaks=[]; o.free=!!outState().free;
      S.breaks=[{kind:'out',start_at:H(1),end_at:H(0.5)}]; o.freeAfter=!!outState().free;
      __T.extra_breaks=[]; let sent=null; const fr=sb.from.bind(sb); sb.from=(n)=>{ const c=fr(n); if(n==='extra_breaks'){ const ins=c.insert; c.insert=(row)=>{ sent=row; return c; }; } return c; };
      await outDlg(); document.querySelector('#o_r').value='Bank work'; document.querySelector('#o_send').click(); await new Promise(r=>setTimeout(r,600)); o.sent=sent; return o; }""")
    if r['used']!=45 or 'out' in r['byKind'] or r['out']!=30: ok=False; print('FAIL outing counted in 1 h break', r)
    if not r['free'] or r['freeAfter']: ok=False; print('FAIL approval use', r)
    if not r['sent'] or r['sent'].get('kind')!='out' or 'Bank work' not in r['sent'].get('reason',''): ok=False; print('FAIL request not sent as outing', r.get('sent'))
    pg2=b.new_page(viewport={'width':1300,'height':900}); pg2.goto(URL); pg2.wait_for_timeout(4800); pg2.evaluate(setup%'staff')
    mx=pg2.evaluate("""async()=>{ __T.extra_breaks=[{employee_id:S.me.id,day:todayStr(),kind:'out',status:'approved',minutes_req:90,minutes_ok:90,reason:'x',created_at:new Date().toISOString()}];
      await outDlg(); return [...document.querySelectorAll('#o_min option')].map(o=>Number(o.value)); }""")
    if not mx or max(mx)>30: ok=False; print('FAIL 2-hour daily limit not applied', mx)
    md=pg2.evaluate("""async()=>{ closeDlg(); const t=todayStr(), d=t.slice(0,8)+(t.endsWith('-01')?'02':'01');
      __T.extra_breaks=[{employee_id:S.me.id,day:d,kind:'out',status:'approved',minutes_req:120,minutes_ok:120,reason:'x',created_at:new Date().toISOString()}];
      await outDlg(); return {send:!!document.querySelector('#o_send'), txt:document.querySelector('dialog').innerText}; }""")
    if md['send'] or 'this month' not in md['txt']: ok=False; print('FAIL monthly 2-hour limit not applied', md)
    b.close()
print('OUTING: ALL PASSED' if ok else 'OUTING: FAILED'); sys.exit(0 if ok else 1)
