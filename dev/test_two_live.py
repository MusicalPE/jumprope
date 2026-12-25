# 점프 Live: 태블릿 한 대로 두 명 (판정기 1.7.0 — 번호를 고르면 혼자·둘이를 물어봄). 큰 화면에 두 칸 · 보스 잡기에 동물 둘 · 시트에 두 명 저장
#   devserver(8890, SEED=1) · http.server 8891 띄운 뒤 python3 test_two_live.py [화면 저장 폴더]
from playwright.sync_api import sync_playwright
import re,json,sys,urllib.request
sys.path.insert(0,'/home/claude/promo')
R='http://localhost:8891'; SH='https://script.google.com/macros/s/TEST/exec'; SHOT=sys.argv[1] if len(sys.argv)>1 else ''; bad=[]; saved=[]
def check(l,c,x=''):
    print(('✔ ' if c else '✘ ')+l,'' if c else str(x)[:500],flush=True)
    if not c: bad.append(l)
def route(r):
    u=r.request.url
    if u.startswith(SH):
        b=r.request.post_data or '{}'; o=urllib.request.urlopen(urllib.request.Request('http://localhost:8890/exec',data=b.encode(),headers={'Content-Type':'text/plain'})).read()
        if '"addLiveRecordsAdmin"' in b: saved.append((json.loads(b)['args'],json.loads(o)))
        return r.fulfill(body=o,content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
    return r.fulfill(body='',content_type='application/javascript' if '.js' in u else 'text/css')
def judge(r):
    h=urllib.request.urlopen(r.request.url).read().decode(); i=h.rindex('</script>')
    r.fulfill(body=h[:i]+';window.__t={linkInit,liveInit,det,LIVE,TWO,setTwo,get running(){return running}};'+h[i:],content_type='text/html')
with sync_playwright() as p:
    b=p.chromium.launch(); errs=[]; al=[]
    def ctx(w,h):
        c=b.new_context(viewport={'width':w,'height':h},screen={'width':w,'height':h}); c.route(re.compile(r'^https://.*'),route); c.route(re.compile(r'^http://localhost:8891/jumpropelive/\?room=.*'),judge)
        g=c.new_page(); g.on('pageerror',lambda e:errs.append(str(e))); g.on('dialog',lambda d:(al.append(d.message),d.accept())); return g
    m=ctx(1366,820); m.goto(R+'/jumpropelive/monitor.html?lite=1&s='+SH); m.wait_for_selector('#pwRow',state='visible'); m.fill('#inPw','1234'); m.keyboard.press('Enter')
    try: m.wait_for_function("document.getElementById('clsChips').children.length>0",timeout=8000)
    except Exception: m.click('#pwRow button'); m.wait_for_function("document.getElementById('clsChips').children.length>0",timeout=8000)
    chip=m.locator('#clsChips .chip:has-text("6학년")'); 
    if 'on' not in chip.get_attribute('class').split(): chip.click()
    o=m.locator('#clsChips .chip:has-text("5학년")')
    if 'on' in o.get_attribute('class').split(): o.click()
    m.wait_for_timeout(300); m.click('#btnOpen'); m.wait_for_timeout(2500); url=m.inner_text('#qrUrl').strip().replace('https://musicalpe.github.io',R); m.evaluate("document.getElementById('qr').hidden=true")
    def enter(w,h,n):
        g=ctx(w,h); g.goto(url); g.evaluate("document.getElementById('cover').remove(); __t.linkInit().then(__t.liveInit)"); g.wait_for_selector('#pickModal.on',timeout=15000); g.wait_for_selector('#pkGrid button:text-is("%s")'%n); g.click('#pkGrid button:text-is("%s")'%n); g.wait_for_timeout(500); return g
    ph=enter(390,844,'3'); check('휴대폰: 묻지 않고 바로 들어감',ph.locator('#askTwo.on').count()==0 and '3번' in ph.inner_text('#livePill'),ph.inner_text('#livePill'))
    t=enter(1366,768,'1'); check('태블릿·웨일북: 번호를 고르면 혼자·둘이를 물어봄',t.is_visible('#askTwo'))
    if SHOT: t.screenshot(path=SHOT+'/ask_two.png')
    t.click('#ask1'); t.wait_for_timeout(300); check('혼자 뛰기: 1인 그대로',not t.is_visible('#askTwo') and not t.evaluate('__t.TWO.on'))
    t.click('#livePill u'); t.wait_for_selector('#pickModal.on'); t.click('#pkGrid button:text-is("1")'); t.wait_for_selector('#askTwo.on'); t.click('#ask2'); t.wait_for_selector('#pickModal.on'); t.wait_for_timeout(1200)
    check('둘이 뛰기: 오른쪽 친구 번호를 이어서 고름 · 내 번호는 못 고름','오른쪽 친구 번호' in t.inner_text('#pkTitle') and t.is_disabled('#pkGrid button:text-is("1")'),t.inner_text('#pkTitle'))
    t.click('#pkGrid button:text-is("2")'); t.wait_for_timeout(700); pl=' '.join(t.inner_text('#livePill').split()); check('연결 문구에 두 사람','왼쪽 6학년 1반 1번' in pl and '오른쪽 6학년 1반 2번' in pl,t.inner_text('#livePill'))
    if SHOT: t.screenshot(path=SHOT+'/two_on.png')
    m.wait_for_timeout(7000); cl=lambda k:m.get_attribute('[data-k="6-1-%d"]'%k,'class'); check('큰 화면: 한 기기의 두 명 + 휴대폰 = 세 칸 들어옴',all('s-none' not in cl(k) for k in (1,2,3)),[cl(k) for k in (1,2,3)])
    m.evaluate("document.getElementById('btnBoss').click()"); m.wait_for_timeout(700); m.click('#plGo'); m.wait_for_function("PLAYX.S.ctl.ph==='go'",timeout=20000)
    for g in (t,ph): g.wait_for_function("__t.running",timeout=30000)
    t.evaluate("__t.det.count=40; __t.TWO.a.count=40; __t.TWO.b.count=25"); ph.evaluate("__t.det.count=12"); m.wait_for_timeout(8000)
    top=m.inner_text('#play'); pets=m.locator('#play .pl-pet').count(); check('보스 잡기: 동물 셋 · 두 명 횟수가 따로 (40 · 25 · 12)',pets==3 and all(x in top for x in ('40회','25회','12회')),(pets,top[-200:]))
    if SHOT: m.screenshot(path=SHOT+'/two_boss.png')
    m.click('#plEnd') if m.locator('#plEnd').count() else m.evaluate("[...document.querySelectorAll('#play button')].find(b=>b.textContent.trim()==='끝').click()")
    m.wait_for_timeout(500)
    if m.evaluate("PLAYX.S.ctl.ph")=='go': m.evaluate("[...document.querySelectorAll('#play button')].find(b=>b.textContent.trim()==='끝').click()")
    m.wait_for_function("document.getElementById('resModal').classList.contains('on')",timeout=60000); m.wait_for_timeout(2500); rec=json.dumps(saved[-1][0],ensure_ascii=False) if saved else ''
    check('결과: 두 명 기록이 각자 시트에 저장',saved and saved[-1][1].get('ok') and '40' in rec and '25' in rec and '12' in rec,saved[-1:] or '저장 없음'); print('   ',rec[:300])
    # 고르는 중에 시작
    m.evaluate("document.getElementById('resModal').classList.remove('on')")
    if m.is_visible('#plBack'): m.click('#plBack')
    for g in (t,ph):
        if g.locator('#saveModal.on').count(): g.evaluate("document.getElementById('saveModal').classList.remove('on')")
    t.evaluate("__t.setTwo(false)"); t.wait_for_timeout(500); t.click('#livePill u'); t.wait_for_selector('#pickModal.on'); t.click('#pkGrid button:text-is("1")'); t.wait_for_selector('#askTwo.on'); t.click('#ask2'); t.wait_for_selector('#pickModal.on'); t.wait_for_timeout(800)
    m.wait_for_timeout(600); m.click('#btnGo'); t.wait_for_function("__t.LIVE.cdTimer||__t.running",timeout=30000); t.wait_for_timeout(400)
    check('친구를 고르는 중에 시작하면: 창이 닫히고 혼자 뛰기로',t.locator('#pickModal.on').count()==0 and not t.evaluate('__t.TWO.on'))
    check('화면 오류 없음',not errs,errs[:4])
print('결과:','모두 통과' if not bad else '실패 '+str(len(bad)))
