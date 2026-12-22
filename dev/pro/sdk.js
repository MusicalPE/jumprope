// 가짜 firebase SDK (app·auth·database 가 한 파일) — 로그인 계정은 localStorage 'mock-mail'
const post=(u,b)=>fetch('http://localhost:8892/'+u,{method:'POST',body:JSON.stringify(b)}).then(async r=>{ if(r.status===403) throw Object.assign(new Error('PERMISSION_DENIED: Permission denied'),{code:'PERMISSION_DENIED'}); if(!r.ok) await new Promise(()=>{}); return r.json(); });
const mails=globalThis.__auth||(globalThis.__auth={});
export const initializeApp=(cfg,name)=>({cfg,name}); export const deleteApp=async()=>{};
const host=c=>c.databaseURL.replace('https://','');
export const getAuth=app=>mails[app.cfg.projectId]||(mails[app.cfg.projectId]={app,cbs:[],get currentUser(){ return this.u||null; }});
const mk=m=>({uid:'u_'+m.split('@')[0],email:m,displayName:'김선생'});
export class GoogleAuthProvider{ setCustomParameters(){} }
export const signInWithPopup=async a=>{ const c=localStorage.getItem('mock-err'); if(c) throw Object.assign(new Error(c),{code:c}); a.u=mk(localStorage.getItem('mock-mail')); a.cbs.forEach(f=>f(a.u)); return {user:a.u}; };
export const signOut=async a=>{ a.u=null; a.cbs.forEach(f=>f(null)); }; export const signInAnonymously=async()=>{};
export const onAuthStateChanged=(a,f)=>{ a.cbs.push(f); setTimeout(()=>f(a.u||null),0); return ()=>{}; };
export const getDatabase=app=>app; export const ref=(db,path='')=>({db,path}); export const serverTimestamp=()=>({'.sv':'timestamp'});
const req=(r,op,v)=>{ const a=mails[r.db.cfg.projectId], u=a&&a.u; return post('op',{db:host(r.db.cfg),op,path:r.path,v,auth:u?{uid:u.uid,email:u.email}:null}); };
export const update=(r,v)=>req(r,'update',v), set=(r,v)=>req(r,'set',v), remove=r=>req(r,'set',null);
const snap=v=>({val:()=>v,exists:()=>v!=null}); export const get=async r=>snap(await req(r,'get'));
export const onValue=(r,cb,er)=>{ if(r.path[0]==='.'){ setTimeout(()=>cb(snap(r.path==='.info/connected'?true:0)),30); return ()=>{}; }
  let last, on=true; (async()=>{ while(on){ try{ const v=await req(r,'get'), s=JSON.stringify(v); if(on&&s!==last){ last=s; cb(snap(v)); } }catch(e){ console.warn('sdk',r.path,e.stack||e); if(er) er(e); return; } await new Promise(z=>setTimeout(z,250)); } })(); return ()=>{ on=false; }; };
export const onDisconnect=()=>({update:async()=>{},cancel:async()=>{}}); export const goOffline=()=>{}, goOnline=()=>{}, forceLongPolling=()=>{};
export const runTransaction=async()=>{}; export const push=()=>({}); export const query=r=>r;
