"""가까이서 보는 작업장. 벽 철근과 거푸집, 작업대 널판, 난간과 그물, 데크와 보의 열린 칸."""
import math
import bpy
import numpy as np
from . import spec as T
from .kit import Geo, Z, aim, boxes, hsec, members, ngon, nrm, pipe, plate, rect, revolve, rng, scatter, sheet, tubes, xf, yaw, steady


def wall_rebar(a, b, th, z0, h, sp=.20, r=.016, rows=(), seed=0, lap=.9, skip=(), m="rebar_rib", lean=.010):
    """벽 철근: 두 면의 수직근(높이가 번갈아 lap만큼 다르다), 묶은 수평근 rows(높이 목록), 폭 고정근과 결속선. a→b 평면 점."""
    q = np.random.default_rng(seed); g = Geo(); a, b = np.asarray(a, float), np.asarray(b, float); d = nrm(b - a); n = np.array([-d[1], d[0]]); L = np.hypot(*(b - a)); s = np.arange(sp / 2, L, sp); s = s[[not any(u <= v <= w for u, w in skip) for v in s]]; k = len(s)
    for sd in (-1, 1):
        o = n * sd * (th / 2 - .06); P = a + d * (s + q.normal(0, .006, k))[:, None] + o; H = h + lap * (np.arange(k) % 2) + q.normal(0, .025, k); tl = q.normal(0, lean, (k, 2)); members(g, np.c_[P, np.full(k, z0 - .4)], np.c_[P + tl * (H[:, None]), z0 + H], ngon(r, 9), m, smooth=True)
        cp = q.random(k) < .30; members(g, np.c_[P[cp] + tl[cp] * .55, z0 + np.full(cp.sum(), .50)], np.c_[P[cp] + tl[cp] * .68, z0 + np.full(cp.sum(), .64)], ngon(r * 1.75, 10), "steel_grey", smooth=True)          # 커플러
        for z in rows:
            t = np.arange(0, L, 5.8); u = np.minimum(t + 6.6, L + .3); w = n * sd * (th / 2 - .06 + r * 2.1); zz = z0 + z + q.normal(0, .008, len(t)); members(g, np.c_[a + d * t[:, None] + w, zz], np.c_[a + d * u[:, None] + w, zz + q.normal(0, .006, len(t))], ngon(r * .82, 8), m, smooth=True); c = P + n * sd * r * .9; f = (np.arange(k) + int(z * 5)) % 2 == 0
            boxes(g, np.c_[c[f], np.full(f.sum(), z0 + z)], (.030, .030, .030), "wire", yaw=math.atan2(d[1], d[0]) + .5)
    for z in list(rows)[::2]:
        t = np.arange(.35, L, .8); members(g, np.c_[a + d * t[:, None] - n * th / 2, np.full(len(t), z0 + z)], np.c_[a + d * t[:, None] + n * th / 2, np.full(len(t), z0 + z)], ngon(.006, 6), m)
    return g


def forms(a, b, th, top=.12, depth=2.6, seed=0):
    """벽 거푸집 양면의 윗부분: 합판, 목재 종보, 강재 띠장, 조임봉과 나비너트."""
    q = np.random.default_rng(seed); g = Geo(); a, b = np.asarray(a, float), np.asarray(b, float); d = nrm(b - a); n = np.array([-d[1], d[0]]); L = np.hypot(*(b - a)); an = math.atan2(d[1], d[0]); k = max(int(round(L / 2.44)), 1); w = L / k; m0 = (a + b) / 2
    for sd in (-1, 1):
        for i in range(k): c = a + d * w * (i + .5) + n * sd * (th / 2 + .011); boxes(g, [[*c, top - depth / 2 + q.normal(0, .003)]], (w - .004, .021, depth), "form_face", yaw=an)
        t = np.arange(.15, L, .30); P = a + d * t[:, None] + n * sd * (th / 2 + .022 + .08); boxes(g, np.c_[P, np.full(len(t), top - depth / 2 - .02)], (.06, .16, depth - .06), "timber", yaw=an, part=q.random(len(t)))
        for z in (top - .42, top - 1.5): members(g, [[*(a + n * sd * (th / 2 + .25)), z]], [[*(b + n * sd * (th / 2 + .25)), z]], hsec(.14, .12, .008, .012), "acs_yellow", up=np.r_[n, 0]); t = np.arange(.6, L, 1.2); P = a + d * t[:, None]; tubes(g, np.c_[P + n * sd * (th / 2), np.full(len(t), z)], np.c_[P + n * sd * (th / 2 + .42), np.full(len(t), z)], .010, "galv", 8); boxes(g, np.c_[P + n * sd * (th / 2 + .335), np.full(len(t), z)], (.13, .03, .13), "steel_grey", yaw=an); tubes(g, np.c_[P + n * sd * (th / 2 + .35), np.full(len(t), z)], np.c_[P + n * sd * (th / 2 + .39), np.full(len(t), z)], .034, "galv", 6)
    return g


def planks(rects, z=0.0, seed=0, m="deck_ply", t=.021, sheet_=(2.44, 1.22), joist=True):
    """합판을 깐 작업대. rects: [(x0, y0, x1, y1)…]. 장마다 결과 색이 다르고 이음매가 살짝 어긋난다."""
    q = np.random.default_rng(seed); g = Geo()
    for x0, y0, x1, y1 in rects:
        lx, ly = sheet_ if (x1 - x0) >= (y1 - y0) else sheet_[::-1]; nx, ny = max(int(math.ceil((x1 - x0) / lx)), 1), max(int(math.ceil((y1 - y0) / ly)), 1); C, S = [], []
        for j in range(ny):
            off = (j % 2) * lx / 2 if lx > ly else 0
            for i in range(-1, nx + 1):
                u0, u1 = max(x0 + i * lx - off, x0), min(x0 + (i + 1) * lx - off, x1); v0, v1 = y0 + j * ly, min(y0 + (j + 1) * ly, y1)
                if u1 - u0 < .1 or v1 - v0 < .1: continue
                C.append(((u0 + u1) / 2, (v0 + v1) / 2, z - t / 2 + q.normal(0, .0022))); S.append((u1 - u0 - .006, v1 - v0 - .006, t))
        if not C: continue
        boxes(g, C, S, m, part=q.random(len(C)), uvo=q.random((len(C), 1, 1, 2)) * 20)
        if joist: xs = np.arange(x0 + .2, x1, .6); boxes(g, np.c_[xs, np.full(len(xs), (y0 + y1) / 2), np.full(len(xs), z - t - .08)], (.08, y1 - y0, .16), "timber")
    return g


def guard(path, h=1.25, net="net_green", post=1.5, seed=0, toe=.18, m="galv", clamp_=True):
    """가설 난간: 강관 기둥과 세 줄 난간, 클램프, 발끝막이, 안쪽에 댄 그물."""
    q = np.random.default_rng(seed); g = Geo(); P = np.asarray(path, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; k = max(int(round(L[-1] / post)), 1); s = np.linspace(0, L[-1], k + 1); at = lambda v: np.stack([np.interp(v, L, P[:, i]) for i in range(3)], -1); Q = at(s); tl = np.c_[q.normal(0, .012, (k + 1, 2)), np.zeros(k + 1)]; tubes(g, Q - Z * .25, Q + tl + Z * (h + q.uniform(.04, .22, k + 1))[:, None], .0243, m, 12)
    for f in (.32, .68, 1.0):
        t = np.arange(0, L[-1], 3.9); A, B = at(t), at(np.minimum(t + 4.2, L[-1])); o = np.c_[q.normal(0, .006, (len(t), 2)), np.zeros(len(t))]; tubes(g, A + o + Z * h * f, B + o + Z * h * f, .0243, m, 12)
        if clamp_: boxes(g, Q + Z * h * f, (.075, .075, .07), "clamp", yaw=q.random(k + 1))
    d = nrm(np.diff(P, axis=0))
    for a, b, e in zip(P[:-1], P[1:], d): members(g, [a + Z * toe / 2], [b + Z * toe / 2], rect(.02, toe), "timber")
    if net:
        from .plant import cloth
        for i in range(k):
            a, b = Q[i], Q[i + 1]; e = nrm(b - a); n = np.array([e[1], -e[0]]); cloth(g, a[:2] - n * .03, b[:2] - n * .03, a[2] + .02, a[2] + h * q.uniform(.90, .98), n, net, 9, 7, .05, .06)
    return g


def ibeam(L, h=.45, b=.20, tw=.009, tf=.014, m="primer_new", holes=True, clip=True):
    """달아 올리는 철골 보: 필릿, 끝단 볼트 구멍 덧판, 스티프너, 걸이 고리, 부재 번호. x 방향, 원점은 가운데."""
    g = Geo(); members(g, [[-L / 2, 0, 0]], [[L / 2, 0, 0]], hsec(h, b, tw, tf, .012), m)
    for x in np.linspace(-L * .3, L * .3, 3):
        for sd in (-1, 1): boxes(g, [[x, sd * (tw / 2 + (b - tw) / 4), 0]], (.010, (b - tw) / 2 - .006, h - 2 * tf - .004), m)
    for sx in (-1, 1):
        for z in np.linspace(-h * .3, h * .3, 5):
            for y in (-1, 1): tubes(g, [[sx * (L / 2 - .05), y * (tw / 2 + .0005), z]], [[sx * (L / 2 - .05), y * (tw / 2 + .0015), z]], .0115, "cw_dark", 14)
        boxes(g, [[sx * L * .24, 0, h / 2 + .055]], (.12, .02, .11), "steel_grey"); a = np.linspace(-.15, 1.15, 16) * np.pi; pipe(g, np.c_[np.full(16, sx * L * .24), .045 * np.cos(a), h / 2 + .11 + .055 * np.sin(a) * 1.0], .010, "galv", 10)
    return g


def deck_edge(x0, y0, x1, y1, z, open_=(), seed=0, rib=.30):
    """합성 데크: 골이 진 강판 위 철망, 가장자리 마감 앵글. 콘크리트를 치기 전 상태."""
    q = np.random.default_rng(seed); g = Geo(); n = int((x1 - x0) / rib); u = []; h = .06
    for i in range(n): b = x0 + i * rib; u += [(b, 0), (b + .09, 0), (b + .12, h), (b + .27, h)]
    u.append((x0 + n * rib, 0)); u = np.array(u); P = np.stack([np.c_[u[:, 0], np.full(len(u), y), z + u[:, 1] - h] for y in np.linspace(y0, y1, 3)]); sheet(g, P, "deck_galv", False, True); return g


steady(globals())
