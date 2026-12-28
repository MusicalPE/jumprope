# 점퍼스 3 — 이용약관·처리방침 링크, 동의 받기, 공간 삭제 때 현황판 집계 지우기:  node mockserver.js 띄운 뒤  python3 test_terms.py
from playwright.sync_api import sync_playwright
import json, re, os, time, urllib.request
ROOT = 'http://localhost:8891'; APP = ROOT + '/jumprope/cloud/'; HERE = os.path.dirname(os.path.abspath(__file__)); V = HERE + '/../vendor/'
ok = True
def check(l, c, x=''):
    global ok; ok = ok and bool(c); print(('✔' if c else '✘'), l, x)
def fb(body): return json.loads(urllib.request.urlopen(urllib.request.Request(ROOT + '/__fb', data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})).read())
def dump(): return fb({'op': 'dump'})['result']['docs']
fb({'op': 'reset'}); fb({'op': 'console_set', 'path': 'admins/teacher1', 'data': {'ok': True}})
sent = []; down = [False]
def route(r):
    u = r.request.url
    if 'chart.js' in u: return r.fulfill(path=V + 'chart.umd.js', content_type='application/javascript')
    if 'qrcode' in u: return r.fulfill(path=V + 'qrcode.js', content_type='application/javascript')
    if 'script.google' in u:
        if r.request.method == 'POST': sent.append((json.loads(r.request.post_data), len([k for k in dump() if '/book/' in k])))
        return r.abort() if down[0] else r.fulfill(body='{"ok":true,"result":{}}', content_type='application/json', headers={'Access-Control-Allow-Origin': '*'})
    return r.fulfill(body='', content_type='text/css')
PW = 'sunny-2026!'
with sync_playwright() as p:
    b = p.chromium.launch(); errs = []; ans = [True]; asked = []
    def ctx(g=None):
        c = b.new_context(viewport={'width': 1000, 'height': 900}); c.route(re.compile(r'https://.*'), route); pg = c.new_page(); pg.set_default_timeout(15000); pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('dialog', lambda d: (asked.append(d.message), d.accept() if ans[0] or '집계를 지우지 못했어요' not in d.message else d.dismiss()))
        if g: pg.goto(APP); pg.evaluate("g=>localStorage.setItem('mock-google', JSON.stringify(g))", g)
        return pg
    legal = lambda pg, sel='': (pg.get_attribute(sel + ' .jc-terms', 'href'), pg.get_attribute(sel + ' .jc-privacy', 'href')) == (APP + 'terms.html', APP + 'privacy.html')
    t = ctx({'uid': 'teacher1', 'name': '김선생', 'email': 't1@example.com'}); t.goto(APP); t.wait_for_selector('#jcG'); check('첫 화면: 이용약관 · 처리방침 링크', legal(t))
    t.screenshot(path='/tmp/terms_home.png'); check('두 페이지가 열림', all(k in urllib.request.urlopen(APP + f).read().decode() for f, k in (('terms.html', '이용약관'), ('privacy.html', '보호책임자'))))
    def make(name):
        t.goto(APP); t.wait_for_selector('#jcG, #jcNew')
        if t.locator('#jcG').count(): t.click('#jcG'); t.wait_for_selector('#jcNew')
        t.click('#jcNew'); t.fill('#jcFind', name); t.fill('#jcPw', PW); t.fill('#jcPw2', PW)
    make('햇살초등학교'); check('동의 칸은 미리 체크되어 있지 않음', not t.is_checked('#jcAg')); t.screenshot(path='/tmp/terms_new.png', full_page=True)
    n0 = len(dump()); t.click('#jcMk'); t.wait_for_timeout(500); check('체크하지 않으면 못 만듦', '동의 칸에 체크' in t.inner_text('#jcM') and len(dump()) == n0)
    t.check('#jcAg'); t.click('#jcMk'); t.wait_for_selector('#jcRc'); t.check('#jcOk'); t.click('#jcGo'); t.wait_for_selector('.jc-setup'); sid = re.search(r's=([a-z0-9]+)', t.url).group(1); K = 'spaces/' + sid
    ag = dump()[K].get('agree') or {}; check('공간에 동의한 날짜와 시행일 저장', ag.get('terms') == '2026-12-28' and abs(ag.get('at', 0) - time.time() * 1000) < 60000 and ag.get('by') == 'teacher1', ag)
    U = APP + '?s=' + sid; t.goto(U); t.wait_for_selector('#recordForm'); check('새로 만든 공간은 다시 묻지 않음', t.locator('#jcAg').count() == 0)
    link = t.evaluate('APP.stuLink'); t.goto(U + '&page=space'); t.wait_for_selector('#jcInvMk'); t.click('#jcInvMk'); t.wait_for_selector('.jc-code'); code = t.inner_text('.jc-code').strip()
    # ---- 약관 전에 만든 공간 ----
    old = dump()[K]; old.pop('agree'); fb({'op': 'console_set', 'path': K, 'data': old})
    s = ctx(); s.goto(link); s.wait_for_selector('#recordForm'); s.wait_for_timeout(500); check('학생 화면에는 안 띄움', s.locator('#jcAg').count() == 0)
    t2 = ctx({'uid': 'teacher2', 'name': '이선생', 'email': 't2@example.com'}); t2.goto(APP); t2.wait_for_selector('#jcG'); t2.click('#jcG'); t2.wait_for_selector('#jcInv'); t2.fill('#jcInv', code); t2.click('#jcJoin'); t2.wait_for_selector('#jcPw'); t2.fill('#jcPw', PW); t2.click('#jcGo'); t2.wait_for_selector('#recordForm')
    check('함께 쓰는 선생님(주인 아님)에게도 안 띄움', t2.locator('#jcAg').count() == 0)
    j = t.context.new_page(); j.goto(APP + 'terms.html'); r = j.evaluate("sid=>import('/jumprope/cloud/js/bridge.js').then(m=>m.adminToken(sid)).then(x=>!!x)", sid); j.close(); check('점프 Live 큰 화면(다리)은 막지 않음', r)
    t.goto(U + '&page=space'); t.wait_for_selector('#jcDelGo'); check('공간 관리는 묻지 않고 열림 (내려받기 · 삭제)', t.locator('#jcAg').count() == 0)
    t.goto(U); t.wait_for_selector('#jcAgGo'); check('주인 선생님이 들어오면 물어봄 · 미리 체크 안 됨', not t.is_checked('#jcAg')); t.screenshot(path='/tmp/terms_ask.png')
    t.click('#jcAgGo'); t.wait_for_timeout(300); check('체크하지 않으면 넘어가지 않음', 'agree' not in dump()[K] and '체크해' in t.inner_text('#jcM'))
    t.check('#jcAg'); t.click('#jcAgGo'); t.wait_for_selector('#recordForm'); ag = dump()[K].get('agree') or {}; check('동의하면 저장하고 이어짐', ag.get('terms') == '2026-12-28' and ag.get('at', 0) > 0)
    t.goto(U); t.wait_for_selector('#recordForm'); check('다음부터 묻지 않음', t.locator('#jcAg').count() == 0)
    check('메인 화면 맨 아래 링크 두 개', t.evaluate("[...document.querySelectorAll('#app a')].slice(-2).map(a=>a.href)") == [APP + 'terms.html', APP + 'privacy.html'])
    # ---- 공간 삭제 = 현황판 집계도 ----
    SET = "k=>(async()=>{const tk=(await window.JRCLOUD.call('verifyAdminPassword',[''])).token;await window.JRCLOUD.call('setExtraSettings',[tk,{nat:{on:true,key:k,name:'햇살초등학교',showName:true}}])})()"
    def dele(name): t.goto(APP + '?s=' + sid + '&page=space'); t.wait_for_selector('#jcDelGo'); sent.clear(); t.fill('#jcDelNm', name); t.click('#jcDelGo')
    t.evaluate(SET, 'space-nat-key-00000001'); down[0] = True; ans[0] = False; dele('햇살초등학교'); t.wait_for_function("/그대로 두었어요/.test(document.getElementById('jcDelM').textContent)")
    check('현황판이 답하지 않으면 먼저 물어보고, 취소하면 공간 그대로', K in dump() and any('집계를 지우지 못했어요' in a for a in asked))
    down[0] = False; ans[0] = True; dele('햇살초등학교'); t.wait_for_selector('#jcNew'); lv = [x for x in sent if x[0]['fn'] == 'leave']
    check('공간을 지우면 현황판 집계 지우기(leave)를 먼저 보냄', lv and lv[0][0]['args'][0]['key'] == 'space-nat-key-00000001' and lv[0][1] > 0, len(lv)); check('공간 문서는 모두 사라짐', not [k for k in dump() if k.startswith(K)])
    make('새싹초등학교'); t.check('#jcAg'); t.click('#jcMk'); t.wait_for_selector('#jcRc'); t.check('#jcOk'); t.click('#jcGo'); t.wait_for_selector('.jc-setup'); sid = re.search(r's=([a-z0-9]+)', t.url).group(1); dele('새싹초등학교'); t.wait_for_selector('#jcNew')
    check('현황판에 참여한 적 없는 공간은 요청 없이 삭제', not sent and 'spaces/' + sid not in dump()); check('JS 에러 없음', not errs, errs[:3])
print('결과:', '모두 통과' if ok else '실패 있음')
