# Every staff member sees average working hours and break details on My attendance; tapping a day shows its breaks
import sys; sys.path.insert(0,'tests')
from harness import *
ok=True
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME); pg=b.new_page(viewport={'width':420,'height':1400})
    pg.goto(URL); pg.wait_for_timeout(4800); pg.evaluate(setup%'staff'); pg.evaluate(seedA)
    pg.evaluate("""()=>{const d=todayStr()>todayStr().slice(0,8)+'02'?todayStr().slice(0,8)+'02':todayStr(),iso=h=>new Date(d+'T'+h+':00+05:30').toISOString();if(d===todayStr()&&!__T.attendance.some(a=>a.employee_id==='e1'&&a.day===d))__T.attendance.push({employee_id:'e1',day:d,in_at:iso('08:52'),out_at:iso('18:04')});__T.breaks=(__T.breaks||[]).concat([{employee_id:'e1',day:d,kind:'lunch',start_at:iso('13:00'),end_at:iso('13:50')}]);}""")
    pg.evaluate("S.view='my'; render()"); pg.wait_for_timeout(1500)
    t=pg.evaluate("document.querySelector('#main').innerText")
    for w in ['Avg working hours','Avg check-in','Avg break','Breaks by type'.upper() if False else 'Lunch']:
        if w not in t: ok=False; print('FAIL missing', w)
    r=pg.evaluate("document.querySelector('#main tr[data-myday]')?.dataset.myday")
    if not r: ok=False; print('FAIL rows not tappable')
    else:
        pg.click(f'#main tr[data-myday="{r}"]'); pg.wait_for_timeout(700)
        if 'Worked (minus breaks)' not in pg.evaluate("document.body.innerText"): ok=False; print('FAIL day dialog')
    b.close()
print('MY-AVG: ALL PASSED' if ok else 'MY-AVG: FAILED'); sys.exit(0 if ok else 1)
