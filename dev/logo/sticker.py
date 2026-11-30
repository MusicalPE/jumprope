from PIL import Image, ImageFilter, ImageDraw
import numpy as np, cv2
src=np.array(Image.open('st_g.png').convert('RGB')).astype(int)
H,W=src.shape[:2]; Y,X=np.mgrid[0:H,0:W]
r,g,b=src[...,0],src[...,1],src[...,2]
mn=np.minimum(np.minimum(r,g),b); mx=np.maximum(np.maximum(r,g),b)
content=((mn<175)|((mx-mn)>60))&((Y<733)|((X<228)&(Y<790))|(((X-546.5)**2+(Y-510)**2)<=229**2))
swirl=(((X>415)&(X<482)&(Y>180)&(Y<252))|((X>632)&(X<712)&(Y>222)&(Y<298)))
content&=~swirl
# yellow motion marks from ccd385
s2=np.array(Image.open('/mnt/user-data/attachments/f265a844-c9ac-518b-a0c4-5740eadeeeda/ccd385a8-image.png').convert('RGB')).astype(int)
R_,G_,B_=s2[...,0],s2[...,1],s2[...,2]
ym=(R_>215)&(G_>165)&(B_<150)&(R_-B_>90)&(Y>170)&(Y<300)&(((X>420)&(X<485))|((X>630)&(X<705)))
ym=cv2.morphologyEx(ym.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))>0
def fillholes(m):
    m=m.astype(np.uint8)*255; inv=255-m; ff=inv.copy(); mask=np.zeros((H+2,W+2),np.uint8)
    cv2.floodFill(ff,mask,(0,0),0); return (m|ff)>0
cm=fillholes(cv2.morphologyEx(content.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))>0)
# text
import os, json
def letter(path,x0,y0,x1,y1,gentle=False,fixnavy=True):
    L=np.array(Image.open(path).convert('RGB')).astype(float)
    crop=L[y0:y1,x0:x1].copy(); cr,cg,cb=crop[...,0],crop[...,1],crop[...,2]
    yy,xx=np.mgrid[0:crop.shape[0],0:crop.shape[1]]; yy=yy-(548-y0)
    gx0,gx1=330-x0,780-x0   # 원본 로고의 지구가 글씨 위로 내려온 가로 범위
    top=(yy<70)&(xx>gx0)&(xx<gx1)
    bad=((((cb>cr+35)|(cg>cr+35))&~((cr<90)&(cg<100)&(cb<150)))|(crop.min(axis=2)>200))&top
    bad|=(cg>cr+30)&(cg>=cb-25)&(yy<80)&(xx>gx0)&(xx<gx1)
    if gentle:   # Earth: 지구와 E 머리가 맞닿아 있어 줄째로 지우지 않고 밝은 파랑·초록(지구)만 지움
        mxc=crop.max(axis=2); bad=(((cb>cr+35)|(cg>cr+35))&(mxc>165)&(yy<60)&(xx>gx0)&(xx<gx1))|((crop.min(axis=2)>200)&(yy<60)&(xx>gx0)&(xx<gx1))
        bad|=(yy<62)&(xx>gx0)&((xx<566)|(xx>=700))&(xx<gx1); bad|=(yy<30)&(xx>=566)&(xx<700)
    else: bad|=(yy<62)&(xx>gx0)&(xx<gx1-140)
    crop[bad]=255
    # 글자만 뽑기: 색이 있거나 진한 곳만 (원본의 흰 테두리·회색 그림자는 버림)
    import cv2
    mxc=crop.max(axis=2); mnc=crop.min(axis=2); sat=mxc-mnc
    a=np.maximum(np.clip((sat-30)/35,0,1),np.clip((150-mxc)/40,0,1))
    a=np.maximum(a,np.clip((crop[...,2]-crop[...,0]-22)/10,0,1))   # 남색 글자의 윗부분 반짝임(연한 파랑)도 글자로
    a=cv2.GaussianBlur(a.astype(np.float32),(0,0),0.6)
    a[a<0.05]=0
    hard=(a>0.5).astype(np.uint8)
    # 글자마다 따로 오목하게 파인 곳(반짝임 자국) 메우기
    nl,lab=cv2.connectedComponents(hard); fillm=np.zeros_like(hard)
    for k in range(1,nl):
        cm_=(lab==k).astype(np.uint8)
        if cm_.sum()<200 or not fixnavy or (crop[cm_>0][:,2]-crop[cm_>0][:,0]).mean()<0: fillm|=cm_; continue   # 주황 글자는 그대로, 남색 글자만 메움
        cl=cv2.morphologyEx(cm_,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(15,15)))
        ys_=np.where(cm_.any(axis=1))[0]; lim=ys_.min()+int((ys_.max()-ys_.min())*0.22)   # 글자 윗부분(반짝임 자리)만 메움
        cl[lim:]=cm_[lim:]; fillm|=cl
    newpx=(fillm>0)&(hard==0)
    if newpx.any():
        # 메운 자리는 주변 글자 색으로
        # 메운 자리는 바로 아래 같은 줄의 글자 색(윗부분 반짝임 색)으로
        good=(hard>0)&~newpx&(a>0.9)
        for xcol in np.where(newpx.any(axis=0))[0]:
            rows=np.where(newpx[:,xcol])[0]; below=np.where(good[:,xcol])[0]
            for rr in rows:
                bl=below[below>rr]
                if len(bl): crop[rr,xcol]=crop[min(bl[0]+3,crop.shape[0]-1),xcol] if good[min(bl[0]+3,crop.shape[0]-1),xcol] else crop[bl[0],xcol]
        crop=np.where(newpx[...,None],cv2.GaussianBlur(crop.astype(np.float32),(0,0),1.0),crop); a=np.where(newpx,1.0,a)
    hard=(a>0.5).astype(np.uint8)
    # 남색 글자는 줄마다 같은 색(위는 반짝이는 밝은 띠, 아래는 진한 남색)으로 다시 칠해 얼룩을 없앰
    nl2,lab2=cv2.connectedComponents(hard); navy=np.zeros(hard.shape,bool)
    for k in range(1,nl2):
        m_=lab2==k
        if m_.sum()>=200 and (crop[m_][:,2]-crop[m_][:,0]).mean()>0 and (crop[m_][:,:3].max(axis=1)<170).mean()>0.5: navy|=m_
    icon=((crop[...,1]>crop[...,0]+40)&(crop[...,1]>crop[...,2]-30))
    icon=cv2.dilate(cv2.morphologyEx(icon.astype(np.uint8),cv2.MORPH_OPEN,np.ones((3,3),np.uint8)),np.ones((3,3),np.uint8))>0
    # Earth의 a 안 작은 지구(초록·밝은 파랑 덩어리)는 그대로 둠
    nli,labi,sti,_=cv2.connectedComponentsWithStats(icon.astype(np.uint8)); keepi=np.zeros_like(icon)
    for k in range(1,nli):
        if sti[k,4]>60: keepi|=labi==k
    if keepi.any():
        keepi=cv2.dilate(keepi.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(15,15)))>0
        ff=keepi.astype(np.uint8)*255; navy&=~keepi
    if fixnavy and navy.any():
        inner=cv2.erode(navy.astype(np.uint8),np.ones((7,7),np.uint8))>0
        samp=inner&(crop.max(axis=2)<215)
        rowc=np.zeros((crop.shape[0],3)); have=np.zeros(crop.shape[0],bool)
        for yv in range(crop.shape[0]):
            px=crop[yv][samp[yv]]
            if len(px)>=6: rowc[yv]=np.median(px,axis=0); have[yv]=True
        idx=np.where(have)[0]
        for c_ in range(3): rowc[:,c_]=np.interp(np.arange(crop.shape[0]),idx,rowc[idx,c_])
        rowc=cv2.GaussianBlur(rowc.astype(np.float32).reshape(-1,1,3),(1,0),sigmaX=0,sigmaY=1.5).reshape(-1,3) if False else rowc
        newcol=np.repeat(rowc[:,None,:],crop.shape[1],axis=1)
        dist=cv2.distanceTransform(navy.astype(np.uint8),cv2.DIST_L2,3)
        edgef=np.clip(dist/2.5,0,1)[...,None]; newcol=newcol*(0.62+0.38*edgef)   # 가장자리 얇은 진한 테
        crop=np.where(navy[...,None],newcol,crop); a=np.where(navy,np.maximum(a,cv2.GaussianBlur(navy.astype(np.float32),(0,0),0.6)),a)
    ol=cv2.GaussianBlur(cv2.dilate(hard,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(13,13))).astype(np.float32),(0,0),0.9)
    o=np.zeros(crop.shape[:2]+(4,)); o[...,:3]=255; o[...,3]=ol*255
    g=np.zeros(crop.shape[:2]+(4,)); g[...,:3]=crop; g[...,3]=a*255
    O=Image.fromarray(o.astype('uint8'),'RGBA'); O.alpha_composite(Image.fromarray(g.astype('uint8'),'RGBA'))
    return O
WORD=os.environ.get('WORD','us')
BR='/home/claude/jumprope/dev/logo/src/'
if WORD=='us':   t=letter(BR+'jump-us-logo.png',95,528,1005,745); MX=457-95; SC=720/910
elif WORD=='jumpers': t=letter(BR+'jumpers-club-logo.png',60,528,1040,745); MX=439.5-60; SC=720/910
else:
    t=letter(BR+'jump-earth-club-logo.png',10,528,1095,745,True,False); bang=letter(BR+'jump-us-logo.png',908,548,985,745)
    # 느낌표는 남색 글자만 뽑고 흰 테두리를 새로 둘러 깔끔하게
    import cv2
    ba=np.array(bang).astype(float); br_,bg_,bb_=ba[...,0],ba[...,1],ba[...,2]
    glyph=(ba[...,3]>150)&(bb_>br_+15)
    nl,lab,st,_=cv2.connectedComponentsWithStats(glyph.astype(np.uint8))
    keepc=[i for i in range(1,nl) if st[i,4]>150 and st[i,0]+st[i,2]>20]
    glyph=np.isin(lab,keepc)
    glyph=cv2.morphologyEx(glyph.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
    ff=(1-glyph).astype(np.uint8)*255; fm=np.zeros((glyph.shape[0]+2,glyph.shape[1]+2),np.uint8); cv2.floodFill(ff,fm,(0,0),0); glyph=((glyph*255)|ff)>0
    ga=cv2.GaussianBlur(glyph.astype(np.float32),(0,0),0.7)
    ol=cv2.GaussianBlur(cv2.dilate(glyph.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11))).astype(np.float32),(0,0),0.8)
    out_=np.zeros_like(ba); out_[...,:3]=255; out_[...,3]=ol*255
    ta=np.array(t).astype(float); hm=(ta[...,3]>240)&(ta[...,2]>ta[...,0]+40)&(ta[...,:3].max(axis=2)<200); ec=ta[hm][:,:3].mean(axis=0)   # Earth 글자 파랑
    lum=ba[...,:3].mean(axis=2); lm=lum[glyph].mean(); rec=np.clip(ec[None,None,:]*np.clip(0.92+0.08*(lum/lm),0.85,1.0)[...,None],0,255)
    gl_=np.zeros_like(ba); gl_[...,:3]=rec; gl_[...,3]=ga*255
    bang=Image.fromarray(out_.astype('uint8'),'RGBA'); bang.alpha_composite(Image.fromarray(gl_.astype('uint8'),'RGBA'))
    bb=bang.getbbox(); bang=bang.crop((bb[0],0,bb[2],bang.height))
    tb=t.getbbox(); w=tb[2]+22+bang.width; c=Image.new('RGBA',(w,t.height),(0,0,0,0)); c.paste(t.crop((0,0,tb[2],t.height)),(0,0)); ab=np.where(np.array(bang.split()[3]).max(axis=1)>120)[0]; at=np.where(np.array(t.split()[3])[:, tb[2]-150:tb[2]].max(axis=1)>120)[0]
    dy=int(at.max()-ab.max()); c=Image.new('RGBA',(w,t.height+max(0,dy)),(0,0,0,0)); c.paste(t.crop((0,0,tb[2],t.height)),(0,0)); c.alpha_composite(bang,(tb[2]+22,max(0,dy)))
    # 느낌표도 Earth 글자처럼 위→아래 그라데이션: 같은 높이의 Earth 글자 색을 그대로
    C=np.array(c).astype(float); bx=tb[2]+22
    tn=(C[...,3]>240)&(C[...,2]>C[...,0]+40)&(C[...,:3].max(axis=2)<200); tn[:,bx-5:]=False
    rows=np.full((C.shape[0],3),np.nan)
    for yv in range(C.shape[0]):
        px=C[yv,:bx-5][tn[yv,:bx-5]][:,:3]
        if len(px)>=6: rows[yv]=np.median(px,axis=0)
    ok=~np.isnan(rows[:,0]); idx=np.where(ok)[0]
    for k in range(3): rows[:,k]=np.interp(np.arange(C.shape[0]),idx,rows[idx,k])
    bm=(C[...,3]>200)&(C[...,:3].max(axis=2)<200); bm[:,:bx]=False
    dist=cv2.distanceTransform(bm.astype(np.uint8),cv2.DIST_L2,3); ef=np.clip(dist/2.5,0,1)
    col=rows[:,None,:]*(0.7+0.3*ef[...,None])
    C[...,:3]=np.where(bm[...,None],col,C[...,:3]); t=Image.fromarray(C.clip(0,255).astype('uint8'),'RGBA')
    # a 안의 작은 지구를 큰 지구와 같은 그림으로
    gm=((C[...,1]>C[...,0]+40)&(C[...,1]>C[...,2]-30)&(C[...,3]>200))
    nlg,lbg,stg,_=cv2.connectedComponentsWithStats(gm.astype(np.uint8)); big=[k for k in range(1,nlg) if stg[k,4]>40]
    if big:
        # 원래 작은 지구: 밝은 파랑·초록 덩어리 전체의 둘레
        icon_all=(((C[...,1]>C[...,0]+40)&(C[...,1]>C[...,2]-30))|((C[...,2]>C[...,0]+70)&(C[...,2]>170)))&(C[...,3]>200)
        ys_,xs_=np.where(np.isin(lbg,big)); cy0,cx0=ys_.mean(),xs_.mean()
        yb,xb=np.where(icon_all); near=(np.abs(xb-cx0)<70)&(np.abs(yb-cy0)<70); xb,yb=xb[near],yb[near]
        cx_,cy_=(xb.min()+xb.max())/2,(yb.min()+yb.max())/2; rad=max(xb.max()-xb.min(),yb.max()-yb.min())/2+1
        Gc=Image.open('globe_only.png')
        GS=float(os.environ.get('GS','1'))
        GX=float(os.environ.get('GX','0')); GY=float(os.environ.get('GY','0'))
        d_=int(round(2*rad*GS)); gl=Gc.resize((d_,d_),Image.LANCZOS)
        T=Image.fromarray(C.clip(0,255).astype('uint8'),'RGBA')
        # 원래 작은 지구 자리를 글자 색으로 덮고 새 지구 올림
        cover=Image.new('L',T.size,0); ImageDraw.Draw(cover).ellipse([cx_-rad-3,cy_-rad-3,cx_+rad+3,cy_+rad+3],fill=255)
        FL=np.zeros((T.size[1],T.size[0],4),np.uint8)
        for yy in range(T.size[1]): FL[yy,:,:3]=np.array(rows[min(max(yy,0),len(rows)-1)]).astype(np.uint8)
        FL[...,3]=255
        T.paste(Image.fromarray(FL,'RGBA'),(0,0),cover)
        T.alpha_composite(gl,(int(round(cx_+GX-d_/2)),int(round(cy_+GY-d_/2))))
        t=T
    MX=364.5-10; SC=float(os.environ.get('SC','0.69'))
bb=t.getbbox(); t=t.crop(bb); MX-=bb[0]
TW=int(t.width*SC); t=t.resize((TW,int(t.height*SC)),Image.LANCZOS)
TX=int(float(os.environ.get('MTARGET','557'))-MX*SC); TX=max(TX,int(os.environ.get('MINX','236'))); TY=762+int(os.environ.get('DY','0'))
PADR=max(0,TX+TW+50-W)
if PADR:
    def padarr(A,val):
        P=np.full((A.shape[0],A.shape[1]+PADR)+A.shape[2:],val,dtype=A.dtype); P[:,:A.shape[1]]=A; return P
    src=padarr(src,255); s2=padarr(s2,255); cm=padarr(cm,False); ym=padarr(ym,False); W=W+PADR
# 줄 고리 안쪽(지구 오른쪽 위)에 남은 옅은 회색 자국 지우기
_yy,_xx=np.mgrid[0:H,0:W]; _rgb=src[...,:3].astype(int)
_pale=(_rgb.min(2)>170)&(_rgb.max(2)-_rgb.min(2)<40)
_side=((_xx-546.5)**2+(_yy-510)**2>229**2)&(_xx>546.5+228*0.55)&(_yy<550)&(_yy>282)
cm=cm&~(_pale&_side)
tl=Image.new('RGBA',(W,H),(0,0,0,0)); tl.paste(t,(TX,TY))
tm=np.array(tl.split()[3])>40
allm=(cm|ym|tm).astype(np.uint8)*255
k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(29,29))
stick=cv2.GaussianBlur(cv2.dilate(allm,k),(0,0),1.0)
out=Image.new('RGBA',(W,H),(255,255,255,255))
sh=Image.fromarray(stick).filter(ImageFilter.GaussianBlur(9)); sha=(np.array(sh)*0.25).astype('uint8')
shl=np.zeros((H,W,4),np.uint8); shl[...,:3]=(40,50,70); shl[...,3]=np.roll(sha,6,axis=0)
out.alpha_composite(Image.fromarray(shl))
wl=np.zeros((H,W,4),np.uint8); wl[...,:3]=255; wl[...,3]=stick; out.alpha_composite(Image.fromarray(wl))
em=np.zeros((H,W,4),np.uint8); em[...,:3]=src.astype(np.uint8); em[...,3]=(cv2.GaussianBlur(cm.astype(np.float32),(0,0),0.7)*255).astype(np.uint8)
out.alpha_composite(Image.fromarray(em))
yl=np.zeros((H,W,4),np.uint8); yl[...,:3]=s2.astype(np.uint8); yl[...,3]=(cv2.GaussianBlur(ym.astype(np.float32),(0,0),0.6)*255).astype(np.uint8)
out.alpha_composite(Image.fromarray(yl)); out.alpha_composite(tl)
if os.environ.get('EMB'):
    E_=Image.fromarray(em); E_.save('emblem_main.png'); Image.fromarray(yl).save('emblem_marks.png')
o=out.convert('RGB'); A=np.array(o); nz=np.where(A.min(axis=2)<250)
o=o.crop((max(0,nz[1].min()-30),max(0,nz[0].min()-30),min(W,nz[1].max()+30),min(H,nz[0].max()+30))); o.save('st_final.png')
