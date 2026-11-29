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
    copts = pg.eval_on_selector_all('#tchCls option', 'o=>o.map(x=>x.value)')
    check('반 고르기: 6-1 · 5-2 담임 · 전담', copts == ['5-2', '6-1', '0-0'], copts)
    pg.fill('#tchName', '김햇살'); pg.select_option('#tchCls', '6-1'); pg.click('#tchAdd'); pg.wait_for_selector('#tchSave', timeout=15000)
    st = call('getAllStudents', tok); t = [s for s in st if str(s['number']) == '0']
    check('담임 선생님 = 그 반 0번 (6-1-0)', len(t) == 1 and t[0]['name'] == '김햇살' and str(t[0]['grade']) == '6' and str(t[0]['cls']) == '1', t)
    check('화면에 이름 · 6학년 1반 선생님', '6학년 1반 선생님' in pg.text_content('#tchBox'))
    # 전담 선생님 둘 (0-0-0, 0-0-1)
    pg.click('#tchBox details:not(#tchEditBox) summary'); pg.fill('#tchName', '박바다'); pg.select_option('#tchCls', '0-0'); pg.click('#tchAdd'); pg.wait_for_function("document.getElementById('tchWho')", timeout=15000)
    pg.click('#tchBox details:not(#tchEditBox) summary'); pg.fill('#tchName', '최구름'); pg.select_option('#tchCls', '0-0'); pg.click('#tchAdd'); pg.wait_for_function("document.querySelectorAll('#tchWho option').length===3", timeout=15000)
    st = call('getAllStudents', tok)
    pe = sorted([(str(s['grade']), str(s['cls']), str(s['number']), s['name']) for s in st if str(s['grade']) == '0'])
    check('전담 선생님 0-0-0 · 0-0-1', pe == [('0', '0', '0', '박바다'), ('0', '0', '1', '최구름')], pe)
    pg.click('#tchBox details:not(#tchEditBox) summary')
    dis = pg.eval_on_selector("#tchCls option[value='6-1']", 'o=>o.disabled')
    check('담임이 있는 반은 다시 못 고름', dis)
    pg.select_option('#tchWho', t[0]['id']); pg.wait_for_timeout(1500)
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
    pg.wait_for_timeout(1200)
    pid = [s for s in st if s['name'] == '박바다'][0]['id']
    pg.select_option('#tchWho', pid); pg.wait_for_timeout(1500)
    pg.fill('#tchCnt', '50'); pg.click('#tchSave'); pg.wait_for_function("/50회를 넣었어요/.test(document.getElementById('tchMsg').textContent)", timeout=15000)
    check('전담 선생님 기록도 넣기', sum(r['count'] for r in call('getStudentRecordsForAdmin', tok, pid)['records']) == 50)
    # 이름·반 바꾸기: 김햇살 6-1 → 5-2 담임, 최구름 → 최하늘 · 6-1 담임 (기록은 그대로)
    pg.select_option('#tchWho', t[0]['id']); pg.wait_for_timeout(1500)
    pg.click('#tchEditBox summary'); check('바꾸기 칸에 지금 반이 골라져 있음', pg.input_value('#tchEdCls') == '6-1')
    pg.select_option('#tchEdCls', '5-2'); pg.click('#tchEdSave'); pg.wait_for_function("/바꿨어요/.test(document.getElementById('tchMsg').textContent)", timeout=15000)
    st2 = {x['id']: x for x in call('getAllStudents', tok)}
    k = st2[t[0]['id']]; check('김햇살 → 5-2-0', (str(k['grade']), str(k['cls']), str(k['number'])) == ('5', '2', '0'), k)
    check('반을 바꿔도 기록 그대로', sum(r['count'] for r in call('getStudentRecordsForAdmin', tok, t[0]['id'])['records']) == 150)
    cid = [x for x in st2.values() if x['name'] == '최구름'][0]['id']
    pg.wait_for_timeout(800); pg.select_option('#tchWho', cid); pg.wait_for_timeout(1500)
    pg.click('#tchEditBox summary'); pg.fill('#tchEdName', '최하늘'); pg.select_option('#tchEdCls', '6-1'); pg.click('#tchEdSave'); pg.wait_for_function("/바꿨어요/.test(document.getElementById('tchMsg').textContent)", timeout=15000)
    k = {x['id']: x for x in call('getAllStudents', tok)}[cid]
    check('최구름 → 최하늘 · 6-1-0 (비었던 반)', k['name'] == '최하늘' and (str(k['grade']), str(k['cls']), str(k['number'])) == ('6', '1', '0'), k)
    after = sum(s['total'] for s in call('getStudentsSummary')['list'])
    check('우리 반 합계에 더해짐 (+200)', after - before == 200, (before, after))
    # 메인 화면
    pg.goto(APPU); pg.wait_for_selector('#recordForm'); pg.wait_for_timeout(2000)
    gopts = pg.eval_on_selector_all('#gradeSelect option', 'o=>o.map(x=>x.textContent)')
    check('기록 넣기 칸에 0학년 없음', gopts[1:] == ['5학년', '6학년'], gopts)
    pg.select_option('#gradeSelect', '6'); pg.select_option('#classSelect', '1')
    nopts = pg.eval_on_selector_all('#nameSelect option', 'o=>o.map(x=>x.textContent)')
    check('6학년 1반 이름 칸에 선생님 없음', not any('김햇살' in o for o in nopts) and len(nopts) == 4, nopts)
    check('등록 학생 수에 선생님 안 셈', pg.text_content('#statStudents').strip() == '4', pg.text_content('#statStudents'))
    labels = pg.evaluate("Object.values(Chart.instances).map(c=>c.data.labels).flat()")
    check('그래프에 "김햇살 선생님" · "박바다 선생님" 막대', '김햇살 선생님' in labels and '박바다 선생님' in labels, labels)
    check('누적 합계에 포함', pg.text_content('#statTotal').replace(',', '').strip() == str(after), pg.text_content('#statTotal'))
    gsel = pg.eval_on_selector_all('#chartGradeFilter option', 'o=>o.map(x=>x.textContent)')
    check('그래프 학년 고르기에 "선생님학년" · "0학년" 없음', not any('선생님' in o or '0학년' in o for o in gsel), gsel)
    # 전국 현황판
    pg.goto(APPU + '&page=admin&token=' + urllib.parse.quote(tok)); pg.wait_for_selector('#adminNav'); pg.wait_for_timeout(800)
    pg.locator('#adminNav button[data-tab="national"]').click(); pg.wait_for_timeout(500)
    pg.check('#natOn'); pg.fill('#natName', '수원햇살초등학교'); pg.fill('#natTeacher', '김햇살'); pg.check('#natShowName'); pg.click('#saveNatBtn')
    pg.wait_for_function("/보냈어요/.test(document.getElementById('natMsg').textContent)", timeout=20000)
    pg.goto(H + '/jumprope/' + CH + 'board.html'); pg.wait_for_timeout(2500)
    body = pg.inner_text('body')
    check('현황판: 선생님 이름 옆 "선생님" 표시', '김*살' in body and '선생님' in body, body[:200])
    check('현황판: "선생님학년" · "0학년" 이 없음', '선생님학년' not in body and '0학년' not in body)
    sch = [x for x in json.loads(urllib.request.urlopen(H + '/__col/state').read())['schools']]
    check('현황판 등록 학생 수에 선생님 안 셈 (4명)', any('햇살' in str(r[7]) and str(r[3]) == '4' for r in sch), [r[:4] for r in sch])
    check('JS 오류 없음', not errs, errs[:3])
    b.close()
print('결과:', '모두 통과' if not fails else '실패 있음 ' + str(fails))
