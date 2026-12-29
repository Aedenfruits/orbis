# ADN-CODES: old staff codes still sign in for 30 days (and show the new code); new Aeden Fruits staff get the next ADN number, not counting Aeden Fresh's ADN1xx or the developer
import sys; sys.path.insert(0,'tests')
from harness import *
ok=True
def chk(c,m):
    global ok
    print(('PASS ' if c else 'FAIL ')+m); ok=ok and c
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME); pg=b.new_page(viewport={'width':390,'height':844})
    pg.goto(URL); pg.wait_for_timeout(5000); pg.evaluate(setup%'hr')
    r=pg.evaluate("""()=>{S.emps=[...S.emps.map(e=>({...e,company:'Aeden Fruits',code:e.code.replace('AE','ADN')})),{id:'f1',code:'ADN118',name:'Fresh One',company:'Aeden Fresh'},{id:'d1',code:'ADN00',name:'Dev',access:'dev',company:'Aeden Fruits'}];
      return [nextEmpCode().next, nextEmpCode('Aeden Fresh').next]}""")
    chk(r==['ADN004','ADN119'], 'next codes per company: '+str(r))
    # sign in with an old code
    pg.evaluate("""()=>{window.__si=[];sb.auth.signInWithPassword=async a=>{__si.push(a.email);return a.email==='adn010@'+EMAIL_DOMAIN?{error:null,data:{}}:{error:{message:'Invalid login credentials'}}};
      const orp=sb.rpc.bind(sb);sb.rpc=(n,a)=>n==='code_moved'?Promise.resolve({data:String(a.p_code).toUpperCase()==='AFI024'?'ADN010':null,error:null}):orp(n,a);
      window.launchFx=async()=>{};window.boot=()=>{};S.me=null;renderLogin();}""")
    pg.wait_for_timeout(600)
    pg.evaluate("()=>{const d=document.querySelector('#intro');d&&d.remove()}")
    pg.fill('#l_code','afi024'); pg.fill('#l_pw','secret123'); pg.click('#loginF button[type=submit]')
    pg.wait_for_timeout(2600)
    si=pg.evaluate("__si"); txt=pg.evaluate("document.querySelector('dialog[open]')?.textContent||''")
    chk(si[-1]=='adn010@'+pg.evaluate('EMAIL_DOMAIN'), 'old code retried with the new code: '+str(si))
    chk('ADN010' in txt, 'shows "Your new employee code ADN010"')
    pg.evaluate("()=>{closeDlg&&closeDlg();renderLogin()}"); pg.wait_for_timeout(400)
    chk('start with ADN' in pg.evaluate("document.querySelector('#l_adn')?.textContent||''"), 'sign-in screen tells staff about the new codes')
    # wrong code stays wrong
    pg.evaluate("()=>{closeDlg&&closeDlg();__si=[];renderLogin()}"); pg.wait_for_timeout(500)
    pg.fill('#l_code','XYZ999'); pg.fill('#l_pw','nope'); pg.click('#loginF button[type=submit]'); pg.wait_for_timeout(1200)
    chk('Wrong employee code' in pg.evaluate("document.querySelector('#l_msg')?.textContent||''"), 'unknown code still says wrong code or password')
    b.close()
print('ADN CODES: ALL PASSED' if ok else 'ADN CODES: FAILED'); sys.exit(0 if ok else 1)
