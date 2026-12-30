# 휴대폰 선생님 아래 단추 시험 (2.18.2): SEED=1 node devserver.js 띄운 뒤 python3 test_atab.py  (CH=club/ 도)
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
    vis=lambda g,s:g.locator(s).count()>0 and g.locator(s).first.is_visible()
    tab=lambda g,t:(g.click(f'.abar [data-g={t}]'),g.wait_for_timeout(700))
    shot=lambda g,n:OUT and g.screenshot(path=OUT+n+'.png')
    A=lambda x='':BASE+'&page=admin&token='+urllib.parse.quote(tok)+x; AP=BASE+'&page=approval&token='+urllib.parse.quote(tok)
    c,g=ctx(390,844); g.on('dialog',lambda d:d.accept())
    rpc('setAppSettings',tok,{'approvalOn':False}); g.goto(A()); g.wait_for_timeout(3000)
    check('대기 없음 → 수업부터', vis(g,'.abox') and g.locator('.abar .on').get_attribute('data-g')=='les' and g.inner_text('#aTitle')=='수업' and not vis(g,'.admin-layout')); shot(g,'a_les')
    for a in ('levels','certs','journey','camera'):
        g.click(f'#aList [data-a={a}]'); g.wait_for_timeout(500); check(f'수업 › {a}', vis(g,f'.tab-pane[data-tab={a}]') and vis(g,'#aBack') and WD(g)<=390, f'{g.inner_text("#aTitle")} {WD(g)}'); a=='levels' and shot(g,'a_lv'); g.click('#aBack'); g.wait_for_timeout(200); check('뒤로 → 목록', vis(g,'.abox'))
    if g.locator('#aList .abig button').count(): g.click('#aList .abig button'); g.wait_for_timeout(300); check('점프 Live 열기', vis(g,'.tab-pane[data-tab=live]'))
    # 급수 체크·저장
    tab(g,'les'); g.click('#aList [data-a=levels]'); g.wait_for_timeout(800); ck=g.locator('.lvCk:not([disabled]):not(:checked)')
    if ck.count(): ck.first.check(); g.click('#lvSave'); g.wait_for_timeout(1500); check('급수 저장', '저장' in g.text_content('#lvMsg') or '했' in g.text_content('#lvMsg'), g.text_content('#lvMsg'))
    # 학생
    tab(g,'stu'); n=g.locator('#studentTable tbody tr:not(.sep)').count(); check('학생 명단', n>0 and vis(g,'#aSeg') and WD(g)<=390, f'{n} {WD(g)}'); shot(g,'a_stu')
    # 손가락으로 순서 바꾸기 (2.18.3)
    ids=lambda:g.evaluate("[...document.querySelectorAll('#studentTable tbody tr')].map(r=>r.dataset.id)"); srv=lambda:[x['id'] for x in rpc('getAllStudents',tok)]
    cd=c.new_cdp_session(g)
    def finger(sel_from,dy,steps=12):
        bx=g.locator(sel_from).bounding_box(); x,y=bx['x']+bx['width']/2,bx['y']+bx['height']/2
        cd.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
        for i in range(1,steps+1): cd.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x,'y':y+dy*i/steps}]}); g.wait_for_timeout(25)
        shot(g,'a_drag'); cd.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]}); g.wait_for_timeout(900)
    o0=ids(); h1='#studentTable tbody tr:first-child .drag-handle'; g.locator(h1).scroll_into_view_if_needed(); rh=g.locator('#studentTable tbody tr:first-child').bounding_box()['height']
    finger(h1,rh*2.1); o1=ids(); check('첫 학생을 두 칸 아래로', o1==[o0[1],o0[2],o0[0]]+o0[3:], [o0.index(x) for x in o1]); check('서버에 저장', srv()==o1); check('순 번호 다시 매김', g.inner_text('#studentTable tbody tr:first-child .order-cell')=='1')
    finger('#studentTable tbody tr:nth-child(3) .drag-handle',-rh*2.4); check('다시 위로', ids()==o0 and srv()==o0)
    r=g.locator(f'#studentTable tr[data-id="{ST["id"]}"]'); check('접힌 줄은 낮고 칸을 못 건드림', r.bounding_box()['height']<80 and not r.locator('.pw').is_visible(), r.bounding_box()['height'])
    r.locator('[data-action=edit]').click(); g.wait_for_timeout(200); check('고치기 → 펼침', r.locator('.pw').is_visible() and r.locator('[data-action=del]').is_visible() and r.locator('[data-action=save]').is_visible()); shot(g,'a_edit')
    r.locator('[data-field=number]').fill('19'); r.locator('[data-action=save]').click(); g.wait_for_timeout(1800); check('번호 고쳐 저장', any(str(x['number'])=='19' for x in rpc('getAllStudentsPublic')))
    r=g.locator(f'#studentTable tr[data-id="{ST["id"]}"]'); r.locator('[data-action=edit]').click(); r.locator('[data-field=number]').fill(str(ST['number'])); r.locator('[data-action=save]').click(); g.wait_for_timeout(1500)
    g.locator(f'#studentTable tr[data-id="{ST["id"]}"] [data-action=view]').click(); g.wait_for_timeout(1500); check('기록 보기만 남음', vis(g,'#recordsPanel') and not vis(g,'#studentTable') and WD(g)<=390, WD(g)); shot(g,'a_rec')
    g.click('#closeRecordsPanel'); check('닫으면 명단', vis(g,'#studentTable')); g.fill('#stuSearch',ST['name']); g.wait_for_timeout(200); check('이름 찾기', g.locator('#studentTable tbody tr:visible').count()>=1 and g.locator('#studentTable tbody tr:visible').count()<=n)
    g.click('#aSeg [data-a=register]'); g.wait_for_timeout(400); check('등록', vis(g,'.tab-pane[data-tab=register]') and WD(g)<=390, WD(g)); g.reload(); g.wait_for_timeout(2800); check('새로고침해도 등록', vis(g,'.tab-pane[data-tab=register]'))
    if g.locator('#aSeg [data-a=teacher]').count(): g.click('#aSeg [data-a=teacher]'); g.wait_for_timeout(500); check('선생님도 뛰기', vis(g,'.tab-pane[data-tab=teacher]'))
    # 전국·설정
    tab(g,'nat'); check('전국', vis(g,'#natOn') and WD(g)<=390, WD(g)); shot(g,'a_nat'); g.click('#aSeg [data-a=duel]'); g.wait_for_timeout(600); check('학교 대결', vis(g,'.tab-pane[data-tab=duel]') and WD(g)<=390, WD(g))
    tab(g,'set'); shot(g,'a_set')
    for a in ('basic','ai','theme','security','updates'):
        g.click(f'#aList [data-a={a}]'); g.wait_for_timeout(500); check(f'설정 › {a}', vis(g,f'.tab-pane[data-tab={a}]') and WD(g)<=390, WD(g)); g.click('#aBack')
    g.click('#aList [data-l=help]'); g.wait_for_timeout(200); check('사용 안내', g.locator('.jrhelp-sheet').count()==1); g.keyboard.press('Escape')
    # 승인 켜기 (기본 설정에서) → 학생 기록 → 승인
    tab(g,'ok'); g.wait_for_timeout(2000); check('승인 꺼짐 안내', vis(g,'#aOff') and g.locator('.abar .on').get_attribute('data-g')=='ok'); g.click('#aOff a'); g.wait_for_timeout(2800); check('안내 → 기본 설정', vis(g,'#approvalOn')); g.check('#approvalOn'); g.click('#saveApprovalBtn'); g.wait_for_timeout(1500)
    ty=rpc('getJumpTypes')[0]
    sg=c.new_page(); sg.goto(BASE+'&tab=run'); sg.wait_for_timeout(3000)
    for k in (41,42,43):
        sg.select_option('#gradeSelect',str(ST['grade'])); sg.select_option('#classSelect',str(ST['cls'])); sg.select_option('#nameSelect',str(ST['id'])); sg.select_option('#typeSelect',ty); sg.fill('#countInput',str(k)); sg.click('#recordForm button[type=submit]'); sg.wait_for_timeout(1800)
    sg.close(); g.goto(A()); g.wait_for_timeout(4500); check('대기 있음 → 승인부터', 'page=approval' in g.url and g.inner_text('#aCnt')=='3', g.url[-40:]); shot(g,'a_ok')
    check('승인 표 안 깨짐', WD(g)<=390 and not vis(g,'#pendingTable thead') and '41회' in g.inner_text('#pendingTable'))
    g.locator('#pendingTable [data-action=approve]').first.click(); g.wait_for_timeout(1500); check('승인하면 숫자 줄어듦', g.inner_text('#aCnt')=='2'); g.locator('#pendingTable [data-action=reject]').first.click(); g.wait_for_timeout(1500); check('거절', g.inner_text('#aCnt')=='1')
    tab(g,'stu'); g.wait_for_timeout(2500); check('승인 화면 → 학생, 숫자 유지', vis(g,'#studentTable') and g.inner_text('#aCnt')=='1'); tab(g,'ok'); g.wait_for_timeout(2500); g.locator('#pendingTable [data-action=approve]').first.click(); g.wait_for_timeout(1500); check('다 끝나면 숫자 사라짐', not vis(g,'#aCnt') and vis(g,'#emptyMsg'))
    g.click('.atop a'); g.wait_for_timeout(2800); check('학생 화면으로 → 흰 하단바', vis(g,'.mbar') and g.locator('.abar').count()==0)
    g.goto(A('&g=set')); g.wait_for_timeout(2500); g.click('#aList [data-l=out]'); g.wait_for_timeout(2500); check('로그아웃', vis(g,'.mbar') and not g.evaluate("localStorage.getItem('jumpropeAdminSession')"))
    check('오류 없음', not g.errs, g.errs[:2]); c.close()
    c,g=ctx(360,640); g.goto(A('&g=set')); g.wait_for_timeout(2500)
    for t in ('stu','les','nat','set'): tab(g,t); check(f'작은 휴대폰 {t}', WD(g)<=360, WD(g))
    c.close()
    for w,h,n in ((1280,800,'컴퓨터'),(820,1180,'태블릿')):
        c,g=ctx(w,h,False); g.goto(A()); g.wait_for_timeout(2800); check(n+': 예전 메뉴 그대로', vis(g,'#adminNav') and vis(g,'.admin-layout') and not any(vis(g,x) for x in ('.abar','.atop','.alist','.aseg','[data-action=edit]')))
        g.click('#adminNav [data-tab=students]'); g.wait_for_timeout(300); check(n+': 명단 표', vis(g,'#studentTable thead') and vis(g,'#studentTable [data-action=del]')); shot(g,'a_wide%d'%w); g.goto(AP); g.wait_for_timeout(2000); check(n+': 승인 화면', not vis(g,'.abar') and not vis(g,'.anote')); check('오류 없음', not g.errs, g.errs[:2]); c.close()
    rpc('setAppSettings',tok,{'approvalOn':False})
print('결과:','모두 통과' if ok else '실패 있음')
