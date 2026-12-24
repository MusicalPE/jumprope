# 각자 기기로 대결 — 개인전(3~4명, 판정기 1.6.0): 다섯 기기가 진짜 껍데기 코드로 방에 들어와 결과까지. 1대1·2대2도 그대로인지
#   devserver(8890, SEED=1) · http.server 8891 띄운 뒤 python3 test_ffa.py [화면 저장 폴더]
from playwright.sync_api import sync_playwright
import re, json, sys, time, urllib.request
SH='https://script.google.com/macros/s/TEST/exec'; SHOT=sys.argv[1] if len(sys.argv)>1 else ''; bad=[]
def check(l,c,x=''):
    print(('✔ ' if c else '✘ ')+l,'' if c else str(x)[:500],flush=True)
    if not c: bad.append(l)
def rpc(fn,*a):
    return json.loads(urllib.request.urlopen(urllib.request.Request('http://localhost:8890/exec',data=json.dumps({'fn':fn,'args':list(a)}).encode(),headers={'Content-Type':'text/plain'})).read())
def route(r):
    u=r.request.url; H={'Access-Control-Allow-Origin':'*'}
    if u.startswith(SH):
        q='http://localhost:8890/exec'+u[len(SH):]
        b=urllib.request.urlopen(urllib.request.Request(q,data=r.request.post_data.encode(),headers={'Content-Type':'text/plain'}) if r.request.method=='POST' else q).read()
        return r.fulfill(body=b,content_type='application/json',headers=H)
    return r.fulfill(body='' ,content_type='application/javascript' if 'js' in u else 'text/css')
def judge(r):
    h=urllib.request.urlopen(r.request.url).read().decode(); i=h.rindex('</script>')
    r.fulfill(body=h[:i]+';window.__t={linkInit,stuFinish,det,LIVE,STU};'+h[i:],content_type='text/html')
tk=rpc('verifyAdminPassword','1234')['result']['token']
rpc('addStudent',tk,'6','1','4','한도윤',''); print(rpc('setCameraSettings',tk,{'enabled':True,'autoApprove':False,'sens':10,'url':''}).get('ok'))
S=rpc('getAllStudentsPublic')['result']
with sync_playwright() as p:
    b=p.chromium.launch(); errs=[]; P=[]
    for s in S:
        c=b.new_context(viewport={'width':1180,'height':820}); c.route(re.compile(r'^https://.*'),route); c.route(re.compile(r'^http://localhost:8891/jumpropelive/\?.*'),judge)
        m=c.new_page(); m.on('pageerror',lambda e:errs.append(str(e))); m.al=[]; m.on('dialog',lambda d,m=m:(m.al.append(d.message),d.accept()))
        t=rpc('issueCameraToken',s['id'],'모아뛰기')['result']['url'].split('&t=')[1].split('&')[0]
        m.goto('http://localhost:8891/jumpropelive/?app='+SH+'&t='+t+'&kind=%EB%AA%A8%EC%95%84&sens=10&target=rope'); m.evaluate("document.getElementById('cover').remove(); __t.linkInit()"); m.wait_for_selector('#stuBtn',timeout=15000); m.nm=s['name']; P.append(m)
    host=P[0]
    def play(mode,joiners,cnt,label):
        host.click('#stuBtn'); host.click('#stuMd [data-v="%s"]'%mode)
        if SHOT and mode=='ffa': host.screenshot(path=SHOT+'/ffa_make.png')
        host.click('#stuMake'); host.wait_for_selector('#stuBar',timeout=15000); code=host.evaluate('__t.STU.code')
        for i,m in enumerate(joiners):
            if mode=='ffa' and i in (1,2): host.wait_for_timeout(3600); check(f'{i+1}명일 때 시작 단추 '+('막힘' if i==1 else '열림'),host.is_disabled('#stuGo')==(i==1),host.inner_text('#stuGo'))
            m.click('#stuBtn'); m.fill('#stuCode',code); m.click('#stuJoin'); m.wait_for_selector('#stuBar',timeout=15000)
        host.wait_for_timeout(3600); return code
    def finish(ms,cnt):
        host.click('#stuGo'); host.wait_for_function("__t.LIVE.ctl&&__t.LIVE.ctl.ph==='go'"); rid=host.evaluate('__t.LIVE.ctl.id'); host.wait_for_timeout(4000)
        for m,n in zip(ms,cnt):
            m.wait_for_function("__t.LIVE.ctl&&__t.LIVE.ctl.id==='%s'"%rid,timeout=15000)
            m.evaluate("([n,id])=>{ const L=__t.LIVE; __t.det.count=n; L.ctlRun=id; }",[n,rid])
            me=m.evaluate("(()=>{const w=__t.LIVE.me; const d=__t.STU; return w})()")
            s=[x for x in S if x['name']==m.nm][0]; rpc('liteSend',m.evaluate('__t.LIVE.room'),'dev'+str(abs(hash(m.nm)))[:9],{'g':int(s['grade']),'c':int(s['cls']),'n':int(s['number']),'cnt':n,'best':n,'st':'done','run':False,'ctl':rid},False)
        host.wait_for_timeout(7000)   # 시작(6초 뒤)이 지나고 숫자가 모든 기기에 퍼진 뒤
        for m,n in zip(ms,cnt):   # 판정기 기기도 같은 숫자를 보내 두고
            m.evaluate("n=>{ __t.det.count=n; }",n)
        host.wait_for_timeout(4500)
        for m,n in zip(ms,cnt): m.evaluate("n=>{ __t.det.count=n; __t.stuFinish(); }",n)
        for m in ms: m.wait_for_selector('.dvCheer',timeout=30000)
    def leave():
        for m in P[1:]+[host]:
            if m.locator('#smOk').count() and m.is_visible('#smOk'): m.click('#smOk')
        host.click('#stuOut'); host.wait_for_selector('#stuBtn')
        for m in P[1:]:
            if m.evaluate('__t.STU.on'): m.wait_for_selector('#stuBtn',timeout=12000)
    play('ffa',P[1:4],0,''); check('네 명이 다 왔어요','4명 다 왔어요' in host.inner_text('#stuBar') and '개인전' in P[2].inner_text('#stuBar'),P[2].inner_text('#stuBar'))
    P[4].click('#stuBtn'); P[4].fill('#stuCode',host.evaluate('__t.STU.code')); P[4].click('#stuJoin'); P[4].wait_for_timeout(6000)
    check('다섯 번째 친구는 꽉 찼다고 알리고 나감',any('꽉 찼어요 (개인전은 4명까지)' in a for a in P[4].al) and not P[4].evaluate('__t.STU.on'),P[4].al)
    if SHOT: host.screenshot(path=SHOT+'/ffa_room.png')
    finish(P[:4],[88,103,97,88]); R=[m.locator('.dvF .fr').all_inner_texts() for m in P[:4]]; rows=[re.sub(r'\s+','',x) for x in R[0]]
    check('순위: 103 · 97 · 88 · 88 (같은 횟수는 같은 3등)',[x[:2] for x in rows]==['1등','2등','3등','3등'] and [re.search(r'(\d+)회',x).group(1) for x in rows]==['103','97','88','88'],rows)
    check('네 화면 모두 같은 순위 · 1등 문구',len({m.inner_text('.dvAnn') for m in P[:4]})==1 and '1등! 2등과 6회 차이' in host.inner_text('.dvAnn'),[m.inner_text('.dvF')+m.inner_text('.dvAnn') for m in P[:4]])
    host.wait_for_timeout(1500); check('내 기록도 승인 대기로 보냄',all('회를 보냈어요' in m.inner_text('#stuSave') for m in P[:4]),host.inner_text('#stuSave'))
    if SHOT: P[1].screenshot(path=SHOT+'/ffa_res.png'); P[1].set_viewport_size({'width':390,'height':780}); P[1].screenshot(path=SHOT+'/ffa_res_m.png'); P[1].set_viewport_size({'width':1180,'height':820})
    leave(); play('1v1',P[1:2],0,''); finish(P[:2],[50,61]); check('1대1은 그대로','승리! 11회 차이' in host.inner_text('.dvAnn') and host.locator('.dv .sd').count()==2,host.inner_text('.dvAnn'))
    leave(); play('2v2',P[1:4],0,''); finish(P[:4],[50,60,70,81]); check('2대2는 그대로','팀 승리!' in host.inner_text('.dvAnn') and '주황팀' in host.inner_text('.dv'),host.inner_text('.dv'))
    check('화면 오류 없음',not errs,errs[:3])
print('결과:','모두 통과' if not bad else '실패 '+str(len(bad)))
