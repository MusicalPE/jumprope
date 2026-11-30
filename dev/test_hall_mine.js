const {chromium}=require('playwright');
const mk=(n,g,c,cam)=>({n,g,c,cam});
const top=[mk('최*진',4,1131,900),mk('송*서',6,1128,0),mk('박*우',6,1089,10)];
const all=top.concat(Array.from({length:60},(_,i)=>mk('학*'+i,(i%6)+1,i<2?500:400-i,0))).concat([mk('영*',3,0,0)]);
function hall(inMine){return {ok:true,result:{current:'2026-11',minRegistered:5,list:['2026-10','2026-09'],alias:{OLD:'ME'},month:{month:'2026-10',schoolCount:8,total:99999,
 schools:{total:[{rank:1,label:'전주햇살초등학교',named:true,pid:'A',total:9000,avg:90,rate:80}],avg:[],rate:[]},
 students:[{rank:1,pid:'A',n:'전*영',g:5,c:5231,cam:3381,school:'전주햇살초등학교'}],students50:[{rank:1,pid:'A',n:'전*영',g:5,c:5231,cam:3381,school:'전주햇살초등학교'}],
 streaks50:[],best50:[],schools50:{total:[],avg:[],rate:[]},
 inSchool:(inMine?[{label:'완주별빛초등학교',named:true,pid:'ME',top:top.map(x=>({n:x.n,g:x.g,c:x.c}))}]:[]).concat([{label:'전주햇살초등학교',named:true,pid:'A',top:top}])}}};}
(async()=>{const b=await chromium.launch();const R=[];const ok=(c,m)=>{R.push((c?'OK  ':'FAIL ')+m)};
for(const sc of [{name:'목록에 우리 학교 있음',q:'?me=ME',inMine:true,fail:false},{name:'별칭 pid + 목록에 없음',q:'?me=OLD',inMine:false,fail:false},{name:'me 없음',q:'',inMine:true,fail:false},{name:'학교 순위 불러오기 실패',q:'?me=ME',inMine:true,fail:true},{name:'클럽판',q:'?me=ME',inMine:true,fail:false,club:true}]){
 const p=await b.newPage({viewport:{width:1100,height:900}});const errs=[];p.on('pageerror',e=>errs.push(String(e)));let schoolCalls=[];
 await p.route('**/national.json*',r=>r.fulfill({json:{collector:'http://mock.test/exec'}}));
 await p.route('http://mock.test/**',r=>{const u=new URL(r.request().url());const api=u.searchParams.get('api');
  if(api==='hall')return r.fulfill({json:hall(sc.inMine)});
  if(api==='school'){schoolCalls.push(u.search);if(sc.fail)return r.fulfill({json:{ok:false,error:'x'}});return r.fulfill({json:{ok:true,result:{month:u.searchParams.get('month'),school:{label:'완주별빛초등학교',named:true,pid:'ME'},students:all}}});}
  r.fulfill({json:{ok:true,result:{}}})});
 await p.goto('http://localhost:8765/'+(sc.club?'club/':'')+'hall.html'+sc.q);await p.waitForTimeout(1200);
 const body=await p.locator('#body').innerText();
 ok(!/학교별 1~3등 보기|클럽별 1~3등 보기/.test(body),sc.name+': 다른 학교 목록 없음');
 ok(/전국 (학생|회원) 1~3등/.test(body)||/1~3등/.test(body),sc.name+': 전국 1~3등 그대로');
 if(!sc.q){ok(!/우리 (학교|클럽) 1~3등/.test(body),sc.name+': 우리 학교 칸 없음');}
 else{
  ok(/우리 (학교|클럽) 1~3등/.test(body)&&/최\*진/.test(body)&&/1,131회/.test(body),sc.name+': 우리 학교 1~3등 보임');
  const card=p.locator('[id^="mine-"]');ok((await card.locator('.pl').count())===3,sc.name+': 3명');
  const btn=card.locator('[data-mine]');ok(await btn.count()===1,sc.name+': 50등 단추');
  await btn.click();await p.waitForTimeout(600);const mt=await p.locator('#rankModal').innerText();
  if(sc.fail)ok(/불러오지 못했어요/.test(mt),sc.name+': 실패 안내');
  else{const rows=await p.locator('#rankModal tbody tr').count();ok(rows===50,sc.name+': 팝업 50줄('+rows+')');ok(!/영\*/.test(mt),sc.name+': 0회 학생 빠짐');
   const r4=await p.locator('#rankModal tbody tr').nth(3).innerText(),r5=await p.locator('#rankModal tbody tr').nth(4).innerText();ok(/^4/.test(r4.trim())&&/^4/.test(r5.trim()),sc.name+': 같은 횟수 같은 등수');
   ok(schoolCalls.every(s=>/pid=ME/.test(s)&&/month=2026-10/.test(s)),sc.name+': 우리 학교·그 달로 요청 '+schoolCalls.length+'번');
   if(sc.name[0]==='목')await p.screenshot({path:require('os').tmpdir()+'/hall_modal.png'});}
  await p.keyboard.press('Escape');await p.waitForTimeout(200);ok(await p.locator('#rankModal').count()===0,sc.name+': 팝업 닫힘');
  if(sc.name[0]==='목')await p.screenshot({path:require('os').tmpdir()+'/hall_new.png'});
 }
 // 기존: 전국 50등 팝업·달 바꾸기
 await p.locator('[data-more="stu"]').count().then(async c=>{ if(c){await p.locator('[data-more="stu"]').click();ok(await p.locator('#rankModal').count()===1,sc.name+': 전국 팝업');await p.keyboard.press('Escape');} });
 await p.selectOption('#monthSel','2026-09');await p.waitForTimeout(600);ok(/1~3등/.test(await p.locator('#body').innerText()),sc.name+': 달 바꾸기 뒤에도 그려짐');
 ok(errs.length===0,sc.name+': 스크립트 오류 없음 '+errs.join('|'));await p.close();}
console.log(R.join('\n'));console.log(R.filter(x=>x[0]==='F').length?'실패 있음':'모두 통과 '+R.length);await b.close()})()
