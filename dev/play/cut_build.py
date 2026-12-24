import numpy as np,cv2,json,re
from PIL import Image
U='/mnt/user-data/uploads/'
M={'windmill':'1786a74e','bakery':'0badebc3','lighthouse':'ea96cf04','library':'35589d73','circus':'4f6d0a29','observatory':'69053b9c','station':'27297e65','potion':'f7378a65','toyshop':'814c0d77','greenhouse':'0faab35b','dcastle':'19688021','railway':'74fc08de','robot':'2ac94805','candy':'2e0be344'}
for n,f in M.items():
    a=np.asarray(Image.open(U+f+'-image.png').convert('RGB').resize((1932,1932),3)).astype(np.float32); r,g,b=a[...,0],a[...,1],a[...,2]
    m=np.minimum(r,b)-g; near=cv2.dilate((m>200).astype(np.uint8),np.ones((15,15)))>0
    al=np.where(near|(m>150),np.clip(1-(m-90)/130,0,1),1.)
    c=np.clip((a-np.array([255,0,255])*(1-al[...,None]))/np.maximum(al[...,None],.2),0,255)
    s=np.where(near,np.maximum(np.minimum(c[...,0],c[...,2])-c[...,1]-22,0),0); c[...,0]-=s; c[...,2]-=s
    t=g/220; gl=(r>=240)&(np.abs(b-(255-165*t))<42)&(t<1.05)&(t>.03); c[gl]=(255,222,110); al=np.where(gl,np.clip(t*.75,0,1),al)
    z=np.zeros_like(near); z[1775:1880,1772:1880]=True; al[z&(m>60)]=0
    if n=='observatory':
        q=np.zeros_like(near); q[780:1005,1525:1850]=True; q&=(al>0)&(np.minimum(c[...,0],c[...,2])-c[...,1]>8); w=np.clip(c[...,1]*.35+160,0,245); c[q]=np.stack([w,w-4,w+6],-1)[q]
    o=np.dstack([np.clip(c,0,255),al*255]).astype(np.uint8); o[o[...,3]<14]=0
    ys,xs=np.where(o[...,3]>70); y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1; S=max(y1-y0,x1-x0); q=np.zeros((S,S,4),np.uint8); x=(S-(x1-x0))//2; q[S-(y1-y0):,x:x+x1-x0]=o[y0:y1,x0:x1]
    Image.fromarray(q).resize((900,900),Image.LANCZOS).save(f'img/{n}.webp',quality=82,method=6)
C={}
for n in 'tree balloon rocket statue castle park'.split()+list(M):
    a=np.asarray(Image.open(f'img/{n}.webp').convert('RGBA'))[...,3]; C[n]=''.join('1' if (a[i*90:i*90+90,j*90:j*90+90]>60).mean()>.01 else '0' for i in range(10) for j in range(10))
h=open('index.html').read(); h=re.sub(r'const CELL=\{.*?\};','const CELL='+json.dumps(C,separators=(',',':'))+';',h,count=1)
def R(a,b):
    global h
    assert a in h,a[:60]; h=h.replace(a,b)
if 'dcastle\',' not in h:
    R(",['park','놀이공원',60]]",",['park','놀이공원',60],['windmill','풍차 집'],['bakery','동네 빵집'],['lighthouse','바닷가 등대'],['library','시계탑 도서관'],['circus','서커스 극장'],['observatory','별빛 천문대'],['station','작은 기차역'],['potion','마법 물약 가게'],['toyshop','장난감 가게'],['greenhouse','유리 온실'],['railway','증기 기차역'],['robot','로봇 공장'],['candy','과자 궁전'],['dcastle','황금 용의 성']];const RARE={boss:'king',build:'dcastle'},isR=k=>k==='king'||k==='dcastle'")
    h=h.replace("황금 용의 성']];const RARE={boss:'king',build:'dcastle'},isR=k=>k==='king'||k==='dcastle';;","황금 용의 성']];const RARE={boss:'king',build:'dcastle'},isR=k=>k==='king'||k==='dcastle';")
    R("m==='boss'?BOSS.filter(b=>b[0]!=='king'):BLD,","(m==='boss'?BOSS:BLD).filter(b=>!isR(b[0])),")
    R("if(m==='boss'&&(forceKing||Math.random()<KINGP))L[n-1]=BOSS.find(b=>b[0]==='king');","if(forceKing||Math.random()<KINGP)L[n-1]=(m==='boss'?BOSS:BLD).find(b=>b[0]===RARE[m]);")
    R("b[0]==='king'?80:","isR(b[0])?80:")
    R("x[0]==='king'?'rare'","isR(x[0])?'rare'"); R("x[0]==='king'?'<small>","isR(x[0])?'<small>")
    R("B[i][0]==='king'?' king'","isR(B[i][0])?' king'")
    R("st.classList.remove('dark');if(G.run)say(B[G.b][1]+' 만들기!','',900);","const k=isR(B[G.b][0]);st.classList.toggle('dark',k);if(G.run)say(B[G.b][1]+' 만들기!',k?'아주 드물게 나타나요':'',k?1900:900);")
    R(">대마왕 꼭 나오게<",">드문 것 꼭 나오게<")
    R("['rocket','balloon'].includes","['rocket','balloon'].includes")
open('index.html','w').write(h)
c=Image.new('RGB',(7*340,2*340),(205,190,176))
for i,n in enumerate(M):
    t=Image.open(f'img/{n}.webp').convert('RGBA').resize((330,330),3); c.paste(t,(i%7*340+5,i//7*340+5),t)
c.save('s2.png')
