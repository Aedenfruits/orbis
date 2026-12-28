# Complete my details: when HR needs only PAN, the form must show only PAN (others folded away as already saved) (23 Dec, Unni)
import sys; sys.path.insert(0,'tests')
from harness import *
ok=True
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME); pg=b.new_page(viewport={'width':1300,'height':900})
    pg.goto(URL); pg.wait_for_timeout(4800); pg.evaluate(setup%'staff')
    pg.evaluate("""()=>{S.me.info_missing=['pan']; if(!C().vaultPub) C().vaultPub={kty:'RSA'}; S.view='profile'; render();}""")
    pg.wait_for_timeout(2500)
    pg.evaluate("document.querySelector('#puOpen').click()"); pg.wait_for_timeout(800)
    vis=pg.evaluate("[...document.querySelectorAll('dialog [data-pu]')].filter(i=>i.checkVisibility()).map(i=>i.dataset.pu)")
    if vis!=['pan']: ok=False; print('FAIL visible fields:', vis)
    if not pg.evaluate("!!document.querySelector('#puRest')"): ok=False; print('FAIL no folded section')
    pg.screenshot(path='/tmp/pu-only.png')
    # nothing missing: every detail shows "Saved" with a Change button, no empty boxes to fill again
    pg.evaluate("closeDlg(); S.me.info_missing=[]; render();"); pg.wait_for_timeout(1500)
    pg.evaluate("puDlg()"); pg.wait_for_timeout(600)
    vis2=pg.evaluate("[...document.querySelectorAll('dialog [data-pu]')].filter(i=>i.checkVisibility()).length")
    ch=pg.evaluate("document.querySelectorAll('dialog [data-puedit]').length")
    if vis2!=0 or ch<5: ok=False; print('FAIL saved details not shown as Saved/Change', vis2, ch)
    pg.evaluate("document.querySelector('dialog [data-puedit]').click()"); pg.wait_for_timeout(300)
    if pg.evaluate("[...document.querySelectorAll('dialog [data-pu]')].filter(i=>i.checkVisibility()).length")!=1: ok=False; print('FAIL Change did not open the box')
    b.close()
print('PU-ONLY: ALL PASSED' if ok else 'PU-ONLY: FAILED'); sys.exit(0 if ok else 1)
