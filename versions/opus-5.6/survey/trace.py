"""도면 래스터 → 미터 좌표. 구조설계 발표(김종호) PDF 14·16·18·21쪽의 원본 이미지를 추적한다.

사용: python trace.py <이미지 폴더> <출력 폴더>
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2])


def load(name):
    return np.asarray(Image.open(SRC / name).convert("L")).astype(float)


def outside(img, thr=200):
    """바깥 흰 영역을 채워 가장 바깥 선(외피 끝선)을 남긴다."""
    ink = img < thr
    lab, n = ndi.label(~ink)
    edge = set(lab[0]) | set(lab[-1]) | set(lab[:, 0]) | set(lab[:, -1])
    edge.discard(0)
    return np.isin(lab, list(edge))


def boundary(mask):
    """마스크의 가장 큰 덩어리 외곽을 시계 방향 픽셀 열로 따라간다 (Moore 이웃)."""
    lab, n = ndi.label(mask)
    big = 1 + np.argmax(ndi.sum(mask, lab, range(1, n + 1)))
    m = np.pad(lab == big, 2)
    ys, xs = np.nonzero(m)
    start = (ys.min(), xs[ys == ys.min()].min())
    nb = [(-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1)]
    pts, cur, back = [start], start, 6
    for _ in range(40000):
        for k in range(1, 9):
            d = (back + k) % 8
            q = (cur[0] + nb[d][0], cur[1] + nb[d][1])
            if m[q]:
                back = (d + 4) % 8
                cur = q
                break
        if cur == start and len(pts) > 20:
            break
        pts.append(cur)
    p = np.array(pts, float)[:, ::-1] - 2
    return p


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name in ("p14-x698.jpeg", "p16-x763.jpeg", "p18-x817.jpeg"):
        img = load(name)
        body = ~outside(img)
        body = ndi.binary_opening(body, iterations=1)
        p = boundary(body)
        grey = (img > 150) & (img < 215)
        grey = ndi.binary_opening(grey, iterations=2)
        lab, n = ndi.label(grey)
        boxes = []
        for i, sl in enumerate(ndi.find_objects(lab), 1):
            h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
            fill = (lab[sl] == i).mean()
            if 24 < h < 42 and 24 < w < 42 and fill > .9:
                boxes.append(((sl[1].start + sl[1].stop) / 2, (sl[0].start + sl[0].stop) / 2, w, h))
        print(name, img.shape, "outline", len(p), "x", p[:, 0].min(), p[:, 0].max(), "y", p[:, 1].min(), p[:, 1].max())
        print("  columns", [(round(a, 1), round(b, 1), w, h) for a, b, w, h in boxes])
        core = ndi.binary_opening(grey, iterations=1)
        ys, xs = np.nonzero(core)
        big = [(sl[1].start, sl[1].stop, sl[0].start, sl[0].stop) for sl in ndi.find_objects(lab)]
        cx = [b for b in big if (b[1] - b[0]) * (b[3] - b[2]) > 1500 and not (24 < b[1] - b[0] < 42 and 24 < b[3] - b[2] < 42)]
        print("  core x", min(b[0] for b in cx), max(b[1] for b in cx), "y", min(b[2] for b in cx), max(b[3] for b in cx))
        np.save(OUT / (name[:3] + ".npy"), p)
        im = Image.open(SRC / name).convert("RGB")
        d = ImageDraw.Draw(im)
        d.line([tuple(q) for q in p] + [tuple(p[0])], fill=(255, 0, 80), width=2)
        im.save(OUT / (name[:3] + "-trace.png"))
