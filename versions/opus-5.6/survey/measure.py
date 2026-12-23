"""추적선·입면·측량표를 하나의 치수 파일(tower.json)로 묶는다.

사용: python measure.py <이미지 폴더> <추적 폴더> <출력 json>
좌표: 도면 위쪽이 +y, 단위 m, 원점은 평면의 회전 중심. 실제 방위는 'rotation' 만큼 반시계로 돌린다.
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.ndimage import gaussian_filter1d

IMG, TRC, OUT = map(Path, sys.argv[1:4])

# ── 1. 층 표고 ─────────────────────────────────────────────────────────────
# 시공 발표 29쪽 GNSS 표(해발)와 10·11·20·22·28쪽의 지상 높이가 만나는 값: 지상 0 = 해발 16.73 m
DATUM = 16.73
gnss = {12: 76.73, 30: 157.63, 48: 231.69, 64: 294.73, 80: 354.73, 95: 408.73, 110: 463.03}
known = {1: 0.0, **{k: round(v - DATUM, 2) for k, v in gnss.items()},
         38: 177.0, 39: 180.6, 44: 200.1, 71: 305.3, 72: 309.2, 76: 323.6, 100: 410.0, 101: 413.65,
         104: 424.0, 107: 434.6, 118: 478.0, 123: 498.8}
ks = sorted(known)
levels = {str(n): round(float(np.interp(n, ks, [known[k] for k in ks])), 3) for n in range(1, 124)}
base = {"B6": -31.6, "B5": -27.4, "B4": -23.0, "B3": -18.6, "B2": -13.2, "B1": -6.6, "mat_bottom": -38.1}

# ── 2. 입면 폭: 구조설계 21쪽 입면의 일점쇄선 ────────────────────────────────
a = np.asarray(Image.open(IMG / "p21-x969.jpeg").convert("L")).astype(int)
zs, ws = [], []
for y in list(range(18, 335, 6)) + list(range(468, 546, 6)) + list(range(655, 930, 12)):
    band = a[max(0, y - 6):y + 7, 0:165]
    dark = np.nonzero((band < 150).any(0))[0]
    zs.append(555 - (y - 15) * 0.6335)
    ws.append(dark.max() - dark.min() - 1.5)
zs, ws = np.array(zs), np.array(ws, float)
k = 71.7 / np.median(ws[zs < 120])
c = np.polynomial.chebyshev.Chebyshev.fit(np.r_[zs, np.linspace(-30, 110, 60)], np.r_[ws * k, np.full(60, 71.7)], 9)
prof = [[float(z), round(float(c(z)), 3)] for z in range(-30, 556, 5)]
for p in prof:
    if p[0] <= 90: p[1] = 71.7

W = lambda z: float(np.interp(z, [p[0] for p in prof], [p[1] for p in prof]))


# ── 3. 평면: 외피 한 장(북서 날개 끝 → 북 → 북동 → 동 → 남동 날개 끝) ──────────
def corners(p):
    """북서 홈의 네 꼭짓점과 남동 홈의 네 꼭짓점을 찾는다."""
    c = (p.min(0) + p.max(0)) / 2
    q = p - c
    d = (-q[:, 0] - q[:, 1]) / np.sqrt(2)          # 북서 방향 거리 (이미지 y 아래)
    s = (q[:, 0] - q[:, 1]) / np.sqrt(2)           # 북서 축에 직각
    near = np.abs(s) < 90
    up = near & (s > 0) & (d > 0)
    dn = near & (s < 0) & (d > 0)
    tipN = np.nonzero(up)[0][np.argmax((d + .55 * -s)[up])]
    tipW = np.nonzero(dn)[0][np.argmax((d + .55 * s)[dn])]
    return c, q, d, s, tipN, tipW


def shells(name, z):
    p = np.load(TRC / f"{name}.npy")
    c, q, d, s, tn, tw = corners(p)
    scale = W(z) / ((np.ptp(q[:, 0]) + np.ptp(q[:, 1])) / 2)
    q = np.c_[q[:, 0], -q[:, 1]] * scale
    n = len(q)
    # 남동 홈의 꼭짓점은 북서 꼭짓점을 180도 돌린 자리
    ts = np.argmin(np.hypot(*(q + q[tw]).T))       # 동측 끝 = 서측 끝의 대칭점
    tn2 = np.argmin(np.hypot(*(q + q[tn]).T))
    def run(i, j):
        idx = np.arange(i, i + ((j - i) % n) + 1) % n
        return q[idx]
    A = run(tn, ts)
    if len(A) > n * .7: A = run(ts, tn)[::-1]
    B = -run(tn2, tw) if len(run(tn2, tw)) < n * .7 else -run(tw, tn2)[::-1]
    def even(P, m=241):
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        P = np.c_[gaussian_filter1d(P[:, 0], 9, mode="nearest"), gaussian_filter1d(P[:, 1], 9, mode="nearest")] if m else P
        P[0], P[-1] = P[0], P[-1]
        t = np.linspace(0, s[-1], m)
        return np.c_[np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])]
    S = (even(A) + even(B)) / 2
    for ch in (0, 1):
        S[3:-3, ch] = gaussian_filter1d(S[:, ch], 2.5, mode="nearest")[3:-3]
    # 홈: 북서 축 좌표계에서 날개 끝 간격의 절반(g)과 되돌림 깊이(e)
    ax = np.array([-1, 1]) / np.sqrt(2)
    lat = np.array([1, 1]) / np.sqrt(2)
    g = float(abs(q[tn] @ lat - q[tw] @ lat) / 2)
    near = np.abs(q @ lat) < g * .5
    far = q @ ax > 0
    chamfer = float(np.median((q @ ax)[near & far]))
    e = float(min(q[tn] @ ax, q[tw] @ ax) - chamfer)
    arc = float(np.hypot(*np.diff(S, axis=0).T).sum())
    return dict(z=z, scale=round(scale, 5), shell=np.round(S, 3).tolist(), half_gap=round(g, 3), return_depth=round(e, 3),
                chamfer=round(chamfer, 3), tip=round(float(q[tn] @ ax), 3), arc=round(arc, 2))


plans = {k: shells(n, z) for k, n, z in (("office", "p14", 118.0), ("officetel", "p16", 207.5), ("hotel", "p18", 392.0))}


# ── 4. 코어벽·기둥 ─────────────────────────────────────────────────────────
def walls(name, key):
    img = np.asarray(Image.open(IMG / name).convert("L")).astype(float)
    p = np.load(TRC / f"{name[:3]}.npy"); c = (p.min(0) + p.max(0)) / 2; sc = plans[key]["scale"]
    g = (img > 150) & (img < 218)
    g = ndi.binary_opening(ndi.binary_closing(g, np.ones((2, 2))), np.ones((3, 3)))
    rect = []
    m = g.copy()
    while True:                                     # 가장 큰 직사각형부터 떼어 낸다
        h = np.zeros(m.shape[1], int); best = (0,)
        for y in range(m.shape[0]):
            h = np.where(m[y], h + 1, 0)
            st = []
            for x in range(len(h) + 1):
                cur = h[x] if x < len(h) else 0
                s = x
                while st and st[-1][1] >= cur:
                    s, v = st.pop()
                    if v * (x - s) > best[0]: best = (v * (x - s), s, y - v + 1, x, y + 1)
                st.append((s, cur))
        if best[0] < 60: break
        _, x0, y0, x1, y1 = best
        m[max(0, y0 - 1):y1 + 1, max(0, x0 - 1):x1 + 1] = False
        rect.append([round((x0 - .5 - c[0]) * sc, 3), round(-(y1 + .5 - c[1]) * sc, 3), round((x1 + .5 - c[0]) * sc, 3), round(-(y0 - .5 - c[1]) * sc, 3)])
    sq = [r for r in rect if abs((r[2] - r[0]) - (r[3] - r[1])) < .35 and 2.2 < r[2] - r[0] < 3.6]
    rest = [r for r in rect if r not in sq]
    return rest, [[round((r[0] + r[2]) / 2, 3), round((r[1] + r[3]) / 2, 3), round(((r[2] - r[0]) + (r[3] - r[1])) / 2, 3)] for r in sq]


for key, name in (("office", "p14-x698.jpeg"), ("officetel", "p16-x763.jpeg"), ("hotel", "p18-x817.jpeg")):
    w, sq = walls(name, key)
    plans[key]["core_walls"], plans[key]["columns"] = w, sq
    xs = [r[0] for r in w] + [r[2] for r in w]; ys = [r[1] for r in w] + [r[3] for r in w]
    plans[key]["core_box"] = [min(xs), min(ys), max(xs), max(ys)]

# 호텔층 외곽 상자기둥: 작은 속 빈 사각형
img = np.asarray(Image.open(IMG / "p18-x817.jpeg").convert("L")).astype(float)
p = np.load(TRC / "p18.npy"); c = (p.min(0) + p.max(0)) / 2; sc = plans["hotel"]["scale"]
lab, n = ndi.label(img < 130, np.ones((3, 3)))
hc = []
for i, sl in enumerate(ndi.find_objects(lab), 1):
    h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
    if 5 <= h <= 13 and 5 <= w <= 13:
        x, y = (sl[1].start + sl[1].stop) / 2, (sl[0].start + sl[0].stop) / 2
        if not (195 < x < 590 and 175 < y < 555): hc.append([round((x - c[0]) * sc, 2), round(-(y - c[1]) * sc, 2)])
plans["hotel"]["box_columns"] = hc

OUT.write_text(json.dumps(dict(rotation=22.9, levels=levels, basement=base, profile=prof, plans=plans), ensure_ascii=False))
print("levels", {k: levels[k] for k in ("12", "30", "39", "48", "64", "76", "95", "107", "123")})
print("width", {z: round(W(z), 1) for z in (0, 100, 150, 207, 270, 330, 392, 434, 480, 500, 530, 555)})
for k, v in plans.items():
    print(k, {q: v[q] for q in ("scale", "half_gap", "return_depth", "chamfer", "tip", "arc", "core_box")}, "walls", len(v["core_walls"]), "cols", [c[2] for c in v["columns"]], "box", len(v.get("box_columns", [])))
