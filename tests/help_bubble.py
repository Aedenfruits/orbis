# HR help: the staff member's message must be readable (dark text), not white on grey (Bikki's question, 22 Dec)
import sys; sys.path.insert(0,'tests')
from harness import *
ok=True
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME); pg=b.new_page(viewport={'width':1200,'height':900})
    pg.goto(URL); pg.wait_for_timeout(4800); pg.evaluate(setup%'staff')
    pg.evaluate("""()=>{const d=document.createElement('div'); d.innerHTML='<div class="tkthread"><div class="tkm usr"><p>My work tenure is wrong</p></div><div class="tkm hr"><p>Noted</p></div></div>'; document.body.append(d);}""")
    c=pg.evaluate("getComputedStyle(document.querySelector('.tkm.usr p')).color")
    w=pg.evaluate("getComputedStyle(document.querySelector('.tkm.usr p')).fontSize")
    if c.replace(' ','') in ('rgb(255,255,255)',) : ok=False; print('FAIL staff bubble text is white', c)
    if float(w.replace('px',''))<13: ok=False; print('FAIL staff bubble text too small', w)
    # the real template must not use the badge class "u"
    src=open('index.html').read()
    if 'class="tkm u"' in src or "'hr' : 'u'" in src: ok=False; print('FAIL template still uses badge class u')
    b.close()
print('HELP-BUBBLE: ALL PASSED' if ok else 'HELP-BUBBLE: FAILED'); sys.exit(0 if ok else 1)
