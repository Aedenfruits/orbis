# Pilot group: people on the pilot list open /pilot/ (next version), everyone else stays on / (main version)
import sys, os, shutil; sys.path.insert(0,'tests')
from harness import *
os.makedirs(os.path.join(BUILD,'pilot'),exist_ok=True); shutil.copy(os.path.join(BUILD,'index.html'),os.path.join(BUILD,'pilot','index.html'))
ok=True
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME); pg=b.new_page()
    pg.goto(URL); pg.wait_for_timeout(4800); pg.evaluate(setup%'staff')
    if pg.evaluate("pilotRoute()"): ok=False; print('FAIL non-pilot was moved')
    pg.evaluate("S.settings.pilotIds=[S.me.id]; pilotRoute()"); pg.wait_for_timeout(2500)
    if '/pilot/' not in pg.url: ok=False; print('FAIL pilot not moved to /pilot/', pg.url)
    pg.wait_for_timeout(3000); pg.evaluate(setup%'staff')
    if pg.evaluate("S.settings.pilotIds=[S.me.id]; pilotRoute()"): ok=False; print("FAIL pilot moved away from /pilot/")
    pg.evaluate("S.settings.pilotIds=[]; pilotRoute()"); pg.wait_for_timeout(2500)
    if '/pilot/' in pg.url: ok=False; print('FAIL removed pilot stayed on /pilot/')
    b.close()
print('PILOT: ALL PASSED' if ok else 'PILOT: FAILED'); sys.exit(0 if ok else 1)
