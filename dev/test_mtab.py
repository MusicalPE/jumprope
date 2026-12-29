# 휴대폰 아래 단추 시험 (2.18.1): SEED=1 node devserver.js 띄운 뒤 python3 test_mtab.py  (CH=club/ 도)
from playwright.sync_api import sync_playwright
import urllib.parse, re, os, json, urllib.request
EXEC='http://localhost:8890/exec'; CH=os.environ.get('CH',''); OUT=os.environ.get('OUT','')
ROOT='http://localhost:8890/jumprope/'+CH; BASE=ROOT+'?s='+urllib.parse.quote(EXEC, safe='')
V=os.path.dirname(os.path.abspath(__file__))+'/vendor/'
def route(r):
    u=r.request.url
    if 'chart.js' in u: return r.fulfill(path=V+'chart.umd.js', content_type='application/javascript')
    if 'qrcode' in u: return r.fulfill(path=V+'qrcode.js', content_type='application/javascript')
    return r.fulfill(body='', content_type='text/css')
def rpc(fn,*a): return json.loads(urllib.request.urlopen(urllib.request.Request(EXEC, data=json.dumps({'fn':fn,'args':list(a)}).encode())).read()).get('result')
tok=rpc('verifyAdminPassword','1234')['token']; ST=[s for s in rpc('getAllStudentsPublic') if s['grade']][0]
ok=True
def check(l,c,x=''):
    global ok; ok=ok and bool(c); print(('✔' if c else '✘'),l,x)
with sync_playwright() as p:
    b=p.chromium.launch()
    def ctx(w,h,phone=True):
        c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=phone,has_touch=phone,locale='ko-KR'); c.route(re.compile(r'https://(cdn\.jsdelivr\.net|fonts\.).*'),route)
        g=c.new_page(); g.errs=[]; g.on('pageerror',lambda e:g.errs.append(str(e))); return c,g
    H=lambda g:g.evaluate('document.documentElement.scrollHeight'); WD=lambda g:g.evaluate('document.documentElement.scrollWidth')
    vis=lambda g,s:g.locator(s).first.is_visible()
    tab=lambda g,t:(g.click(f'.mbar [data-t={t}]'),g.wait_for_timeout(700))
    shot=lambda g,n:OUT and g.screenshot(path=OUT+n+'.png')
    c,g=ctx(390,844); g.goto(BASE); g.wait_for_timeout(3500)
    check('처음은 홈', vis(g,'.hero') and not vis(g,'#recordForm') and g.locator('.mbar .on').get_attribute('data-t')=='home')
    check('참여 전: Jump Earth! 카드 숨김', not vis(g,'.dash .mje'))
    tab(g,'more'); check('참여 전: 더보기에도 숨김', not vis(g,'.mmore .mje') and vis(g,'.mmore [data-via=navAdmin]'))
    tab(g,'cls'); bx=g.locator('#barChart').bounding_box(); check('숨어 있던 그래프가 제 크기로', bx and bx['width']>250 and bx['height']>120, str(bx))
    check('하단 이름이 우리 학교/반에 맞음', g.inner_text('.mbar [data-t=cls]').strip()==g.evaluate('APP.ourLabel'), g.inner_text('.mbar [data-t=cls]'))
    g.click('#chartTitle'); g.wait_for_timeout(300); check('표로 보기 열림', g.locator('#tblOverlay').count()==1); g.click('#tblClose')
    # 기록 넣기
    tab(g,'run'); check('뛰기: 입력 칸이 한 화면에', vis(g,'#countInput') and H(g)<=900, H(g)); shot(g,'run0')
    g.select_option('#gradeSelect',str(ST['grade'])); g.select_option('#classSelect',str(ST['cls'])); g.select_option('#nameSelect',str(ST['id'])); g.check('#meRemember'); g.wait_for_timeout(200)
    check('기억하면 한 줄로', vis(g,'.msum') and ST['name'] in g.inner_text('#mWho') and not vis(g,'#nameSelect'), g.inner_text('#mWho'))
    g.click('#mEdit'); check('바꾸기 누르면 고르기 칸', vis(g,'#nameSelect') and not vis(g,'.msum'))
    g.evaluate("document.getElementById('nameSelect').dispatchEvent(new Event('change'))")
    g.select_option('#typeSelect',index=1); g.fill('#countInput','77'); g.click('#recordForm button[type=submit]'); g.wait_for_timeout(2500)
    check('저장됨', '저장' in g.text_content('#formMsg') and g.input_value('#countInput')=='', g.text_content('#formMsg')); check('저장 뒤에도 뛰기 칸 그대로', vis(g,'#recordForm') and vis(g,'.msum'))
    tab(g,'cls'); g.click('.mseg [data-s=pend]'); g.wait_for_timeout(300); t=g.inner_text('#pendingTable tbody tr:first-child')
    check('오늘 입력에 77회, 이름이 안 깨짐', '77회' in g.inner_text('#pendingTable') and g.locator('#pendingTable tbody td:nth-child(4)').first.bounding_box()['height']<34, t.replace('\n',' '))
    tab(g,'more'); g.click('.mmore [data-via=navQr]'); g.wait_for_timeout(400); check('더보기 → 접속 QR', g.locator('#qrOverlay').count()==1); g.keyboard.press('Escape'); g.wait_for_timeout(200)
    g.click('.mmore [data-help]'); g.wait_for_timeout(200); check('더보기 → 사용 안내', g.locator('.jrhelp-sheet').count()==1); g.keyboard.press('Escape')
    # 내 기록
    tab(g,'me'); g.wait_for_timeout(2000); check('내 기록 → 기억한 학생 화면', 'page=student' in g.url and g.is_visible('#authPw') and vis(g,'.mbar') and not vis(g,'.mseg'))
    g.fill('#authPw','1234'); g.click('#authForm button'); g.wait_for_timeout(2500)
    check('비밀번호 뒤 동물·배지', vis(g,'#petCard') and vis(g,'.mseg') and not vis(g,'#dailyTable')); shot(g,'me_pet')
    g.click('.mseg [data-s=day]'); g.wait_for_timeout(700); bx=g.locator('#lineChart').bounding_box(); check('날짜별 기록·그래프 높이', vis(g,'#dailyTable') and bx['height']>180 and '77회' in g.inner_text('#dailyTable'), str(bx)); shot(g,'me_day')
    check('가로로 안 넘침(내 기록)', WD(g)<=390, WD(g))
    g.go_back(); g.wait_for_timeout(2500); check('뒤로 → 메인 (튕기지 않음)', 'page=student' not in g.url and vis(g,'.mbar'))
    c2=g.context.new_page(); c2.goto(BASE); c2.wait_for_timeout(3000); check('기억한 기기를 새로 열면 뛰기', c2.locator('.mbar .on').get_attribute('data-t')=='run' and vis(c2,'.msum')); c2.close()
    tab(g,'home'); g.reload(); g.wait_for_timeout(2800); check('새로고침하면 보던 칸', g.locator('.mbar .on').get_attribute('data-t')=='home')
    check('오류 없음', not g.errs, g.errs[:2]); c.close()
    # 이름을 기억하지 않은 기기의 내 기록
    c,g=ctx(360,640); g.goto(BASE+'&tab=me'); g.wait_for_timeout(3000); check('주소의 tab=me', vis(g,'#mG')); g.click('#mGo'); check('안 고르면 안내', '골라' in g.inner_text('#mMsg'))
    g.select_option('#mG',str(ST['grade'])); g.select_option('#mC',str(ST['cls'])); g.select_option('#mN',str(ST['id'])); shot(g,'me_pick'); g.click('#mGo'); g.wait_for_timeout(2000); check('고르면 그 학생 화면', str(ST['id']) in urllib.parse.unquote(g.url))
    tab(g,'run'); g.wait_for_timeout(2500); check('학생 화면에서 뛰기로', vis(g,'#recordForm'))
    for t in ('home','cls','run','more'): tab(g,t); check(f'작은 휴대폰 가로 안 넘침 {t}', WD(g)<=360, WD(g))
    g.goto(BASE+'&join=1234'); g.wait_for_timeout(2500); check('대결 방 QR → 뛰기', g.locator('.mbar .on').get_attribute('data-t')=='run'); check('오류 없음', not g.errs, g.errs[:2]); c.close()
    # 전국 참여 + 승인 켜기
    rpc('setAppSettings',tok,{'approvalOn':True}); ex=rpc('getExtraSettings') or {}; nat0=ex.get('nat')
    rpc('setExtraSettings',tok,{'nat':{'on':True,'key':'mtabtestkey0123456789abcdef','name':'햇살초등학교','showName':True}})
    c,g=ctx(390,844); g.goto(BASE); g.wait_for_timeout(4000)
    check('참여 중: 홈에 Jump Earth! 카드', vis(g,'.dash .mje')); hr=[a.get_attribute('href') for a in g.locator('.dash .mje a').all()]
    check('현황판·기록실 주소', 'board.html?me=' in hr[0] and 'hall.html?me=' in hr[2], str(hr)); shot(g,'home'); check('홈이 거의 한 화면', H(g)<=900, H(g))
    tab(g,'more'); check('더보기 맨 위 카드', vis(g,'.mmore .mje') and g.locator('.mmore .mje').bounding_box()['y']<120); check('기록 승인이 보임', vis(g,'#mApv')); shot(g,'more')
    tab(g,'run'); g.select_option('#gradeSelect',str(ST['grade'])); g.select_option('#classSelect',str(ST['cls'])); g.select_option('#nameSelect',str(ST['id'])); g.select_option('#typeSelect',index=1); g.fill('#countInput','55'); g.click('#recordForm button[type=submit]'); g.wait_for_timeout(2500)
    tab(g,'more'); check('승인 대기 숫자', g.inner_text('#mApvN').strip()==g.text_content('#statPending').strip()!='0', g.inner_text('#mApvN')); shot(g,'more')
    g.click('#mApv'); g.wait_for_timeout(2500); check('기록 승인 → 로그인', g.is_visible('#pw')); g.fill('#pw','1234'); g.click('#loginForm button'); g.wait_for_timeout(3000)
    if 'page=setup' in g.url: g.goto(BASE+'&page=approval&token='+urllib.parse.quote(tok)); g.wait_for_timeout(2500)   # 비밀번호가 1234 면 첫 설정 도우미로 감
    check('승인 화면(선생님 단추)', g.is_visible('.abar') and '55회' in g.inner_text('#pendingTable') and g.locator('.mbar').count()==0)
    g.click('#pendingTable tbody tr:first-child button[data-action="approve"]'); g.wait_for_timeout(2000); check('승인됨', '55회' not in g.inner_text('#pendingTable') or '승인됨' in g.inner_text('#pendingTable'))
    g.goto(BASE); g.wait_for_timeout(3000); tab(g,'more'); g.click('.mmore [data-via=navAdmin]'); g.wait_for_timeout(2500); check('관리자 메뉴로', 'page=admin' in g.url and g.is_visible('.abar'))
    g.goto(hr[0]); g.wait_for_timeout(1500); check('현황판 열림', 'board.html' in g.url); check('오류 없음', not g.errs, g.errs[:2]); c.close()
    # 넓은 화면은 예전 그대로
    for w,h,n in ((1280,800,'컴퓨터'),(820,1180,'태블릿 세로')):
        c,g=ctx(w,h,False); g.goto(BASE); g.wait_for_timeout(3500)
        check(n+': 아래 단추 없음, 모두 보임', not vis(g,'.mbar') and all(vis(g,x) for x in ('.hero','#recordForm','#barChart','#pendingTable','#navQr','#navAdmin','#navBoard','.dev-credit')) and not any(vis(g,x) for x in ('.mje','.mme','.mmore','.msum','.mseg'))); shot(g,'wide%d'%w)
        g.goto(BASE+'&page=student&id='+str(ST['id'])); g.wait_for_timeout(1500); g.fill('#authPw','1234'); g.click('#authForm button'); g.wait_for_timeout(2000); check(n+': 학생 화면 모두 보임', all(vis(g,x) for x in ('#petCard','#lineChart','#dailyTable')) and not vis(g,'.mseg')); check('오류 없음', not g.errs, g.errs[:2]); c.close()
    rpc('setExtraSettings',tok,{'nat':nat0 or {'on':False}}); rpc('setAppSettings',tok,{'approvalOn':False})
print('결과:','모두 통과' if ok else '실패 있음')
