# Shared test setup: builds index.html with fake data (tests/stub.js) and serves it locally.
# Never put live staff data in this folder.
import threading,functools,http.server,socketserver
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
socketserver.TCPServer.allow_reuse_address=True
import os,tempfile
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD=tempfile.mkdtemp(prefix='orbis-test-')
src=open(os.path.join(ROOT,'index.html'),encoding='utf-8').read(); n=src.find('const SB_URL')
open(os.path.join(BUILD,'index.html'),'w',encoding='utf-8').write(src[:n]+open(os.path.join(ROOT,'tests','stub.js'),encoding='utf-8').read()+src[n:])
for f in os.listdir(ROOT):
    if f.endswith(('.js','.png','.svg','.json','.webmanifest')) and f!='sw.js':
        try: os.symlink(os.path.join(ROOT,f),os.path.join(BUILD,f))
        except Exception: pass
PORT=int(os.environ.get('ORBIS_TEST_PORT','9177'))
srv=socketserver.ThreadingTCPServer(('127.0.0.1',PORT),functools.partial(Q,directory=BUILD))
threading.Thread(target=srv.serve_forever,daemon=True).start()
from playwright.sync_api import sync_playwright
import json
setup="""(()=>{S.me={id:'e1',code:'AE001',name:'Riya Thomas',access:'%s',dept:'Accounts',office:'Kochi',active:true,reports_to:'e2'};
S.emps=[S.me,{id:'e2',code:'AE002',name:'Kamar CH',access:'md',dept:'Management',office:'Kochi',active:true},{id:'e3',code:'AE003',name:'Arun Kumar',access:'staff',dept:'Sales',office:'Kochi',active:true,reports_to:'e1'}];
S.team=['e3'];S.settings={leaveTypes:[{k:'CL',name:'Casual leave',days:12},{k:'SL',name:'Sick leave',days:12},{k:'EL',name:'Earned leave',days:15}],offices:['Kochi'],idcard:{address:'Kochi, Kerala'}};S.splashed=true;})()"""
seedA="""(()=>{const t=todayStr(),A=[],iso=(d,h)=>new Date(d+'T'+h+':00+05:30').toISOString();
for(let i=35;i>=1;i--){const d=addDays(t,-i);if(dowOf(d)===0)continue;
 A.push({employee_id:'e1',day:d,in_at:iso(d,'08:52'),out_at:iso(d,'18:04')});
 if(i>12||i%3)A.push({employee_id:'e3',day:d,in_at:iso(d,dowOf(d)===1||i<10?'09:34':'09:05'),out_at:i%4?iso(d,'18:10'):null});
 if(i%2)A.push({employee_id:'e2',day:d,in_at:iso(d,'09:20'),out_at:iso(d,'19:00')});}
window.__T.attendance=A;window.__T.breaks=[];window.__T.work_plans=A.filter(a=>a.employee_id==='e1').map(a=>({employee_id:'e1',day:a.day}));
window.__T.leave_requests=[{employee_id:'e3',type:'CL',days:1,status:'approved',from_date:addDays(t,-20),to_date:addDays(t,-20)},{employee_id:'e3',type:'SL',days:1,status:'approved',from_date:'2026-10-05',to_date:'2026-10-05'},{employee_id:'e3',type:'SL',days:1,status:'approved',from_date:'2026-10-26',to_date:'2026-10-26'}];
window.__T.pulse=[{week:'2026-10-02',mood:4},{week:'2026-10-02',mood:3},{week:'2026-10-09',mood:3},{week:'2026-10-16',mood:3},{week:'2026-10-23',mood:2},{week:'2026-10-30',mood:3},{week:'2026-11-06',mood:2},{week:'2026-11-13',mood:2}];
const mk=(id,code,name,ctc,uan,m,tds)=>{const r={'Calendar days':30,'Working days':25,Present:24,'Payable days':m=='2026-10'?29:30,'Absent / LOP days':m=='2026-10'?1:0,'Half days':0};return {id:'s'+id+m,employee_id:id,month:m,published:m!='2026-10',data:{code,name,uan,pan:id=='e2'?'':'ABCDE1234F',acct4:id=='e3'?'':'1234',payable:29,lop:r['Absent / LOP days'],...payCalc(ctc,r,{tds})}}};
window.__T.payslips=[mk('e1','AE001','Riya Thomas',45000,'100257274743','2026-09',0),mk('e1','AE001','Riya Thomas',55000,'100257274743','2026-10',0),mk('e2','AE002','Kamar CH',120000,'','2026-10',0),mk('e3','AE003','Arun Kumar',18000,'100257274744','2026-10',0)];
window.__T.tasks=[{assigned_to:'e3',status:'open',due:addDays(t,-4),created_at:addDays(t,-10)},{assigned_to:'e3',status:'open',due:addDays(t,-2),created_at:addDays(t,-10)}];})()"""
seedB="""(()=>{const G=APR_STD.map(([t,w])=>({t,w}));window.__T.appraisals=[
{id:'p1',cycle:'Annual review 2026-27',period_from:'2026-04-01',period_to:'2027-03-31',employee_id:'e3',manager_id:'e1',status:'manager',goals:G,self:{note:'Closed 40 new retail accounts this year.',r:G.map((_,i)=>({r:4,c:i==0?'Zero billing errors since June':''}))},mgr:{},hr:{},created_at:'2026-11-01'},
{id:'p2',cycle:'Annual review 2026-27',period_from:'2026-04-01',period_to:'2027-03-31',employee_id:'e1',manager_id:'e2',status:'self',goals:G,self:{},mgr:{},hr:{},created_at:'2026-11-01'},
{id:'p3',cycle:'Annual review 2026-27',period_from:'2026-04-01',period_to:'2027-03-31',employee_id:'e2',manager_id:null,status:'done',goals:G,self:{r:G.map(()=>({r:4}))},mgr:{str:'Strong leadership',imp:'Delegate more',r:G.map((_,i)=>({r:i%2?5:4}))},hr:{r:5,rec:'Increment',inc:'10',note:'Excellent year'},created_at:'2026-11-01'}];})()"""

URL=f'http://localhost:{PORT}/'
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
