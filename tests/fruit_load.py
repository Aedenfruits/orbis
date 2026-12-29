# FRUIT-LOAD: start-up screen = fruits circling the aeden logo + a fruit fact; opening a page = hopping fruits "Picking fresh data for <page>…"
import sys; sys.path.insert(0,'tests')
from harness import *
ok=True
def chk(c,m):
    global ok
    print(('PASS ' if c else 'FAIL ')+m); ok=ok and c
shot='--shot' in sys.argv
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME); pg=b.new_page(viewport={'width':390,'height':760},device_scale_factor=2)
    pg.goto(URL); pg.wait_for_timeout(4500)
    r=pg.evaluate("""async()=>{const h=await (await fetch(location.href)).text();const d=new DOMParser().parseFromString(h,'text/html');const bl=d.querySelector('#app .bootld');
      return {fo:!!(bl&&bl.classList.contains('fo')),fruits:bl?bl.querySelectorAll('.fo-spin i').length:0,logo:!!(bl&&bl.querySelector('.fo-orb svg')),facts:(h.match(/DID YOU KNOW\\?/g)||[]).length,html:bl?bl.outerHTML:''}}""")
    chk(r['fo'] and r['fruits']==6 and r['logo'] and r['facts']>=1, f"start-up screen has 6 fruits around the logo and a fruit fact: {r['fruits']}")
    if shot:
        pg.evaluate("h=>{const w=document.createElement('div');w.innerHTML=h;document.body.appendChild(w.firstChild);const t=document.querySelector('body > .bootld .fo-tip');t.innerHTML='<b>DID YOU KNOW?</b>Kiwis have more vitamin C than oranges 🥝';document.querySelector('body > .bootld').style.zIndex=99999}", r['html']); pg.wait_for_timeout(500); pg.screenshot(path='/tmp/fl-boot.png')
        pg.evaluate("()=>document.querySelector('body > .bootld').remove()")
    pg.evaluate(setup%'staff'); pg.evaluate(seedA)
    pg.evaluate("()=>{S.view='punch';return render()}"); pg.wait_for_timeout(1200)
    pg.evaluate("()=>{const v=VIEWS.leave;VIEWS.leave=async()=>{await new Promise(r=>setTimeout(r,4000));return v()};S.view='leave';render()}"); pg.wait_for_timeout(1500)
    t=pg.evaluate("document.querySelector('#main')?.textContent||''"); n=pg.evaluate("document.querySelectorAll('#main .fo-row span').length")
    chk('Picking fresh data for Leave' in t and n==3, 'opening a page shows hopping fruits and its name: '+t.strip()[:60])
    chk('🍎' in t and pg.evaluate("document.querySelectorAll('#main .fo-pg .eic').length")==0, 'the red apple stays a real apple (not swapped for an icon)')
    if shot: pg.screenshot(path='/tmp/fl-page.png')
    b.close()
print('FRUIT LOAD: ALL PASSED' if ok else 'FRUIT LOAD: FAILED'); sys.exit(0 if ok else 1)
