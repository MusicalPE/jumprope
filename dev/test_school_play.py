# 두 학교 함께 보스 잡기 · 학교 대항 줄다리기 (점프 Live 1.10.0 · 수집기 25판): 두 학교 큰 화면을 동시에 띄워 진짜 수집기 코드로 끝까지
#   devserver(8890, SEED=1) · (cd /home/claude && python3 -m http.server 8891) 띄운 뒤 python3 test_school_play.py [화면 저장 폴더]
from playwright.sync_api import sync_playwright
import re, json, sys, threading, time, urllib.request
ROOT='http://localhost:8891'; SH='https://script.google.com/macros/s/TEST/exec'; SHOT=sys.argv[1] if len(sys.argv)>1 else ''
bad=[]
def check(l,c,x=''):
    print(('✔ ' if c else '✘ ')+l,'' if c else str(x)[:600],flush=True)
    if not c: bad.append(l)
def post(path,o): return json.loads(urllib.request.urlopen(urllib.request.Request('http://localhost:8890/'+path,data=json.dumps(o).encode(),headers={'Content-Type':'text/plain'})).read())
def col(fn,**p): j=post('collector',{'fn':fn,'args':[p]}); return j
post('__col/seed',{})
KEY={'A':'seed-school-key-aaaaaaaaaaaa','B':'seed-school-key-bbbbbbbbbbbb'}
saved=[]
def router(k):
    def f(r):
        u=r.request.url
        if u.startswith(SH):
            body=json.loads(r.request.post_data or '{}'); j=post('exec',body)
            if body.get('fn')=='getExtraSettingsAdmin' and j.get('ok'): j['result']=dict(j.get('result') or {},nat={'on':True,'key':KEY[k]})
            if body.get('fn')=='addLiveRecordsAdmin': saved.append((k,body['args'][2],j))
            return r.fulfill(body=json.dumps(j),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
        if u.endswith('.js'): return r.fulfill(body='',content_type='application/javascript')
        return r.fulfill(body='',content_type='text/css')
    return f
# 서버: 바뀐 수집기 값 확인
r=col('lmOpen',key=KEY['A'],kind='boss',dur=300,per=140)['result']; check('수집기: 보스 방 (5분·어려움)',(r['kind'],r['dur'],r['per'],r['rv'])==('boss',300,140,'live'),r)
r=col('lmOpen',key=KEY['A'],kind='tug',dur=60,rv='end')['result']; check('수집기: 줄다리기 방은 상대 숫자를 늘 보여 줌',(r['kind'],r['dur'],r['per'],r['rv'])==('tug',60,0,'live'),r)
r=col('lmOpen',key=KEY['A'],kind='vs',dur=120,rv='i10')['result']; check('수집기: 실시간 대결은 그대로',(r['kind'],r['dur'],r['rv'])==('vs',120,'i10'),r)
r=col('lmOpen',key=KEY['A'],kind='coop',per=100)['result']; check('수집기: 함께 박 깨기는 그대로',(r['kind'],r['dur'],r['per'])==('coop',180,100),r)
p=col('postCreate',key=KEY['A'],kind='lboss',dur=300,players=20,days=7,slots=['%d-%d'%(d,h) for d in range(1,6) for h in (9,10,11,13,14)],grade='5학년')['result']; check('게시판: 보스 잡기 도전장',p['kind']=='lboss' and p['dur']==300,p)
L=col('postList',key=KEY['B'])['result']; check('게시판: 판 번호를 알려 줌',L.get('v')>= 25,L.get('v'))
import datetime
d=datetime.date.today()+datetime.timedelta(days=1)
while d.weekday()>4: d+=datetime.timedelta(days=1)
t=col('postTake',key=KEY['B'],id=p['id'],slot=str(d)+'|10',myslots=[]); check('게시판: 상대 학교가 시간을 골라 받기',t['ok'],t)
t=col('postReply',key=KEY['A'],id=p['id'],t='ok'); f=col('lmForPost',key=KEY['A'],id=p['id']); check('게시판 약속 → 보스 방으로 열림',f['ok'] and (f['result']['kind'],f['result']['dur'],f['result']['per'])==('boss',300,100),f)
with sync_playwright() as pw:
    b=pw.chromium.launch(); errs=[]; M={}
    for k,cls in (('A','6'),('B','5')):
        c=b.new_context(viewport={'width':1366,'height':820}); 
        if SHOT:
            sys.path.insert(0,'/home/claude/promo'); import cap; cap.setup(c); c.route(re.compile(r'^https://(script\.google|www\.gstatic|cdnjs)'),router(k))
        else: c.route(re.compile(r'^https://.*'),router(k))
        c.route('**/jumprope/national.json*',lambda r:r.fulfill(body=json.dumps({'collector':'http://localhost:8890/collector'}),content_type='application/json'))
        m=c.new_page(); m.on('pageerror',lambda e,k=k:errs.append(k+': '+str(e))); m.on('dialog',lambda d:d.accept())
        m.goto(ROOT+'/jumpropelive/monitor.html?lite=1&s='+SH); m.wait_for_selector('#pwRow',state='visible',timeout=8000); m.fill('#inPw','1234'); m.keyboard.press('Enter')
        try: m.wait_for_function("document.getElementById('clsChips').children.length>0",timeout=8000)
        except Exception: m.click('#pwRow button'); m.wait_for_function("document.getElementById('clsChips').children.length>0",timeout=8000)
        m.click('#clsChips .chip:has-text("%s학년")'%cls); m.wait_for_timeout(300); m.click('#btnOpen'); m.wait_for_selector('#qrUrl'); m.wait_for_timeout(2500)
        M[k]=(m,re.search(r'room=([^&]+)',m.inner_text('#qrUrl')).group(1)); m.evaluate("document.getElementById('qr').hidden=true")
    A,ra=M['A']; B,rb=M['B']
    DEV=[('A',ra,'devaaaa0001',6,1,1),('A',ra,'devaaaa0002',6,1,2),('B',rb,'devbbbb0001',5,2,7)]
    cnt={d[2]:0 for d in DEV}
    def send(d,st): return post('exec',{'fn':'liteSend','args':[d[1],d[2],{'g':d[3],'c':d[4],'n':d[5],'cnt':cnt[d[2]],'st':st,'ctl':CT[d[0]]},False]})
    CT={'A':'','B':''}
    def beat(st='ready'):
        for d in DEV:
            x=send(d,st)
            if not x.get('ok'): print('send',x)
    def both(ms):
        A.wait_for_timeout(ms//2); B.wait_for_timeout(ms//2)
    def txt(m,s): return m.inner_text(s)
    def ids():
        for m in (A,B): m.wait_for_function("PLAYX.S.ctl.ph==='go'",timeout=40000)
        CT['A'],CT['B']=[m.evaluate("PLAYX.S.ctl.id") for m in (A,B)]
    beat(); both(3000)
    def room(kind,extra=None):
        A.click('#btnLm'); A.wait_for_selector('#lmKind [data-v=%s]'%kind,state='visible',timeout=15000); A.click('#lmKind [data-v=%s]'%kind); A.wait_for_timeout(150)
        if SHOT: A.screenshot(path=SHOT+'/dlg_'+kind+'.png')
        if extra: extra()
        A.click('#lmMakeGo'); A.wait_for_selector('.lm-code',timeout=15000); code=txt(A,'.lm-code').strip()
        B.click('#btnLm'); B.click('.lm-tabs [data-t=join]'); B.fill('#lmCodeIn',code); B.click('#lmJoinGo'); B.wait_for_function("document.getElementById('lmDlg').hidden",timeout=15000); A.wait_for_function("!document.getElementById('lmStart').disabled",timeout=15000)
    def start():
        for d in cnt: cnt[d]=0
        A.click('#lmStart'); t0=time.time()
        for m in (A,B): m.wait_for_selector('#play',state='visible',timeout=40000)
        ids(); beat('ready')
        for m in (A,B): m.wait_for_function("PLAYX&&PLAYX.S.ctl.ph==='go'&&PLAYX.B().now()>=PLAYX.S.ctl.at",timeout=30000)
        beat('jump')
    for m in (A,B): m.evaluate("0")
    # ---- 함께 보스 잡기 ----
    room('boss',lambda:(A.click('#lmBdur [data-v="120"]'),A.click('#lmLv [data-v="70"]')))
    check('두 화면 막대에 함께 보스 잡기','함께 보스 잡기' in txt(A,'#lmTop') and '함께 보스 잡기' in txt(B,'#lmTop'),txt(B,'#lmTop'))
    P=lambda m,s:m.evaluate('(()=>{const P=PLAYX.m.peek(),G=P.G,U=P.U;return '+s+'})()')
    start(); both(1500)
    la,lb=P(A,'G.L.map(x=>[x.k,x.full])'),P(B,'G.L.map(x=>[x.k,x.full])'); check('두 화면에 같은 보스 · 같은 체력',la==lb and len(la)==5,(la,lb)); print('   ',la)
    check('체력이 두 학교 인원(3명) 기준',la[1][1]==max(10,round(3*40*.7*120/180/10)*10),la)
    check('동물 = 우리 반 + 상대 학교 인원',A.locator('#play .pl-pet').count()==3 and B.locator('#play .pl-pet').count()==3,(A.locator('#play .pl-pet').count(),B.locator('#play .pl-pet').count()))
    check('상대 학교 학생 이름은 안 보임',A.locator('#play .pl-tag:visible').count()==2 and B.locator('#play .pl-tag:visible').count()==1)
    tot=sum(x[1] for x in la); step=0
    while step<14 and not (P(A,'G.i')>=5 and P(B,'G.i')>=5):
        step+=1
        for d in cnt: cnt[d]+=max(3,round(tot/3/8))
        beat('jump'); both(3200)
        if step==3 and SHOT: A.screenshot(path=SHOT+'/boss_A.png'); B.screenshot(path=SHOT+'/boss_B.png')
        if A.evaluate("PLAYX.S.ctl.ph")!='go' and B.evaluate("PLAYX.S.ctl.ph")!='go': break
    check('두 화면 모두 다섯 마리를 끝내고 저절로 끝남',P(A,'G.i')==5 and P(B,'G.i')==5,(P(A,'G.i'),P(B,'G.i'),step)); 
    for m in (A,B):
        try: m.wait_for_function("PLAYX.m.peek().G.phase==='done'",timeout=45000)
        except Exception: pass
        beat('stop')
    both(800); ma,mb=txt(A,'#plMsg'),txt(B,'#plMsg'); check('두 화면의 마지막 문구가 같음','보스 5마리' in ma and ma==mb,(ma,mb))
    if SHOT: A.screenshot(path=SHOT+'/boss_done.png')
    both(7000); check('결과 창 · 두 학교 모두 시트에 저장',A.evaluate("document.getElementById('resModal').classList.contains('on')") and {s[0] for s in saved}=={'A','B'} and all(s[2].get('ok') for s in saved),saved)
    n0=len(saved)
    for m in (A,B): m.evaluate("document.getElementById('resModal').classList.remove('on')")
    A.click('#lmLeave'); both(4500); check('방을 닫으면 상대 화면 막대도 사라짐',B.is_hidden('#lmBar'))
    for m in (A,B):
        if m.is_visible('#play'): m.click('#plBack')
    # ---- 학교 대항 줄다리기: A 1승 → B 1승 → B 우승 ----
    both(600); room('tug'); want=['A','B','B']
    for i,w in enumerate(want):
        start(); both(3500)
        if i==0: check('줄다리기: 양쪽 이름표 = 학교 이름',A.locator('.pl-sc b').all_inner_texts()==['햇살초등학교','푸른숲초등학교'] and B.locator('.pl-sc b').all_inner_texts()==['푸른숲초등학교','햇살초등학교'],A.locator('.pl-sc b').all_inner_texts())
        for s in range(8):
            for d in DEV: cnt[d[2]]+=6 if d[0]==w else 2
            beat('jump'); both(2600)
            if s==1 and i==0 and SHOT: A.screenshot(path=SHOT+'/tug_A.png'); B.screenshot(path=SHOT+'/tug_B.png')
            if A.evaluate("PLAYX.S.ctl.ph")!='go' and B.evaluate("PLAYX.S.ctl.ph")!='go': break
        check(f'{i+1}번째 판: 1인당 10회 앞서면 두 화면 모두 끝',A.evaluate("PLAYX.S.ctl.ph")!='go' and B.evaluate("PLAYX.S.ctl.ph")!='go')
        beat('stop')
        for m in (A,B): m.wait_for_function("PLAYX.m.peek().G.phase!=='run'&&PLAYX.m.peek().G.phase!=='wait'",timeout=45000)
        both(500); print('   ',txt(A,'#plMsg').replace('\n',' / '),'|',txt(B,'#plMsg').replace('\n',' / '),P(A,'U.w'),P(B,'U.w'))
        both(5600); shown=A.evaluate("document.getElementById('resModal').classList.contains('on')"); check('판 사이에는 결과 창 없음' if i<2 else '우승 뒤 결과 창',shown==(i==2))
        if i==2 and SHOT: A.evaluate("document.getElementById('resModal').classList.remove('on')"); A.screenshot(path=SHOT+'/tug_done.png')
    check('3판 2승: 두 화면이 서로 뒤집힌 같은 점수',P(A,'U.w')==[1,2] and P(B,'U.w')==[2,1] and '푸른숲초등학교 우승' in txt(A,'#plMsg') and '푸른숲초등학교 우승' in txt(B,'#plMsg'),(P(A,'U.w'),P(B,'U.w')))
    check('줄다리기 세 판도 두 학교 시트에 저장',len(saved)-n0==6,len(saved)-n0)
    for m in (A,B): m.evaluate("document.getElementById('resModal').classList.remove('on')")
    A.click('#lmLeave'); both(4500)
    for m in (A,B):
        if m.is_visible('#play'): m.click('#plBack')
    # ---- 기존: 실시간 대결 한 판 ----
    both(500); room('vs')
    for d in cnt: cnt[d]=0
    A.click('#lmStart'); beat()
    for m in (A,B): m.wait_for_function("PLAYX.S.ctl.ph==='go'",timeout=40000)
    ids(); beat('ready')
    for m in (A,B): m.wait_for_function("PLAYX.B().now()>=PLAYX.S.ctl.at",timeout=30000)
    for d in cnt: cnt[d]=30
    beat('jump'); both(6000); check('기존 실시간 대결: 두 학교 평균이 막대에 보임 · 놀이 화면은 안 열림','30' in txt(A,'#lmBody') and not A.is_visible('#play'),txt(A,'#lmBody'))
    A.click('#btnEnd'); A.wait_for_timeout(300); A.click('#btnEnd'); B.click('#btnEnd'); B.wait_for_timeout(300); B.click('#btnEnd'); beat('stop')
    A.wait_for_function("/승리|비겼/.test(document.getElementById('lmBody').innerText)",timeout=45000); check('기존 실시간 대결: 결과까지',True)
    # 혼자 하는 보스 잡기로 돌아와도 정상
    for m in (A,B): m.evaluate("document.getElementById('resModal').classList.remove('on')")
    A.evaluate("document.getElementById('btnBoss').click()"); A.wait_for_timeout(700); check('우리 반만 하는 보스 잡기로 돌아오면 원래 화면',A.is_visible('#plGo') and txt(A,'#plT')=='보스 잡기' and A.locator('#play .pl-pet').count()==2,(txt(A,'#plT'),A.locator('#play .pl-pet').count()))
    check('화면 오류 없음',not errs,errs[:4])
print('결과:','모두 통과' if not bad else '실패 '+str(len(bad)))
