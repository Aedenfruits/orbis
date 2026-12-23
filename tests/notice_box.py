# Writing a notice: the message box must be big enough to read the notice (22 Dec)
import sys; sys.path.insert(0,'tests')
from harness import *
ok=True
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME); pg=b.new_page(viewport={'width':1300,'height':900},device_scale_factor=2)
    pg.goto(URL); pg.wait_for_timeout(4800); pg.evaluate(setup%'hr')
    pg.evaluate("S.view='board'; render()"); pg.wait_for_timeout(1500)
    if not pg.evaluate("!!document.querySelector('#an_b')"):
        pg.evaluate("S.view='news'; render()"); pg.wait_for_timeout(1500)
    h=pg.evaluate("document.querySelector('#an_b')?.getBoundingClientRect().height||0")
    if h<200: ok=False; print('FAIL box too small', h)
    txt="Dear all,\\n\\nPlease update your documents, office number, email and extension in ORBIS before 31 Dec.\\n\\n1. Open My profile\\n2. Fill contact details\\n3. Upload documents\\n\\nThank you,\\nORBIS Support\\n"*2
    pg.evaluate(f"(()=>{{const t=document.querySelector('#an_b'); t.value='{txt}'; t.dispatchEvent(new Event('input',{{bubbles:true}}));}})()")
    h2=pg.evaluate("document.querySelector('#an_b').getBoundingClientRect().height")
    if h2<=h: ok=False; print('FAIL box does not grow', h, h2)
    pg.evaluate("document.querySelector('#an_b').scrollIntoView({block:'center'})"); pg.screenshot(path='/tmp/notice-box.png')
    b.close()
print('NOTICE-BOX: ALL PASSED' if ok else 'NOTICE-BOX: FAILED'); sys.exit(0 if ok else 1)
