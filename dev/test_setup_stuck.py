# 첫 설정 도우미가 멈추지 않는지 (2.18.3): node devserver.js 띄운 뒤 python3 test_setup_stuck.py
# 전국 현황판이 답하지 않음 · 단계 저장이 답하지 않음 · 칸을 비움 · 주소가 바뀐 시트
from playwright.sync_api import sync_playwright
import urllib.parse, json, urllib.request, re, os, time
EXEC='http://localhost:8890/exec'; CH=os.environ.get('CH',''); A='http://localhost:8890/jumprope/'+CH+'?s='+urllib.parse.quote(EXEC,safe='')
V=os.path.dirname(os.path.abspath(__file__))+'/vendor/'
def rpc(fn,*a): return json.loads(urllib.request.urlopen(urllib.request.Request(EXEC,data=json.dumps({'fn':fn,'args':list(a)}).encode())).read()).get('result')
tok=rpc('verifyAdminPassword','1234')['token']; ok=True
def check(l,c,x=''):
    global ok; ok=ok and bool(c); print(('✔' if c else '✘'),l,x)
def route(r):
    u=r.request.url
    if 'chart.js' in u: return r.fulfill(path=V+'chart.umd.js',content_type='application/javascript')
    if 'qrcode' in u: return r.fulfill(path=V+'qrcode.js',content_type='application/javascript')
    return r.fulfill(body='',content_type='text/css')
now=lambda g:(g.text_content('.jc-steps li.now') or '').strip() if g.locator('.jc-steps li.now').count() else ''
with sync_playwright() as p:
    b=p.chromium.launch(); c=b.new_context(viewport={'width':390,'height':800},is_mobile=True,has_touch=True); c.route(re.compile(r'https://(cdn\.jsdelivr\.net|fonts\.).*'),route); g=c.new_page(); errs=[]; g.on('pageerror',lambda e:errs.append(str(e)))
    rpc('setAppSettings',tok,{'approvalOn':True}); S=A+'&page=setup&token='+urllib.parse.quote(tok)+'&step='
    held=[]
    g.route('**/collector*',lambda r: held.append(r) if r.request.method=='POST' else r.continue_())   # 현황판이 영영 답하지 않음
    g.goto(S+'6'); g.wait_for_timeout(3000); check('6단계',now(g).startswith('6'),now(g))
    g.click('#jcNext'); g.wait_for_timeout(400); check('학교 이름이 비면 그 칸을 알려 줌', ('이름' in g.text_content('#jcSm')) and g.evaluate("getComputedStyle(jcNm).borderColor")!=g.evaluate("getComputedStyle(jcTn).borderColor"), g.text_content('#jcSm'))
    g.fill('#jcNm','햇살초등학교'); g.fill('#jcTn','김선생'); t0=time.time(); g.click('#jcNext')
    try: g.wait_for_function("(document.querySelector('.jc-steps li.now')||{}).textContent?.startsWith('7')",timeout=9000); check('현황판이 답하지 않아도 끝으로 넘어감',True,f'{time.time()-t0:.1f}초')
    except Exception: check('현황판이 답하지 않아도 끝으로 넘어감',False,now(g)+' / '+(g.text_content('#jcNext') or ''))
    ex=rpc('getExtraSettingsAdmin',tok) or {}; check('참여 설정은 저장됨',(ex.get('nat') or {}).get('on') is True)
    # 단계 저장이 답하지 않음 (5 → 6)
    rpc('setExtraSettings',tok,{'nat':None,'setup':'5'})
    def slow(r):
        d=r.request.post_data or ''
        return held.append(r) if 'setExtraSettings' in d and '"setup"' in d else r.continue_()
    g.route('**/exec',slow); g.goto(S+'5'); g.wait_for_timeout(2500); g.click('#jcNext'); g.wait_for_timeout(300); check('누르면 바로 반응', g.is_disabled('#jcNext') if g.locator('#jcNext').count() else True)
    try: g.wait_for_function("(document.querySelector('.jc-steps li.now')||{}).textContent?.startsWith('6')",timeout=12000); check('저장이 늦어도 6단계로',True)
    except Exception: check('저장이 늦어도 6단계로',False,now(g))
    g.unroute('**/exec')
    # 주소가 바뀐 시트: 막다른 길이 아님
    rpc('setExtraSettings',tok,{'nat':{'on':True,'key':'stucktestkey0123456789','name':'햇살초등학교','showName':True,'shell':'다른배포번호'}}); g.goto(S+'6'); g.wait_for_timeout(3000); g.fill('#jcTn','김선생'); g.click('#jcNext'); g.wait_for_timeout(500)
    check('주소가 바뀐 시트: 넘어가는 길을 알려 줌','나중에 하기' in g.text_content('#jcSm') and g.is_enabled('#jcSkip'),g.text_content('#jcSm')); g.click('#jcSkip'); g.wait_for_timeout(3500); check('나중에 하기로 넘어감',now(g).startswith('7'),now(g))
    check('오류 없음',not errs,errs[:2])
print('결과:','모두 통과' if ok else '실패 있음')
