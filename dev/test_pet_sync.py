# 동물 서버 저장(2.15.0 · 껍데기 12판) 시험: SEED=1 node devserver.js (8890) + (cd /home/claude && python3 -m http.server 8891) 띄운 뒤 python3 test_pet_sync.py
from playwright.sync_api import sync_playwright
import urllib.parse, json, urllib.request, re, os, datetime
H = 'http://localhost:8890'; EXEC = H + '/exec'; APPU = H + '/jumprope/?s=' + urllib.parse.quote(EXEC, safe='')
V = os.path.dirname(os.path.abspath(__file__)) + '/vendor/'
def call(fn, *a): return json.loads(urllib.request.urlopen(urllib.request.Request(EXEC, data=json.dumps({'fn': fn, 'args': list(a)}).encode(), headers={'Content-Type': 'text/plain'})).read()).get('result')
fails = []
def check(name, ok, info=''):
    print(('✔ ' if ok else '✘ ') + name + ('' if ok else ' ' + str(info)))
    if not ok: fails.append(name)
tok = call('verifyAdminPassword', '1234')['token']
nm = '동물' + datetime.datetime.now().strftime('%H%M%S')
call('addStudent', tok, '4', '8', '5', nm, '1234'); call('addStudent', tok, '4', '8', '6', nm + '둘', '1234')
sid = [s for s in call('getAllStudents', tok) if s['name'] == nm][0]['id']
call('addRecord', sid, datetime.date.today().strftime('%Y-%m-%d'), 150, '10:00', '모아뛰기')
# ---- 껍데기 ----
check('껍데기 12판', call('ping')['shell'] == 12)
check('비밀번호가 틀리면 저장 안 됨', call('setStudentPet', sid, '0000', '2').get('ok') is False and sid not in call('getPetsPublic'))
check('없는 동물(5)·겹친 값(22)·글자는 저장 안 됨', all(call('setStudentPet', sid, '1234', v).get('ok') is False for v in ('5', '22', 'dog', '012340')))
check('저장 → getPetsPublic · 기록 조회에 같이 옴', call('setStudentPet', sid, '1234', '2').get('ok') is True and call('getPetsPublic').get(sid) == '2' and call('getStudentDetailAuthed', sid, '1234').get('pet') == '2')
check('빈 값이면 지워짐', call('setStudentPet', sid, '1234', '').get('ok') is True and sid not in call('getPetsPublic') and call('getStudentDetailAuthed', sid, '1234').get('pet') == '')
def route(r):
    u = r.request.url
    if 'chart.js' in u: return r.fulfill(path=V + 'chart.umd.js', content_type='application/javascript')
    if 'qrcode' in u: return r.fulfill(path=V + 'qrcode.js', content_type='application/javascript')
    return r.fulfill(body='', content_type='text/css')
def login(pg):
    pg.goto(APPU + '&page=student&id=' + str(sid)); pg.wait_for_selector('#authPw'); pg.fill('#authPw', '1234'); pg.click('#authForm button[type=submit]'); pg.wait_for_selector('#petCard h2', timeout=15000); pg.wait_for_timeout(500)
with sync_playwright() as p:
    b = p.chromium.launch(); errs = []
    def ctx(old=False):
        c = b.new_context(viewport={'width': 420, 'height': 900}); c.route(re.compile(r'https://(cdn\.jsdelivr\.net|fonts\.).*'), route)
        if old:   # 예전 껍데기(11판)인 학교처럼
            def ex(r):
                body = r.request.post_data or ''
                res = urllib.request.urlopen(urllib.request.Request(EXEC, data=body.encode(), headers={'Content-Type': 'text/plain'})).read()
                if '"ping"' in body: j = json.loads(res); j['result']['shell'] = 11; res = json.dumps(j).encode()
                r.fulfill(body=res, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'})
            c.route(EXEC, ex)
        pg = c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept()); return pg
    # ---- 기기 A: 고르기 ----
    a = ctx(); login(a)
    check('처음: 동물 고르기가 나옴', a.locator('#petCard .pet-pick [data-pet]').count() == 5)
    a.click('#petCard [data-pet="otter"]'); a.wait_for_timeout(1200)
    check('고르면 시트에도 적힘 (수달=4)', call('getPetsPublic').get(sid) == '4', call('getPetsPublic'))
    # ---- 기기 B: 고르지 않아도 그대로 ----
    bq = ctx(); login(bq)
    check('다른 기기: 다시 고르지 않고 수달이 보임', bq.locator('#petCard .pet-pick').count() == 0 and '수달' in bq.text_content('#petCard'), bq.text_content('#petCard')[:50])
    check('다른 기기에도 적어 둠', 'otter' in (bq.evaluate("localStorage.getItem('jr_pet_" + str(sid) + "')") or ''))
    # ---- 다시 고르기 → 시트에서도 지워짐 → 기기 A 도 따라감 ----
    bq.click('#petAgain'); bq.wait_for_timeout(1200)
    check('동물 다시 고르기 → 시트에서도 지워짐', sid not in call('getPetsPublic'))
    bq.click('#petCard [data-pet="cat"]'); bq.wait_for_timeout(1200)
    login(a)
    check('먼저 쓰던 기기도 새로 고른 동물(고양이)로', '고양이' in a.text_content('#petCard') and call('getPetsPublic').get(sid) == '1', a.text_content('#petCard')[:50])
    # ---- 이 기기에만 있던 선택(2.14.0 때 고른 것)은 들어올 때 시트로 올라감 ----
    call('setStudentPet', sid, '1234', '')
    c3 = ctx(); c3.goto(APPU); c3.wait_for_timeout(500); c3.evaluate("localStorage.setItem('jr_pet_" + str(sid) + "', JSON.stringify({order:['dino']}))"); login(c3); c3.wait_for_timeout(1000)
    check('기기에만 있던 선택이 시트로 올라감 (공룡=2)', call('getPetsPublic').get(sid) == '2' and '공룡' in c3.text_content('#petCard'), call('getPetsPublic'))
    # ---- 예전 껍데기(11판): 지금처럼 기기에만 ----
    call('setStudentPet', sid, '1234', '')
    o = ctx(old=True); login(o); o.click('#petCard [data-pet="dog"]'); o.wait_for_timeout(1200)
    check('예전 껍데기: 기기에만 저장 · 오류 없음', sid not in call('getPetsPublic') and '강아지' in o.text_content('#petCard'))
    # ---- 점프 Live 레이싱: 고른 동물이 달림 ----
    call('setStudentPet', sid, '1234', '24')   # 공룡을 다 키우고 지금은 수달
    SH = 'https://script.google.com/macros/s/TEST/exec'
    def lroute(r):
        u = r.request.url
        if u.startswith(SH):
            res = urllib.request.urlopen(urllib.request.Request(EXEC, data=(r.request.post_data or '').encode(), headers={'Content-Type': 'text/plain'})).read()
            return r.fulfill(body=res, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'})
        if u.endswith('.js'): return r.fulfill(body='', content_type='application/javascript')
        return r.fulfill(body='', content_type='text/css')
    c = b.new_context(viewport={'width': 1300, 'height': 900}); c.route(re.compile(r'^https://.*'), lroute)
    m = c.new_page(); m.on('pageerror', lambda e: errs.append(str(e))); m.on('dialog', lambda d: d.accept())
    m.goto('http://localhost:8891/jumpropelive/monitor.html?lite=1&s=' + SH); m.wait_for_selector('#pwRow', state='visible', timeout=8000)
    m.fill('#inPw', '1234'); m.keyboard.press('Enter'); m.wait_for_function("document.getElementById('clsChips').children.length>0", timeout=8000)
    for ch in m.locator('#clsChips .chip').all():
        on = 'on' in (ch.get_attribute('class') or ''); want = '4학년 8반' in ch.inner_text()
        if on != want and want: ch.click()
    for ch in m.locator('#clsChips .chip.on').all():
        if '4학년 8반' not in ch.inner_text(): ch.click()
    m.click('#btnOpen'); m.wait_for_timeout(2500); m.evaluate("document.getElementById('qr').hidden=true"); m.evaluate("document.getElementById('btnRace').click()"); m.wait_for_timeout(800)
    ks = m.evaluate("[...document.querySelectorAll('#rcLanes .rc-run')].map(e=>[e.querySelector('.rc-nm').textContent.trim(), e.dataset.kind])")
    me = [k for k in ks if k[0] == nm]; other = [k for k in ks if k[0] == nm + '둘']
    check('레이싱: 고른 동물(지금 키우는 수달)이 달림', len(me) == 1 and me[0][1] == 'otter', ks)
    check('레이싱: 안 고른 친구는 번호로 정한 동물', len(other) == 1 and other[0][1] in ('dog', 'cat', 'dino', 'hog', 'otter'), ks)
    check('스크립트 오류 없음', not errs, errs[:3])
print('결과:', '실패 ' + str(len(fails)) + '개' if fails else '모두 통과')
