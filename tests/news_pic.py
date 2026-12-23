# News posts can carry a picture (Aeden 10 years poster, 23 Dec); tapping it opens it full size; the notice form has a picture picker
import sys, os, shutil; sys.path.insert(0,'tests')
from harness import *
os.makedirs(os.path.join(BUILD,'news'),exist_ok=True)
if os.path.exists('news/aeden-10-years.jpg'): shutil.copy('news/aeden-10-years.jpg', os.path.join(BUILD,'news','aeden-10-years.jpg'))
ok=True
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME); pg=b.new_page(viewport={'width':430,'height':1300},device_scale_factor=2)
    pg.goto(URL); pg.wait_for_timeout(4800); pg.evaluate(setup%'hr')
    pg.evaluate("""()=>{__T.announcements=[{id:'a10',title:'🎉 Ten years of Aeden',body:'On 23 December 2016 we started as Aeden Impex India Private Limited. Thank you, every one of you.',image_url:'/news/aeden-10-years.jpg',pinned:true,created_at:new Date().toISOString(),author_label:'Aeden Fruits International',company:null,office:''}].concat(__T.announcements||[]); S.view='news'; return render();}""")
    pg.wait_for_timeout(2500)
    n=pg.evaluate("(()=>{const i=document.querySelector('img[data-annimg]'); return i? i.naturalWidth : -1})()")
    if n<=0: ok=False; print('FAIL poster not shown', n)
    if not pg.evaluate("!!document.querySelector('#an_img')"): ok=False; print('FAIL no picture picker in the notice form')
    pg.evaluate("document.querySelector('img[data-annimg]')?.scrollIntoView({block:'start'})"); pg.wait_for_timeout(400); pg.screenshot(path='/tmp/news-poster.png')
    pg.click('img[data-annimg]'); pg.wait_for_timeout(600)
    if not pg.evaluate("!!document.querySelector('dialog[open] img')"): ok=False; print('FAIL tap does not open full size')
    b.close()
print('NEWS-PIC: ALL PASSED' if ok else 'NEWS-PIC: FAILED'); sys.exit(0 if ok else 1)
