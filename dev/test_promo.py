# 졸업·전학·진급 (2.12.0) 시험: SEED=1 node devserver.js 띄운 뒤 python3 test_promo.py  (CH=club/ 도)
from playwright.sync_api import sync_playwright
import urllib.parse, json, urllib.request, re, os
CH = os.environ.get('CH', '')
H = 'http://localhost:8890'; EXEC = H + '/exec'
APPU = H + '/jumprope/' + CH + '?s=' + urllib.parse.quote(EXEC, safe='')
V = os.path.dirname(os.path.abspath(__file__)) + '/vendor/'
fails = []
def check(name, ok, info=''):
    print(('✔ ' if ok else '✘ ') + name + ('' if ok else ' ' + str(info)))
    if not ok: fails.append(name)
def call(fn, *a):
    return json.loads(urllib.request.urlopen(urllib.request.Request(EXEC, data=json.dumps({'fn': fn, 'args': list(a)}).encode(), headers={'Content-Type': 'text/plain'})).read()).get('result')
def route(r):
    u = r.request.url
    if 'chart.js' in u: return r.fulfill(path=V + 'chart.umd.js', content_type='application/javascript')
    if 'qrcode' in u: return r.fulfill(path=V + 'qrcode.js', content_type='application/javascript')
    return r.fulfill(body='', content_type='text/css')
tok = call('verifyAdminPassword', '1234')['token']
call('addStudentsBulk', tok, [{'grade': '5', 'cls': '2', 'number': '8', 'name': '김하늘'}, {'grade': '5', 'cls': '2', 'number': '11', 'name': '정다온'}, {'grade': '5', 'cls': '1', 'number': '4', 'name': '정다온'}])
S = lambda: call('getAllStudents', tok)
def sid(name, g):
    return [x['id'] for x in S() if x['name'] == name and str(x['grade']) == g][0]
call('addRecord', sid('박준우', '6'), '2026-11-20', 77, '', '모아뛰기')
total = lambda: sum(x['total'] for x in call('getStudentsSummary')['list'])
T0 = total()
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={'width': 1200, 'height': 900})
    ctx.route(re.compile(r'https://cdn\.jsdelivr\.net/.*'), route)
    pg = ctx.new_page(); pg.set_default_timeout(10000); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
    adm = APPU + '&page=admin&token=' + urllib.parse.quote(tok)
    def students_tab():
        pg.goto(adm); pg.wait_for_selector('#adminNav'); pg.click('#adminNav button[data-tab="students"]'); pg.wait_for_selector('#studentTable tbody tr'); pg.wait_for_timeout(1200)
    # 1. 한 명 빼기 (6학년 → 졸업)
    students_tab()
    pj = sid('박준우', '6')
    pg.click('#studentTable tr[data-id="%s"] button[data-action="leave"]' % pj); pg.wait_for_function("!document.querySelector('#studentTable tr[data-id=\"%s\"]')" % pj, timeout=15000); pg.wait_for_timeout(1500)
    row = [x for x in S() if x['id'] == pj][0]
    check('빼기: 학년 칸이 졸업+학년도, 반·번호는 그대로', re.match(r'^졸업20\d\d$', str(row['grade'])) and str(row['cls']) == '1' and str(row['number']) == '2', row)
    check('빼기: 졸업·전학한 학생 칸에 보임', pg.is_visible('#leftCard') and '박준우' in pg.inner_text('#leftTable') and '졸업 · 1반 2번' in pg.inner_text('#leftTable'), pg.inner_text('#leftCard')[:200])
    check('빼기: 학교 누적은 그대로', total() == T0, (T0, total()))
    pg.goto(APPU); pg.wait_for_selector('#recordForm'); pg.wait_for_timeout(2500)
    check('메인: 누적 합계 그대로', pg.text_content('#statTotal').replace(',', '').strip() == str(T0), pg.text_content('#statTotal'))
    labels = pg.evaluate("Object.values(Chart.instances).map(c=>c.data.labels).flat()")
    check('메인: 그래프에 박준우 없음', '박준우' not in labels, labels)
    check('메인: 학년 칸에 졸업 없음', not any('졸업' in o for o in pg.eval_on_selector_all('#gradeSelect option', 'o=>o.map(x=>x.textContent)')))
    check('메인: 등록 학생 수에서 빠짐 (6명)', pg.text_content('#statStudents').strip() == '6', pg.text_content('#statStudents'))
    # 2. 되돌리기
    students_tab()
    tr = '#leftTable tr[data-id="%s"]' % pj
    pg.fill(tr + ' [data-f="g"]', '6'); pg.click(tr + ' button[data-act="back"]'); pg.wait_for_selector('#studentTable tr[data-id="%s"]' % pj, timeout=15000)
    row = [x for x in S() if x['id'] == pj][0]
    check('되돌리기: 6-1-2 로', (str(row['grade']), str(row['cls']), str(row['number'])) == ('6', '1', '2'), row)
    pg.wait_for_timeout(1500); check('되돌리면 졸업·전학 칸 숨김', not pg.is_visible('#leftCard'))
    # 3. 새 학년 명단으로 바꾸기
    k_old, k_young, cy, d4 = sid('김하늘', '6'), sid('김하늘', '5'), sid('최온유', '5'), [x['id'] for x in S() if x['name'] == '정다온']
    pg.click('#adminNav button[data-tab="register"]'); pg.wait_for_selector('#promoText')
    check('전교생 체크는 처음에 꺼짐', not pg.is_checked('#promoAll'))
    pg.check('#promoAll')
    pg.fill('#promoText', '학년\t반\t번호\t이름\n6\t1\t1\t최온유\n6\t2\t5\t김하늘\n6\t1\t9\t한새봄\n6\t1\t7\t정다온'); pg.wait_for_function("document.getElementById('promoTable')", timeout=10000); pg.wait_for_timeout(500)
    sm = pg.inner_text('#promoPreview')
    check('미리보기: 진급 3 · 새로 1 · 졸업 3 · 전학 1 · 확인 필요 1', all(w in sm for w in ['진급·반 바뀜 3명', '새로 등록 1명', '졸업 3명', '전학 1명', '확인 필요 1명']), sm[:200])
    check('같은 이름: 지난 학년이 하나 아래인 김하늘(5학년)로 맞춤', pg.input_value('select[data-pick="1"]') == k_young)
    # 정다온: 두 번째 후보로 고르기
    pg.select_option('select[data-pick="3"]', d4[1]); pg.wait_for_timeout(300)
    sm = pg.inner_text('#promoPreview')
    check('고르면 확인 필요 해제 · 다른 정다온은 전학', '확인 필요' not in sm and '전학 1명' in sm, sm[:200])
    # 이서연: 졸업 → 전학
    lee = sid('이서연', '6')
    pg.select_option('select[data-kind="%s"]' % lee, '전학'); pg.wait_for_timeout(300)
    check('이서연 전학으로 바꿈', '졸업 2명' in pg.inner_text('#promoPreview') and '전학 2명' in pg.inner_text('#promoPreview'))
    pg.click('#promoGo'); pg.wait_for_function("/바꿨어요/.test(document.getElementById('promoMsg').textContent)", timeout=20000)
    st = {x['id']: x for x in S()}
    gcn = lambda i: (str(st[i]['grade']), str(st[i]['cls']), str(st[i]['number']))
    check('최온유 5-2-7 → 6-1-1', gcn(cy) == ('6', '1', '1'), gcn(cy))
    check('김하늘(5학년) → 6-2-5', gcn(k_young) == ('6', '2', '5'), gcn(k_young))
    check('정다온(고른 쪽) → 6-1-7', gcn(d4[1]) == ('6', '1', '7') and re.match(r'^전학20\d\d$', gcn(d4[0])[0]), (gcn(d4[0]), gcn(d4[1])))
    check('김하늘(6학년) · 박준우 졸업, 이서연 전학', gcn(k_old)[0].startswith('졸업') and gcn(pj)[0].startswith('졸업') and gcn(lee)[0].startswith('전학'), (gcn(k_old), gcn(pj), gcn(lee)))
    check('한새봄 새로 등록 6-1-9', any(x['name'] == '한새봄' and (str(x['grade']), str(x['cls']), str(x['number'])) == ('6', '1', '9') for x in st.values()))
    check('기록은 모두 그대로 (학교 누적 같음)', total() == T0, (T0, total()))
    check('박준우 기록 77회 그대로', sum(r['count'] for r in call('getStudentRecordsForAdmin', tok, pj)['records']) >= 77)
    pg.wait_for_timeout(1500)
    pg.click('#adminNav button[data-tab="students"]'); pg.wait_for_timeout(1500)
    names = pg.eval_on_selector_all('#studentTable tbody tr', 'o=>o.map(x=>x.dataset.name)')
    check('학생 관리: 4명만', sorted(names) == sorted(['최온유', '김하늘', '한새봄', '정다온']), names)
    check('졸업·전학한 학생 4명', pg.locator('#leftTable tbody tr').count() == 4)
    # 4. 반별로 넣기 → 정리하기
    pg.click('#adminNav button[data-tab="register"]'); pg.wait_for_timeout(1500)
    check('전교생 명단 뒤에는 정리할 것 없음', pg.inner_text('#promoDone').strip() == '', pg.inner_text('#promoDone'))
    pg.uncheck('#promoAll')
    pg.fill('#promoText', '7\t1\t1\t최온유\n7\t1\t2\t한새봄'); pg.wait_for_function("document.getElementById('promoTable')", timeout=10000); pg.wait_for_timeout(500)
    check('반별(체크 끔): 빠지는 학생 없음', '졸업' not in pg.inner_text('#promoPreview') and '진급·반 바뀜 2명' in pg.inner_text('#promoPreview'), pg.inner_text('#promoPreview')[:120])
    pg.click('#promoGo'); pg.wait_for_function("/바꿨어요/.test(document.getElementById('promoMsg').textContent)", timeout=20000)
    pg.wait_for_selector('#promoRest', timeout=15000)
    rest = pg.eval_on_selector_all('#promoRest tbody tr', 'o=>o.map(x=>x.children[1].textContent)')
    check('정리하기: 아직 안 들어온 2명 (김하늘 · 정다온)', sorted(rest) == ['김하늘', '정다온'], rest)
    jd = sid('정다온', '6')
    pg.select_option('select[data-rest="%s"]' % jd, '그대로')
    pg.click('#promoRestGo'); pg.wait_for_function("/반별 명단 넣기를 끝냈어요/.test(document.getElementById('promoMsg').textContent)", timeout=20000); pg.wait_for_timeout(1500)
    st = {x['id']: x for x in S()}
    check('정리: 김하늘 졸업 · 정다온 그대로', str(st[k_young]['grade']).startswith('졸업') and str(st[jd]['grade']) == '6', (st[k_young]['grade'], st[jd]['grade']))
    check('정리 뒤 반별 표시 지움', pg.inner_text('#promoDone').strip() == '' and not (call('getExtraSettingsAdmin', tok) or {}).get('promo'))
    check('정리 뒤에도 누적 그대로', total() == T0)
    pg.goto(APPU); pg.wait_for_selector('#recordForm'); pg.wait_for_timeout(2500)
    check('메인: 누적 그대로 · 학생 3명', pg.text_content('#statTotal').replace(',', '').strip() == str(T0) and pg.text_content('#statStudents').strip() == '3', (pg.text_content('#statTotal'), pg.text_content('#statStudents')))
    check('JS 오류 없음', not errs, errs[:3])
    b.close()
print('결과:', '모두 통과' if not fails else '실패 있음 ' + str(fails))
