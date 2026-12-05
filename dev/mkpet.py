# 동물 그림 넣기: dev/pets-src/종류-단계.png (흰 배경) → img/pets/종류-단계.webp (투명 배경, 단계가 오를수록 크게)
#   python3 dev/mkpet.py dog   → 그 뒤 index.html 의 PETS.IMG 에 'dog-1': 1 … 을 적음
import sys, os, numpy as np, cv2
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); W, H = 600, 568; K = [0.62, 0.72, 0.82, 0.92, 1.0]
def cut(path):
    im = np.array(Image.open(path).convert('RGB')); h, w = im.shape[:2]
    near = (im.min(axis=2) > 232).astype(np.uint8)            # 흰 배경 후보
    mask = np.zeros((h + 2, w + 2), np.uint8); bg = near.copy()
    for x, y in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):   # 바깥과 이어진 흰색만 배경 (눈의 흰 점은 남김)
        if bg[y, x] == 1: cv2.floodFill(bg, mask, (x, y), 2)
    a = np.where(bg == 2, 0, 255).astype(np.uint8)
    a = cv2.GaussianBlur(cv2.erode(a, np.ones((3, 3), np.uint8)), (0, 0), 0.8)   # 가장자리 흰 띠 없애고 부드럽게
    ys, xs = np.where(a > 20); box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    return Image.fromarray(np.dstack([im, a]), 'RGBA').crop(box)
for kind in sys.argv[1:]:
    for st in range(1, 6):
        c = cut(HERE + '/pets-src/%s-%d.png' % (kind, st)); k = K[st - 1]
        s = min(W * 0.96 * k / c.width, H * 0.96 * k / c.height); c = c.resize((max(1, round(c.width * s)), max(1, round(c.height * s))), Image.LANCZOS)
        out = Image.new('RGBA', (W, H), (0, 0, 0, 0)); out.paste(c, ((W - c.width) // 2, H - c.height - 6), c)   # 바닥에 맞춤
        out.save(HERE + '/../img/pets/%s-%d.webp' % (kind, st), quality=88, method=6); print(kind, st, c.size)
