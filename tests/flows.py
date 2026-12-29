# Real-situation tests: the bugs staff actually hit, re-checked before every release.
# Each test reproduces a real problem (date in the name) and must keep passing.
# Usage: python3 tests/flows.py   (exit code 1 when any test fails)
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault('ORBIS_TEST_PORT', '9240')
from harness import *

FAIL = []
def check(name, ok, detail=''):
    print(('  ok   ' if ok else '  FAIL ') + name + (f' — {detail}' if detail and not ok else ''))
    if not ok: FAIL.append(name)

# a fake server for work plans with the same rules as the real plan_apply (each change touches only its own task)
FAKE_PLANS = """window.SV={};window.SVOLD={};window.STALE=false;window.__applyCalls=0;const apply=(a)=>{__applyCalls++;SVOLD[a.p_day]=(SV[a.p_day]||[]).slice();let cur=(SV[a.p_day]||[]).slice();cur=cur.filter(e=>!(a.p_del||[]).includes(e.id));
for(const x of a.p_upd||[]){const i=cur.findIndex(e=>e.id===x.id);if(i>=0)cur[i]=x;else if(!(a.p_del||[]).includes(x.id))cur.push(x);}
for(const x of a.p_add||[]){if(x.id&&!cur.some(e=>e.id===x.id))cur.push(x);}cur.sort((x,y)=>(x.from||'').localeCompare(y.from||'')||(x.id||'').localeCompare(y.id||''));SV[a.p_day]=cur;return cur;};
const _r=sb.rpc.bind(sb);sb.rpc=(fn,args)=>fn==='plan_apply'?new Promise(res=>setTimeout(()=>res({data:JSON.parse(JSON.stringify(apply(args))),error:null}),120+Math.random()*250)):_r(fn,args);
const _f=sb.from.bind(sb);sb.from=t=>{if(t!=='work_plans')return _f(t);let dd=null;const o={select(){return o},eq(k,v){if(k==='day')dd=v;return o},lt(){return o},gte(){return o},order(){return o},limit(){return o},
maybeSingle(){const d=dd||todayStr();return Promise.resolve({data:{items:(STALE?SVOLD[d]:SV[d])||[],updated_at:new Date().toISOString()},error:null})},upsert(row){SVOLD[row.day]=(SV[row.day]||[]).slice();SV[row.day]=JSON.parse(JSON.stringify(row.items||[]));return Promise.resolve({data:null,error:null})},then(r,j){return Promise.resolve({data:[],error:null}).then(r,j)}};return o;};1"""

def page(p, role='staff', w=1280, h=900, mobile=False):
    b = p.chromium.launch(executable_path=CHROME) if os.path.exists(CHROME) else p.chromium.launch()
    pg = b.new_page(viewport={'width': w, 'height': h}, is_mobile=mobile, has_touch=mobile)
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_timeout(4500); pg.evaluate(setup % role); pg.evaluate(seedA)
    return b, pg, errs

def section(name, fn):
    try: fn()
    except Exception as e: check(name + ' runs without crashing', False, str(e)[:160])

with sync_playwright() as p:
    # 1. Work plan (Anu, 21 Dec): quick adds, a second device, status change, delete — nothing may be lost
    def t0():
        print('Work plan')
        b, pg, errs = page(p)
        pg.evaluate(FAKE_PLANS); pg.evaluate("location.hash='#plan';1"); pg.wait_for_timeout(2000)
        r = pg.evaluate("""async()=>{const t=todayStr(),T=()=>(SV[t]||[]).map(x=>x.task).join(','),it=(id,f,k,st)=>({id,from:f,to:'23:00',task:k,st:st||'plan'}),o={};
          STALE=true;/* reads come back one save behind, like a slow phone */const a=savePlan(t,[...(S.planT||[]),it('a','09:00','A')]),b2=savePlan(t,[...S.planT,it('b','10:00','B')]),c=savePlan(t,[...S.planT,it('c','11:00','C')]);await Promise.all([a,b2,c]);o.quick=T();STALE=false;
          SV[t].push(it('z','12:00','Z'));await savePlan(t,[...S.planT,it('d','13:00','D')]);o.other=T();
          await savePlan(t,S.planT.map(x=>x.id==='a'?{...x,st:'done'}:x));o.st=SV[t].find(x=>x.id==='a').st;o.afterSt=T();
          await savePlan(t,S.planT.filter(x=>x.id!=='b'));o.del=T();return o;}""")
        check('three quick adds are all kept (slow phone)', r['quick'] == 'A,B,C', r['quick'])
        check('a task added from another device survives', r['other'] == 'A,B,C,Z,D', r['other'])
        check('status change touches only that task', r['st'] == 'done' and r['afterSt'] == 'A,B,C,Z,D', str(r))
        check('delete removes only that task', r['del'] == 'A,C,Z,D', r['del'])
        def add(task, f, t):
            pg.evaluate(f"""(()=>{{const set=(id,v)=>{{const e=document.getElementById(id);if(e){{e.value=v;e.dispatchEvent(new Event('input',{{bubbles:true}}));e.dispatchEvent(new Event('change',{{bubbles:true}}));}}}};set('wp_f','{f}');set('wp_t','{t}');set('wp_k','{task}');document.getElementById('wp_add').click();}})();1""")
            pg.wait_for_timeout(600)
        pg.evaluate("SV={};S.planT=[];render();1"); pg.wait_for_timeout(1200)
        add('One', '14:00', '15:00'); add('Two', '15:00', '16:00'); add('Three', '16:00', '17:00'); pg.wait_for_timeout(1500)
        got = pg.evaluate("(SV[todayStr()]||[]).map(x=>x.task).join(',')")
        check('adding three tasks on the screen saves all three', got == 'One,Two,Three', got)
        check('no page errors (work plan)', not errs, '; '.join(errs[:2])); b.close()

    section('1. Work plan (Anu, 21 Dec): quick adds, ', t0)
    # 2. Add staff (Ganga, 21 Dec): an error after saving + Save again must not add the person twice
    def t1():
        print('Add staff')
        b, pg, errs = page(p, 'hr')
        pg.evaluate("window.__ins=0;const _f=sb.from.bind(sb);sb.from=t=>{const o=_f(t);if(t==='employees'){o.insert=(...a)=>{window.__ins++;const row={...a[0],id:'nid'+window.__ins};return {select:()=>({single:()=>Promise.resolve({data:row,error:null})})}}}return o};1")
        pg.evaluate("location.hash='#people';1"); pg.wait_for_timeout(1500)
        pg.evaluate("""(async()=>{const b=document.createElement('button');b.dataset.emp='new';document.body.append(b);b.click();})();1"""); pg.wait_for_timeout(900)
        pg.evaluate("document.getElementById('e_name').value='Flow Test';document.getElementById('e_pw').value='12';document.querySelector('[data-emp=save]').click();1"); pg.wait_for_timeout(1000)
        check('a too-short password is refused before anything is saved', pg.evaluate('window.__ins') == 0)
        pg.evaluate("document.getElementById('e_pw').value='';let once=true;const _c=window.coRuleSave;window.coRuleSave=async(...a)=>{if(once){once=false;throw new Error('simulated')}return _c&&_c(...a)};document.querySelector('[data-emp=save]').click();1"); pg.wait_for_timeout(1300)
        pg.evaluate("const s=document.querySelector('[data-emp=save]');s&&s.click();1"); pg.wait_for_timeout(1300)
        check('Save again after an error does not add a duplicate', pg.evaluate('window.__ins') == 1, str(pg.evaluate('window.__ins')))
        check('no page errors (add staff)', not errs, '; '.join(errs[:2])); b.close()

    section('2. Add staff (Ganga, 21 Dec): an error a', t1)
    # 3. Updates (Kamar's iPad, 19-20 Dec): a waiting update installs on the next page switch
    def t2():
        print('Updates')
        b, pg, errs = page(p, 'staff', 412, 860, True)
        pg.evaluate("location.hash='#punch';1"); pg.wait_for_timeout(1500)
        pg.evaluate("window.__hr=0;hardRefresh=async()=>{window.__hr++};S.touched=true;S.autoUpd=false;sessionStorage.removeItem('orbis.updAt');updBar();1")
        pg.mouse.click(200, 300); pg.wait_for_timeout(800)
        pg.evaluate("location.hash='#leave';1"); pg.wait_for_timeout(800)
        check('a waiting update installs on the next page switch', pg.evaluate('window.__hr') >= 1)
        check('no page errors (updates)', not errs, '; '.join(errs[:2])); b.close()

    section("3. Updates (Kamar's iPad, 19-20 Dec): a ", t2)
    # 4. Page switching (20 Dec): going back to a page never blinks
    def t3():
        print('Page switching')
        b, pg, errs = page(p, 'hr', 412, 860, True)
        pg.evaluate("localStorage.setItem('orbis.prem','1');1")
        for h in ['#punch', '#leave']: pg.evaluate(f"location.hash='{h}';1"); pg.wait_for_timeout(1800)
        worst = 1
        for h in ['#punch', '#leave', '#punch']:
            pg.evaluate("""h=>{window.__op=[];const t0=performance.now();const f=()=>{const m=document.querySelector('#main');let o=1;if(m){o=+getComputedStyle(m).opacity;const c=m.querySelector('.card,.stack');let x=c;while(x&&x!==m){o=Math.min(o,+getComputedStyle(x).opacity);x=x.parentElement;}}window.__op.push(o);if(performance.now()-t0<1200)requestAnimationFrame(f)};requestAnimationFrame(f);location.hash=h;}""", h)
            pg.wait_for_timeout(1500); worst = min(worst, min(pg.evaluate('window.__op') or [1]))
        check('pages never fade below 80% when switching back', worst >= 0.8, f'lowest {worst}')
        check('no page errors (page switching)', not errs, '; '.join(errs[:2])); b.close()

    section('4. Page switching (20 Dec): going back t', t3)

    # 5. News posters (21 Dec): gallery shows every poster of the day, switching works, one tap sends the wish to the right person
    def t9():
        print('News posters')
        b, pg, errs = page(p, 'staff', 412, 860, True)
        pg.evaluate("""(()=>{const t=todayStr();const E=S.emps.filter(e=>e.active&&e.id!==S.me.id).slice(0,3);E.forEach(e=>e.join_date=e.join_date||'2024-12-21');window.__T.celeb_posts=E.map((e,i)=>({id:'cp'+i,employee_id:e.id,kind:['bday','ann','welcome'][i],day:t,years:2,status:'approved'}));
          window.__wish=null;const _r=sb.rpc.bind(sb);sb.rpc=(fn,a)=>fn==='celeb_feed'?Promise.resolve({data:{posts:window.__T.celeb_posts.map(p=>({...p,emp:S.emps.find(e=>e.id===p.employee_id)})),wishes:[]},error:null}):fn==='celeb_wish'?(window.__wish=a,Promise.resolve({data:null,error:null})):_r(fn,a);})();1""")
        pg.evaluate("localStorage.removeItem('orbis.cpstyle');location.hash='#news';1"); pg.wait_for_timeout(3500)
        n = pg.evaluate("document.querySelectorAll('.cpga .cpgab').length"); shown = pg.evaluate("[...document.querySelectorAll('.cpga .cpgab')].length === document.querySelectorAll('.cpga').length*0 + (window.__T.celeb_posts.filter(p=>typeof empById==='function'&&empById(p.employee_id)).length)")
        check('all of today\'s posters are in the gallery (no long scrolling)', n >= 2 and shown, f'{n} thumbnails')
        pg.evaluate("document.querySelectorAll('.cpgab')[1].click();1"); pg.wait_for_timeout(1200)
        sel = pg.evaluate("document.querySelector('.cpga .cpgam').dataset.cptile")
        pg.evaluate("document.querySelector('.cpgaq [data-cpwq]').click();1"); pg.wait_for_timeout(1000)
        w = pg.evaluate("window.__wish")
        check('one-tap wish goes to the poster on screen', bool(w) and w.get('p_post') == sel == 'cp1', str(w))
        check('no page errors (news posters)', not errs, '; '.join(errs[:2])); b.close()
    section('News posters', t9)

    # 6. Welcome poster (21 Dec): the new "Welcome to the team" poster draws for a new joiner, with or without a photo, short or long name
    def t10():
        print('Welcome poster')
        b, pg, errs = page(p, 'hr')
        r = pg.evaluate("""async()=>{const t=todayStr();const out=[];for(const e of [{id:'w1',name:'Ganga',desig:'Intern _ QC',dept:'Quality',office:'Kochi',join_date:t,photo_at:null},{id:'w2',name:'Muhammed Shabeer Chalil Hamza Kunhimoideen',desig:'Senior Accounts Executive',dept:'Finance',office:'Kochi',join_date:t,photo_at:null}]){const u=await celebPoster(e,'welcome',t);out.push(typeof u==='string'&&u.startsWith('data:image/jpeg')&&u.length>20000);}return out;}""")
        check('welcome poster draws for short and long names', r == [True, True], str(r))
        check('no page errors (welcome poster)', not errs, '; '.join(errs[:2])); b.close()
    section('Welcome poster', t10)

    # 7. Poster approval (21 Dec): HR skipped a new joiner's welcome poster, reopened it and pressed Approve 8 times — it can only be approved with a photo
    def t11():
        print('Poster approval')
        b, pg, errs = page(p, 'hr')
        r = pg.evaluate("""async()=>{const t=todayStr();const e=S.emps.find(x=>x.active&&x.id!==S.me.id);e.photo_at=null;const o={};
          for(const st of ['pending','skipped']){window.__T.celeb_posts=[{id:'ap1',employee_id:e.id,kind:'welcome',day:t,years:0,status:st}];closeDlg&&closeDlg();await celebOpen('ap1');await new Promise(r=>setTimeout(r,500));
            const d=document.querySelector('dialog[open],.dlg,#dlg')||document;o[st]={approve:!!d.querySelector('[data-cpok="1"]'),photo:!!d.querySelector('[data-photo]')};}
          return o;}""")
        check('a poster without a photo shows "Add photo", never Approve (waiting)', r['pending'] == {'approve': False, 'photo': True}, str(r))
        check('a skipped poster without a photo shows "Add photo", never Approve', r['skipped'] == {'approve': False, 'photo': True}, str(r))
        check('no page errors (poster approval)', not errs, '; '.join(errs[:2])); b.close()
    section('Poster approval', t11)

    # 8. Offline break end (21 Dec): a break ended without internet was sent three times when the internet came back — staff saw "Offline entry rejected: You are not on a break"
    def t12():
        print('Offline sync')
        b, pg, errs = page(p, 'staff')
        r = pg.evaluate("""async()=>{window.__calls=[];window.__bad=[];const _t=window.toast;window.toast=(m,bad)=>{if(bad)window.__bad.push(String(m));};
          let open=true;const _r=sb.rpc.bind(sb);sb.rpc=(fn,a)=>['break_end','punch','break_start'].includes(fn)?new Promise(res=>setTimeout(()=>{window.__calls.push(fn);if(fn==='break_end'){if(open){open=false;res({data:{ok:true},error:null})}else res({data:null,error:{message:'You are not on a break',code:'P0001'}})}else res({data:{kind:'in'},error:null})},400)):_r(fn,a);
          lsSet('queue',[]);enqueue({k:'bend',tok:'t1',at:new Date(Date.now()-30000).toISOString()});
          await Promise.all([flushQueue(),flushQueue(),flushQueue()]);await new Promise(r=>setTimeout(r,300));await flushQueue();
          return {calls:window.__calls.length,bad:window.__bad,left:queue().length};}""")
        check('a queued offline break end is sent once, even when sync starts three times together', r['calls'] == 1, str(r))
        check('no "Offline entry rejected" message after the internet comes back', not r['bad'], str(r['bad']))
        check('the offline queue is empty after syncing', r['left'] == 0, str(r))
        check('no page errors (offline sync)', not errs, '; '.join(errs[:2])); b.close()
    section('Offline sync', t12)

    # 9. Dialog over a dialog (Sonu, 22 Dec): on an older Android phone (Chrome 101) opening a window while another was open failed 9 times
    def t13():
        print('Dialog over a dialog')
        b, pg, errs = page(p, 'staff', 412, 860, True)
        r = pg.evaluate("""async()=>{const P=HTMLDialogElement.prototype,_sm=P.showModal;P.showModal=function(){if(this.open)throw new DOMException("Failed to execute 'showModal' on 'HTMLDialogElement': The element already has an 'open' attribute","InvalidStateError");return _sm.call(this)};
          const o={};try{closeDlg();dlg('First','<p>one</p>');dlg('Second','<p id="dd2">two</p>');o.ok=true}catch(e){o.ok=false;o.err=String(e)}
          const d=document.getElementById('dlg');o.open=d.open;o.modal=d.matches(':modal');o.second=!!d.querySelector('#dd2');closeDlg();await new Promise(r=>setTimeout(r,400));o.closed=!d.open;P.showModal=_sm;return o;}""")
        check('opening a window while another is open works on older phones', r.get('ok') and r.get('open') and r.get('second'), str(r))
        check('the window is still modal and closes normally', r.get('modal') and r.get('closed'), str(r))
        check('no page errors (dialog over a dialog)', not errs, '; '.join(errs[:2])); b.close()
    section('Dialog over a dialog', t13)

    # 10. Daily shift on slow internet (23 + 24 Dec, day/night shift staff): the phone showed old saved data, so "Which shift today?" came up
    #     although they were already checked in; every tap said "You have already checked in today" (one person tapped 25 times) and the screen never moved on
    def t14():
        print('Daily shift, already checked in')
        b, pg, errs = page(p, 'staff', 412, 860, True)
        r = pg.evaluate("""async()=>{const t=todayStr();S.settings={...S.settings,shifts:[{k:'gen',name:'General',start:'09:30',end:'18:30'},{k:'wday',name:'Day shift',start:'06:00',end:'18:00',hrOnly:true},{k:'wnight',name:'Night shift',start:'18:00',end:'06:00',hrOnly:true}],dailyShift:{emps:[S.me.id],depts:[],offices:[],exclude:[],shifts:['wday','wnight']}};
          window.__T.attendance=[{employee_id:S.me.id,day:t,in_at:new Date(Date.now()-8*3600e3).toISOString(),out_at:null}];window.__T.shift_roster=[{employee_id:S.me.id,day:t,shift:'wday'}];
          window.__picks=0;window.__bad=[];const _t=window.toast;window.toast=(m,bad)=>{if(bad)window.__bad.push(String(m));};
          const _r=sb.rpc.bind(sb);sb.rpc=(fn,a)=>fn==='pick_day_shift'?new Promise(res=>setTimeout(()=>{__picks++;res({data:null,error:{message:"You have already checked in today. Ask HR to change today's shift."}})},150)):_r(fn,a);
          S.view='punch';await render();
          /* the old saved data (before check-in) is on screen: not checked in, no shift chosen */
          S.today=null;delete S.ros[S.me.id+'|'+t];await stationAction('punch');await new Promise(r=>setTimeout(r,300));
          const o={asked:!!document.querySelector('dialog[open] [data-dspick]')};
          const btn=document.querySelector('dialog[open] [data-dspick]');if(btn)btn.click();await new Promise(r=>setTimeout(r,1500));
          o.picks=__picks;o.stillAsking=!!document.querySelector('#main [data-dspick],dialog[open] [data-dspick]');o.dlgOpen=!!document.querySelector('dialog[open]');o.inAt=!!S.today?.in_at;o.bad=__bad;return o;}""")
        check('test setup shows the shift question from old saved data', r.get('asked'), str(r))
        check('after "already checked in", the shift question goes away (no endless tapping)', r.get('picks') == 1 and not r.get('stillAsking') and not r.get('dlgOpen'), str(r))
        check('after "already checked in", the screen reloads the real check-in from the server', r.get('inAt'), str(r))
        check('no page errors (daily shift already checked in)', not errs, '; '.join(errs[:2])); b.close()
    section('Daily shift already checked in', t14)

    # 11. Company head (28 Dec, Aeden Fresh): a company head who is not that company's HR saw "Leave early" requests with Approve / Not approve,
    #     but the server only lets the company HR decide them, so pressing Approve said "Only HR can decide early leaving"
    def t15():
        print('Company head, HR-only requests')
        b, pg, errs = page(p, 'staff')
        r = pg.evaluate("""()=>{const o=(S.emps||[]).find(e=>e.id!==S.me.id);o.company='Co X';S.me.access='';S.coHR=['Co X'];
          const rows=()=>[{employee_id:o.id,day:todayStr(),leave_at:'17:00',reason:'r',status:'pending'},{employee_id:o.id,minutes_req:30,reason:'r',status:'pending'},{employee_id:o.id,from_date:todayStr(),to_date:todayStr(),status:'pending'}];
          const res={};S.coAdm=['Co X'];S.coHrMine=[];res.head=coHrRows(rows()).length;
          S.coHrMine=['Co X'];res.hr=coHrRows(rows()).length;
          S.coAdm=[];S.coHrMine=[];res.mgr=coHrRows(rows()).length;return res;}""")
        check('a company head (not HR) does not get early-leave / extra-break requests that only HR can decide', r.get('head') == 1, str(r))
        check('the company HR still gets them', r.get('hr') == 3, str(r))
        check('a plain manager still gets only the leave request', r.get('mgr') == 1, str(r))
        check('no page errors (company head)', not errs, '; '.join(errs[:2])); b.close()
    section('Company head HR-only requests', t15)

print(f"\nFLOWS: {'ALL PASSED' if not FAIL else str(len(FAIL)) + ' FAILED: ' + ', '.join(FAIL)}")
sys.exit(1 if FAIL else 0)
