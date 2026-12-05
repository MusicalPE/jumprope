# 동물 키우기 · 배지 (2.14.0) 시험: SEED=1 node devserver.js 띄운 뒤 python3 test_pets.py  (CH=club/ 도)
from playwright.sync_api import sync_playwright
import urllib.parse, json, urllib.request, re, os, datetime
CH = os.environ.get('CH', '')
H = 'http://localhost:8890'; EXEC = H + '/exec'; APPU = H + '/jumprope/' + CH + '?s=' + urllib.parse.quote(EXEC, safe='')
V = os.path.dirname(os.path.abspath(__file__)) + '/vendor/'
def call(fn, *a): return json.loads(urllib.request.urlopen(urllib.request.Request(EXEC, data=json.dumps({'fn': fn, 'args': list(a)}).encode(), headers={'Content-Type': 'text/plain'})).read()).get('result')
fails = []
def check(name, ok, info=''):
    print(('✔ ' if ok else '✘ ') + name + ('' if ok else ' ' + str(info)))
    if not ok: fails.append(name)
tok = call('verifyAdminPassword', '1234')['token']
nm = '시험' + datetime.datetime.now().strftime('%H%M%S')
call('addStudent', tok, '4', '9', '31', nm, '1234')
sid = [s for s in call('getAllStudents', tok) if s['name'] == nm][0]['id']
today = datetime.date.today(); ds = lambda n: (today - datetime.timedelta(days=n)).strftime('%Y-%m-%d')
def add(n, cnt): r = call('addRecord', sid, ds(n), cnt, '10:00', '모아뛰기'); assert r and r.get('ok') is not False, r
add(0, 150)
def route(r):
    u = r.request.url
    if 'chart.js' in u: return r.fulfill(path=V + 'chart.umd.js', content_type='application/javascript')
    if 'qrcode' in u: return r.fulfill(path=V + 'qrcode.js', content_type='application/javascript')
    return r.fulfill(body='', content_type='text/css')
with sync_playwright() as p:
    b = p.chromium.launch(); errs = []
    def ctx(w=1200):
        c = b.new_context(viewport={'width': w, 'height': 900}); c.route(re.compile(r'https://(cdn\.jsdelivr\.net|fonts\.).*'), route)
        pg = c.new_page(); pg.set_default_timeout(10000); pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept()); return c, pg
    def open_(pg):
        pg.goto(APPU + '&page=student&id=' + sid); pg.wait_for_selector('#authPw'); pg.fill('#authPw', '1234'); pg.click('#authForm button[type=submit]'); pg.wait_for_selector('#petCard h2'); pg.wait_for_timeout(600)
    c1, pg = ctx(); open_(pg)
    st = pg.evaluate("PETS.stats({'2026-11-02':120,'2026-11-03':100,'2026-11-04':99,'2026-11-05':300,'2026-11-08':5,'2026-11-09':499})")
    check('계산: 누적 1,123 · 100회 넘긴 날 4 · 500회 채운 주 1 (월~일) · 최고 연속 4일', (st['total'], st['d100'], st['weeks'], st['streak']) == (1123, 4, 1, 4), st)
    check('처음: 동물 고르기 (다섯 가지 · 아기 그림)', '어떤 동물을 키울까요?' in pg.inner_text('#petCard') and pg.locator('#petCard [data-pet]').count() == 5 and pg.locator('#petCard [data-pet] svg, #petCard [data-pet] img').count() == 5)
    check('배지: 아직 없음 · 12개 모두 흐림 · 가장 가까운 배지 안내', '아직 없어요' in pg.inner_text('#badgeCard') and pg.locator('#badgeCard .bdg.off').count() == 12 and '가장 가까운 배지' in pg.inner_text('#badgeCard'))
    pg.click('[data-pet="cat"]'); pg.wait_for_selector('.pet-row')
    t = pg.inner_text('#petCard'); check('고양이를 고르면: 1단계 아기 · 다음 단계까지 1,100회 · 이번 주 150/500', '고양이' in t and '1단계 · 아기' in t and '1,100회' in t and '150/500' in t, t[:120])
    pg.reload(); open_(pg); check('다시 열어도 고른 동물 그대로', '고양이' in pg.inner_text('#petCard') and pg.locator('.pet-row').count() == 1)
    check('기존: 그래프·날짜별 기록 그대로', pg.locator('#lineChart').count() == 1 and pg.locator('#dailyTable tbody tr').count() == 1)
    # 5,600회로: 고양이 다 키움 → 다음 동물 고르기
    for i, cnt in enumerate([1500, 1500, 1500, 950]): add(i + 1, cnt)
    pg.reload(); open_(pg); t = pg.inner_text('#petCard')
    check('5,000회를 넘기면: 다음에 키울 동물 고르기 · 고양이는 못 고름', '다음에 키울 동물을 골라 주세요' in t and pg.locator('[data-pet="cat"]').is_disabled() and not pg.locator('[data-pet="dino"]').is_disabled(), t[:80])
    pg.click('[data-pet="dino"]'); pg.wait_for_selector('.pet-row'); t = pg.inner_text('#petCard')
    check('둘째 동물은 10,000회: 공룡 1단계 아기(600회째, 다음 단계까지 1,900회) · 다 키운 동물 1마리(고양이)', '공룡' in t and '1단계 · 아기' in t and '1,900회' in t and '10,000회를 채우면' in t and '다음 동물은 15,000회' in t and '다 키운 동물 1마리' in t and '고양이' in pg.inner_text('.pet-done'), t[:160])
    bt = pg.inner_text('#badgeCard'); on = pg.locator('#badgeCard .bdg:not(.off)').count()
    check('배지: 횟수 1,000·5,000 + 100회 날 5일 + 적금 1주 + 연속 3일 = 5개', on == 5 and '5개 받았어요' in bt, (on, bt[:60]))
    # 다른 기기 (2.15.0 · 껍데기 12판): 시트에 적힌 차례 그대로 — 다시 고르지 않음
    c2, p2 = ctx(); open_(p2); t = p2.inner_text('#petCard')
    check('다른 기기: 고르지 않아도 공룡 · 다 키운 고양이', p2.locator('.pet-pick').count() == 0 and '공룡' in t and '고양이' in p2.inner_text('.pet-done'), t[:120])
    p2.click('#petAgain'); p2.wait_for_timeout(600); t = p2.inner_text('#petCard')
    check('동물 다시 고르기: 다 키운 동물부터 다시 고름 (자란 정도는 그대로)', '1번째로 다 키운 동물을 골라 주세요' in t and '(1/1)' in t and '5,600회' in t, t[:120])
    p2.click('[data-pet="otter"]'); p2.wait_for_timeout(300); check('이어서 지금 키울 동물', '다음에 키울 동물을 골라 주세요' in p2.inner_text('#petCard') and p2.locator('[data-pet="otter"]').is_disabled())
    p2.click('[data-pet="dog"]'); p2.wait_for_selector('.pet-row'); check('강아지 · 다 키운 수달', '강아지' in p2.inner_text('#petCard') and '수달' in p2.inner_text('.pet-done')); p2.wait_for_timeout(800); c2.close()
    # 휴대폰 너비
    c3, p3 = ctx(390); open_(p3); p3.wait_for_selector('.pet-row')
    check('휴대폰: 가로로 넘치지 않음 · 배지 3칸씩', p3.evaluate("document.documentElement.scrollWidth<=window.innerWidth+1") and p3.evaluate("getComputedStyle(document.querySelector('.bdgs')).gridTemplateColumns.split(' ').length") == 3)
    p3.screenshot(path=os.environ.get('SHOT', '/tmp/pets_m.png'), full_page=True); c3.close()
    pg.screenshot(path=os.environ.get('SHOTW', '/tmp/pets_w.png'), full_page=True)
    check('다섯 마리를 모두 키운 화면', pg.evaluate("(()=>{const m={};for(let i=0;i<25;i++)m['2025-01-'+String(i+1).padStart(2,'0')]=3000;PETS.save('zz',['dog','cat','dino','hedgehog','otter']);PETS.draw('zz',m);return document.getElementById('petCard').innerText})()").find('다섯 마리를 모두 키웠어요') >= 0 and pg.locator('.pet-done svg, .pet-done img').count() == 5)
    check('동물마다 드는 횟수: 5천 · 1만 · 1.5만 · 2만 · 2.5만 (모두 75,000회)', pg.evaluate("[0,1,2,3,4].map(PETS.need).join(',')") == '5000,10000,15000,20000,25000')
    r = pg.evaluate("(()=>{const m={'2025-03-03':5000,'2025-03-04':10000,'2025-03-05':9000};PETS.save('yy',['dog','cat','dino']);PETS.draw('yy',m);return document.getElementById('petCard').innerText})()")
    check('24,000회: 두 마리 다 키우고 셋째(15,000회짜리) 3단계 어린이(9,000회째)', '공룡' in r and '3단계 · 어린이' in r and '다 키운 동물 2마리' in r and '15,000회를 채우면' in r, r[:150])
    check('그림 25장(다섯 가지 × 다섯 단계)이 모두 그려짐', pg.evaluate("PETS.KINDS.every(k=>[1,2,3,4,5].every(s=>PETS.pic(k[0],s).indexOf(PETS.IMG[k[0]+'-'+s]?'<img':'<svg')===0))") and pg.evaluate("Promise.all(Object.keys(PETS.IMG).map(k=>fetch('img/pets/'+k+'.webp').then(r=>r.ok)))") == [True]*pg.evaluate("Object.keys(PETS.IMG).length"))
    check('JS 에러 없음', not errs, errs[:3])
    b.close()
print('결과:', '모두 통과' if not fails else '실패: ' + ', '.join(fails))
