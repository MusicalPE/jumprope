# 점프 Live 선생님도 함께 뛰기: test_teacher.py 를 돌린 devserver(6-1-0 담임 · 0-0-0/0-0-1 전담)에 이어서
#   (cd /home/claude && python3 -m http.server 8891) 띄운 뒤 python3 test_teacher_live.py
from playwright.sync_api import sync_playwright
import re, json, urllib.request
ROOT = 'http://localhost:8891'; SH = 'https://script.google.com/macros/s/TEST/exec'
fails = []; OLD = [False]
def check(l, c, x=''):
    print(('✔ ' if c else '✘ ') + l + ('' if c else ' ' + str(x)))
    if not c: fails.append(l)
def route(r):
    u = r.request.url
    if u.startswith(SH):
        body = r.request.post_data or ''
        res = urllib.request.urlopen(urllib.request.Request('http://localhost:8890/exec', data=body.encode(), headers={'Content-Type': 'text/plain'})).read()
        if OLD[0] and '"ping"' in body: j = json.loads(res); j['result']['shell'] = 9; res = json.dumps(j).encode()
        return r.fulfill(body=res, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'})
    if u.endswith('.js'): return r.fulfill(body='', content_type='application/javascript')
    return r.fulfill(body='', content_type='text/css')
def shell(pg, fn, args):
    src = pg.content(); f = re.search(r"async function shellPost\(shell,fn,args,deny\)\{.*?return j\.result; \}", src, re.S).group(0)
    return pg.evaluate("([f,sh,fn,a])=>{ const g=new Function('return ('+f.replace('async function shellPost','async function')+')')(); return g(sh,fn,a); }", [f, SH, fn, args])
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={'width': 1200, 'height': 900}); errs = []
    c.route(re.compile(r'^https://.*'), route)
    m = c.new_page(); m.on('pageerror', lambda e: errs.append(str(e))); m.on('dialog', lambda d: d.accept())
    m.goto(ROOT + '/jumpropelive/monitor.html?lite=1&s=' + SH)
    m.wait_for_selector('#pwRow', state='visible', timeout=8000)
    m.fill('#inPw', '1234'); m.keyboard.press('Enter')
    try: m.wait_for_function("document.getElementById('clsChips').children.length>0", timeout=8000)
    except Exception: m.click('#pwRow button'); m.wait_for_function("document.getElementById('clsChips').children.length>0", timeout=8000)
    chips = m.eval_on_selector_all('#clsChips .chip', 'o=>o.map(x=>x.textContent)')
    check('반 고르기에 선생님 묶음·0학년 없음 · 인원에 선생님 안 셈', chips == ['5학년 2반 (1명)', '6학년 1반 (3명)'], chips)
    if not m.eval_on_selector('#clsChips .chip:nth-child(2)', 'b=>b.classList.contains("on")'): m.click('#clsChips .chip:nth-child(2)')
    if m.eval_on_selector('#clsChips .chip:nth-child(1)', 'b=>b.classList.contains("on")'): m.click('#clsChips .chip:nth-child(1)')
    check('[선생님도 함께 뛰기] 보임 · 처음엔 꺼짐', m.is_visible('#tchOn') and not m.is_checked('#tchOn'))
    check('누가 함께할지 이름', '김햇살 선생님' in m.inner_text('#tchInfo') and '박바다 선생님' in m.inner_text('#tchInfo'), m.inner_text('#tchInfo'))
    check('끈 채로는 3명', '3명' in m.inner_text('#appInfo'), m.inner_text('#appInfo'))
    m.check('#tchOn')
    check('켜면 6명 (학생 3 · 담임 1 · 전담 2)', '6명' in m.inner_text('#appInfo'), m.inner_text('#appInfo'))
    m.click('#btnOpen'); m.wait_for_function("document.getElementById('qrUrl').textContent.length>10", timeout=15000)
    m.wait_for_timeout(1500)
    surl = m.inner_text('#qrUrl').strip(); room = re.search(r'room=([^&]+)', surl).group(1)
    check('방 이름: 6학년 1반 · 선생님', m.inner_text('#clsName').startswith('6학년 1반 · 전담 선생님'), m.inner_text('#clsName'))
    tiles = m.eval_on_selector_all('#grid .tile', 'o=>o.map(x=>x.dataset.k)')
    check('타일 6개 · 담임은 반 맨 뒤 · 전담 둘', tiles == ['6-1-1', '6-1-2', '6-1-3', '6-1-0', '0-0-1', '0-0-0'] or tiles == ['6-1-1', '6-1-2', '6-1-3', '6-1-0', '0-0-0', '0-0-1'], tiles)
    tt = m.eval_on_selector_all('#grid .no.t', 'o=>o.map(x=>x.textContent)')
    check('선생님 타일에 "선생님"', tt == ['선생님'] * 3, tt)
    check('선생님 타일 이름', '김햇살' in m.inner_text('[data-k="6-1-0"]') and '박바다' in m.inner_text('[data-k="0-0-0"]'))
    check('한 반만이라 "6-1" 앞머리 없음', m.locator('#grid .gc').count() == 0)
    tid = None and [s for s in json.loads(urllib.request.urlopen(urllib.request.Request('http://localhost:8890/exec', data=json.dumps({'fn': 'getAllStudentsPublic', 'args': []}).encode())).read())['result'] if s['name'] == '김햇살'][0]['id']
    def jroute(r):   # 시험용: 판정기 모듈 함수를 밖에서 부를 수 있게
        h = urllib.request.urlopen(r.request.url).read().decode(); i = h.rindex('</script>')
        r.fulfill(body=h[:i] + ';window.__t={linkInit,liveInit};' + h[i:], content_type='text/html')
    c.route(re.compile(r'^http://localhost:8891/jumpropelive/\?room=.*'), jroute)
    j = c.new_page(); j.on('pageerror', lambda e: errs.append('judge: ' + str(e))); j.on('dialog', lambda d: d.accept())
    j.goto(surl.replace('https://musicalpe.github.io', ROOT)); j.wait_for_selector('#btnCam')
    info = shell(j, 'liteInfo', [room])
    check('방 정보에 선생님 자리 (tc)', info['meta'].get('tc') == '6-1,0-0' and '0-0:1' in info['meta'].get('list', ''), info['meta'])
    j.evaluate("__t.linkInit().then(__t.liveInit)")   # 카메라 대신 바로 방에 잇기
    j.wait_for_selector('#pickModal.on', timeout=10000)
    gb = j.eval_on_selector_all('#pkGrid button', 'o=>o.map(x=>x.textContent)')
    check('판정기: 반 고르기에 "선생님"', gb == ['6학년 1반', '전담 선생님'], gb)
    j.click('#pkGrid button:has-text("6학년 1반")'); j.wait_for_timeout(800)
    nb = j.eval_on_selector_all('#pkGrid button', 'o=>o.map(x=>x.textContent)')
    check('판정기: 6학년 1반 번호판 끝에 "선생님"', nb == ['1', '2', '3', '선생님'], nb)
    j.click('#pkBack button'); j.wait_for_timeout(500); j.click('#pkGrid button:has-text("전담 선생님")'); j.wait_for_timeout(800)
    pb = j.eval_on_selector_all('#pkGrid button', 'o=>o.map(x=>x.textContent)')
    check('판정기: 전담 선생님 번호판', sorted(pb) == ['선생님', '선생님 2'], pb)
    j.click('#pkGrid button:text-is("선생님")'); j.wait_for_timeout(1500)
    check('판정기: 연결 문구 "선생님"', '선생님 화면에 연결됨 · 선생님' in j.inner_text('#livePill'), j.inner_text('#livePill'))
    shell(j, 'liteSend', [room, 'devtch00001', {'g': 6, 'c': 1, 'n': 0, 'cnt': 0, 'st': 'ready'}, False])
    m.wait_for_timeout(6000)
    check('큰 화면: 담임 선생님 기기 들어옴', 's-none' not in m.get_attribute('[data-k="6-1-0"]', 'class'), m.get_attribute('[data-k="6-1-0"]', 'class'))
    check('큰 화면: 전담 선생님(판정기) 들어옴', 's-none' not in m.get_attribute('[data-k="0-0-0"]', 'class'), m.get_attribute('[data-k="0-0-0"]', 'class'))
    check('다른 반 접속 경고 없음', m.is_hidden('#others'))
    check('JS 오류 없음', not errs, errs[:3])
    # 예전 껍데기(9판): 고를 수 없고 10판 안내
    OLD[0] = True; m2 = c.new_page(); m2.on('dialog', lambda d: d.accept())
    m2.goto(ROOT + '/jumpropelive/monitor.html?lite=1&s=' + SH + '&x=2'); m2.wait_for_timeout(3000)
    if m2.is_visible('#pwRow'): m2.fill('#inPw', '1234'); m2.keyboard.press('Enter')
    m2.wait_for_function("document.getElementById('clsChips').children.length>0", timeout=8000); m2.wait_for_timeout(500)
    check('껍데기 9판: 고를 수 없고 10판 안내', m2.is_disabled('#tchOn') and '10판' in m2.inner_text('#tchInfo'), m2.inner_text('#tchInfo'))
    b.close()
print('결과:', '모두 통과' if not fails else '실패 있음 ' + str(fails))
