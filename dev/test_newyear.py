# 새 학년 안내 (2.13.0) 시험: SEED=1 node devserver.js (8890) + PORT=8892 node devserver.js (기록 없는 새 학교) 띄운 뒤 python3 test_newyear.py  (CH=club/ 도)
from playwright.sync_api import sync_playwright
import urllib.parse, json, urllib.request, re, os
CH = os.environ.get('CH', '')
V = os.path.dirname(os.path.abspath(__file__)) + '/vendor/'
fails = []
def check(name, ok, info=''):
    print(('✔ ' if ok else '✘ ') + name + ('' if ok else ' ' + str(info)))
    if not ok: fails.append(name)
def mk(port):
    H = 'http://localhost:%d' % port; EXEC = H + '/exec'
    def call(fn, *a):
        return json.loads(urllib.request.urlopen(urllib.request.Request(EXEC, data=json.dumps({'fn': fn, 'args': list(a)}).encode(), headers={'Content-Type': 'text/plain'})).read()).get('result')
    tok = call('verifyAdminPassword', '1234')['token']
    return call, tok, H + '/jumprope/' + CH + '?s=' + urllib.parse.quote(EXEC, safe='') + '&page=admin&token=' + urllib.parse.quote(tok)
def route(r):
    u = r.request.url
    if 'chart.js' in u: return r.fulfill(path=V + 'chart.umd.js', content_type='application/javascript')
    if 'qrcode' in u: return r.fulfill(path=V + 'qrcode.js', content_type='application/javascript')
    return r.fulfill(body='', content_type='text/css')
call, tok, ADM = mk(8890)
call2, tok2, ADM2 = mk(8892)
call('setExtraSettings', tok, {'ny': None})
with sync_playwright() as p:
    b = p.chromium.launch(); errs = []
    def at(day, url=ADM):
        c = b.new_context(viewport={'width': 1200, 'height': 900}); c.route(re.compile(r'https://(cdn\.jsdelivr\.net|fonts\.).*'), route)
        c.clock.install(time=day + 'T09:00:00+09:00')
        pg = c.new_page(); pg.set_default_timeout(10000); pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
        pg.goto(url); pg.wait_for_selector('#adminNav'); pg.wait_for_timeout(2000)
        return c, pg
    if CH:
        c, pg = at('2027-03-02'); check('클럽판: 새 학년 안내 없음', pg.locator('#nyBox').count() == 0); c.close()
    else:
        c, pg = at('2027-03-01'); check('3월 1일: 안내 없음', pg.locator('#nyBox').count() == 0); c.close()
        c, pg = at('2027-03-02')
        check('3월 첫 평일 · 기록 있는 학교: 안내가 뜸', pg.locator('#nyBox').count() == 1 and '2027학년도' in pg.inner_text('#nyBox'), pg.inner_text('#newYearNote')[:80])
        pg.click('#nyMove'); check('학교를 옮겼어요(시트판): 시트 넘기는 방법', '소유권' in pg.inner_text('#nyMoveBox') and pg.locator('#nyMoveBox a').count() == 0, pg.inner_text('#nyMoveBox')[:60])
        pg.click('#nyGo'); pg.wait_for_timeout(600); check('[새 학년 명단으로 바꾸기] → 학생 등록 탭', pg.locator('.tab-pane.on[data-tab="register"] #promoCard').count() == 1)
        pg.click('#nySkip'); pg.wait_for_function("!document.getElementById('nyBox')")
        check('[올해는 그대로]: 설정에 올해가 적힘', call('getExtraSettingsAdmin', tok).get('ny') == 2027, call('getExtraSettingsAdmin', tok).get('ny'))
        pg.reload(); pg.wait_for_selector('#adminNav'); pg.wait_for_timeout(2000); check('다시 열어도 묻지 않음', pg.locator('#nyBox').count() == 0)
        check('기존: 관리자 메뉴 탭·학생 목록이 그대로 열림', pg.locator('#adminNav button').count() > 8); pg.click('#adminNav button[data-tab="students"]'); pg.wait_for_selector('#studentTable tbody tr'); c.close()
        c, pg = at('2028-03-02'); check('다음 해: 다시 물어봄', pg.locator('#nyBox').count() == 1); c.close()
        c, pg = at('2028-03-04'); check('3월 주말에도(시작한 뒤라) 보임', pg.locator('#nyBox').count() == 1); c.close()
        check('기록 없는 새 학교: 준비', not call2('getStudentsSummary')['list'])
        c, pg = at('2027-03-02', ADM2); check('기록 없는 새 학교: 안내 없음', pg.locator('#nyBox').count() == 0)
        check('기록 없는 새 학교: 조용히 올해로 적어 둠', call2('getExtraSettingsAdmin', tok2).get('ny') == 2027); c.close()
    check('JS 에러 없음', not errs, errs[:3])
    b.close()
print('결과:', '모두 통과' if not fails else '실패: ' + ', '.join(fails))
