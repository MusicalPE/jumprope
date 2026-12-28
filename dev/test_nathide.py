# 전국 현황판 학생별 '보내지 않기' (2.18.0 · 껍데기 14판 · 수집기 26판) — SEED=1 node devserver.js 를 켠 상태에서
from playwright.sync_api import sync_playwright
import urllib.parse, json, urllib.request, re, os
H='http://localhost:8890'; EXEC=H+'/exec'; V=os.path.dirname(os.path.abspath(__file__))+'/vendor/'
APPU=H+'/jumprope/?s='+urllib.parse.quote(EXEC, safe='')
ok=True
def check(l,c,x=''):
    global ok; ok=ok and bool(c); print(('✔' if c else '✘'),l,x)
def post(u,fn,args): return json.loads(urllib.request.urlopen(urllib.request.Request(u,data=json.dumps({'fn':fn,'args':args}).encode(),method='POST')).read())
def col(q): return json.loads(urllib.request.urlopen(H+'/collector?'+q).read())['result']
def state(): return json.loads(urllib.request.urlopen(H+'/__col/state').read())
def route(r):
    u=r.request.url
    if 'chart.js' in u: return r.fulfill(path=V+'chart.umd.js',content_type='application/javascript')
    if 'qrcode' in u: return r.fulfill(path=V+'qrcode.js',content_type='application/javascript')
    return r.fulfill(body='',content_type='text/css')
urllib.request.urlopen(urllib.request.Request(H+'/__col/seed',data=b'{}',method='POST')).read()
with sync_playwright() as p:
    b=p.chromium.launch(); c=b.new_context(viewport={'width':1150,'height':1000}); c.route(re.compile(r'https://.*'),route)
    pg=c.new_page(); pg.set_default_timeout(15000); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('dialog',lambda d:d.accept())
    tk=post(EXEC,'verifyAdminPassword',['1234'])['result']['token']
    al=post(EXEC,'getAllDataAdmin',[tk])['result']; st=[s for s in al['students'] if str(s['number'])!='0']; A,B=st[0],st[1]
    today=col('')['today']; m=today[:7]; pm=col('api=hall')['list'][0]
    post(EXEC,'setAppSettings',[tk,{'approvalOn':True}])
    key='test-nathide-key-000001'
    post(EXEC,'setExtraSettings',[tk,{'nat':{'on':True,'key':key,'name':'구름초등학교','showName':True}}])
    for s,n in((A,111),(B,222)):
        post(EXEC,'addRecord',[s['id'],today,n,'10:00','모아뛰기'])
        post(EXEC,'addRecord',[s['id'],pm+'-15',n*10,'10:00','모아뛰기'])
    for r in post(EXEC,'getAllDataAdmin',[tk])['result']['records']:
        if r['status']=='pending': post(EXEC,'updateRecordAdmin',[tk,r['recordId'],r['count'],'approved',r.get('type','')])
    ad=APPU+'&page=admin&token='+tk
    pg.goto(ad); pg.wait_for_selector('#adminNav'); pg.click('#adminNav button[data-tab="national"]'); pg.wait_for_function("document.querySelectorAll('#natHideList input').length>0"); pg.click('#natSyncBtn'); pg.wait_for_function("/보냈어요/.test(document.getElementById('natMsg').textContent)")
    pid=pg.evaluate("NAT.publicId('%s')"%key); sk=lambda s: pg.evaluate("id=>NAT.sha('jr-student|%s|'+id).then(h=>h.slice(0,10))"%key,str(s['id'])); ka,kb=sk(A),sk(B)
    def rows(): return [r for r in state()['daily'][1:] if str(r[0])==pid]
    def keys():
        out={}
        for d in rows(): out[str(d[1])[:10]]=[x[0] for x in json.loads(d[5] or '[]')]
        return out
    # 예전 달(석 달 전) 기록도 있는 것처럼 — 수집기는 이번 달·지난 달만 받으므로 시트에 직접
    k0=keys(); check('보내기 전 상태: 두 학생 모두 현황판에 있음', any(ka in v for v in k0.values()) and any(kb in v for v in k0.values()), len(k0))
    s0=col('api=school&pid=%s&month=%s'%(pid,m)); h0=col('api=hall&month='+pm)
    mask=pg.evaluate("n=>NAT.mask(n)",A['name']); tot0=s0['school']['total']; reg0=s0['school']['registered']
    # ---- 보내지 않기 ----
    pg.select_option('#natHideCls', label='%s학년 %s반'%(A['grade'],A['cls'])); check('바꾼 것이 없으면 저장 안 눌림', pg.is_disabled('#natHideSave'))
    pg.check('#natHideList input[value="%s"]'%A['id']); pg.locator('#natHideCard').screenshot(path='/tmp/nathide.png'); pg.click('#natHideSave')
    pg.wait_for_function("/지웠어요|확인하지 못/.test(document.getElementById('natHideMsg').textContent)"); check('저장 안내', '지웠어요' in pg.text_content('#natHideMsg'), pg.text_content('#natHideMsg'))
    k1=keys(); check('현황판 자료(모든 날)에서 그 학생만 사라짐', not any(ka in v for v in k1.values()) and any(kb in v for v in k1.values()))
    s1=col('api=school&pid=%s&month=%s'%(pid,m)); check('현황판에 바로 반영: 학교 합계 · 등록 학생 수에서 빠짐', s1['school']['total']<=tot0-111 and s1['school']['registered']==reg0-1,(tot0,s1['school']['total'],reg0,s1['school']['registered']))
    h1=col('api=hall&month='+pm); f=lambda h:[x for x in h['month']['schools50']['total'] if x['pid']==pid]
    want=sum(int(r[2]) for r in rows() if str(r[1])[:7]==pm); check('지난 달 기록실 합계도 그 학생을 뺀 값', f(h1) and f(h1)[0]['total']==want and want>0,(f(h1)[0]['total'] if f(h1) else None,want))
    check('합계와 줄이 맞음', all(int(r[2])==sum(x[3] for x in json.loads(r[5] or '[]')) and int(r[3])==len(json.loads(r[5] or '[]')) for r in rows()))
    # ---- 그 뒤로 보내지 않음: 네 가지 길 ----
    sent=[]; pg.on('request',lambda r: sent.append(r.post_data or '') if '/collector' in r.url and r.method=='POST' else None)
    post(EXEC,'addRecord',[A['id'],today,77,'11:00','모아뛰기']); 
    for r in post(EXEC,'getAllDataAdmin',[tk])['result']['records']:
        if r['status']=='pending': post(EXEC,'updateRecordAdmin',[tk,r['recordId'],r['count'],'approved',r.get('type','')])
    n_=len({str(x['studentId']) for x in post(EXEC,'getAllDataAdmin',[tk])['result']['records'] if x['date']==today and x['status']=='approved'})
    r=post(EXEC,'natReportToday',['t']); check('학교 시트가 보내는 오늘 기록: 그 학생 빠짐', (r.get('result') or {}).get('students')==n_-1 and not any(ka in v for v in keys().values()), r)
    pg.click('#natSyncBtn'); pg.wait_for_timeout(1500); rep=[json.loads(x)['args'][0] for x in sent if '"report"' in x]
    check('관리자 화면이 보내는 것에 그 학생이 없음', rep and all(ka!=x[0] for d in rep[-1]['days'] for x in d['students']) and rep[-1]['hide']==[ka])
    old={'key':key,'name':'구름초등학교','showName':True,'schoolName':'구름초등학교','registered':9,'days':[{'date':today,'students':[[ka,mask,'4',500,0],[kb,'이*','4',222,0]]}]}
    post(H+'/collector','report',[old]); check('예전 껍데기·예전 화면이 그대로 보내와도 받지 않음', keys()[today]==[kb], keys()[today])
    check('학생 화면이 읽는 설정에는 표시가 없음', 'natHide' not in json.dumps(post(EXEC,'getExtraSettings',[])['result']))
    check('우리 학교 안 기록은 그대로', sum(r['count'] for r in post(EXEC,'getAllDataAdmin',[tk])['result']['records'] if str(r['studentId'])==str(A['id']) and r['date']==today)>=188)
    post(EXEC,'setExtraSettings',[tk,{'goal':1}]); pg.reload(); pg.wait_for_selector('#adminNav'); pg.click('#adminNav button[data-tab="national"]'); pg.wait_for_function("document.querySelectorAll('#natHideList input').length>0"); pg.wait_for_timeout(500)
    check('다시 열어도 고른 학생 그대로', '1명' in pg.text_content('#natHideCnt') and A['name'] in pg.text_content('#natHideNow'))
    # ---- 다시 보내기 ----
    pg.select_option('#natHideCls', label='%s학년 %s반'%(A['grade'],A['cls'])); pg.uncheck('#natHideList input[value="%s"]'%A['id']); pg.click('#natHideSave'); pg.wait_for_function("/다시 보내는/.test(document.getElementById('natHideMsg').textContent)")
    k3=keys(); check('풀면 이번 달·지난 달 기록이 다시 올라감', ka in k3[today] and ka in k3[pm+'-15'])
    # ---- 수집기가 답하지 않을 때 ----
    c.route(re.compile(r'.*/collector$'),lambda r: r.abort() if '"hide"' in (r.request.post_data or '')[:14] or '"fn":"hide"' in (r.request.post_data or '') else r.continue_())
    pg.check('#natHideList input[value="%s"]'%A['id']); pg.click('#natHideSave'); pg.wait_for_selector('#natHideRetry'); check('지우기 요청이 실패해도 설정은 남고 다시 지우기 단추', not any(ka in v for v in keys().values()), pg.text_content('#natHideMsg')[:60])
    check('JS 에러 없음', not errs, errs[:3])
print('결과:','모두 통과' if ok else '실패 있음')
