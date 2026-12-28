# 점퍼스 3 — 새 QR 만들기(공간 열쇠 바꾸기) 시험:  node mockserver.js 띄운 뒤  python3 test_rotate.py
# 예전 QR 막기(앱·직접 풀기) · 다른 선생님 다시 들어오기 · 도중에 끊긴 네 가지 경우 · 동시에 고치는 경우
from playwright.sync_api import sync_playwright
import json, re, os, urllib.request
ROOT = 'http://localhost:8891'; APP = ROOT + '/jumprope/cloud/'; HERE = os.path.dirname(os.path.abspath(__file__)); V = HERE + '/../vendor/'
ok = True
def check(l, c, x=''):
    global ok; ok = ok and bool(c); print(('✔' if c else '✘'), l, x)
def fb(body):
    return json.loads(urllib.request.urlopen(urllib.request.Request(ROOT + '/__fb', data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})).read())
def dump(): return fb({'op': 'dump'})['result']['docs']
fb({'op': 'reset'}); fb({'op': 'console_set', 'path': 'admins/teacher1', 'data': {'ok': True}})
def route(r):
    u = r.request.url
    if 'chart.js' in u: return r.fulfill(path=V + 'chart.umd.js', content_type='application/javascript')
    if 'qrcode' in u: return r.fulfill(path=V + 'qrcode.js', content_type='application/javascript')
    if u.endswith('.js'): return r.fulfill(body='', content_type='application/javascript')
    if 'script.google' in u: return r.fulfill(body='{"ok":true}', content_type='application/json')
    return r.fulfill(body='', content_type='text/css')
PW = 'sunny-2026!'
# 서버에 있는 것을 주소의 열쇠로 직접 풀어 보기 (앱을 거치지 않는 사람 흉내) → 풀린 문서 이름들
CRACK = """async ([sid, k]) => { const C = await import('/jumprope/cloud/js/crypto.js'), fb = await import('/jumprope/cloud/js/fb.js'); const key = await C.importKeyUrl(k), out = [];
  for (const d of await fb.list('spaces/' + sid + '/book')) if (d.data.box) { try { const o = await C.open(key, d.data.box, sid + '/book/' + d.id); out.push(d.id.replace(/^g.{6}~/, '') + ':' + o.t.length); } catch (e) {} }
  for (const d of await fb.list('spaces/' + sid + '/inbox')) { try { await C.open(key, d.data.box, sid + '/inbox'); out.push('inbox'); } catch (e) {} }
  return out.sort(); }"""
DATA = "(async()=>{const g=(f,a)=>window.JRCLOUD.call(f,a||[]);const tk=(await g('verifyAdminPassword',[''])).token;const d=await g('getAllDataAdmin',[tk]);const e=await g('getExtraSettingsAdmin',[tk]).catch(()=>null);return JSON.stringify([d.students,d.records,d.levels||0,e])})()"
kof = lambda l: l.split('#k=')[1].split('&')[0]
with sync_playwright() as p:
    b = p.chromium.launch(); errs = []
    def ctx(google=None):
        c = b.new_context(viewport={'width': 1100, 'height': 900}); c.route(re.compile(r'https://.*'), route); c.grant_permissions(['clipboard-read', 'clipboard-write'], origin=ROOT)
        pg = c.new_page(); pg.set_default_timeout(20000); pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
        if google: pg.goto(APP); pg.evaluate("g=>localStorage.setItem('mock-google', JSON.stringify(g))", google); pg.goto(APP); pg.wait_for_selector('#jcG'); pg.click('#jcG'); pg.wait_for_selector('#jcNew')
        return pg
    def main(pg): pg.goto(APP + '?s=' + sid); pg.wait_for_selector('#recordForm'); pg.wait_for_timeout(900)
    def link_(pg): pg.goto(APP + '?s=' + sid + '&page=space'); pg.wait_for_selector('#jcCp'); return pg.evaluate("APP.stuLink")
    def data(pg): main(pg); return pg.evaluate(DATA)
    def form(pg, pw, np=''):
        pg.goto(APP + '?s=' + sid + '&page=space'); pg.wait_for_selector('#jcRot'); pg.click('#jcRot'); pg.wait_for_selector('#jcRotBak')
        with pg.expect_download() as dl: pg.click('#jcRotBak')
        pg.wait_for_selector('#jcRotOk:enabled'); pg.check('#jcRotOk'); pg.fill('#jcRotPw', pw); pg.fill('#jcRotNp', np); return dl.value
    def done(pg): pg.wait_for_selector('#jcRc', timeout=60000); r = pg.inner_text('#jcRc').strip(); pg.check('#jcOk'); pg.click('#jcGo'); pg.wait_for_selector('#jcRotCp'); return r
    def unlock(pg, pw): pg.goto(APP + '?s=' + sid); pg.wait_for_selector('#jcPw'); pg.fill('#jcPw', pw); pg.click('#jcGo'); pg.wait_for_selector('#recordForm'); pg.wait_for_timeout(700)
    def jump(pg, n):   # 화면을 거치지 않고 기록 넣기 (열쇠가 바뀌면 화면이 바뀌어 답이 오지 않음 → 3초)
        return late(pg, "([id,n])=>Promise.race([window.JRCLOUD.call('addRecord',[id,'2026-12-20',n,'10:00','모아뛰기']).then(r=>JSON.stringify(r)).catch(e=>'오류 '+e.message),new Promise(o=>setTimeout(()=>o('답 없음'),3000))])", [stu, n])
    def late(pg, js, arg):   # 열쇠가 바뀐 화면은 스스로 새로 열림 → '화면이 새로 열림'
        try: r = pg.evaluate(js, arg)
        except Exception as e: r = '화면이 새로 열림' if 'navigation' in str(e) else str(e)
        pg.wait_for_timeout(1500); return r
    def recs(d): return sorted(int(r['count']) for r in json.loads(d)[1])
    # ---- 준비: 선생님 둘 · 학생 40명 · 기록 700줄(조각 여러 개) ----
    t = ctx({'uid': 'teacher1', 'name': '김선생', 'email': 't1@example.com'})
    t.click('#jcNew'); t.fill('#jcFind', '햇살초등학교'); t.fill('#jcPw', PW); t.fill('#jcPw2', PW); t.check('#jcAg'); t.click('#jcMk'); t.wait_for_selector('#jcRc'); rc0 = t.inner_text('#jcRc').strip()
    t.check('#jcOk'); t.click('#jcGo'); t.wait_for_selector('.jc-setup'); sid = re.search(r's=([a-z0-9]+)', t.url).group(1)
    st = [['4-1-%d' % i, 4, 1, i, '학생%02d' % i, '', i] for i in range(1, 41)]
    rows = [['r%d' % i, '2026-12-01 09:00', '4-1-%d' % (i % 40 + 1), '2026-%02d-%02d' % (11 + i % 2, i % 27 + 1), 50 + i, 'approved' if i % 9 else 'pending', '09:00', '모아뛰기', '', ''] for i in range(700)]
    open('/tmp/rot.json', 'w').write(json.dumps({'app': 'jumpus-backup', 'v': 1, 'name': 'x', 'students': st, 'records': rows, 'levels': [['4-1-1', 0, 0, '2026-12-01'], ['4-1-2', 1, 0, '2026-12-02']], 'props': {}}))
    t.goto(APP + '?s=' + sid + '&page=space'); t.wait_for_selector('#jcBakPick'); t.set_input_files('#jcBakFile', '/tmp/rot.json'); t.wait_for_function("/넣었어요/.test(document.getElementById('jcBkM').textContent)", timeout=60000)
    t.evaluate("(async()=>{const tk=(await window.JRCLOUD.call('verifyAdminPassword',[''])).token;await window.JRCLOUD.call('setCameraSettings',[tk,{enabled:true,autoApprove:true,sens:10,url:''}])})()")
    t.click('#jcInvMk'); t.wait_for_selector('.jc-code'); code = t.inner_text('.jc-code').strip()
    t2 = ctx({'uid': 'teacher2', 'name': '이선생', 'email': 't2@example.com'}); t2.fill('#jcInv', code); t2.click('#jcJoin'); t2.wait_for_selector('#jcPw'); t2.fill('#jcPw', PW); t2.click('#jcGo'); t2.wait_for_selector('#recordForm')
    L1 = link_(t); s = ctx(); s.goto(L1); s.wait_for_selector('#recordForm'); s.wait_for_timeout(800); stu = s.evaluate("window.JRCLOUD.call('getAllStudentsPublic',[]).then(r=>r[0].id)")
    D0 = data(t); check('준비: 학생 40 · 기록 700 · 급수 2', len(json.loads(D0)[0]) == 40 and len(recs(D0)) == 700)
    check('예전 QR 열쇠로 지금은 풀림 (비교용)', len(s.evaluate(CRACK, [sid, kof(L1)])) >= 5, s.evaluate(CRACK, [sid, kof(L1)]))
    t2.goto(APP + '?s=' + sid + '&page=space'); t2.wait_for_selector('#jcCp'); check('주인 아닌 선생님: 단추 대신 안내', t2.locator('#jcRot').count() == 0 and '주인 선생님만' in t2.inner_text('body'))
    # ---- 1. 순서 지키기 · 틀린 비밀번호 ----
    t.goto(APP + '?s=' + sid + '&page=space'); t.wait_for_selector('#jcRot'); t.click('#jcRot'); t.wait_for_selector('#jcRotGo')
    check('백업 전에는 못 누름', t.is_disabled('#jcRotGo') and t.is_disabled('#jcRotOk'))
    t.locator('#jcRotBox').locator('xpath=..').screenshot(path='/tmp/rot_form.png')
    bk = json.load(open(form(t, 'wrong-pass').path())); check('백업 파일: 학생 40 · 기록 700', len(bk['students']) == 40 and len(bk['records']) == 700)
    before = dump(); t.click('#jcRotGo'); t.wait_for_function("/맞지 않아요/.test(document.getElementById('jcRotM').textContent)")
    check('틀린 비밀번호: 아무것도 안 바뀜', dump() == before)
    # ---- 2. 정상: 열어 둔 화면(학생 s · 선생님 t2)이 있는 채로 ----
    main(t2); main(s); s.wait_for_timeout(300); r = jump(s, 11); check('바꾸기 전 학생이 넣은 기록(대기)', '"ok":true' in r.replace(' ', ''), r[:80])
    form(t, PW); t.click('#jcRotGo'); rc1 = done(t); t.locator('#jcRotBox').locator('xpath=..').screenshot(path='/tmp/rot_done.png')
    L2 = link_(t); d = dump(); sp = d['spaces/' + sid]
    check('열쇠·쓰기표가 모두 새것', kof(L2) != kof(L1) and L2.split('&w=')[1] != L1.split('&w=')[1])
    check('예전 쓰기표는 지워짐 · 마무리 표시(prev) 없음', 'spaces/' + sid + '/keys/' + L1.split('&w=')[1] not in d and 'prev' not in sp and 'rcTodo' not in sp)
    check('예전 열쇠로 서버의 표를 하나도 못 풂', s.evaluate(CRACK, [sid, kof(L1)]) == [], s.evaluate(CRACK, [sid, kof(L1)]))
    r = late(t2, "([id])=>Promise.race([window.JRCLOUD.call('addRecord',[id,'2026-12-20',999,'10:00','모아뛰기']).then(r=>JSON.stringify(r)),new Promise(o=>setTimeout(()=>o('답 없음'),4000))])", [stu])
    check('열어 둔 다른 선생님 화면: 새 표를 덮어쓰지 않고 비밀번호 화면으로', r == '화면이 새로 열림' and t2.locator('#jcPw').count() == 1 and '열쇠가 바뀌었어요' in t2.inner_text('body'), r[:80])
    r = jump(s, 500); check('열어 둔 학생 화면: 못 넣고 QR 다시 찍기 · 이름 사라짐', r == '화면이 새로 열림' and 'QR이 바뀌었어요' in s.inner_text('body') and '학생01' not in s.content(), r[:80])
    s2 = ctx(); s2.goto(L1); s2.wait_for_selector('#jcG'); check('새 기기에서 예전 QR: 명단이 안 보임', 'QR이 바뀌었어요' in s2.inner_text('body') and '학생' + '01' not in s2.content())
    check('예전 열쇠를 이 기기에서 지움', s2.evaluate("localStorage.getItem('jumpus:stu:%s')" % sid) is None)
    j = s2.evaluate("([sid,h])=>{localStorage.setItem('jumpus:stu:'+sid,JSON.stringify({k:h[0],w:h[1]}));return import('/jumprope/cloud/js/bridge.js').then(m=>m.api(sid,{api:'rope_x_who',t:'x'}))}", [sid, [kof(L1), L1.split('&w=')[1]]]) if False else None
    w = s2.evaluate("async([sid,w])=>{const fb=await import('/jumprope/cloud/js/fb.js');await fb.signInAnon();try{await fb.add('spaces/'+sid+'/inbox',{box:{v:1,iv:'x',ct:'y'},n:10,src:'hand',st:'wait',w,t:fb.NOW});return 'ok'}catch(e){return e.code}}", [sid, L1.split('&w=')[1]]); check('예전 쓰기표로 직접 넣기도 막힘', w == 'permission-denied', w)
    D1 = data(t); A, B = json.loads(D0), json.loads(D1)
    check('명단·급수·설정이 그대로', A[0] == B[0] and A[2] == B[2] and A[3] == B[3]); check('기록 700 + 새 1건 모두 있음', recs(D1) == sorted(recs(D0) + [11]))
    unlock(t2, PW); check('다른 선생님: 같은 비밀번호로 다시 들어옴', t2.text_content('#statStudents').strip() == '40')
    s.goto(L2); s.wait_for_selector('#recordForm'); s.wait_for_timeout(800); r = jump(s, 12); check('새 QR: 학생이 다시 넣을 수 있음', '"ok":true' in r.replace(' ', ''), r[:80])
    t3 = ctx({'uid': 'teacher1', 'name': '김선생', 'email': 't1@example.com'}); t3.goto(APP + '?s=' + sid); t3.wait_for_selector('#jcPw'); t3.fill('#jcPw', rc0); t3.click('#jcGo'); t3.wait_for_function("/맞지 않아요/.test(document.getElementById('jcM').textContent)")
    check('예전 복구 코드는 안 됨', True); unlock(t3, rc1); check('새 복구 코드로 열림', t3.text_content('#statStudents').strip() == '40')
    # ---- 3. 도중에 끊김 ----
    def cut(pg, expr):   # 쓰기 요청 가운데 조건에 맞는 것을 끊음. expr(ops, 몇 번째) → 'drop'(안 감) | 'lost'(갔는데 답을 못 받음) | None
        st_ = {'n': 0, 'dead': False, 'hit': 0}
        def h(r):
            body = json.loads(r.request.post_data or '{}')
            if st_['dead']: return r.abort()
            if body.get('op') == 'write':
                st_['n'] += 1; a = expr(body['ops'], st_['n'])
                if a: st_['hit'] += 1
                if a == 'drop': st_['dead'] = True; return r.abort()
                if a == 'lost': r.fetch(); st_['dead'] = True; return r.abort()
                if a == 'lost1': r.fetch(); return r.abort()
            return r.continue_()
        pg.context.route('**/__fb', h); return st_
    flip = lambda ops: any(o[0] == 'update' and 'crypto' in o[2] for o in ops)
    stage = lambda ops: any(o[0] == 'set' and '/book/g' in o[1] and 'box' in o[2] for o in ops)
    def case(label, expr, changed, wait_err=True):
        global ok
        Db = data(t); Lb = link_(t); form(t, PW); c = cut(t, expr); t.click('#jcRotGo')
        if wait_err == 'any': t.wait_for_selector('#jcRc, #jcRotM .jc-err', timeout=60000)
        elif wait_err: t.wait_for_function("document.querySelector('#jcRotM .jc-err')", timeout=60000)
        else: t.wait_for_selector('#jcRc', timeout=60000)
        t.context.unroute('**/__fb'); mid = dump()['spaces/' + sid]
        # 화면을 닫았다가 다시 엶
        t.goto(APP + '?s=' + sid); t.wait_for_selector('#recordForm, #jcPw')
        if t.locator('#jcPw').count(): unlock(t, PW)
        Da = data(t); La = link_(t)
        check(label + ': 기록·명단이 모두 그대로', Da == Db and c['hit'] >= 1, (len(recs(Db)), len(recs(Da)), c['hit']))
        check(label + (': 새 QR로 바뀜' if changed else ': 예전 QR 그대로 쓸 수 있음'), (kof(La) != kof(Lb)) == changed)
        d = dump(); check(label + ': 마무리까지 끝남', 'prev' not in d['spaces/' + sid] and (not changed or s.evaluate(CRACK, [sid, kof(Lb)]) == []))
        return mid
    case('사본 만드는 중 끊김', lambda ops, n: 'drop' if stage(ops) else None, False)
    case('바꾸기 직전 끊김', lambda ops, n: 'drop' if flip(ops) else None, False)
    case('바꾸는 순간 답을 못 받고 끊김', lambda ops, n: 'lost' if flip(ops) else None, True)
    case('바꾸기 답만 못 받음 (연결은 살아 있음)', lambda ops, n: 'lost1' if flip(ops) else None, True, False)
    seen = {'f': 0}
    def after(ops, n):
        if flip(ops): seen['f'] = 1; return None
        return 'drop' if seen['f'] else None
    m = case('바꾼 뒤 마무리 전에 끊김', after, True, 'any')
    check('  (끊긴 때는 마무리 표시가 남아 있었음)', 'prev' in m)
    # 마무리 전에 끊긴 것을 다른 선생님이 이어서
    Db = data(t); Lb = link_(t); form(t, PW); seen['f'] = 0; cut(t, after); t.click('#jcRotGo'); t.wait_for_selector('#jcRc, #jcRotM .jc-err', timeout=60000)
    unlock(t2, PW); d = dump(); check('다른 선생님이 열어도 마무리를 이어서 함', 'prev' not in d['spaces/' + sid] and s.evaluate(CRACK, [sid, kof(Lb)]) == [])
    t.context.unroute('**/__fb'); check('  기록 그대로', data(t) == Db)
    t.goto(APP + '?s=' + sid + '&page=space'); t.wait_for_selector('#jcQm .jc-warn'); check('복구 코드를 못 적었으면 다시 만들라고 안내', '복구 코드를 새로' in t.inner_text('#jcQm'))
    # ---- 4. 바꾸는 바로 그때 학생·다른 선생님이 넣음 ----
    L4 = link_(t); s.goto(L4); s.wait_for_selector('#recordForm'); s.wait_for_timeout(800); main(t2); Db = data(t); form(t, PW)
    done_ = {'x': 0}; hold = []
    def race(r):
        body = json.loads(r.request.post_data or '{}')
        if body.get('op') == 'write' and flip(body['ops']) and not done_['x']: done_['x'] = 1; hold.append(r); return
        return r.continue_()
    t.context.route('**/__fb', race); t.click('#jcRotGo')
    for _ in range(200):
        if hold: break
        t.wait_for_timeout(100)
    r1 = jump(s, 21); r2 = t2.evaluate("([id])=>window.JRCLOUD.call('addRecord',[id,'2026-12-20',22,'10:00','모아뛰기']).then(r=>JSON.stringify(r))", [stu]); hold[0].continue_()
    done(t); t.context.unroute('**/__fb'); Da = data(t)
    check('바꾸는 순간 학생(21)·다른 선생님(22)이 넣은 기록도 남음', recs(Da) == sorted(recs(Db) + [21, 22]), (r1[:40], r2[:40], len(recs(Db)), len(recs(Da))))
    # ---- 5. 새 비밀번호도 함께 ----
    form(t, PW, 'moon-2027!'); t.click('#jcRotGo'); done(t); t2.goto(APP + '?s=' + sid); t2.wait_for_selector('#jcPw'); t2.fill('#jcPw', PW); t2.click('#jcGo'); t2.wait_for_function("/맞지 않아요/.test(document.getElementById('jcM').textContent)")
    unlock(t2, 'moon-2027!'); check('비밀번호까지 바꾸면 새 비밀번호로만 열림', data(t2) == data(t))
    bk = [k for k in dump() if k.startswith('spaces/' + sid + '/book/')]; check('여러 번 바꿔도 문서가 쌓이지 않음', len(bk) <= 2 * len([k for k in bk if (dump()[k]).get('box')]) + 1, len(bk))
    # ---- 6. 현황판 '보내지 않기'(2.18.0)가 점퍼스 3에서도: 보낼 때 빠지고, 새 QR 뒤에도 남고, 학생이 읽는 설정에는 없음 ----
    main(t); t.evaluate('''(async()=>{const g=(f,a)=>window.JRCLOUD.call(f,a||[]);const tk=(await g('verifyAdminPassword',[''])).token;await g('setAppSettings',[tk,{approvalOn:true}]);const h=[await NAT.hideId('4-1-1')];
      await g('setExtraSettings',[tk,{natHide:h,nat:{on:true,key:'cloud-nathide-key-0001',name:'햇살초등학교',showName:true,shell:'cloud:'+APP.shellUrl}}]);const d=await g('getAllDataAdmin',[tk]);const today=d.records.length&&new Date(Date.now()+9*36e5).toISOString().slice(0,10);
      for(const id of ['4-1-1','4-1-2']) await g('addRecord',[id,today,50,'10:00','모아뛰기']);for(const r of (await g('getAllDataAdmin',[tk])).records)if(r.status==='pending'&&r.date===today)await g('updateRecordAdmin',[tk,r.recordId,r.count,'approved',r.type]);})()''')
    form(t, 'moon-2027!'); t.click('#jcRotGo'); done(t); main(t); sent = []
    t.context.on('request', lambda r: sent.append(r.post_data or '') if 'script.google' in r.url and r.method == 'POST' else None)
    rr = t.evaluate("window.JRCLOUD.call('natReportToday',['t'])"); rep = [json.loads(x)['args'][0] for x in sent if '"report"' in x]
    check('점퍼스 3: 보내지 않기로 고른 학생은 빼고 보냄 (새 QR 뒤에도)', bool(rep) and len(rep[-1]['days'][0]['students']) == 1 and len(rep[-1]['hide']) == 1 and rep[-1]['registered'] == 39, rr)
    s.goto(link_(t)); s.wait_for_selector('#recordForm'); s.wait_for_timeout(800); x = s.evaluate("window.JRCLOUD.call('getExtraSettings',[]).then(r=>JSON.stringify(r))"); check('학생 기기가 읽는 설정에는 그 표시가 없음', 'natHide' not in x and 'cloud-nathide' not in x and 'nat' in x)
    # ---- 7. 새 QR 뒤 점프 Live 학생 방: 이름(공간 열쇠로 잠금)이 두 기기에서 보임 ----
    s3 = ctx(); s3.goto(link_(t)); s3.wait_for_selector('#recordForm'); s3.wait_for_timeout(800)
    T = "id=>window.JRCLOUD.call('issueCameraToken',[id,'모아뛰기']).then(r=>new URL(r.url).searchParams.get('t'))"; k1, k2 = s.evaluate(T, '4-1-1'), s3.evaluate(T, '4-1-2')
    rm = s.evaluate("t=>window.JRCLOUD.call('liteStuOpen',[t,{mode:'all'}])", k1); s3.evaluate("([t,c])=>window.JRCLOUD.call('liteStuJoin',[t,c])", [k2, rm['code']])
    bd = [json.dumps(x.evaluate("r=>window.JRCLOUD.call('liteStuBoard',[r])", rm['room']), ensure_ascii=False) for x in (s, s3)]; check('새 QR 뒤 점프 Live 방: 두 기기에서 서로 이름이 보임', all('학생01' in x and '학생02' in x for x in bd))
    check('JS 에러 없음', not errs, errs[:3])
print('결과:', '모두 통과' if ok else '실패 있음')
