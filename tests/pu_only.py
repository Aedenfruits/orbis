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
    b.close()
print('PU-ONLY: ALL PASSED' if ok else 'PU-ONLY: FAILED'); sys.exit(0 if ok else 1)
