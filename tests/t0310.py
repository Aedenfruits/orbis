# T-0310 (1 Jan 2027): payroll rules from Jan 2027 - late cut after more than 5 late days, early leave + extra break 3 h a month,
# regularise 5 free then pro rata, earned leave 14 days notice / 6 days stretch / not joined to CL-SL / management final; Warehouse + listed people exempt
import sys,datetime; sys.path.insert(0,'tests')
from harness import *
ok=True
def chk(c,m):
    global ok; print(('PASS' if c else 'FAIL'),m); ok=ok and bool(c)
IST=datetime.timezone(datetime.timedelta(hours=5,minutes=30))
ts=lambda *a: datetime.datetime(*a,tzinfo=IST).timestamp()
RULES="""Object.assign(S.settings,{t0310From:'%s',lateRules:[{from:'2027-01',lg:6,lc:0.5}],ruleExempt:{depts:['Warehouse'],ids:['e2']},earlyExtraMin:180,fixFree:5,
 plRule:{type:'EL',notice:14,maxRun:6,noClub:['CL','SL'],final:'e2'}});
S.emps.push({id:'e9',code:'AE009',name:'Wasim Ware',access:'',dept:'Warehouse',office:'Kochi',active:true,reports_to:'e1'});"""
def page(b,t,frm='2027-01-01',mob=False):
    ctx=b.new_context(viewport={'width':390,'height':844} if mob else {'width':1366,'height':820},is_mobile=mob,has_touch=mob); pg=ctx.new_page(); pg.clock.install(time=t)
    pg.goto(URL); pg.wait_for_timeout(4000); pg.evaluate(setup%'hr'); pg.evaluate(seedA); pg.evaluate(RULES%frm); return ctx,pg
JAN="""()=>{const iso=(d,h)=>new Date(d+'T'+h+':00+05:30').toISOString();const A=[],F=[];let late=0,k=0;
 for(let d=1;d<=30;d++){const ds='2027-01-'+String(d).padStart(2,'0');if(isWeekOff(ds,S.me))continue;k++;
  const lt=late<7&&k%2===0;if(lt)late++;A.push({employee_id:'e1',day:ds,in_at:iso(ds,lt?'09:30':'08:55'),out_at:iso(ds,'18:05')});
  A.push({employee_id:'e2',day:ds,in_at:iso(ds,'09:40'),out_at:iso(ds,'18:05')});
  if(k<=7)F.push({employee_id:'e1',day:ds,kind:'fix',status:'approved',created_at:ds+'T10:00:00Z',sys_in:iso(ds,'09:00'),sys_out:iso(ds,k>5?'13:00':'18:00')});}
 window.__T.attendance=A;window.__T.breaks=[];window.__T.leave_requests=[];window.__T.punch_fixes=F;
 sb.rpc=(n,a)=>Promise.resolve({data:n==='ee_month'?[{employee_id:'e1',minutes:300},{employee_id:'e2',minutes:500}]:null,error:null});}"""
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME)
    ctx,pg=page(b,ts(2027,1,31,20,0))
    r=pg.evaluate("[payRules('2026-12',S.me).lg,payRules('2027-01',S.me).lg,payRules('2027-01',empById('e9')).lg,payRules('2027-01',empById('e2')).lg]")
    chk(r==[3,6,0,0],'late rule: every 3 lates in Dec 2026, every 6 from Jan 2027; Warehouse and Anas-style exempt get no late cut: %r'%r)
    pg.evaluate(JAN)
    r=pg.evaluate("""async()=>{const R=await salaryRows('2027-01');const a=R.sum.find(x=>x.Code==='AE001'),x=R.sum.find(x=>x.Code==='AE002');
      const LR=S.settings.lateRules;S.settings.t0310From='2099-01-01';S.settings.lateRules=[];const R0=await salaryRows('2027-01');S.settings.t0310From='2027-01-01';S.settings.lateRules=LR;const a0=R0.sum.find(x=>x.Code==='AE001');
      return {late:a['Late days'],lc:a['Late cut (days)'],ee:a['Early leave + extra break (min)'],o3:a['Over 3 h half-day leave (days)'],lt:a['Leave taken (days)'],xl:a['Extra leave cut (days)'],rt:a['Regularised (times)'],rc:a['Regularise cut (days)'],pay:a['Payable days'],pay0:a0['Payable days'],lc0:a0['Late cut (days)'],xo3:x['Over 3 h half-day leave (days)'],xrc:x['Regularise cut (days)'],xlc:x['Late cut (days)'],xn:x['Rule note']}}""")
    chk(r['late']==7 and r['lc']==0.5 and r['lc0']==1,'7 late days: half day cut now (was 1 day on the old rule): %r'%[r['late'],r['lc'],r['lc0']])
    chk(r['ee']==300 and r['o3']==0.5 and r['lt']>=0.5 and r['xl']==0,'300 min early leave + extra break = 2 h over 3 h = half-day leave, paid while the month has leave left: %r'%[r['ee'],r['o3'],r['lt'],r['xl']])
    chk(r['rt']==7 and r['rc']==1,'7 regularisations: 6th and 7th had 4 h recorded of 8 h = half a day each: %r'%[r['rt'],r['rc']])
    chk(abs(r['pay']-(r['pay0']+r['lc0']-r['lc']-r['rc']))<1e-9,'payable days take the new cuts: %r'%[r['pay'],r['pay0']])
    r2=pg.evaluate("async()=>{S.settings.leavePerMonth=0;const R=await salaryRows('2027-01');S.settings.leavePerMonth=2;const a=R.sum.find(x=>x.Code==='AE001');return [a['Over 3 h half-day leave (days)'],a['Extra leave cut (days)']]}")
    chk(r2==[0.5,0.5],'no leave left in the month: the half-day leave becomes a half-day cut: %r'%r2)
    r3=pg.evaluate("""async()=>{const iso=(d,h)=>new Date(d+'T'+h+':00+05:30').toISOString();const A=window.__T.attendance;
      const x=A.find(a=>a.employee_id==='e2'&&a.day==='2027-01-05');x.out_at=iso('2027-01-05','13:30');const y=A.find(a=>a.employee_id==='e2'&&a.day==='2027-01-07');y.out_at=iso('2027-01-07','17:00');
      const e2=empById('e2'),d0=e2.dept;e2.dept='Sales';const RX=S.settings.ruleExempt;S.settings.ruleExempt={depts:[],ids:[]};
      window.__T.early_outs=[{employee_id:'e2',day:'2027-01-05',leave_at:'13:30',status:'approved'},{employee_id:'e2',day:'2027-01-07',leave_at:'17:00',status:'approved'}];
      const R=await salaryRows('2027-01');const a=R.sum.find(z=>z.Code==='AE002');e2.dept=d0;S.settings.ruleExempt=RX;window.__T.early_outs=[];
      return [a['Early leave before 4 PM (half-day leave)'],a['Half days']]}""")
    chk(r3==[0.5,0],'early leave at 1:30 PM = half-day leave (not also a loss-of-pay half day); 5 PM early leave is not: %r'%r3)
    chk(r['xo3']==0 and r['xrc']==0 and r['xlc']==0 and 'exempt' in (r['xn'] or ''),'exempt person: no new cuts, no late cut')
    ctx.close()
    # earned leave checks in the leave form (same rules as the server)
    ctx,pg=page(b,ts(2027,1,1,10,0))
    pg.evaluate("()=>{S.myLeaves=[{type:'CL',status:'approved',from_date:'2027-02-22',to_date:'2027-02-22',days:1},{type:'EL',status:'pending',from_date:'2027-03-01',to_date:'2027-03-04',days:4}]}")
    r=pg.evaluate("[lpCheck('EL','2027-01-05','2027-01-05',1,false,10),lpCheck('EL','2027-02-01','2027-02-09',7,false,10),lpCheck('EL','2027-03-05','2027-03-09',3,false,10),lpCheck('EL','2027-02-23','2027-02-23',1,false,10),lpCheck('CL','2027-03-05','2027-03-05',1,false,10),lpCheck('EL','2027-02-10','2027-02-10',1,false,10)]")
    chk('at least 14 days' in r[0],'EL needs 14 days notice: %r'%r[0])
    chk('at most 6 days' in r[1] and 'at most 6 days' in r[2],'EL at most 6 days in one stretch (also joined to another EL): %r'%r[1:3])
    chk('cannot be joined with casual or sick' in r[3] and 'cannot be joined with earned' in r[4],'EL not joined to CL/SL, both ways')
    chk(r[5]=='','a normal EL 6 weeks ahead is fine')
    pg.evaluate("()=>{S.me.dept='Warehouse'}"); chk(pg.evaluate("lpCheck('EL','2027-01-05','2027-01-05',1,false,10)")=='','Warehouse staff: EL rules do not apply'); pg.evaluate("()=>{S.me.dept='Accounts'}")
    h=pg.evaluate("lpHint('EL')"); chk('final approval by Kamar' in h and '14 days before' in h,'leave form shows the EL rules: %r'%h[:160])
    # management stage in approvals
    R="{id:'L1',employee_id:'e3',type:'EL',from_date:'2027-02-01',to_date:'2027-02-02',days:2,status:'pending',chain:['e1'],step:1,trail:[{by:'e1',s:'approved'}],mgmt_wait:true}"
    t=pg.evaluate(f"chainBtns({R},'dlv')"); chk('Waiting for Kamar (final)' in t and 'data-dlv' not in t,'HR sees "Waiting for Kamar (final)" and no buttons')
    pg.evaluate("()=>{S.me=Object.assign({},S.me,{id:'e2',access:'md'})}"); t=pg.evaluate(f"chainBtns({R},'dlv')"); chk('data-dlv="approved"' in t,'Kamar (management) gets the Approve button')
    ctx.close()
    # 3-hour note in the extra break and early leave forms; regularise count
    ctx,pg=page(b,ts(2027,1,12,15,0),mob=True)
    pg.evaluate("()=>{sb.rpc=(n)=>Promise.resolve({data:n==='my_ee_used'?{used:170,cap:180,on:true,exempt:false}:null,error:null});window.__T.extra_breaks=[]}")
    pg.evaluate("extraDlg()"); pg.wait_for_timeout(800); t=pg.evaluate("document.querySelector('.dlg,dialog[open]')?.innerText||document.body.innerText")
    chk('3 h a month' in t and '10 min left' in t,'extra break form: one 3-hour limit with early leave, 10 min left')
    chk(pg.evaluate("[...document.querySelectorAll('#x_min option')].map(o=>o.value).includes('30')"),'can still ask for more (HR decides)')
    pg.evaluate("closeDlg()"); pg.evaluate("eoForm()"); pg.wait_for_timeout(800)
    pg.evaluate("()=>{const i=document.querySelector('#eo_t');i.value='17:00';i.dispatchEvent(new Event('input'))}"); chk('10 min left' in pg.evaluate("document.querySelector('#eo_t3')?.innerText||''"),'early leave after 4 PM: form shows the 3-hour limit')
    pg.evaluate("()=>{const i=document.querySelector('#eo_t');i.value='13:30';i.dispatchEvent(new Event('input'))}"); t=pg.evaluate("document.querySelector('#eo_t3')?.innerText||''"); chk('half-day leave' in t and 'min left' not in t,'early leave before 4 PM: form says half-day leave: %r'%t)
    pg.evaluate("closeDlg()")
    pg.evaluate("()=>{window.__T.punch_fixes=[1,2,3,4,5].map(i=>({employee_id:'e1',day:'2027-01-0'+i,kind:'fix',status:i<5?'approved':'pending'})).concat([{employee_id:'e1',day:'2027-01-06',kind:'od',status:'approved'}])}")
    pg.evaluate("fixDlg('2027-01-11')"); pg.wait_for_timeout(900); t=pg.evaluate("document.querySelector('#fx_t3')?.innerText||''")
    chk('5 of 5' in t and 'pro rata' in t,'regularise form: 5 of 5 free used (on-duty not counted), then pro rata: %r'%t)
    ctx.close()
    # a leave waiting for final approval can still be decided by HR when HR sets "final OK" to nobody
    ctx,pg=page(b,ts(2027,1,12,15,0))
    r=pg.evaluate("()=>{const L={status:'pending',mgmt_wait:true,chain:['e2'],step:1,type:'EL',employee_id:'e3'};const a=chainMine(L);const f=S.settings.plRule.final;S.settings.plRule.final=null;const b=chainMine(L);S.settings.plRule.final=f;return [a,b]}")
    chk(r==[False,True],'final approver removed: HR can decide a waiting earned leave: %r'%r)
    ctx.close()
    # 1st and 3rd Saturday: the 9:00 shift ends 5 PM, the 9:30 shift 5:30 PM; other days and shifts unchanged (owner 2 Jan 2027)
    ctx,pg=page(b,ts(2027,1,12,15,0))
    r=pg.evaluate("""()=>{S.settings.satEarly={weeks:[1,3],ends:{gen:'17:00',s0930:'17:30'}};S.settings.shifts=[{k:'s0930',start:'09:30',end:'18:30'},{k:'mum',start:'09:30',end:'17:30'}];
      const g={id:'zz1',shift:null},h={id:'zz2',shift:'s0930'},m={id:'zz3',shift:'mum'};
      return [shiftOf(g,'2027-01-02').end,shiftOf(h,'2027-01-02').end,shiftOf(g,'2027-01-16').end,shiftOf(g,'2027-01-09').end,shiftOf(h,'2027-01-23').end,shiftOf(m,'2027-01-02').end,shiftOf(g,'2027-01-04').end]}""")
    chk(r==['17:00','17:30','17:00','18:00','18:30','17:30','18:00'],'short Saturdays: 1st/3rd Sat 9:00→5 PM, 9:30→5:30 PM; others unchanged: %r'%r)
    ctx.close()
    # HR can change every T-0310 rule in Settings > HR rules
    ctx,pg=page(b,ts(2027,1,12,15,0))
    pg.evaluate("()=>{S.settings.depts=['Sales','Warehouse','Accounts'];const d=document.createElement('div');document.body.appendChild(d);d.innerHTML=rulesCard()}"); pg.wait_for_timeout(300)
    have=pg.evaluate("['t3_from','t3_lg','t3_lc','t3_ee','t3_hb','t3_ff','t3_pn','t3_pm','t3_pf'].filter(i=>!document.getElementById(i))")
    chk(have==[] and pg.evaluate("document.querySelectorAll('.t3_xd').length")==3 and pg.evaluate("document.querySelectorAll('.t3_xi').length")>=3,'HR rules card has every T-0310 rule: missing %r'%have)
    pg.evaluate("""()=>{const s=(i,v)=>document.getElementById(i).value=v;s('t3_lg','5');s('t3_lc','1');s('t3_ee','4');s('t3_hb','15:00');s('t3_ff','3');s('t3_pn','10');s('t3_pm','5');
      document.querySelectorAll('.t3_xd').forEach(c=>c.checked=c.value==='Accounts');document.querySelectorAll('.t3_xi').forEach(c=>c.checked=c.value==='e2');}""")
    pg.click('#hr_save'); pg.wait_for_timeout(900)
    c=pg.evaluate("(({lateRules,earlyExtraMin,earlyHalfBefore,fixFree,plRule,ruleExempt,t0310From})=>({lr:lateRules[0],ee:earlyExtraMin,hb:earlyHalfBefore,ff:fixFree,pn:plRule.notice,pm:plRule.maxRun,xd:ruleExempt.depts,xi:ruleExempt.ids,f:t0310From}))(S.settings)")
    chk(c['lr']['lg']==5 and c['lr']['lc']==1 and c['ee']==240 and c['hb']=='15:00' and c['ff']==3 and c['pn']==10 and c['pm']==5 and c['xd']==['Accounts'] and c['xi']==['e2'] and c['f']=='2027-01-01','HR rule changes are saved: %r'%c)
    ctx.close()
    b.close()
print('T0310: ALL PASSED' if ok else 'T0310: FAILED'); sys.exit(0 if ok else 1)
