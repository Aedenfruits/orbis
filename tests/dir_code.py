# DIR-BY-CODE: the staff directory is listed by employee code, not by name
import sys; sys.path.insert(0,'tests')
from harness import *
ok=True
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME); pg=b.new_page(viewport={'width':1200,'height':900})
    pg.goto(URL); pg.wait_for_timeout(5000); pg.evaluate(setup%'staff')
    pg.evaluate("""()=>{S.emps=[{id:'a',code:'ADN010',name:'Aaron',active:true},{id:'b',code:'ADN002',name:'Zed',active:true},{id:'c',code:'INT001',name:'Bob',active:true},{id:'d',code:'ADN00',name:'Dev',access:'dev',active:true},{id:'e',code:'ADN001',name:'Mike',active:true}];S.view='people';return render()}""")
    pg.wait_for_timeout(800)
    codes=pg.evaluate("[...document.querySelectorAll('.pcard > span.small.muted')].map(x=>x.textContent.trim())")
    good=codes==['ADN001','ADN002','ADN010','INT001','ADN00']
    print(('PASS' if good else 'FAIL'),'directory order:',codes); ok=good
    b.close()
print('DIR CODE: ALL PASSED' if ok else 'DIR CODE: FAILED'); sys.exit(0 if ok else 1)
