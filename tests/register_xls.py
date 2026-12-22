# Attendance register download must be a register (staff x days grid with codes and totals), not only raw punch rows (22 Dec)
import sys; sys.path.insert(0,'tests')
from harness import *
ok=True
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME); pg=b.new_page(viewport={'width':1300,'height':900})
    pg.goto(URL); pg.wait_for_timeout(4800); pg.evaluate(setup%'hr'); pg.evaluate(seedA)
    pg.evaluate("""()=>{ window.__wb=null; window.loadXLSX=async()=>({utils:{book_new:()=>({SheetNames:[],S:{}}),aoa_to_sheet:a=>({aoa:a}),book_append_sheet:(wb,ws,n)=>{wb.SheetNames.push(n);wb.S[n]=ws.aoa;}},writeFile:(wb,n)=>{window.__wb={name:n,wb};}}); S.view='register'; return render(); }""")
    pg.wait_for_timeout(1500)
    if not pg.evaluate("!!document.querySelector('#regXls')"): ok=False; print('FAIL no Register (Excel) button')
    if not pg.evaluate("!!document.querySelector('#regCsv')"): ok=False; print('FAIL daily times button removed')
    pg.click('#regXls'); pg.wait_for_timeout(2500)
    r=pg.evaluate("""()=>{const w=window.__wb; if(!w) return null; const n=w.wb.SheetNames; const g=w.wb.S[n[0]]; const hdr=g.find(r=>r[0]==='Code'); const rows=g.slice(g.indexOf(hdr)+1); return {name:w.name, sheets:n, hdr:hdr, rows:rows.length, sample:rows[0]};}""")
    if not r: ok=False; print('FAIL nothing downloaded')
    else:
        if not r['name'].startswith('ORBIS-register-'): ok=False; print('FAIL file name', r['name'])
        if len(r['sheets'])<2: ok=False; print('FAIL sheets', r['sheets'])
        h=r['hdr']
        if not (h and h[3]==1 and 'Present' in h and 'Absent' in h): ok=False; print('FAIL header not a day grid', h)
        if r['rows']<1: ok=False; print('FAIL no staff rows')
        elif not any(v in ('P','P*','L','A','WO','H','OD') for v in r['sample'][3:]): ok=False; print('FAIL no status codes', r['sample'])
    b.close()
print('REGISTER-XLS: ALL PASSED' if ok else 'REGISTER-XLS: FAILED'); sys.exit(0 if ok else 1)
