# 점프 Live (Pro) 시험: 설치 도우미 → 규칙 → 방 열기 → 학생 판정기 → 결과 시트 저장, 그리고 만든 사람 파이어베이스 잠금
#   devserver(8890, SEED=1) · (cd /home/claude && python3 -m http.server 8891) · rtserver.js(8892) 띄운 뒤 python3 test_pro.py
from playwright.sync_api import sync_playwright
import re, json, os, sys, urllib.request
ROOT='http://localhost:8891'; SH='https://script.google.com/macros/s/TEST/exec'; HERE=os.path.dirname(os.path.abspath(__file__)); LIVE=HERE+'/../../../jumpropelive/'
SHOT=sys.argv[1] if len(sys.argv)>1 else ''
MINE='jumpropelive-default-rtdb.asia-southeast1.firebasedatabase.app'; PRO='haessal-live-default-rtdb.asia-southeast1.firebasedatabase.app'
bad=[]
def check(l,c,x=''):
    print(('✔ ' if c else '✘ ')+l,'' if c else x)
    if not c: bad.append(l)
def rt(u,b): return json.loads(urllib.request.urlopen(urllib.request.Request('http://localhost:8892/'+u,data=json.dumps(b).encode())).read())
calls=[]
def ex(fn,*a): return json.loads(urllib.request.urlopen(urllib.request.Request('http://localhost:8890/exec',data=json.dumps({'fn':fn,'args':list(a)}).encode())).read())['result']
if len([x for x in ex('getAllStudentsPublic') if str(x['grade'])=='5'])<2: ex('addStudentsBulk',ex('verifyAdminPassword','1234')['token'],[{'grade':'5','cls':'2','number':'8','name':'한바다'}])   # 줄다리기는 두 팀이 있어야 해서
def route(r):
    u=r.request.url
    if u.startswith(SH):
        body=r.request.post_data or ''
        try: calls.append(json.loads(body))
        except Exception: pass
        return r.fulfill(body=urllib.request.urlopen(urllib.request.Request('http://localhost:8890/exec',data=body.encode(),headers={'Content-Type':'text/plain'})).read(),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
    if 'firebasejs' in u: return r.fulfill(body=open(HERE+'/sdk.js').read() if 'app.js' in u else "export * from 'https://www.gstatic.com/firebasejs/10.14.1/firebase-app.js';",content_type='application/javascript',headers={'Access-Control-Allow-Origin':'*'})
    if u.endswith('.js'): return r.fulfill(body='',content_type='application/javascript')
    return r.fulfill(body='',content_type='text/css')
CFG='const firebaseConfig = {\n  apiKey: "AIzaTEST",\n  authDomain: "haessal-live.firebaseapp.com",\n%s  projectId: "haessal-live",\n  storageBucket: "haessal-live.firebasestorage.app",\n  messagingSenderId: "123",\n  appId: "1:123:web:abc"\n};'
raw=open(LIVE+'database.rules.json').read()
rt('rules',{'db':MINE,'rules':json.loads(raw.replace('__EMAILS__',"(auth.token.email.toLowerCase() == 'owner@example.com')"))})
OPEN={'rules':{'.read':True,'.write':True}}; LOCK={'rules':{'.read':False,'.write':False}}
with sync_playwright() as p:
    b=p.chromium.launch(args=['--disable-features=LocalNetworkAccessChecks']); c=b.new_context(viewport={'width':1200,'height':900},permissions=['clipboard-read','clipboard-write']); errs=[]
    if SHOT:
        sys.path.insert(0,'/home/claude/kid'); import cap; cap.setup(c)
        c.route(re.compile(r'^https://(script\.google|www\.gstatic|cdnjs)'),route)
    else: c.route(re.compile(r'^https://.*'),route)
    def page():
        g=c.new_page(); g.on('pageerror',lambda e:errs.append(str(e))); g.on('dialog',lambda d:d.accept()); return g
    def shot(g,n,**k):
        if SHOT: g.screenshot(path=SHOT+'/'+n+'.png',**k)
    # 1. 연결 없이 pro=1 → 설치 도우미로
    s=page(); s.goto(ROOT+'/jumpropelive/monitor.html?pro=1&s='+SH); s.wait_for_url('**/pro.html?s=*'); check('연결 전에 Pro를 열면 설치 도우미로',True)
    s.evaluate("document.getElementById('domain').textContent='musicalpe.github.io'"); s.wait_for_timeout(600); shot(s,'setup_start',full_page=True)
    s.fill('#email','aa@bb'); s.locator('#email').blur(); check('잘못된 이메일은 규칙이 안 나옴',s.input_value('#rules')=='' and 'aa@bb' in s.inner_text('#emailMsg'))
    s.fill('#email',"Teacher@gmail.com, mate@school.kr"); rules=s.input_value('#rules')
    try: R=json.loads(rules)
    except Exception as e: R=None
    check('이메일 두 개로 규칙이 만들어짐',R and 'teacher@gmail.com' in rules and 'mate@school.kr' in rules and 'matrooms' not in rules and '__EMAILS__' not in rules)
    s.fill('#cfg','apiKey: "x"'); check('연결 정보가 모자라면 알려 줌','모두' in s.inner_text('#cfgMsg'))
    s.fill('#cfg',CFG%''); check('데이터베이스 주소가 빠지면 알려 줌','주소가 빠져' in s.inner_text('#cfgMsg') and s.is_disabled('#btnTest'))
    s.fill('#cfg',CFG%'' +'\nhttps://'+PRO+'/'); check('주소만 따로 붙여 넣어도 됨','haessal-live' in s.inner_text('#cfgMsg'))
    s.fill('#cfg',CFG%('  databaseURL: "https://'+PRO+'",\n'))
    def test(mail,err=''):
        s.evaluate("([m,e])=>{localStorage.setItem('mock-mail',m);localStorage.setItem('mock-err',e)}",[mail,err]); s.click('#btnTest'); s.wait_for_function("!document.getElementById('btnTest').disabled",timeout=30000); return s.inner_text('#testMsg')
    check('승인된 도메인을 안 넣으면 2단계 안내','2단계' in test('teacher@gmail.com','auth/unauthorized-domain'))
    rt('rules',{'db':PRO,'rules':LOCK}); check('규칙을 안 올리면 3단계 안내','3단계' in test('teacher@gmail.com'))
    rt('rules',{'db':PRO,'rules':OPEN}); t=test('teacher@gmail.com'); check('누구나 쓰는 규칙이면 알려 줌','열려 있어요' in t and not s.is_visible('#done'),t)
    rt('rules',{'db':PRO,'rules':R}); check('규칙에 없는 이메일이면 3단계 안내','other@gmail.com' in test('other@gmail.com'))
    t=test('teacher@gmail.com'); check('다 맞으면 통과 · 내 Pro 주소가 나옴','모두 맞아요' in t and s.is_visible('#done'),t)
    check('시험 방이 남지 않음',not (rt('dump',{'db':PRO}) or {}).get('rooms'),rt('dump',{'db':PRO})); shot(s,'setup_done',full_page=True)
    my=s.inner_text('#myUrl')
    # 1-2. 이미 연결한 학교에서 선생님 추가
    a=page(); a.goto(ROOT+'/jumpropelive/pro.html?s='+SH); a.wait_for_selector('#addMail',state='visible')
    check('연결한 뒤에는 추가하기 칸이 먼저 · 원래 이메일이 채워져 있음',a.input_value('#addMail')=='teacher@gmail.com, mate@school.kr' and not a.is_visible('#email'),a.input_value('#addMail')); shot(a,'add',full_page=True)
    a.fill('#addMail',a.input_value('#addMail')+', new@school'); a.locator('#addMail').blur(); check('잘못된 이메일이면 복사 못 함',a.is_disabled('#addCopy') and 'new@school' in a.inner_text('#addMsg'))
    a.fill('#addMail','teacher@gmail.com, mate@school.kr, new@school.kr'); a.click('#addCopy'); R=json.loads(a.evaluate("navigator.clipboard.readText()"))
    a.click('#addUrl'); check('보낼 주소 = 내 Pro 주소',a.evaluate("navigator.clipboard.readText()")==my)
    a.evaluate("window.open=u=>{window.__u=u}"); a.click('#addOpen'); check('규칙 화면 주소가 내 프로젝트',a.evaluate("window.__u")=='https://console.firebase.google.com/project/haessal-live/database/haessal-live-default-rtdb/rules',a.evaluate("window.__u"))
    def can(mail):
        try: urllib.request.urlopen(urllib.request.Request('http://localhost:8892/op',data=json.dumps({'db':PRO,'op':'update','path':'/','v':{'rooms/'+'B'*22+'/owner':mail,'rooms/'+'B'*22+'/meta':{'g':1,'c':1,'max':1,'at':1},'rooms/'+'B'*22+'/control':{'ph':'open'}},'auth':{'uid':mail,'email':mail}}).encode())); return True
        except Exception: return False
    n0=can('new@school.kr'); rt('rules',{'db':PRO,'rules':R}); check('규칙을 다시 올리면 새 선생님도 열 수 있음 (그 전에는 안 됨)',not n0 and can('new@school.kr'))
    urllib.request.urlopen(urllib.request.Request('http://localhost:8892/op',data=json.dumps({'db':PRO,'op':'update','path':'/','v':{'rooms/'+'B'*22+'/control':None,'rooms/'+'B'*22+'/meta':None},'auth':{'uid':'new@school.kr','email':'new@school.kr'}}).encode()))
    urllib.request.urlopen(urllib.request.Request('http://localhost:8892/op',data=json.dumps({'db':PRO,'op':'set','path':'rooms/'+'B'*22+'/owner','v':None,'auth':{'uid':'new@school.kr','email':'new@school.kr'}}).encode()))
    a.reload(); check('더한 이메일도 기억함','new@school.kr' in a.input_value('#addMail')); a.click('#redo'); check('처음부터 다시 연결하기',a.is_visible('#email')); a.close()
    # 2. 방 열기
    m=page(); m.goto(my.replace('https://musicalpe.github.io',ROOT)); m.wait_for_selector('#btnIn',state='visible'); check('제목에 Pro','Pro' in m.inner_text('header h1')); m.click('#btnIn')
    m.wait_for_selector('#pwRow',state='visible',timeout=15000); m.fill('#inPw','1234'); m.click('#pwRow button'); m.wait_for_function("document.getElementById('clsChips').children.length>0",timeout=10000)
    check('일반 껍데기에서도 자동 저장 경고가 안 뜸','점프 라이브판이 아니' not in m.inner_text('#appInfo'),m.inner_text('#appInfo'))
    m.click('#btnOpen'); m.wait_for_function("document.getElementById('qrUrl').textContent.length>10||document.getElementById('setupErr').textContent",timeout=15000)
    su=m.inner_text('#qrUrl').strip(); check('방 열림 · QR에 내 데이터베이스 주소','db='+PRO in su,su+m.inner_text('#setupErr')); room=re.search(r'room=([^&]+)',su).group(1)
    check('이름은 서버에 없음',not re.search('[가-힣]',json.dumps(rt('dump',{'db':PRO}),ensure_ascii=False)))
    shot(m,'live_qr')
    # 3. 학생 판정기 (진짜 화면) + 학생 두 명 신호
    j=page()   # 카메라가 없으니 카메라 켠 뒤에 하는 일(방 접속)을 바로 부름
    def open_live(r): x=r.fetch(); t=x.text(); i=t.rindex('</script>'); r.fulfill(response=x,body=t[:i]+';window.__li=()=>{document.getElementById("cover").classList.add("hide");return linkInit().then(liveInit);};'+t[i:])
    j.route(re.compile(r'/jumpropelive/\?room='),open_live); j.goto(su.replace('https://musicalpe.github.io',ROOT)); j.evaluate("window.__li()"); j.wait_for_timeout(2500)
    check('학생 화면이 그 방의 반을 읽어 번호를 보여 줌',j.evaluate("[...document.querySelectorAll('button')].filter(e=>e.offsetParent&&/^\\d+(번)?$/.test(e.innerText.trim())).length")>0,j.inner_text('body')[:200]); shot(j,'student')
    g=(rt('dump',{'db':PRO}))['rooms'][room]['meta']; ns=m.evaluate("[...document.querySelectorAll('.tile')].length"); seat=m.evaluate("[...document.querySelectorAll('.tile')].map(e=>e.innerText)")
    ids=[x for x in [int(re.search(r'\d+',t).group(0)) for t in seat if re.search(r'\d+',t)] if x][:2]
    def send(d,n,cnt,st='jump',ctl=''): urllib.request.urlopen(urllib.request.Request('http://localhost:8892/op',data=json.dumps({'db':PRO,'op':'update','path':f'rooms/{room}/devs/{d}','v':{'g':g['g'],'c':g['c'],'n':n,'cnt':cnt,'best':cnt,'st':st,'run':st=='jump','ctl':ctl,'t':{'.sv':'timestamp'}}}).encode()))
    send('devaaaa0001',ids[0],0,'ready'); m.evaluate("document.getElementById('qr').hidden=true"); m.wait_for_timeout(700)
    m.select_option('#selDur','30') if m.locator('#selDur option[value="30"]').count() else None
    m.click('#btnGo'); m.wait_for_timeout(5600); ctl=rt('dump',{'db':PRO})['rooms'][room]['control']; check('시작 신호가 내 파이어베이스로 감',ctl['ph']=='go',ctl)
    send('devaaaa0001',ids[0],37,'jump',ctl['id']); m.wait_for_timeout(900); check('횟수가 1초 안에 큰 화면에 보임','37' in m.inner_text('#vLive')); shot(m,'live_run')
    m.click('#btnEnd'); m.wait_for_timeout(600)
    if m.locator('#btnEnd').is_visible() and rt('dump',{'db':PRO})['rooms'][room]['control']['ph']=='go': m.click('#btnEnd')
    send('devaaaa0001',ids[0],37,'stop',ctl['id'])
    m.wait_for_timeout(9000); sv=[x for x in calls if x['fn']=='addLiveRecordsAdmin']
    check('끝나면 학교 시트에 승인 기록으로 저장',len(sv)==1 and sv[0]['args'][2][0]['count']==37 and '시트에 1명' in m.inner_text('#resModal'),str(sv)+m.inner_text('#resModal')[:200])
    # 3-2. 새 놀이(1.9.0)도 진짜 신호로 움직이고 기록이 똑같이 저장되는지
    m.evaluate("document.getElementById('resModal').classList.remove('on')")
    def stop(n):
        m.click('#plEnd'); m.wait_for_timeout(600)
        if rt('dump',{'db':PRO})['rooms'][room]['control']['ph']=='go' and not m.is_disabled('#plEnd'): m.click('#plEnd')
    def saved(): return [x for x in calls if x['fn']=='addLiveRecordsAdmin']
    m.evaluate("document.getElementById('btnBoss').click()"); m.wait_for_selector('#play .pl-pet'); m.wait_for_timeout(400)
    check('보스 잡기: 들어온 학생만 동물로 나옴',m.locator('#play .pl-pet').count()==1,m.locator('#play .pl-pet').count())
    m.click('#plGo'); m.wait_for_timeout(5700); ct=rt('dump',{'db':PRO})['rooms'][room]['control']; send('devaaaa0001',ids[0],4,'jump',ct['id']); m.wait_for_timeout(700)
    check('보스 잡기: 체력 = 1명×20, 뛴 만큼 줄어듦',m.inner_text('#play .pl-hp .v')=='16 / 20',m.inner_text('#play .pl-hp .v')); send('devaaaa0001',ids[0],64,'jump',ct['id']); m.wait_for_timeout(2600); stop(0); send('devaaaa0001',ids[0],71,'stop',ct['id']); m.wait_for_timeout(9500); sv=saved()
    check('보스 잡기: 마지막 숫자까지 넣어 2마리 · 시트에 저장',len(sv)==2 and sv[1]['args'][2][0]['count']==71 and '보스 2마리' in m.inner_text('#plMsg') and '시트에 1명' in m.inner_text('#resModal'),str(sv[1:])+m.inner_text('#plMsg'))
    m.evaluate("document.getElementById('resModal').classList.remove('on')"); send('devaaaa0002',ids[1],0,'ready'); m.wait_for_timeout(500); m.evaluate("document.getElementById('btnTug').click()"); m.wait_for_timeout(600)
    n0=len(sv)
    for k in (1,2):
        m.click('#plGo'); m.wait_for_timeout(5700); ct=rt('dump',{'db':PRO})['rooms'][room]['control']; send('devaaaa0002',ids[1],3,'jump',ct['id']); send('devaaaa0001',ids[0],14+k,'jump',ct['id']); m.wait_for_timeout(1500); send('devaaaa0001',ids[0],14+k,'stop',ct['id']); send('devaaaa0002',ids[1],3,'stop',ct['id']); m.wait_for_timeout(4000)
    m.wait_for_timeout(5000); sv=saved()[n0:]; check('줄다리기: 10회 앞서면 판이 끝나고, 판마다 두 명씩 저장',len(sv)==2 and all(len(x['args'][2])==2 for x in sv) and '우승' in m.inner_text('#plMsg'),str(sv)+m.inner_text('#plMsg'))
    t=m.inner_text('#resModal'); check('줄다리기: 결과 창은 두 판 합계',"줄다리기 2판 합계" in t and '31' in t and '판마다' in t,t[:300]); shot(m,'tug_result')
    n1=len(saved()); m.evaluate("document.getElementById('resModal').classList.remove('on')"); m.reload(); m.wait_for_timeout(1200)
    if m.is_visible('#btnIn'): m.click('#btnIn')
    m.wait_for_timeout(1200); check('새로고침해도 방이 이어짐',m.is_visible('#vLive')); m.click('#btnClose'); m.wait_for_timeout(1200)
    check('방을 닫으면 서버에서 지워짐',not (rt('dump',{'db':PRO}) or {}).get('rooms'),rt('dump',{'db':PRO}))
    # 4. 만든 사람 파이어베이스 (Pro 연결 없이 여는 지금 주소)
    def own(mail):
        m.evaluate("x=>localStorage.setItem('mock-mail',x)",mail); m.goto(ROOT+'/jumpropelive/monitor.html'); m.click('#btnIn'); m.wait_for_selector('#btnOpen',state='visible'); m.click('#btnOpen'); m.wait_for_timeout(2500)
        return m.inner_text('#setupErr') if m.is_visible('#btnOpen') else 'OPEN'
    t=own('other@gmail.com'); check('다른 계정은 만든 사람 파이어베이스에서 방을 못 엶 + Pro 안내','허락된 계정만' in t and not (rt('dump',{'db':MINE}) or {}).get('rooms'),t); shot(m,'denied')
    t=own('owner@example.com'); u2=m.inner_text('#qrUrl') if t=='OPEN' else t; check('허락된 계정은 그대로 열림 · 학생 주소도 그대로',t=='OPEN' and 'db=' not in u2,u2)
    def op(path,v,mail): 
        try: urllib.request.urlopen(urllib.request.Request('http://localhost:8892/op',data=json.dumps({'db':MINE,'op':'update','path':'/','v':v,'auth':{'uid':'x9','email':mail}}).encode())); return True
        except Exception: return False
    k='A'*22; check('색동 방은 지금처럼 다른 계정도 열림',op('/',{f'matrooms/{k}/owner':'x9',f'matrooms/{k}/meta':{'game':'color','mats':4,'at':1},f'matrooms/{k}/control':{'ph':'open'}},'z@z.kr'))
    check('화면 오류 없음',not errs,errs)
    # 5. 점퍼스 관리자 메뉴
print('실패 %d'%len(bad)); sys.exit(bool(bad))
