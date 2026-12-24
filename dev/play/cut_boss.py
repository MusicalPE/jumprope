import numpy as np,cv2
from PIL import Image
U='/mnt/user-data/uploads/'
M={'pudding':'dd00b92f','dragon':'aa35386b','bread':'ec04e217','cloud':'b1bffa1b','sofa':'8c6a852a','puff':'81c3370e',
'hamster':'d85483a2','block':'b179046c','whale':'a371e203','sloth':'fc254d80','alpaca':'a2a3c69b','turtle':'01557672','fox':'07fbb88c','penguin':'f2ddfec4','raccoon':'53dc6b39','macaron':'e1f365d0','owl':'90f8a16a','chameleon':'f2f97317','teacup':'fa955e2a','marsh':'9af2574d','honey':'f71435ec','king':'d77a1f1f'}
for n,f in M.items():
    im=Image.open(U+f+'-image.png').convert('RGB'); s=2576/im.width
    if abs(s-1)>.01: im=im.resize((2576,round(im.height*s)),3)
    a=np.asarray(im).astype(np.float32); H,W=a.shape[:2]; r,g,b=a[...,0],a[...,1],a[...,2]; ex=g-np.maximum(r,b)
    near=cv2.dilate((ex>150).astype(np.uint8),np.ones((13,13)))>0
    al=np.where(near,np.clip(1-(ex-25)/165,0,1),1.)
    c=np.clip((a-np.array([0,255,0])*(1-al[...,None]))/np.maximum(al[...,None],.15),0,255); c[...,1]=np.where(near,np.minimum(c[...,1],np.maximum(c[...,0],c[...,2])+6),c[...,1])
    o=np.dstack([c,al*255]).astype(np.uint8); o[int(H*.86):,2380:]=0; o[o[...,3]<14]=0
    k,lab,st,_=cv2.connectedComponentsWithStats((o[...,3]>40).astype(np.uint8)); ids=sorted(range(1,k),key=lambda i:-st[i,4]); big=sorted(ids[:3],key=lambda i:st[i,0]); grp={i:[i] for i in big}
    for i in ids[3:]:
        if st[i,4]<60: continue
        x,y,w,h=st[i,:4]; 
        def d(j): X,Y,Q,R=st[j,:4]; return max(X-x-w,x-X-Q,0)+max(Y-y-h,y-Y-R,0)*.5+abs((x+w/2)-(X+Q/2))*.05
        grp[min(big,key=d)].append(i)
    for q,j in enumerate(big):
        m=np.isin(lab,grp[j]); m=cv2.dilate(m.astype(np.uint8),np.ones((3,3)))>0; p=o.copy(); p[~m]=0; ys,xs=np.where(p[...,3]>40)
        t=Image.fromarray(p[ys.min():ys.max()+1,xs.min():xs.max()+1]); z=.72 if n!='king' else .82; t=t.resize((round(t.width*z),round(t.height*z)),Image.LANCZOS)
        if n=='whale' and q==2: t=t.transpose(Image.FLIP_LEFT_RIGHT)
        t.save(f'img/{n}-{q}.webp',quality=84,method=6)
