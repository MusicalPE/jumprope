"""새 로고를 화면 그림·링크 미리보기 그림·브랜드 파일에 반영"""
import os
from PIL import Image
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); O=os.path.join(R,'dev/logo/out/')
def L(n): return Image.open(O+n+'.png').convert('RGB')
def fit(im,w,h,pad=0):
    c=Image.new('RGB',(w,h),'white'); t=im.copy(); t.thumbnail((w-2*pad,h-2*pad),Image.LANCZOS); c.paste(t,((w-t.width)//2,(h-t.height)//2)); return c
# 현황판·기록실 머리 그림
e=L('JumpEarth_school'); e.save(os.path.join(R,'img/jump-earth-logo.webp'),quality=90,method=6); print('hero',e.size)
for f,n in [('jumpers-logo','Jumpers_school'),('jump-earth-club-logo','JumpEarth_club'),('jumpers-club-logo','Jumpers_club')]:
    L(n).save(os.path.join(R,'img',f+'.webp'),quality=90,method=6)
# 링크 미리보기(왼쪽 흰 칸 560x630)
for og,n in [('og-app','JumpUs_school'),('og-board','JumpEarth_school'),('og-hall','Jumpers_school'),('og-club-app','JumpUs_club'),('og-club-board','JumpEarth_club'),('og-club-hall','Jumpers_club')]:
    p=os.path.join(R,'img',og+'.jpg'); im=Image.open(p).convert('RGB'); im.paste(fit(L(n),560,630,18),(0,0)); im.save(p,quality=90)
# 브랜드 파일(1100x824 흰 바탕)
for f,n in [('jump-us-logo','JumpUs_school'),('jumpers-logo','Jumpers_school'),('jump-us-club-logo','JumpUs_club'),('jump-earth-club-logo','JumpEarth_club'),('jumpers-club-logo','Jumpers_club')]:
    fit(L(n),1100,824,10).save(os.path.join(R,'share/brand/files',f+'.png'),optimize=True)
fit(L('JumpEarth_school'),1536,1024,20).save(os.path.join(R,'share/brand/files/jump-earth-logo-v3.png'),optimize=True)
