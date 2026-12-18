# Bug bot crawler: opens EVERY page as every kind of user (staff, manager, HR, MD, developer) on phone and computer,
# clicks EVERY button / link / tab / row / menu (and the buttons inside the windows they open), and checks every image.
# Uses fake data only (tests/stub.js) — nothing is saved anywhere, no live staff data.
# Reports: JavaScript errors, broken images, "undefined/NaN/Invalid Date" text, content running off the screen,
# empty icons/buttons, clicks that freeze the page. Writes tests/clickall-report.json and prints a summary.
# Usage: python3 tests/clickall.py [--quick] [--roles=staff,hr] [--sizes=phone,computer]      (exit code 1 when problems are found)
import os, sys, re, json, time
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'harness.py')).read())
QUICK = '--quick' in sys.argv
ROLES = [('staff', ''), ('manager', 'mgr'), ('hr', 'hr'), ('md', 'md'), ('developer', 'dev')]
SIZES = [('phone', 390, 844)] if QUICK else [('phone', 390, 844), ('computer', 1366, 900)]
arg = lambda k: next((a.split('=', 1)[1].split(',') for a in sys.argv if a.startswith(k + '=')), None)
if arg('--roles'): ROLES = [r for r in ROLES if r[0] in arg('--roles')]
if arg('--sizes'): SIZES = [x for x in SIZES if x[0] in arg('--sizes')]
PER_PAGE = 25 if QUICK else 80
IN_DIALOG = 0 if QUICK else 12
BAD = r"\bundefined\b|\bNaN\b|\[object Object\]|Invalid Date|\bInfinity\b|\$\{|\ufffd"
SKIP = re.compile(r"sign ?out|log ?out|install|uninstall|delete account|wipe|erase|reset app|take down", re.I)
CLICKABLE = "button,a[href^='#'],a.btn,[role=button],[role=tab],summary,select,.li[data-eid],[data-v],[data-hc],[data-hrq],[data-taskid],[data-and],[data-anal],[data-bug],.chip[data-ef],[onclick]"
CHECK = """(sel)=>{const r={};const root=document.querySelector(sel);if(!root)return r;const t=root.innerText||'';const re=new RegExp(%s,'g');const m=t.match(re);
 if(m){const i=t.search(new RegExp(%s));r.text=[...new Set(m)].join(' ')+' :: '+t.slice(Math.max(0,i-60),i+60).replace(/\\s+/g,' ');}
 const bi=[...root.querySelectorAll('img')].filter(i=>i.getAttribute('src')&&i.complete&&i.naturalWidth===0&&!/^(blob|data):|supabase\\.co|googleusercontent|gravatar/.test(i.src)).map(i=>(i.alt||'')+' '+i.src.slice(0,70));if(bi.length)r.image=bi.slice(0,3).join(' | ');
 const W=innerWidth;const ov=[...root.querySelectorAll('*')].filter(e=>{const b=e.getBoundingClientRect();if(!(b.width>0&&b.right>W+3))return false;const cs=getComputedStyle(e);if(cs.position==='fixed')return false;
   for(let p=e.parentElement;p&&p!==document.body;p=p.parentElement){const o=getComputedStyle(p).overflowX;if(o==='auto'||o==='scroll'||o==='hidden')return false;}return true}).slice(0,2)
   .map(e=>e.tagName+'.'+String(e.className||'').slice(0,30)+' "'+(e.innerText||'').slice(0,30).replace(/\\s+/g,' ')+'"');if(ov.length)r.offscreen=ov.join(' | ');
 const eb=[...root.querySelectorAll('button')].filter(x=>x.offsetParent&&!x.innerText.trim()&&!x.querySelector('svg,img,i,span')&&!x.getAttribute('aria-label')&&!x.title).length;if(eb)r.emptyButton=eb+' button(s) with no label';
 return r}""" % (json.dumps(BAD), json.dumps(BAD))
ENV = re.compile(r"fetching the script|Check the internet|Failed to fetch|NetworkError|Load failed|offline", re.I)  # problems caused by the test machine having no internet, not ORBIS bugs
issues, clicks, t0 = [], 0, time.time()
def add(kind, who, view, where, detail):
    if ENV.search(str(detail)): return
    k = (kind, view, re.sub(r'\d+', '#', str(detail))[:120])
    if any((i['kind'], i['page'], re.sub(r'\d+', '#', i['detail'])[:120]) == k for i in issues): return
    issues.append({'kind': kind, 'who': who, 'page': view, 'where': where, 'detail': str(detail)[:300]})
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    for size, vw, vh in SIZES:
        for who, acc in ROLES:
            tag = f'{who} · {size}'
            pg = b.new_page(viewport={'width': vw, 'height': vh}, is_mobile=vw < 600, has_touch=vw < 600)
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)[:220]))
            pg.on('console', lambda m: m.type == 'error' and not re.search(r'net::|Failed to load resource|ERR_|jsdelivr|unpkg|google|supabase|favicon', m.text) and errs.append('console: ' + m.text[:200]))
            pg.on('dialog', lambda d: d.dismiss())
            pg.on('popup', lambda pp: pp.close())
            pg.goto(URL); pg.wait_for_timeout(1500)
            pg.evaluate(setup % ('' if acc in ('', 'mgr') else acc)); pg.evaluate(seedA)
            try: pg.evaluate(seedB)
            except Exception: pass
            if acc == 'mgr': pg.evaluate("S.team=['e3'];S.me.approver=true")
            pg.evaluate("window.open=()=>null;0")
            views = pg.evaluate("[...new Set(navList().map(x=>x[0]))].filter(v=>VIEWS[v]&&v!=='welcome')")
            def go(v):
                if pg.evaluate("!!document.querySelector('dialog[open]')"): pg.evaluate("try{closeDlg()}catch{}")
                pg.evaluate(f"S.view={json.dumps(v)};render()"); pg.wait_for_timeout(500)
            def scan(view, where, sel):
                for k, val in pg.evaluate(CHECK, sel).items(): add(k, tag, view, where, val)
                while errs: add('error', tag, view, where, errs.pop(0))
            def labels(root):
                return pg.evaluate(f"(r)=>[...document.querySelectorAll(r)].map(x=>x.offsetParent?((x.innerText||x.getAttribute('aria-label')||x.title||x.value||x.className||x.tagName)+'').trim().replace(/\\s+/g,' ').slice(0,40):null)", root)
            def click(root, i):
                return pg.evaluate(f"([r,i])=>{{const x=[...document.querySelectorAll(r)][i];if(!x||!x.offsetParent)return false;x.scrollIntoView({{block:'center'}});if(x.tagName==='SELECT'){{const o=x.options;if(o.length>1){{x.selectedIndex=(x.selectedIndex+1)%o.length;x.dispatchEvent(new Event('change',{{bubbles:true}}));}}return true}}x.click();return true}}", [root, i])
            for v in views:
                try:
                    go(v); scan(v, 'page opened', '#main')
                    root = ', '.join(f'#main {c}' for c in CLICKABLE.split(','))
                    L, seen, n = labels(root), set(), 0
                    for i, lab in enumerate(L):
                        if lab is None or SKIP.search(lab): continue
                        key = re.sub(r'\d+', '#', lab)
                        if key in seen: continue
                        seen.add(key); n += 1
                        if n > PER_PAGE: break
                        try:
                            if pg.evaluate("S.view") != v or pg.evaluate("!!document.querySelector('dialog[open]')"): go(v)
                            st = time.time()
                            if not click(root, i): continue
                            pg.wait_for_timeout(350); clicks += 1
                            if time.time() - st > 8: add('slow', tag, v, f'click "{lab}"', f'page froze {int(time.time()-st)} s')
                            if pg.evaluate("!!document.querySelector('dialog[open]')"):
                                scan(v, f'click "{lab}" → window', 'dialog[open]')
                                DL = labels('dialog[open] button, dialog[open] summary, dialog[open] [role=tab], dialog[open] select')
                                m = 0
                                for j, dl in enumerate(DL):
                                    if m >= IN_DIALOG or dl is None or SKIP.search(dl) or re.search(r'^(✕|close|cancel)$', dl, re.I): continue
                                    m += 1
                                    if not pg.evaluate("!!document.querySelector('dialog[open]')"):
                                        go(v)
                                        if not click(root, i): break
                                        pg.wait_for_timeout(350)
                                    if not click('dialog[open] button, dialog[open] summary, dialog[open] [role=tab], dialog[open] select', j): continue
                                    pg.wait_for_timeout(300); clicks += 1
                                    scan(v, f'click "{lab}" → "{dl}"', 'dialog[open]' if pg.evaluate("!!document.querySelector('dialog[open]')") else '#main')
                            else:
                                scan(pg.evaluate("S.view"), f'click "{lab}" on {v}', '#main')
                        except Exception as ex:
                            add('stuck', tag, v, f'click "{lab}"', str(ex).split('\n')[0][:200])
                except Exception as ex:
                    add('stuck', tag, v, 'page', str(ex).split('\n')[0][:200])
            print(f'{tag}: {len(views)} pages, clicks so far {clicks}, problems {len(issues)}, {int(time.time()-t0)} s', flush=True)
            pg.close()
    b.close()
rep = {'when': time.strftime('%Y-%m-%d %H:%M'), 'clicks': clicks, 'seconds': int(time.time() - t0), 'problems': issues}
json.dump(rep, open(os.environ.get('CLICKALL_OUT') or os.path.join(ROOT, 'tests', 'clickall-report.json'), 'w'), indent=1)
by = {}
for i in issues: by.setdefault(i['kind'], []).append(i)
print(f"\nCLICKALL: {clicks} clicks, {len(issues)} problems")
for k, L in by.items():
    print(f"\n[{k}] {len(L)}")
    for i in L[:40]: print(f"  - {i['who']} · {i['page']} · {i['where']}: {i['detail'][:160]}")
sys.exit(1 if issues else 0)
