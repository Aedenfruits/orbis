# Offline break end sent again (30 Dec, pilot): a break ended without internet came back as
# "Offline entry rejected: You are not on a break" — the break HAD ended, but the same entry was sent
# more than once: End break pressed again while still offline (each press was queued), and/or two ORBIS
# tabs on the same computer syncing the shared offline list at the same moment.
# Usage: python3 tests/offline_dupes.py   (exit code 1 when any test fails)
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault('ORBIS_TEST_PORT', '9277')
from harness import *

FAIL = []
def check(name, ok, detail=''):
    print(('  ok   ' if ok else '  FAIL ') + name + (f' — {detail}' if detail and not ok else ''))
    if not ok: FAIL.append(name)

# fake server shared by every tab through localStorage: one open break; a second break_end is refused
STUB = """(()=>{window.__bad=[];window.toast=(m,bad)=>{if(bad)window.__bad.push(String(m));};
const cnt=()=>+(localStorage.getItem('fk.calls')||0);
const _r=sb.rpc.bind(sb);sb.rpc=(fn,a)=>['break_end','break_start','punch'].includes(fn)?new Promise(res=>setTimeout(()=>{localStorage.setItem('fk.calls',cnt()+1);
 if(fn==='break_end'){if(localStorage.getItem('fk.open')==='1'){localStorage.setItem('fk.open','0');res({data:{ok:true},error:null})}else res({data:null,error:{message:'You are not on a break',code:'P0001'}})}
 else res({data:{kind:'in'},error:null})},300)):_r(fn,a);})();1"""

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME) if os.path.exists(CHROME) else p.chromium.launch()
    ctx = b.new_context(viewport={'width': 1280, 'height': 900})
    errs = []
    def tab():
        pg = ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_timeout(4500); pg.evaluate(setup % 'staff'); pg.evaluate(seedA); pg.evaluate(STUB)
        return pg
    try:
        a = tab()
        # 1. End break pressed three times while the internet is down: only one entry may be saved
        r = a.evaluate("""async()=>{lsSet('queue',[]);lsSet('device','tok1');S.device={kind:'desk',id:'d1'};S.view='x';
          const _r=sb.rpc;sb.rpc=(fn,x)=>fn==='break_end'?Promise.resolve({data:null,error:{message:'Failed to fetch'}}):_r(fn,x);
          for(let i=0;i<3;i++)await stationAction('bend');
          sb.rpc=_r;return queue().map(x=>x.k).join(',');}""")
        check('End break pressed three times offline saves one break end', r == 'bend', r)
        r = a.evaluate("""()=>{lsSet('queue',[]);enqueue({k:'bstart',tok:'t',kind:'tea',at:'2026-12-30T08:00:00Z'});enqueue({k:'bend',tok:'t',at:'2026-12-30T08:10:00Z'});
          enqueue({k:'bstart',tok:'t',kind:'tea',at:'2026-12-30T08:20:00Z'});enqueue({k:'bend',tok:'t',at:'2026-12-30T08:30:00Z'});return queue().map(x=>x.k).join(',');}""")
        check('two real breaks taken offline are both kept', r == 'bstart,bend,bstart,bend', r)
        # 1b. Wi-Fi connected but the internet is down (browser still says "online"): a queued check-in must be kept, not dropped
        r = a.evaluate("""async()=>{lsSet('queue',[]);window.__bad=[];enqueue({k:'punch',tok:'t',at:'2026-12-30T03:30:00Z'});
          const _r=sb.rpc;sb.rpc=(fn,x)=>fn==='punch'?Promise.resolve({data:null,error:{message:'TypeError: Failed to fetch',code:''}}):_r(fn,x);
          await flushQueue();sb.rpc=_r;const o={left:queue().length,bad:window.__bad.slice()};lsSet('queue',[]);window.__bad=[];return o;}""")
        check('a queued check-in is kept when the internet is still down (not dropped)', r['left'] == 1 and not r['bad'], str(r))
        # 2. Two ORBIS tabs open on the same computer: the internet comes back in both at once
        bt = tab()
        a.evaluate("lsSet('queue',[]);localStorage.setItem('fk.calls','0');localStorage.setItem('fk.open','1');enqueue({k:'bend',tok:'t1',at:new Date(Date.now()-30000).toISOString()});1")
        a.evaluate("window.__p=flushQueue();1"); bt.evaluate("window.__p=flushQueue();1")
        a.wait_for_timeout(2500); a.evaluate("window.__p"); bt.evaluate("window.__p")
        calls = int(a.evaluate("localStorage.getItem('fk.calls')") or 0)
        bad = a.evaluate('window.__bad') + bt.evaluate('window.__bad')
        check('two tabs syncing together send the break end once', calls == 1, f'{calls} calls')
        check('no "Offline entry rejected" message in either tab', not bad, str(bad))
        check('the offline list is empty after syncing', a.evaluate('queue().length') == 0)
    except Exception as e:
        check('runs without crashing', False, str(e)[:200])
    check('no page errors (offline duplicates)', not errs, '; '.join(errs[:2]))
    b.close()

print(f"\nOFFLINE DUPES: {'ALL PASSED' if not FAIL else str(len(FAIL)) + ' FAILED: ' + ', '.join(FAIL)}")
sys.exit(1 if FAIL else 0)
