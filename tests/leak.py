# Company separation check: a hidden-company employee (Zara) must never appear.
# Usage: python3 tests/leak.py admin|coadm   (staff are protected by the database rules, which this fake-data test cannot emulate)
import os,sys
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'harness.py')).read())
mode=sys.argv[1] if len(sys.argv)>1 else 'admin'
LEAK="""(()=>{const Z={id:'z9',name:'Zara Fruitwala',code:'AFI099',dept:'Sales',office:'Kochi',active:true,access:'',company:'Aeden Fruits',bday:'12-11',join_date:'2025-12-11'};
S.empsAll=S.empsAll||S.emps.slice(); if(!S.empsAll.find(e=>e.id==='z9')) S.empsAll.push(Z);
const t=todayStr();
const add=(k,r)=>{window.__T[k]=(window.__T[k]||[]).concat(r)};
add('attendance',[{id:'za',employee_id:'z9',day:t,in_at:new Date().toISOString(),out_at:null,note:''}]);
add('leave_requests',[{id:'zl',employee_id:'z9',type:'casual',from_date:t,to_date:t,days:1,status:'approved',created_at:new Date().toISOString()},{id:'zl2',employee_id:'z9',type:'casual',from_date:t,to_date:t,days:1,status:'pending',created_at:new Date().toISOString()}]);
add('tasks',[{id:'zt',title:'Zara task',assigned_to:'z9',assigned_by:'z9',status:'open',due:t}]);
add('wishes',[{id:'zw',to_emp:'z9',from_emp:'z9',kind:'bday',day:t,msg:'hi Zara'}]);
add('xmas_wall',[{id:'zx',from_emp:'z9',msg:'Zara card',yr:2026,created_at:new Date().toISOString()}]);
add('payslips',[{id:'zp',employee_id:'z9',month:'2026-11',published:true,data:{code:'AFI099',name:'Zara Fruitwala',net:1000}}]);
add('work_plans',[{employee_id:'z9',day:t,items:[{id:'zz',from:'09:00',to:'10:00',task:'Zara plan',st:'plan'}]}]);
add('appraisals',[{id:'zap',employee_id:'z9',cycle:'Annual review 2026-27',status:'self',created_at:new Date().toISOString(),manager_id:'z9'}]);
add('advances',[{id:'zad',employee_id:'z9',amount:5000,emi:1000,status:'pending',created_at:new Date().toISOString()}]);
add('letter_requests',[{id:'zlr',employee_id:'z9',kind:'salary',status:'pending',created_at:new Date().toISOString()}]);
add('exits',[{id:'zex',employee_id:'z9',last_day:t,status:'open',created_at:new Date().toISOString()}]);
add('onboarding',[{id:'zon',employee_id:'z9',items:[],created_at:new Date().toISOString()}]);
add('punch_fixes',[{id:'zpf',employee_id:'z9',day:t,status:'pending',kind:'fix',created_at:new Date().toISOString()}]);
add('extra_breaks',[{id:'zeb',employee_id:'z9',day:t,status:'pending',minutes_req:10,created_at:new Date().toISOString()}]);
add('early_outs',[{id:'zeo',employee_id:'z9',day:t,status:'pending',reason:'x',created_at:new Date().toISOString()}]);
add('pulse',[{id:'zpu',employee_id:'z9',day:t,mood:3,created_at:new Date().toISOString()}]);
add('assets',[{id:'zas',assigned_to:'z9',name:'Zara laptop',created_at:new Date().toISOString()}]);
add('doc_submissions',[{id:'zds',employee_id:'z9',title:'Zara doc',status:'pending',created_at:new Date().toISOString()}]);
add('profile_updates',[{id:'zpr',employee_id:'z9',status:'pending',fields:['phone'],created_at:new Date().toISOString()}]);
add('tickets',[{id:'ztk',employee_id:'z9',subject:'Zara question',status:'open',created_at:new Date().toISOString()}]);
add('field_days',[{id:'zfd',employee_id:'z9',day:t,purpose:'Zara visit',created_at:new Date().toISOString()}]);
add('breaks',[{id:'zb',employee_id:'z9',day:t,kind:'tea',start_at:new Date().toISOString(),end_at:null}]);
})()"""
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME)
    pg=b.new_page(viewport={'width':1500,'height':900})
    pg.goto(URL);pg.wait_for_timeout(3000); pg.evaluate(setup%('staff' if mode in ('staff','coadm') else 'hr'));pg.evaluate(seedA)
    pg.evaluate(LEAK)
    if mode=='coadm':
        pg.evaluate("S.empsAll.forEach(e=>{if(e.id!=='z9' && e.id!==S.me.id)e.company='Aeden Fresh'}); S.coAdm=['Aeden Fresh']; lsSet('coF',''); coScope()")
    elif mode=='admin':
        pg.evaluate("S.empsAll.forEach(e=>{if(e.id!=='z9')e.company='Aeden Fresh'}); lsSet('coF','Aeden Fresh'); coScope()")
    else:
        pg.evaluate("S.empsAll.forEach(e=>{if(e.id!=='z9')e.company='Aeden Fresh'}); S.me.company='Aeden Fresh'; coScope()")
    print('visible emps', pg.evaluate("S.emps.map(e=>e.name)"))
    views=[v for v in pg.evaluate("Object.keys(VIEWS)") if v not in ('welcome',)]
    hits={}
    for v in views:
        try:
            pg.evaluate(f"S.view='{v}';render()"); pg.wait_for_timeout(1100)
            t=pg.evaluate("document.querySelector('#main')?.innerText||''")
            if 'Zara' in t:
                i=t.find('Zara'); hits[v]=t[max(0,i-60):i+40].replace('\n',' | ')
        except Exception as e: hits[v]='ERR '+str(e)[:60]
    for k,v in hits.items(): print(mode, k, '::', v)
    print('done', len(views))
    sys.exit(1 if hits else 0)
