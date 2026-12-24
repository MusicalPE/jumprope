# 점프 Live 1.9.0 새 놀이(보스 잡기·함께 만들기·줄다리기·우리 반 도감) 시험 — (cd /home/claude && python3 -m http.server 8891) 띄운 뒤 python3 test_play_live.py [화면 저장 폴더] (6분쯤)
from playwright.sync_api import sync_playwright
import re,sys,tempfile
S=(sys.argv[1] if len(sys.argv)>1 else tempfile.mkdtemp())+'/'
ok=True
def check(l,c,x=''):
    global ok; ok=ok and bool(c); print(('✔' if c else '✘'),l,'' if c else x,flush=True)
with sync_playwright() as p:
    b=p.chromium.launch(); c=b.new_context(viewport={'width':1600,'height':900})
    c.route(re.compile(r'^https://.*'), lambda r: r.fulfill(body='',content_type='text/css'))
    m=c.new_page(); errs=[]; bad=[]; dl=[]
    m.on('pageerror',lambda e:errs.append(str(e))); m.on('dialog',lambda d:(dl.append(d.message),d.accept())); m.on('response',lambda r:bad.append(r.url) if r.status>=400 and 'favicon' not in r.url else None)
    G=lambda s:m.evaluate('(()=>{const P=PLAYT.m.peek(),G=P.G,U=P.U;return '+s+'})()')
    def closeres():
        for _ in range(3):
            if m.evaluate("document.getElementById('resModal').classList.contains('on')"): m.evaluate("document.getElementById('btnResClose').click()"); m.wait_for_timeout(250)
    m.goto('http://localhost:8891/jumpropelive/monitor.html?demo=1'); m.wait_for_timeout(1200)
    m.fill('#inMax','24'); m.click('#btnOpen'); m.wait_for_timeout(5000); m.evaluate("document.getElementById('qr').hidden=true")
    check('새 놀이 그림은 열기 전에 안 받음', m.evaluate("performance.getEntriesByType('resource').filter(e=>/img\\/play/.test(e.name)).length")==0)
    for kind,btn in (('boss','btnBoss'),('build','btnBuild')):
        m.select_option('#gameSel',btn); m.wait_for_timeout(1200)
        check(kind+': 메뉴에서 열림 · 동물이 들어온 학생만큼', m.locator('#play').is_visible() and G('document.querySelectorAll("#play .pl-pet").length')>=20, G('document.querySelectorAll("#play .pl-pet").length'))
        check(kind+': 무엇이 나올지 미리 안 보임', m.locator('#plRow .pl-m').all_inner_texts()==['?']*(5 if kind=='boss' else 4))
        m.screenshot(path=S+kind+'_idle.png')
        m.click('#plLv [data-l="0.7"]'); G('P.force(1)'); m.click('#plGo'); m.wait_for_timeout(5600+5000)
        check(kind+': 첫 번째가 나타남', G('G.show')>=0 and G('G.L.length')==(5 if kind=='boss' else 4))
        check(kind+': 드문 것은 맨 끝에만', G('G.L.map(x=>x.rare)')==[False]*(4 if kind=='boss' else 3)+[True])
        check(kind+': 목표가 인원에 맞춤 (첫 번째 = 인원×몫×0.7)', G('G.L[0].full')==round(G('P.G&&document.querySelectorAll("#play .pl-pet").length')*(20 if kind=='boss' else 30)*.7/10)*10, G('G.L[0].full'))
        m.screenshot(path=S+kind+'_run.png')
        m.wait_for_function("PLAYT.m.peek().G.i>=2",timeout=170000); m.wait_for_timeout(1500); m.screenshot(path=S+kind+'_mid.png')
        rest=G('G.phase')
        # 남은 양을 줄여 마지막(드문 것)까지 빨리 감
        G('G.L.forEach((x,i)=>{ if(i>G.i) x.full=60; })'); 
        m.wait_for_function("PLAYT.m.peek().G.i>=%d||PLAYT.m.peek().G.phase=='done'"%(4 if kind=='boss' else 3),timeout=170000); m.wait_for_timeout(1700); m.screenshot(path=S+kind+'_rare.png')
        m.wait_for_function("PLAYT.m.peek().G.phase=='done'",timeout=170000); m.wait_for_timeout(1200); m.screenshot(path=S+kind+'_done.png')
        n=G('G.i'); check(kind+': 끝 문구 · 격려 · 아군이 끝낸 수만큼', str(n) in m.inner_text('#plMsg') and m.locator('#plCh .cheer').count()==1 and m.locator('#play .pl-ally').count()==n, (n,m.locator('#play .pl-ally').count(),m.inner_text('#plMsg')))
        check(kind+': 도감에 끝낸 것만 1번씩', G('Object.entries(P.BOOK.n).filter(([k,v])=>G.L.some(x=>x.k===k)&&v===1).length')==n, G('P.BOOK'))
        m.wait_for_timeout(4200); on=m.evaluate("document.getElementById('resModal').classList.contains('on')"); check(kind+': 4초 뒤 결과 창에 횟수', on and m.evaluate("(()=>{const t=document.getElementById('resModal').innerText;return /\\d+/.test(t)})()"))
        closeres()
    m.click('#plDex'); m.wait_for_timeout(600); check('도감: 모은 수 / 전체 42', re.search(r'\d+ / 42$',m.inner_text('#plBN')) and m.locator('#plBook .no').count()>10, m.inner_text('#plBN')); m.screenshot(path=S+'dex.png'); m.click('#plBC')
    m.click('#plBack'); m.wait_for_timeout(300); check('닫으면 메인 화면', not m.locator('#play').is_visible())
    r=G('(()=>{let k=0;P.force(0);for(let i=0;i<4000;i++) if(P.draw("build").slice(-1)[0].rare) k++;return k/4000})()'); check('드문 것 확률 15% 안팎', .12<r<.18, r)
    # 줄다리기
    m.select_option('#gameSel','btnTug'); m.wait_for_timeout(700); m.click('#plRt [data-d="30"]'); m.screenshot(path=S+'tug_idle.png')
    check('줄다리기: 두 팀 · 팀 나누기 단추', m.locator('#plTeam').is_visible() and m.locator('#play .pl-pet.r').count()>0)
    m.click('#plTeam'); m.wait_for_timeout(300); m.click('#tmDlg [data-n="3"]'); m.wait_for_timeout(200); m.evaluate("[...document.querySelectorAll('#tmDlg button')].find(b=>/완료|닫기|다 됐/.test(b.textContent)).click()"); m.wait_for_timeout(400)
    check('줄다리기: 3팀으로 나눠도 두 팀으로 되돌림', m.evaluate("PLAYT.m.peek().U.w.length")==2 and any('두 팀' in d for d in dl), dl)
    rounds=0
    while rounds<8:
        rounds+=1; m.click('#plGo'); m.wait_for_timeout(5600+4000)
        if rounds==1: m.screenshot(path=S+'tug_run.png'); check('줄다리기: 평균이 오름', float(re.search(r'[\d.]+',m.locator('#play .pl-sc.l span').inner_text()).group())>0)
        m.wait_for_function("PLAYT.m.peek().G.phase!='run'",timeout=60000); m.wait_for_timeout(800)
        w=G('U.w'); print('   판',rounds,w)
        if G('G.phase')=='done': break
        if rounds==1: m.wait_for_timeout(4500); check('줄다리기: 판 사이에는 결과 창 안 뜸', not m.evaluate("document.getElementById('resModal').classList.contains('on')")); m.screenshot(path=S+'tug_between.png')
    check('줄다리기: 두 판 먼저 이기면 우승', max(w)==2 and '우승' in m.inner_text('#plMsg'), w); m.screenshot(path=S+'tug_done.png')
    m.wait_for_timeout(4500); check('줄다리기: 결과 창은 모든 판 합계', m.evaluate("document.getElementById('resModal').classList.contains('on')") and str(G('Math.max(...Object.values(U.tot))')) in m.inner_text('#resModal')); m.screenshot(path=S+'tug_result.png')
    closeres(); m.click('#plBack'); m.wait_for_timeout(300)
    # 중간에 끝내기 → 도감 안 올라감 · 휴대폰 크기
    m.set_viewport_size({'width':390,'height':844}); m.evaluate("document.getElementById('btnBoss').click()"); m.wait_for_timeout(700); m.click('#plGo'); m.wait_for_timeout(9500); m.screenshot(path=S+"boss_m.png"); check("휴대폰: 동그라미·닫기 단추가 안 잘림", m.evaluate("[...document.querySelectorAll(\"#plRow .pl-m,#plBack\")].every(e=>{const r=e.getBoundingClientRect();return r.right<=380&&r.width>20})"))
    check('휴대폰: 옆으로 안 넘침', m.evaluate("document.documentElement.scrollWidth")<=391)
    m.click('#plEnd'); m.wait_for_timeout(300); m.click('#plEnd'); m.wait_for_function("PLAYT.m.peek().G.phase=='done'",timeout=20000); check('중간에 끝내도 마무리됨', m.locator('#plCh .cheer').count()==1); m.wait_for_timeout(4500); closeres(); m.click('#plBack'); m.set_viewport_size({'width':1600,'height':900})
    m.evaluate("document.getElementById('btnBoss').click()"); m.wait_for_timeout(300); m.evaluate("document.getElementById('btnRace').click()"); m.wait_for_timeout(300); check('다른 놀이로 바로 바꿔도 겹치지 않음', m.locator('#race').is_visible() and not m.locator('#play').is_visible()); m.click('#rcBack')
    check('못 받은 파일 없음', not bad, bad[:4]); check('스크립트 오류 없음', not errs, errs[:3])
print('결과:', '모두 통과' if ok else '실패 있음')
