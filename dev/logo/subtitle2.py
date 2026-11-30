import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont
FP='/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc'
OR=(242,101,34); NV=(31,47,95)
def sat(a):
    a=a.astype(int); return (a.max(2)-a.min(2)>60)|(a.max(2)<110)
def render(txt,sc):
    S=4; f=ImageFont.truetype(FP,round(33.5*sc*S),index=1)
    d0=ImageDraw.Draw(Image.new('RGB',(10,10)))
    parts=[('점퍼스',OR),(' · '+txt,NV)]; ws=[d0.textlength(p,font=f) for p,_ in parts]
    L=round(100*sc*S); G=round(20*sc*S); T=round(6*sc*S); H=round(60*sc*S)
    W=int(sum(ws)+2*(L+G)+8*S); im=Image.new('RGB',(W,H),'white'); d=ImageDraw.Draw(im)
    x=4*S+L+G
    for (p,c),w in zip(parts,ws): d.text((x,H/2),p,font=f,fill=c,anchor='lm'); x+=w
    for x0,rev in [(4*S,False),(W-4*S-L,True)]:
        g=Image.new('RGB',(L,T)); px=g.load()
        for i in range(L):
            t=i/(L-1); t=1-t if rev else t
            c=tuple(round(a*(1-t)+b*t) for a,b in zip((247,137,30),(255,190,50)))
            for j in range(T): px[i,j]=c
        m=Image.new('L',(L,T),0); ImageDraw.Draw(m).rounded_rectangle([0,0,L-1,T-1],T//2,fill=255)
        im.paste(g,(x0,H//2-T//2+round(2*sc*S)),m)
    return im.resize((W//S,H//S),Image.LANCZOS)
SETS={'학교':[('JumpUs','우리 반 줄넘기 기록'),('JumpEarth','전국 줄넘기 현황판'),('Jumpers','전국 줄넘기 기록실')],
      '클럽':[('JumpUs','클럽 줄넘기 기록'),('JumpEarth','클럽 리그 현황판'),('Jumpers','클럽 리그 기록실')]}
for kind,lst in SETS.items():
    for name,txt in lst:
        F=Image.open(f'점퍼스_로고_{name}.png').convert('RGB'); A=np.array(F); fm=sat(A); H=A.shape[0]
        fx=np.where(fm[H-110:H-50].any(0))[0]; fy=np.where(fm[H-200:].any(1))[0]+H-200
        cx=(fx.min()+fx.max())/2; sc=1.0
        sub=render(txt,sc); y0=fy.max()+19
        C=Image.new('RGB',(F.width,max(H,y0+sub.height+30)),'white'); C.paste(F,(0,0))
        x0=round(cx-sub.width/2); reg=C.crop((x0,y0,x0+sub.width,y0+sub.height))
        C.paste(ImageChops.darker(reg,sub),(x0,y0)); C.save(f'점퍼스_로고_{name}_{kind}.png')
ims=[Image.open(f'점퍼스_로고_{n}_{k}.png') for k in SETS for n,_ in SETS[k]]
c=Image.new('RGB',(3200,1880),'white')
for i,im in enumerate(ims): c.paste(im,((i%3)*1066,(i//3)*940))
c.save('sub_cmp.png')
