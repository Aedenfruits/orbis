# ORBIS must switch to a newer version right when it opens, even if the person taps at once (Syam, 23 Dec: opened, swiped check-in, closed — stayed on the old version)
import sys; sys.path.insert(0,'tests')
from harness import *
ok=True
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME); pg=b.new_page(viewport={'width':412,'height':860})
    pg.goto(URL); pg.wait_for_timeout(4800); pg.evaluate(setup%'staff')
    r=pg.evaluate("()=>{window.__hr=0;hardRefresh=async()=>{window.__hr++};S.touched=true;S.ptrDown=false;S.autoUpd=false;sessionStorage.removeItem('orbis.updAt');updBar();return [performance.now()<15000, window.__hr]}")
    if not r[0]: print('note: page took long to open', r)
    elif r[1] < 1: ok=False; print('FAIL newer version found right after opening was not applied at once', r)
    # while a finger is on the screen (mid-swipe) it must wait
    pg2=b.new_page(viewport={'width':412,'height':860}); pg2.goto(URL); pg2.wait_for_timeout(4800); pg2.evaluate(setup%'staff')
    r2=pg2.evaluate("()=>{window.__hr=0;hardRefresh=async()=>{window.__hr++};S.touched=true;S.ptrDown=true;S.autoUpd=false;sessionStorage.removeItem('orbis.updAt');updBar();return window.__hr}")
    if r2: ok=False; print('FAIL refreshed while a finger was on the screen')
    b.close()
print('OPEN-UPDATE: ALL PASSED' if ok else 'OPEN-UPDATE: FAILED'); sys.exit(0 if ok else 1)
