import sys, time; sys.path.insert(0,'tests')
from harness import *
LAT="""(()=>{window.__R=[];const D=350;const of=sb.from.bind(sb),orp=sb.rpc.bind(sb);
 const mk=(t,name,path)=>new Proxy(t,{get(o,k){ if(k==='url')return 'https://x.supabase.co/rest/v1/'+name+'?q='+encodeURIComponent(path); if(k==='method')return /insert|update|upsert|delete/.test(path)?'POST':'GET'; if(k==='headers')return new Headers();
  const v=o[k]; if(k==='then')return (r,j)=>{window.__R.push([name,Math.round(performance.now())]);return new Promise(z=>setTimeout(z,D)).then(()=>v.call(o,r,j))};
  if(typeof v==='function')return (...a)=>{const x=v.apply(o,a);return (x&&typeof x==='object')?mk(x,name,path+'.'+String(k)+JSON.stringify(a)):x};return v;}});
 sb.from=n=>mk(of(n),n,'');
 sb.rpc=(n,a)=>{window.__R.push(['rpc:'+n,Math.round(performance.now())]);return new Promise(z=>setTimeout(z,D)).then(()=>orp(n,a))};
 sb.auth.getSession=()=>Promise.resolve({data:{session:{access_token:'t'}}});
 tFetch=async(u)=>{const m=String(u).match(/rest\\/v1\\/([a-z_]+)/);window.__R.push(['PF:'+m[1],Math.round(performance.now())]);await new Promise(z=>setTimeout(z,D));const {data}=await of(m[1]).select('*');return new Response(JSON.stringify(data??[]),{status:200});};
})()"""
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME); pg=b.new_page(viewport={'width':400,'height':860})
    pg.goto(URL); pg.wait_for_timeout(5000); pg.evaluate(setup%'staff'); pg.evaluate(seedA); pg.evaluate(LAT)
    res={}
    for rnd in (1,2):
      for v in ['punch','news','plan','tasks','leave']:
        r=pg.evaluate(f"""async()=>{{window.__R=[];QC.mem.clear();QC.pvAt=0;QC.pvLast='';const t=performance.now(); S.view='{v}'; await render(); return [Math.round(performance.now()-t), window.__R.length]}}""")
        res[(rnd,v)]=r[0]
      pg.wait_for_timeout(5000)
    b.close()
bad=[v for v in ['punch','news','plan','leave'] if res[(2,v)] > 900]
print('SPEED:', {v:res[(2,v)] for v in ['punch','news','plan','tasks','leave']})
print('SPEED: ALL PASSED' if not bad else 'SPEED: SLOW PAGES '+','.join(bad)); sys.exit(1 if bad else 0)
