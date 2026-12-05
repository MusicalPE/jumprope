# 학생 순위 세 가지(수집기 24판) 시험: SEED=1 node devserver.js 띄운 뒤 python3 test_rank3.py
#  많이 뛴 친구(총 횟수) · 100회 넘게 뛴 날 수 · 주 500회 적금(달성한 주 수 → 적금 합계)
from playwright.sync_api import sync_playwright
import json, urllib.request, re, os, datetime
H='http://localhost:8890'
def post(u,b): return json.loads(urllib.request.urlopen(urllib.request.Request(u,data=json.dumps(b).encode(),method='POST')).read() or b'{}')
def get(u): return json.loads(urllib.request.urlopen(u).read())
post(H+'/__col/seed',{})
today=datetime.date.today(); m=today.strftime('%Y-%m'); nd=today.day
day=lambda d: '%s-%02d'%(m,d)
# 산들초: 큰 숫자 3일 / 여울가람초: 날마다 꾸준히
big=[('가온',[2500,2500,2000]),('나래',[2200,2100,2015]),('다솜',[700,700,609]),('라온',[2000,0,0]),('마루',[60,70,80])]
A={'key':'rank3-test-key-aaaaaaaaaaaaa','name':'산들초등학교','showName':True,'registered':13,
   'days':[{'date':day(nd-2+i),'students':[['a%d'%j,n,'4',c[i],0] for j,(n,c) in enumerate(big) if c[i]>0]} for i in range(3) if nd-2+i>=1]}
cntB={'준이':lambda d:150,'하람':lambda d:120 if d%2 else 40,'서우':lambda d:99}
B={'key':'rank3-test-key-bbbbbbbbbbbbb','name':'여울가람초등학교','showName':True,'registered':20,
   'days':[{'date':day(d),'students':[['b0','준이','4',150,150],['b1','하람','4',120 if d%2 else 40,0],['b2','서우','5',99,99]]} for d in range(1,nd+1)]}
for p in (A,B): r=post(H+'/collector',{'fn':'report','args':[p]}); assert r.get('ok') is not False, r
bd=get(H+'/collector?api=board')['result']; ok=True
def check(l,c,x=''):
    global ok; ok=ok and bool(c); print(('✔' if c else '✘'),l,'' if c else x)
# ---- 기대값 계산 ----
D=lambda d: datetime.date(today.year,today.month,d)
mon=today-datetime.timedelta(days=today.weekday())
def weeks():
    m0=D(1)-datetime.timedelta(days=D(1).weekday()); out=[]
    for i in range(6):
        w=m0+datetime.timedelta(days=7*i); f=w+datetime.timedelta(days=4)
        if f.month==today.month and f.year==today.year: out.append(w)
    return out
def sav(cnt):   # cnt(date) → 그날 횟수 (이 달 1일~오늘만 보냄)
    f=lambda d: cnt(d) if (d.month==today.month and d.year==today.year and d<=today) else 0
    ws=[sum(f(w+datetime.timedelta(days=k)) for k in range(7)) for w in weeks()]
    return sum(1 for x in ws if x>=500), sum(min(x,500) for x in ws), sum(f(mon+datetime.timedelta(days=k)) for k in range(7))
def bigc(i): return lambda d: big[i][1][2-(today-d).days] if 0<=(today-d).days<=2 and 2-(today-d).days<len(big[i][1]) and nd-2+(2-(today-d).days)>=1 else 0
jun=sav(lambda d:150); ha=sav(lambda d:120 if d.day%2 else 40); seo=sav(lambda d:99); ga=sav(bigc(0))
d100_jun=nd; d100_ha=len([d for d in range(1,nd+1) if d%2]); d100_ga=len([c for i,c in enumerate(big[0][1]) if nd-2+i>=1 and c>=100])
check('수집기 24판 응답', bd.get('v')==24 and isinstance(bd.get('days100'),list) and isinstance(bd.get('savings'),list) and bd.get('saveGoal')==500, bd.get('v'))
fd=lambda lst,nm,sch: ([x for x in lst if x['n'].startswith(nm) and x['school'].startswith(sch)] or [None])[0]
x=fd(bd['days100'],'준','여울'); check('100회 넘게 뛴 날: 준이 %d일'%d100_jun, x and x['d100']==d100_jun, x)
x=fd(bd['days100'],'하','여울'); check('100회 넘게 뛴 날: 하람(홀수 날만) %d일'%d100_ha, (x is None and d100_ha==0) or (x and x['d100']==d100_ha), x)
x=fd(bd['days100'],'가','산들'); check('100회 넘게 뛴 날: 사흘 7,000회 학생 %d일 (많이 뛰어도 날 수만)'%d100_ga, x and x['d100']==d100_ga, x)
check('100회 넘게 뛴 날: 99회만 뛴 서우·100회 미만 마루는 없음', fd(bd['days100'],'서','여울') is None and fd(bd['days100'],'마','산들') is None)
dl=bd['days100']; check('100회 날 순위: 날 수 많은 순 · 같은 날 수는 같은 등수', dl==sorted(dl,key=lambda x:(-x['d100'],-x['c'])) and all((dl[i]['rank']==dl[i-1]['rank'])==(dl[i]['d100']==dl[i-1]['d100']) for i in range(1,len(dl))) and dl[0]['rank']==1)
for nm,sch,e in (('준','여울',jun),('하','여울',ha),('서','여울',seo),('가','산들',ga)):
    x=fd(bd['savings'],nm,sch); check('적금 %s: 달성 %d주 · 적금 %d회 · 이번 주 %d회'%((nm,)+e), (x is None and e[1]==0 and e[2]==0) or (x and (x['sw'],x['sv'],x['now'])==e), x)
sl=bd['savings']; check('적금 순위: 달성한 주 → 적금 합계 순 · 둘 다 같아야 같은 등수', sl==sorted(sl,key=lambda x:(-x['sw'],-x['sv'],-x['now'])) and all((sl[i]['rank']==sl[i-1]['rank'])==((sl[i]['sw'],sl[i]['sv'])==(sl[i-1]['sw'],sl[i-1]['sv'])) for i in range(1,len(sl))))
check('적금 합계는 주마다 500회까지만 (7,000회 학생도 %d회)'%ga[1], ga[1]<=500*max(1,len(weeks())) and (fd(sl,'가','산들') or {'sv':ga[1]})['sv']==ga[1])
check('많이 뛴 친구(총 횟수)는 그대로: 첫째 7,000회', bd['students'][0]['c']==7000)
check('예전 화면용 steady·big 도 그대로 옴', isinstance(bd.get('steady'),list) and len(bd.get('big',[]))==3)
pidA=[s for s in bd['schools'] if s['label'].startswith('산들')][0]['pid']; pidB=[s for s in bd['schools'] if s['label'].startswith('여울')][0]['pid']
sc=get(H+'/collector?api=school&pid='+pidB)['result']; j=[x for x in sc['students'] if x['n'].startswith('준')][0]
check('학교 하나 받기: 100회 날·적금과 전국 등수(dr·sr)', (j['d100'],j['sw'],j['sv'],j['now'])==(d100_jun,)+jun and j['dr']==fd(dl,'준','여울')['rank'] and j['sr']==fd(sl,'준','여울')['rank'] and sc.get('days100Total')>0 and sc.get('savingsTotal')>0, j)
prev=(today.replace(day=1)-datetime.timedelta(days=1)).strftime('%Y-%m')
hl=get(H+'/collector?api=hall&month='+prev)['result']['month']
check('기록실(지난달): days50·savings50 (이번 주 칸 없음)', isinstance(hl.get('days50'),list) and isinstance(hl.get('savings50'),list) and all('now' not in x for x in hl['savings50']) and hl.get('saveGoal')==500)
bp=get(H+'/collector?api=board&month='+prev)['result']; check('지난달 현황판: 이번 주 쌓은 횟수 0', all(x['now']==0 for x in bp['savings']))
with sync_playwright() as p:
    b=p.chromium.launch()
    for name,vp,cols in (('넓은 PC',{'width':1500,'height':900},3),('노트북',{'width':1150,'height':800},1),('태블릿',{'width':800,'height':1000},3),('휴대폰',{'width':390,'height':844},1)):
        ctx=b.new_context(viewport=vp); ctx.route(re.compile(r'https://(cdn\.jsdelivr\.net|fonts\.).*'), lambda r: r.fulfill(body='',content_type='text/css'))
        for ch in ('',):   # 클럽판 현황판은 이 시험 서버에 수집기가 없어 따로 못 봄 (같은 코드에서 만들어짐)
            if ch and name!='넓은 PC': continue
            pg=ctx.new_page(); errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.goto(H+'/jumprope/'+ch+'board.html?me='+pidB); pg.wait_for_selector('.rk3', timeout=15000); pg.wait_for_timeout(1500)
            tag=name+(' 클럽판' if ch else '')
            cards=pg.locator('.rk3 > .card'); t=[cards.nth(i).inner_text() for i in range(3)]
            check(tag+': 칸 세 개 (많이 뛴 친구 · 100회 넘게 뛴 날 · 주 500회 적금)', cards.count()==3 and '많이 뛴 친구' in t[0] and '100회 넘게 뛴 날' in t[1] and '주 500회 적금' in t[2], [x[:20] for x in t])
            xs=[cards.nth(i).bounding_box() for i in range(3)]
            check(tag+': %s'%('세 칸 나란히' if cols==3 else '위아래로 쌓임'), (abs(xs[0]['y']-xs[1]['y'])<3 and xs[1]['x']>xs[0]['x']+50) if cols==3 else (xs[1]['y']>xs[0]['y']+50 and abs(xs[0]['x']-xs[1]['x'])<3))
            check(tag+': 가로로 넘치지 않음', pg.evaluate("document.documentElement.scrollWidth<=window.innerWidth+1") and all(pg.evaluate("(i)=>{const c=document.querySelectorAll('.rk3 > .card')[i];return c.scrollWidth<=c.clientWidth+1}",i) for i in range(3)))
            check(tag+': 각 칸 5명까지 · 꾸준히 뛴 친구 칸은 없음', all(cards.nth(i).locator('tbody tr').count()<=5 for i in range(3)) and '꾸준히 뛴 친구' not in pg.inner_text('#body'))
            check(tag+': 많이 뛴 친구 첫 줄 7,000회 · 100회 날 첫 줄 %d일'%d100_jun, '7,000회' in cards.nth(0).locator('tbody tr').nth(0).inner_text() and ('%d일'%dl[0]['d100']) in cards.nth(1).locator('tbody tr').nth(0).inner_text())
            r0=cards.nth(2).locator('tbody tr').nth(0).inner_text(); check(tag+': 적금 첫 줄 = 달성한 주 수 + 이번 주', (('%d주'%sl[0]['sw']) if sl[0]['sw'] else '–') in r0 and ('이번 주' in r0 or sl[0]['now']==0), r0.replace('\n',' | '))
            check(tag+': 우리 학교 줄 색칠', pg.locator('.rk3 tr.me').count()>=1)
            for bid,ttl,myk in (('d100More','100회 넘게 뛴 날','일'),('savMore','적금','주'),('stuMore','전국 학생 순위','')):
                pg.click('#'+bid); pg.wait_for_selector('#rankModal'); mt=pg.inner_text('#rankModal')
                okp = ttl in mt and pg.locator('#rankModal tbody tr').count()>=1
                pg.click('#rankModal .pop-mine'); pg.wait_for_timeout(1200); mm=pg.inner_text('#rankModal')
                okp = okp and '우리 학교 학생의 전국 등수' in mm and '준' in mm
                pg.fill('#rankModal .pop-search','가'); pg.wait_for_timeout(200)
                pg.keyboard.press('Escape'); pg.wait_for_timeout(150)
                check(tag+': [%s] 팝업 · 우리 학교만 · 닫기'%bid, okp and pg.locator('#rankModal').count()==0, mm[:80])
            if cols==3:   # 마우스가 지나는 자리의 칸만 넓어짐 (왼쪽·가운데·오른쪽)
                pg.evaluate("document.querySelector('.rk3').scrollIntoView({block:'start'})"); pg.wait_for_timeout(200)
                bx=pg.locator('.rk3').bounding_box(); w0=[cards.nth(i).bounding_box()['width'] for i in range(3)]; okh=True; seq=[]
                for i in (0,1,2,1,0):   # 넓어진 칸이 옆 자리를 덮어도, 마우스를 옆 자리로 옮기면 그 자리 칸으로 바뀜
                    pg.mouse.move(bx['x']+bx['width']*(i+0.5)/3-30,bx['y']+150); pg.mouse.move(bx['x']+bx['width']*(i+0.5)/3,bx['y']+150); pg.wait_for_timeout(350)
                    op=[cards.nth(k).evaluate("e=>e.classList.contains('rk-open')") for k in range(3)]; seq.append(op.index(True) if True in op else -1)
                    okh = okh and op==[k==i for k in range(3)] and cards.nth(i).bounding_box()['width']>w0[i]*1.4 and cards.nth(i).locator('th.rk-x').first.is_visible() and pg.evaluate("document.documentElement.scrollWidth<=window.innerWidth+1")
                pg.mouse.move(bx['x']+bx['width']/6-30,bx['y']+150); pg.mouse.move(bx['x']+bx['width']/6,bx['y']+150); pg.wait_for_timeout(350)
                nb=pg.locator('.rk3 .rk-b').count(); okh = okh and nb>0 and pg.locator('.rk3 > .card:nth-child(1) .rk-b').first.evaluate("e=>getComputedStyle(e).display")=='inline' and pg.locator('.rk3 > .card:nth-child(2) .rk-b').count()==0
                pg.mouse.move(3,3); pg.wait_for_timeout(350)
                okh = okh and pg.locator('.rk3 .rk-b').first.evaluate("e=>getComputedStyle(e).display")=='none'   # 지난 달 1~3등 배지는 넓어졌을 때만
                check(tag+': 마우스가 지나는 자리의 칸만 넓어지고 자세한 칸이 보임 · 벗어나면 원래대로', okh and seq==[0,1,2,1,0] and pg.locator('.rk3 .rk-open').count()==0 and abs(cards.nth(1).bounding_box()['width']-w0[1])<2 and not cards.nth(0).locator('th.rk-x').first.is_visible(), seq)
            else:
                bx=pg.locator('.rk3').bounding_box(); pg.mouse.move(bx['x']+bx['width']/2,bx['y']+100); pg.wait_for_timeout(250)
                check(tag+': 위아래로 쌓였을 때는 넓어지지 않음', pg.locator('.rk3 .rk-open').count()==0); pg.mouse.move(3,3)
            check(tag+': 며칠 연속 칸이 세 칸 바로 아래(같은 오른쪽 묶음 안)에 있음', pg.evaluate("(()=>{const r=document.querySelector('.rk3'),u=document.querySelector('.o-run');return !!r&&!!u&&r.parentElement===u.parentElement&&r.parentElement.classList.contains('bw-r')&&u.getBoundingClientRect().top>=r.getBoundingClientRect().bottom-1&&(innerWidth<1000||Math.abs(u.getBoundingClientRect().left-r.getBoundingClientRect().left)<3)})()"))
            check(tag+': 기존 칸(학교 순위·며칠 연속)도 그대로', pg.locator('.o-sch').count()>=1 and pg.locator('.o-run').count()>=1)
            check(tag+': 스크립트 오류 없음', not errs, errs[:2]); pg.close()
        ctx.close()
    # 예전 수집기(23판 이하) 응답이면 예전 화면 그대로
    ctx=b.new_context(viewport={'width':1280,'height':900}); ctx.route(re.compile(r'https://(cdn\.jsdelivr\.net|fonts\.).*'), lambda r: r.fulfill(body='',content_type='text/css'))
    def old(route):
        r=route.fetch(); j=r.json()
        for k in ('days100','savings','saveGoal'): j.get('result',{}).pop(k,None)
        route.fulfill(response=r, body=json.dumps(j))
    ctx.route(re.compile(r'.*/collector\?api=board.*'), old)
    pg=ctx.new_page(); errs=[]; pg.on('pageerror', lambda e: errs.append(str(e))); pg.goto(H+'/jumprope/board.html?me='+pidB); pg.wait_for_selector('.o-stu', timeout=15000); pg.wait_for_timeout(1200)
    check('예전 수집기 응답: 꾸준히 뛴 친구 칸으로 보이고 오류 없음', '꾸준히 뛴 친구' in pg.inner_text('.o-stu') and pg.locator('.rk3').count()==0 and not errs, errs[:2]); ctx.close()
    # 기록실
    ctx=b.new_context(viewport={'width':1280,'height':900}); ctx.route(re.compile(r'https://(cdn\.jsdelivr\.net|fonts\.).*'), lambda r: r.fulfill(body='',content_type='text/css'))
    pg=ctx.new_page(); errs=[]; pg.on('pageerror', lambda e: errs.append(str(e))); pg.goto(H+'/jumprope/hall.html?month='+prev); pg.wait_for_selector('.podium', timeout=15000); pg.wait_for_timeout(1200)
    body=pg.inner_text('#body'); check('기록실: 100회 넘게 뛴 날 1~3등 칸', '100회 넘게 뛴 날 1~3등' in body)
    if pg.locator('[data-more="d100"]').count():
        pg.click('[data-more="d100"]'); pg.wait_for_selector('#rankModal'); check('기록실: 100회 날 50등 팝업', pg.locator('#rankModal tbody tr').count()>3); pg.keyboard.press('Escape')
    check('기록실: 전국 학생 1~3등·연속 그대로 · 오류 없음', '전국 학생 1~3등' in body and '며칠 연속' in body and not errs, errs[:2])
    b.close()
print('결과:', '모두 통과' if ok else '실패 있음')
