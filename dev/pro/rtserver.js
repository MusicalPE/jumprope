// 점프 Live (Pro) 시험용 가짜 실시간 데이터베이스 — 진짜 규칙 파일을 targaryen 으로 돌려 막을 것은 막음 (npm i targaryen 한 곳을 NODE_PATH 로)
//   NODE_PATH=…/node_modules node rtserver.js   (8892)  · 데이터베이스마다 규칙을 따로: POST /rules {db,rules}
const http=require('http'), T=require('targaryen');
const DB={};
const at=(o,p)=>p.split('/').filter(Boolean).reduce((v,k)=>v==null?null:v[k]===undefined?null:v[k],o);
http.createServer((q,s)=>{ let b=''; q.on('data',d=>b+=d); q.on('end',()=>{
  const out=(c,v)=>{ s.writeHead(c,{'Content-Type':'application/json','Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'*'}); s.end(JSON.stringify(v===undefined?null:v)); };
  if(q.method==='OPTIONS') return out(200); const j=JSON.parse(b||'{}');
  if(q.url==='/rules'){ DB[j.db]={rules:j.rules,data:DB[j.db]?DB[j.db].data:{}}; return out(200,{}); }
  if(q.url==='/dump') return out(200,DB[j.db]&&DB[j.db].data);
  const d=DB[j.db]; if(!d) return setTimeout(()=>out(404,{e:'no db'}),50);
  const auth=j.auth?{uid:j.auth.uid,token:{email:j.auth.email,email_verified:j.auth.verified!==false}}:null, now=Date.now();
  const db=T.database(d.rules,d.data,now).as(auth);
  if(j.op==='get'){ const r=db.read(j.path); return r.allowed?out(200,at(d.data,j.path)):out(403,{}); }
  const fix=v=>JSON.parse(JSON.stringify(v,(k,x)=>x&&x['.sv']==='timestamp'?now:x));
  const r=j.op==='set'?db.write(j.path||'/',fix(j.v),undefined,now):db.update(j.path||'/',fix(j.v),now);
  if(!r.allowed) return out(403,{}); d.data=r.newDatabase.root.$value()||{}; out(200,{});
}); }).listen(8892,()=>console.log('rt 8892'));
