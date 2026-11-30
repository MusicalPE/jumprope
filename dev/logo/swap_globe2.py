from PIL import Image, ImageDraw, ImageFilter
import numpy as np, cv2, sys
BASE=sys.argv[1]; CX,CY,RO=float(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4]); OUT=sys.argv[5]
base=np.array(Image.open(BASE).convert('RGB')).astype(int)
H,W=base.shape[:2]; S=3
tex=np.array(Image.open('globe-tex.png').convert('RGB')).astype(float); TH,TW=tex.shape[:2]
N=int(2*RO*S)+8; C=N/2; OW=8*S; R=RO*S-OW*0.5
import os
Z=float(os.environ.get('ZOOM','1')); lon0,lat0=np.radians(float(os.environ.get('LON','124'))),np.radians(float(os.environ.get('LAT','28')))
y,x=np.mgrid[0:N,0:N]; X=(x-C)/R; Y=-(y-C)/R
inside=np.sqrt(X**2+Y**2)<=1; X=X/Z; Y=Y/Z; rho=np.sqrt(X**2+Y**2)
c=np.arcsin(np.clip(rho,0,1))
lat=np.arcsin(np.clip(np.cos(c)*np.sin(lat0)+np.where(rho>0,Y*np.sin(c)*np.cos(lat0)/np.maximum(rho,1e-9),0),-1,1))
lon=lon0+np.arctan2(X*np.sin(c),rho*np.cos(lat0)*np.cos(c)-Y*np.sin(lat0)*np.sin(c))
u=((np.degrees(lon)+180)%360)/360*(TW-1); v=(90-np.degrees(lat))/180*(TH-1)
col=tex[v.astype(int).clip(0,TH-1),u.astype(int).clip(0,TW-1)]
land=(col[...,1]>col[...,2]).astype(np.uint8)*255
land=cv2.GaussianBlur(land,(0,0),1.6*S/2*Z); land=(land>127)
rng=np.random.default_rng(7)
def nz(sig):
    n=cv2.GaussianBlur(rng.standard_normal((N,N)).astype(np.float32),(0,0),sig); return (n-n.min())/(n.max()-n.min())
lu=land.astype(np.uint8)
dl=cv2.distanceTransform(lu,cv2.DIST_L2,5); do=cv2.distanceTransform(1-lu,cv2.DIST_L2,5)
# 그림책 느낌: 땅은 밝은 초록 + 큼직한 진초록 산 얼룩(2단), 바다는 해안 둘레 얕은 띠 + 깊은 파랑 (경계는 매끈하게)
h=np.clip(dl/(45*S),0,1)**0.8*(0.35+0.65*nz(26*S/3)); h=cv2.GaussianBlur(h.astype(np.float32),(0,0),3*S/3)
mtn=(cv2.GaussianBlur(np.clip((h-0.25)/0.35,0,1).astype(np.float32),(0,0),9*S/3)*land)[...,None]   # 산 쪽으로 갈수록 서서히 진해짐
lc=np.array([120,206,74.])*(1-mtn)+np.array([86,172,62.])*mtn
# 바다: 해안에서 멀어질수록 얕은 하늘빛 → 파랑 → 깊은 남청으로 부드럽게
dd=np.clip(do/(70*S),0,1); dd=cv2.GaussianBlur(dd.astype(np.float32),(0,0),4*S/3)
d1=np.clip(dd/0.25,0,1)[...,None]; d2=np.clip((dd-0.25)/0.75,0,1)[...,None]**0.9
oc=np.array([84,186,240.])*(1-d1)+np.array([42,146,226.])*d1
oc=oc*(1-d2)+np.array([24,104,196.])*d2
img=np.where(land[...,None],lc,oc)
edge=(lu-cv2.erode(lu,np.ones((5,5),np.uint8)))>0
img[edge]=img[edge]*0.82
XX=X*Z; YY=Y*Z; rr=np.sqrt(XX**2+YY**2)
light=np.clip(1.10-0.30*np.sqrt((XX+0.45)**2+(YY-0.5)**2),0.78,1.12)
img=img*light[...,None]*(1-0.18*np.clip(rr,0,1)**4)[...,None]
img=np.clip(img,0,255)
BR=float(os.environ.get('BRIGHT','0'))
if BR>0:
    hsv=cv2.cvtColor(img.astype(np.uint8),cv2.COLOR_RGB2HSV).astype(np.float32)
    hsv[...,2]=np.clip(hsv[...,2]*(1+BR)+10,0,255); hsv[...,1]=np.clip(hsv[...,1]*1.04,0,255)
    img=cv2.cvtColor(hsv.astype(np.uint8),cv2.COLOR_HSV2RGB).astype(np.float64)
rgba=np.zeros((N,N,4)); rgba[...,:3]=img; rgba[...,3]=inside*255
g=Image.fromarray(rgba.astype('uint8'),'RGBA')
d=ImageDraw.Draw(g); d.ellipse([C-RO*S+OW/2,C-RO*S+OW/2,C+RO*S-OW/2,C+RO*S-OW/2],outline=(31,41,55,255),width=OW)
hl=Image.new('L',(N,N),0); ImageDraw.Draw(hl).ellipse([C-R*0.70,C-R*0.80,C-R*0.15,C-R*0.45],fill=120); hl=hl.filter(ImageFilter.GaussianBlur(14*S))
wl=Image.new('RGBA',(N,N),(255,255,255,0)); wl.putalpha(Image.fromarray(np.minimum(np.array(hl),inside*255).astype('uint8'))); g=Image.alpha_composite(g,wl)
g=g.resize((N//S,N//S),Image.LANCZOS)
g.save('globe_only.png')
# keep-mask: rope (orange) + kid pixels over the globe stay from original
r,gg,b=base[...,0],base[...,1],base[...,2]
Yy,Xx=np.mgrid[0:H,0:W]
incircle=(Xx-CX)**2+(Yy-CY)**2<=(RO+2)**2
orange=(r>170)&(gg<170)&(b<110)&(r-b>90)
kidzone=(Yy<CY-RO+75)&(Xx>CX-70)&(Xx<CX+75)
globeish=((gg>r+15)&(gg>b+5))|((b>r+15)&(b>gg+8)&(np.maximum(np.maximum(r,gg),b)>80)&(r>40))|((b>r+60)&(b>gg+30)&(np.maximum(np.maximum(r,gg),b)>120))   # 옛 지구의 초록/밝은 파랑만 (아이의 남색 바지는 남김)
darkpx=np.maximum(np.maximum(r,gg),b)<110
K=(kidzone&(~globeish|darkpx)&~((np.minimum(np.minimum(r,gg),b)>190)&(Xx<CX-35))).astype(np.uint8)*255
ff=255-K; fm=np.zeros((H+2,W+2),np.uint8); cv2.floodFill(ff,fm,(0,0),0)
kid=((K|ff)>0)&kidzone   # 운동화처럼 테두리 안에 갇힌 흰 부분도 아이로
zone=cv2.dilate(orange.astype(np.uint8),np.ones((15,15),np.uint8))>0
greenish=(gg>r+8)&(gg>=b-10)
darkline=np.maximum(np.maximum(r,gg),b)<95
ropelike=((r-gg>55)&(r>120))|((np.minimum(np.minimum(r,gg),b)>185)&(r>=b))
rope=orange|(zone&ropelike&~darkline)
rope=cv2.morphologyEx(rope.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((11,11),np.uint8))>0
keep=(rope|kid)&incircle

# remove the kid's old shadow on globe (green ellipse) -> just replaced by new globe
out=Image.fromarray(base.astype('uint8')).convert('RGBA')
gl=Image.new('RGBA',(W,H),(0,0,0,0)); gl.paste(g,(int(round(CX-g.width/2)),int(round(CY-g.height/2))),g)
km=cv2.GaussianBlur(keep.astype(np.float32),(0,0),0.8)
gla=np.array(gl).astype(float); gla[...,3]=gla[...,3]*(1-np.clip(km*1.3,0,1)); gl=Image.fromarray(gla.astype('uint8'))
out=Image.alpha_composite(out,gl).convert('RGB'); out.save(OUT)
