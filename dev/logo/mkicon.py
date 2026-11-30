import numpy as np, cv2
from PIL import Image, ImageDraw
CX,CY,RO=546.5,510,228
em=Image.open('emblem_main.png'); mk=Image.open('emblem_marks.png'); gl=Image.open('globe_only.png')
RING=0
def emblem(kid):
    E=np.array(em).copy()
    if not kid:
        yy,xx=np.mgrid[0:E.shape[0],0:E.shape[1]]
        inglobe=(xx-CX)**2+(yy-CY)**2<(RO-2)**2
        zone=(yy<CY-RO+80)&(xx>CX-110)&(xx<CX+120)
        E[zone,3]=0
        # 지구 안쪽은 아이 자리 포함 전부 새 지구로 깔기 (줄은 위에 다시 올림)
    yy,xx=np.mgrid[0:E.shape[0],0:E.shape[1]]
    rgb=E[...,:3].astype(int); pale=(rgb.min(2)>170)&(rgb.max(2)-rgb.min(2)<40)
    side=((xx-CX)**2+(yy-CY)**2>(RO+1)**2)&(xx>CX+RO*0.55)&(yy<CY+40)&(yy>CY-RO)
    E[pale&side,3]=0
    c=Image.new('RGBA',em.size,(0,0,0,0))
    if not kid: c.alpha_composite(gl,(int(round(CX-gl.width/2)),int(round(CY-gl.height/2))))
    c.alpha_composite(Image.fromarray(E))
    if kid: c.alpha_composite(mk)
    if RING:
        C=np.array(c); r,g,b=[C[...,k].astype(int) for k in range(3)]
        rope=((r>190)&(g>60)&(g<190)&(b<110)&(C[...,3]>100)).astype(np.uint8)
        rope=cv2.dilate(rope,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(13,13)))>0
        ring=np.zeros(C.shape[:2],np.uint8); cv2.circle(ring,(int(round(CX*16)),int(round(CY*16))),int(round((RO-RING/2+1.5)*16)),255,RING,cv2.LINE_AA,4)
        a=(ring/255.0)*(~rope); a=a[...,None]
        C[...,:3]=(C[...,:3]*(1-a)+np.array([20,27,42])*a).astype(np.uint8); C[...,3]=np.maximum(C[...,3],(a[...,0]*255).astype(np.uint8))
        c=Image.fromarray(C)
    global GC; bb=c.getbbox(); GC=(CX-bb[0],CY-bb[1]); return c.crop(bb)
def icon(e,size=512,fill=0.80,rounded=True,center=False,margin=0.07):
    S=4; N=size*S; bg=Image.new('RGBA',(N,N),(0,0,0,0)); d=ImageDraw.Draw(bg)
    if rounded: d.rounded_rectangle([0,0,N-1,N-1],int(N*0.225),fill=(255,255,255,255))
    else: d.rectangle([0,0,N,N],fill=(255,255,255,255))
    t=e.copy(); k=fill*N/max(t.size); t=t.resize((int(t.width*k),int(t.height*k)),Image.LANCZOS)
    if center:
        gx,gy=GC; k=fill*N/max(e.size)
        t=e.resize((int(e.width*k),int(e.height*k)),Image.LANCZOS); bg.alpha_composite(t,((N-t.width)//2,int(round(N/2-gy*k))))
    else: bg.alpha_composite(t,((N-t.width)//2,(N-t.height)//2))
    return bg.resize((size,size),Image.LANCZOS)
RING=9; e_=emblem(False); B=icon(e_,fill=0.84); A=icon(e_,fill=0.84,center=True)
A.save('icon_A.png'); B.save('icon_B.png')
old=Image.open('/home/claude/jumprope/icons/icon-512.png').convert('RGBA')
c=Image.new('RGB',(1700,760),(232,235,240))
for i,im in enumerate([old,B,A]):
    c.paste(im,(40+i*560,30),im)
    x=40+i*560
    for s in (192,96,48):
        t=im.resize((s,s),Image.LANCZOS); c.paste(t,(x,570+(192-s)//2-10),t); x+=s+24
c.save('icon_cmp.png')

A.save('icon_final_512.png'); e_.save('icon_emblem.png'); print(GC,e_.size)
