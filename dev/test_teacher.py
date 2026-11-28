# 선생님도 뛰기 (2.11.0) 시험: SEED=1 node devserver.js 띄운 뒤 python3 test_teacher.py  (CH=club/ 도)
from playwright.sync_api import sync_playwright
import urllib.parse, json, urllib.request, re, os
CH = os.environ.get('CH', '')
H = 'http://localhost:8890'
EXEC = H + '/exec'
APPU = H + '/jumprope/' + CH + '?s=' + urllib.parse.quote(EXEC, safe='')
V = os.path.dirname(os.path.abspath(__file__)) + '/vendor/'
fails = []
def check(name, ok, info=''):
    print(('✔ ' if ok else '✘ ') + name + ('' if ok else ' ' + str(info)))
    if not ok: fails.append(name)
def call(fn, *a, url=EXEC):
    return json.loads(urllib.request.urlopen(urllib.request.Request(url, data=json.dumps({'fn': fn, 'args': list(a)}).encode(), headers={'Content-Type': 'text/plain'})).read()).get('result')
def route(r):
    u = r.request.url
    if 'chart.js' in u: return r.fulfill(path=V + 'chart.umd.js', content_type='application/javascript')
    if 'qrcode' in u: return r.fulfill(path=V + 'qrcode.js', content_type='application/javascript')
    if 'pretendard' in u: return r.fulfill(body='', content_type='text/css')
    return r.continue_()
tok = call('verifyAdminPassword', '1234')['token']
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={'width': 1200, 'height': 900})
    ctx.route(re.compile(r'https://cdn\.jsdelivr\.net/.*'), route)
    pg = ctx.new_page(); pg.set_default_timeout(10000); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
    before = sum(s['total'] for s in call('getStudentsSummary')['list'])
    pg.goto(APPU + '&page=admin&token=' + urllib.parse.quote(tok)); pg.wait_for_selector('#adminNav')
    tab = pg.locator('#adminNav button[data-tab="teacher"]')
    check('관리자 메뉴에 [선생님도 뛰기]', tab.count() == 1)
    tab.click(); pg.wait_for_selector('#tchAdd')
    pg.fill('#tchName', ''); pg.click('#tchAdd'); pg.wait_for_timeout(300)
    check('이름 없으면 막음', '이름' in pg.text_content('#tchMsg'))
    pg.fill('#tchName', '김햇살'); pg.click('#tchAdd'); pg.wait_for_selector('#tchSave', timeout=15000)
    st = call('getAllStudents', tok); t = [s for s in st if s['grade'] == '선생님']
    check('선생님으로 등록 (학년 칸 = 선생님)', len(t) == 1 and t[0]['name'] == '김햇살', t)
    check('화면에 이름 · 오늘 0회', '김햇살 선생님' in pg.text_content('#tchBox'))
    # 승인 절차 꺼진 학교
    pg.fill('#tchCnt', '120'); pg.click('#tchSave'); pg.wait_for_function("/120회를 넣었어요/.test(document.getElementById('tchMsg').textContent)", timeout=15000)
    pg.wait_for_function("document.getElementById('tchToday') && document.getElementById('tchToday').textContent === '120'", timeout=15000)
    check('손으로 넣기 120회 → 오늘 120회', pg.text_content('#tchToday') == '120')
    # 승인 절차 켜진 학교: 선생님 기록은 바로 승인
    call('setAppSettings', tok, {'approvalOn': True})
    pg.fill('#tchCnt', '30'); pg.click('#tchSave'); pg.wait_for_function("/30회를 넣었어요/.test(document.getElementById('tchMsg').textContent)", timeout=15000)
    recs = call('getStudentRecordsForAdmin', tok, t[0]['id'])['records']
    check('승인 절차가 켜져 있어도 선생님 기록은 바로 승인', all(r['status'] == 'approved' for r in recs) and sorted(r['count'] for r in recs) == [30, 120], recs)
    check('승인 대기 목록에 선생님 기록 없음', not [r for r in call('getPendingRecords', tok) if r.get('name') == '김햇살'])
    after = sum(s['total'] for s in call('getStudentsSummary')['list'])
    check('우리 반 합계에 더해짐 (+150)', after - before == 150, (before, after))
    # 메인 화면
    pg.goto(APPU); pg.wait_for_selector('#recordForm'); pg.wait_for_timeout(2000)
    gopts = pg.eval_on_selector_all('#gradeSelect option', 'o=>o.map(x=>x.textContent)')
    check('기록 넣기 칸에는 선생님이 없음', not any('선생님' in o for o in gopts), gopts)
    labels = pg.evaluate("Object.values(Chart.instances).map(c=>c.data.labels).flat()")
    check('그래프에 "김햇살 선생님" 막대', '김햇살 선생님' in labels, labels)
    check('누적 합계에 포함', pg.text_content('#statTotal').replace(',', '').strip() == str(after), pg.text_content('#statTotal'))
    gsel = pg.eval_on_selector_all('#chartGradeFilter option', 'o=>o.map(x=>x.textContent)')
    check('그래프 학년 고르기에 "선생님학년" 없음', not any('선생님' in o for o in gsel), gsel)
    # 전국 현황판
    pg.goto(APPU + '&page=admin&token=' + urllib.parse.quote(tok)); pg.wait_for_selector('#adminNav'); pg.wait_for_timeout(800)
    pg.locator('#adminNav button[data-tab="national"]').click(); pg.wait_for_timeout(500)
    pg.check('#natOn'); pg.fill('#natName', '수원햇살초등학교'); pg.fill('#natTeacher', '김햇살'); pg.check('#natShowName'); pg.click('#saveNatBtn')
    pg.wait_for_function("/보냈어요/.test(document.getElementById('natMsg').textContent)", timeout=20000)
    pg.goto(H + '/jumprope/' + CH + 'board.html'); pg.wait_for_timeout(2500)
    body = pg.inner_text('body')
    check('현황판: 선생님 이름 옆 "선생님" 표시', '김*살' in body and '선생님' in body, body[:200])
    check('현황판: "선생님학년" 이 없음', '선생님학년' not in body)
    check('JS 오류 없음', not errs, errs[:3])
    b.close()
print('결과:', '모두 통과' if not fails else '실패 있음 ' + str(fails))
