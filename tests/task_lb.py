# Task leaderboard tab (28 Dec): shows the podium from task_leaderboard, month switch, tap a person -> their counted tasks
import sys; sys.path.insert(0,'tests')
from harness import *
ok=True
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME); pg=b.new_page(viewport={'width':1300,'height':1000})
    pg.goto(URL); pg.wait_for_timeout(4800); pg.evaluate(setup%'staff')
    pg.evaluate("""()=>{ const me=S.me.id, o=(S.emps||[]).find(e=>e.id!==me)||{id:'x2',name:'Other'}; window.__o=o.id;
      const mo=todayStr().slice(0,7); window.__calls=[];
      const r0=sb.rpc.bind(sb); sb.rpc=(n,a)=>{ if(n==='task_leaderboard'){ __calls.push(a); return Promise.resolve({data:{total:2,top:[{id:o.id,name:o.name||'Other',dept:'Ops',done:5,ontime:4,hi:1,overdue:1,pts:22,rank:1,me:false},{id:me,name:S.me.name,dept:'Acc',done:3,ontime:3,hi:0,overdue:0,pts:15,rank:2,me:true}],me:{done:3,ontime:3,hi:0,overdue:0,pts:15,rank:2}},error:null}); } return r0(n,a); };
      __T.tasks=[{id:'t1',title:'Send GST working',assigned_to:o.id,assigned_by:me,status:'done',due:mo+'-05',first_due:mo+'-05',done_at:mo+'-04T10:00:00Z',created_at:mo+'-01T10:00:00Z',priority:'high'}];
      S.settings=S.settings||{}; S.settings.taskLb={viewers:[me],depts:['Finance']}; S.tkS='lb'; S.view='tasks'; render(); }""")
    pg.wait_for_timeout(2500)
    t=pg.evaluate("document.querySelector('#main').innerText")
    if 'Task leaderboard' not in t or '22' not in t or '#2' not in t: ok=False; print('FAIL board not shown:', t[:300])
    pg.screenshot(path='/tmp/task-lb.png')
    pg.evaluate("document.querySelector('.pod.p1').click()"); pg.wait_for_timeout(700)
    d=pg.evaluate("document.querySelector('dialog[open]')?.innerText||''")
    if 'Send GST working' not in d: ok=False; print('FAIL drill-down:', d[:200])
    pg.evaluate("closeDlg(); document.querySelector('[data-tlm=\"-1\"]').click()"); pg.wait_for_timeout(1200)
    c=pg.evaluate("__calls.map(x=>x.p_month)")
    if len(c)<2 or c[-1]==c[0]: ok=False; print('FAIL month switch', c)
    pg.evaluate("closeDlg(); S.settings.taskLb={viewers:['someone-else']}; S.tkS='lb'; render();"); pg.wait_for_timeout(1500)
    if pg.evaluate("!!document.querySelector('[data-tks=\"lb\"]')") or 'Task leaderboard' in pg.evaluate("document.querySelector('#main').innerText"): ok=False; print('FAIL leaderboard visible to someone not allowed')
    b.close()
print('TASK-LB: ALL PASSED' if ok else 'TASK-LB: FAILED'); sys.exit(0 if ok else 1)
