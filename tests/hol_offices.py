# HOL-OFFICES: one holiday can be for several offices (Kochi + Bengaluru, not Mumbai); uploads accept "Kochi & Bangalore"
import sys; sys.path.insert(0,'tests')
from harness import *
ok=True
def chk(c,m):
    global ok
    print(('PASS ' if c else 'FAIL ')+m); ok=ok and c
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME); pg=b.new_page(viewport={'width':390,'height':844})
    pg.goto(URL); pg.wait_for_timeout(5000); pg.evaluate(setup%'staff')
    r=pg.evaluate("""()=>{S.settings.offices=['Bengaluru','Kochi','Mumbai','Nettoor Market'];S.holidays=[{day:'2027-04-15',name:'Vishu',office:'Kochi, Nettoor Market, Bengaluru'},{day:'2027-05-01',name:'Maharashtra Day',office:'Mumbai'},{day:'2027-01-26',name:'Republic Day',office:''}];
      return {k:!!holOn('2027-04-15','Kochi'),b:!!holOn('2027-04-15','Bengaluru'),m:!!holOn('2027-04-15','Mumbai'),mm:!!holOn('2027-05-01','Mumbai'),km:!!holOn('2027-05-01','Kochi'),all:!!holOn('2027-01-26','Mumbai')}}""")
    chk(r=={'k':True,'b':True,'m':False,'mm':True,'km':False,'all':True}, 'holiday per office: '+str(r))
    pg.evaluate("()=>{loadHolidays=async()=>{};S.me.office='Mumbai';S.holYear=2027;S.view='holidays';return render()}"); pg.wait_for_timeout(800)
    t=pg.evaluate("document.querySelector('#main').textContent")
    chk('Maharashtra Day' in t and 'Vishu' not in t, 'Mumbai staff see Mumbai holidays, not Kochi ones')
    b.close()
print('HOL OFFICES: ALL PASSED' if ok else 'HOL OFFICES: FAILED'); sys.exit(0 if ok else 1)
