# Smoke test: every page loads without errors for staff, HR and MD, and the punch card shows.
# Usage: python3 tests/smoke.py
import os,sys
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'harness.py')).read())
bad=0
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME)
    for role in ['staff','hr','md']:
        pg=b.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
        errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)[:160]))
        pg.goto(URL); pg.wait_for_timeout(1500); pg.evaluate(setup%('' if role=='staff' else role)); pg.evaluate(seedA)
        views=[v for v in pg.evaluate("Object.keys(VIEWS)") if v!='welcome']
        for v in views:
            try: pg.evaluate(f"S.view='{v}';render()"); pg.wait_for_timeout(500)
            except Exception as e: errs.append(v+': '+str(e)[:120])
        pg.evaluate("S.view='punch';render()"); pg.wait_for_timeout(700)
        ok=pg.evaluate("!!document.querySelector('#main .clock, #main .pb, #main #pbGo, #main .pbc, #main [class*=punch]')")
        print(role,'pages',len(views),'errors',len(errs),'punch-card',ok, errs[:3]); bad+=len(errs)+(0 if ok else 1)
        pg.close()
print('SMOKE', 'OK' if not bad else 'FAIL'); sys.exit(1 if bad else 0)
