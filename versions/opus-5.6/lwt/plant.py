"""장비와 가설. 크레인, 자동상승 거푸집, 노란 보호 스크린, 공용 호이스트, 콘크리트 분배기, 그물.
색과 비례는 2013~14년 현장 사진에서 보고 정했다."""
import bpy
import numpy as np
from . import spec as T
from .kit import Geo, Z, aim, boxes, csec, hollow, hsec, lsec, members, ngon, nrm, pipe, plate, rect, revolve, rng, scatter, sheet, tubes, xf, yaw, steady


def lattice(g, A, B, w0, h0, w1=None, h1=None, bay=1.5, rc=.05, rl=.022, m="crane_red", up=Z, m2=None, bands=None, end=0.0):
    """네 가닥 격자 붐. (w0,h0) → (w1,h1), end 비율만큼 양 끝이 뾰족해진다. bands: [(끝 비율, 재질)…]"""
    A, B = np.asarray(A, float), np.asarray(B, float); w1, h1 = w1 or w0, h1 or h0; L = np.linalg.norm(B - A); n = max(int(round(L / bay)), 2); t = np.linspace(0, 1, n + 1)
    d = nrm(B - A); r = np.cross(d, up); r = nrm(r); u = np.cross(r, d)
    s = np.clip(np.minimum(t, 1 - t) / end, .22, 1) if end else np.ones(n + 1)
    W, H = (w0 + (w1 - w0) * t) * s / 2, (h0 + (h1 - h0) * t) * s / 2; C = A + (B - A) * t[:, None]
    P = np.stack([C + r * (a * W)[:, None] + u * (b * H)[:, None] for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 1)
    mt = np.array([m] * n, object)
    if bands:
        for lim, mm in bands[::-1]: mt[(t[:-1] + t[1:]) / 2 < lim] = mm
    for mm in dict.fromkeys(mt):
        k = np.where(mt == mm)[0]
        for c in range(4):
            tubes(g, P[k, c], P[k + 1, c], rc, mm, 8, caps=False)
            e = (c + 1) % 4; z = k % 2 == 0
            tubes(g, np.where(z[:, None], P[k, c], P[k, e]), np.where(z[:, None], P[k + 1, e], P[k + 1, c]), rl, mm, 6, caps=False)
            tubes(g, P[k, c], P[k, e], rl, mm, 6, caps=False)
    for q in (0, -1):
        for c in range(4): tubes(g, P[q, c][None], P[q, (c + 1) % 4][None], rl * 1.4, mt[q], 6)
    return P


def handrail(g, path, h=1.1, post=1.5, m="rail", r=.021, mid=True, closed=False, toe=True):
    P = np.asarray(path, float); P = np.vstack([P, P[:1]]) if closed else P
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1); s = np.r_[0, np.cumsum(seg)]; q = np.linspace(0, s[-1], max(int(s[-1] / post), 1) + 1); Q = np.stack([np.interp(q, s, P[:, i]) for i in range(3)], 1)
    tubes(g, Q, Q + Z * h, r, m, 6)
    for k in ((1.0, .52) if mid else (1.0,)): tubes(g, P[:-1] + Z * h * k, P[1:] + Z * h * k, r, m, 6)
    if toe: members(g, P[:-1] + Z * .06, P[1:] + Z * .06, rect(.01, .12), m)


def crane(name="crane", boom=58.0, scheme="red", luff=62.0, hook=26.0, mast=34.0, counter=8.6, cab="cab_white", seed=1):
    """러핑 지브 타워크레인. 원점은 선회링 중심, +y가 붐 방향. 반환 Geo (마스트 포함, 아래로 mast 만큼)."""
    g = Geo(); Y, R = {"red": ("crane_white", "crane_red"), "orange": ("crane_orange", "crane_orange"), "yellow": ("crane_yellow", "crane_yellow")}[scheme]
    base = "crane_white" if scheme == "red" else Y
    M = Geo()                                                                                      # 마스트 (돌지 않는다)
    lattice(M, [0, 0, -mast], [0, 0, -.7], 2.45, 2.45, bay=2.25, rc=.11, rl=.05, m=base, up=np.array([0, 1.0, 0]))
    P = np.arange(-mast, -1.5, 2.25); 
    tubes(M, np.c_[np.full(len(P), -.35), np.full(len(P), .75), P], np.c_[np.full(len(P), .05), np.full(len(P), .75), P], .014, "galv", 5)   # 사다리
    for x in (-.35, .05): members(M, [[x, .75, -mast]], [[x, .75, -.8]], rect(.05, .02), "galv")
    revolve(M, [(1.5, -.75), (1.62, -.7), (1.62, -.42), (1.5, -.38), (1.5, -.75)], None, "crane_grey", 40)
    revolve(g, [(1.0, -.36), (1.68, -.36), (1.72, -.3), (1.72, -.08), (1.0, -.05)], None, base, 40)
    # 선회대: 긴 상자보 두 줄과 가로보
    for x in (-1.05, 1.05): boxes(g, [[x, -2.7, .32]], (.34, 11.6, .72), base)
    boxes(g, [[0, y, .3] for y in (-8.2, -6.2, -4.1, -1.7, .9, 2.6)], (2.1, .28, .5), base)
    boxes(g, [[0, -5.0, .71]], (3.7, 7.4, .04), "grating"); handrail(g, [[1.85, 1.0, .73], [1.85, -8.7, .73], [-1.85, -8.7, .73], [-1.85, 1.0, .73]], m=base)
    # 평형추: 매달린 강판 콘크리트 블록
    for i in range(6): boxes(g, [[-1.25 + .5 * i, -counter, -.55 + .02 * (i % 2)]], (.44, 1.9, 2.5), "counter")
    boxes(g, [[0, -counter, .95]], (3.3, 2.1, .22), base)
    # 권상 드럼·동력실
    for y, r in ((-4.9, .62), (-3.1, .55)):
        Mx = xf([[0, y, 1.5]], aim([[1.0, 0, 0]]))[0]; revolve(g, [(0, -.95), (r + .22, -.95), (r + .22, -.86), (r, -.86), (r, .86), (r + .22, .86), (r + .22, .95), (0, .95)], Mx, "crane_grey", 28)
        for k in range(26): pass
        revolve(g, [(r + .015 + .012 * (j % 2), -.84 + j * .042) for j in range(41)], Mx, "wire", 28); boxes(g, [[1.12, y, 1.25], [-1.12, y, 1.25]], (.1, 1.1, 1.3), base)
    boxes(g, [[0, -6.75, 1.62]], (2.7, 1.7, 1.75), "machine"); boxes(g, [[0, -6.75, 2.53]], (2.8, 1.8, .06), base)
    for k in range(9): boxes(g, [[1.37, -7.3 + k * .14, 1.6]], (.02, .09, 1.2), "cw_louver"); boxes(g, [[-1.37, -7.3 + k * .14, 1.6]], (.02, .09, 1.2), "cw_louver")
    tubes(g, [[.7, -6.9, 2.5]], [[.7, -6.9, 3.4]], .08, "crane_grey", 12)
    # A 프레임
    top = np.array([0, -5.4, 10.4])
    for x in (-1, 1):
        members(g, [[x * 1.05, -1.4, .7]], [[x * .5, *top[1:]]], rect(.26, .3), base); members(g, [[x * 1.05, -7.9, .7]], [[x * .5, *top[1:]]], rect(.2, .22), base)
        members(g, [[x * .86, -3.0, 4.6]], [[x * .82, -6.9, 4.6]], rect(.12, .14), base)
    boxes(g, [top], (1.6, .5, .42), base); members(g, [[-.88, -2.7, 4.0]], [[.88, -2.7, 4.0]], rect(.12, .14), base)
    for x in (-.4, -.15, .15, .4): revolve(g, [(.1, -.05), (.36, -.06), (.31, -.02), (.31, .02), (.36, .06), (.1, .05)], xf([top + [x, .1, .36]], aim([[1.0, 0, 0]]))[0], "crane_grey", 24)
    # 조종실
    c = np.array([1.95, 1.35, .55]); boxes(g, [c + [0, 0, .06], c + [0, 0, 2.16]], (1.28, 1.9, .1), cab); boxes(g, [c + [0, -.9, 1.1]], (1.28, .08, 2.1), cab)
    boxes(g, [c + [0, .02, 1.12]], (1.2, 1.78, 2.0), "glass_cab"); boxes(g, [c + [sx * .61, sy * .9, 1.1] for sx in (-1, 1) for sy in (-1, 1)], (.07, .07, 2.05), cab); boxes(g, [c + [0, .92, .8], c + [.63, 0, .8]], (.06, .06, .06), cab)
    boxes(g, [c + [.62, -.1, .42]], (.05, 1.7, .7), cab); boxes(g, [[c[0], c[1] - .15, .98]], (.5, .5, .5), "cw_dark"); boxes(g, [[1.6, 1.3, .3]], (.9, 1.4, .3), base)
    # 붐 (세 토막 색띠)
    a = np.radians(luff); d = np.array([0, np.cos(a), np.sin(a)]); u = np.array([0, -np.sin(a), np.cos(a)]); f = np.array([0, 1.5, .95]); tip = f + d * boom
    bands = [(.10, R), (.42, Y), (.55, R), (.86, Y), (1.0, R)] if scheme == "red" else None
    Q = lattice(g, f, tip, 2.25, 2.05, 1.7, 1.5, 2.1, .075, .034, Y, u, bands=bands, end=.11)
    boxes(g, [[-.72, 1.5, .9], [.72, 1.5, .9]], (.18, .7, .7), base); tubes(g, [[-1.0, 1.5, .95]], [[1.0, 1.5, .95]], .1, "crane_grey", 14)
    k = np.arange(1, len(Q) - 1); members(g, (Q[k[:-1], 0] + Q[k[:-1], 1]) / 2 + u * .06, (Q[k[1:], 0] + Q[k[1:], 1]) / 2 + u * .06, rect(.5, .03), "grating", up=u)     # 붐 안 보행로
    head = tip + u * .55; boxes(g, [tip], (1.15, .7, .5), R)
    for x in (-.35, 0, .35): revolve(g, [(.1, -.06), (.44, -.07), (.38, -.02), (.38, .02), (.44, .07), (.1, .06)], xf([tip + d * .5 + [x, 0, 0]], aim([[1.0, 0, 0]]))[0], "crane_grey", 26)
    boxes(g, [tip + d * .2 + u * .5], (.12, .12, .5), "crane_grey"); revolve(g, [(0, 0), (.09, .02), (.09, .16), (0, .2)], xf([tip + d * .2 + u * .78])[0], "lamp_red", 12)
    # 러핑 로프 (붐 끝 ↔ A 프레임)와 지지봉
    for x in (-.42, -.2, .2, .42): tubes(g, [top + [x, .3, .4]], [f + d * boom * .87 + u * 1.0 + [x, 0, 0]], .016, "wire", 5, False)
    bridle = top + (f + d * boom * .87 + u - top) * .28; boxes(g, [bridle], (1.1, .5, .3), "crane_grey")
    # 권상 로프, 후크 블록
    hk = tip + d * .5 + np.array([0, .38, -hook])
    for x in (-.16, .16): tubes(g, [tip + d * .5 + [x, .38, 0]], [hk + [x * .9, 0, .9]], .014, "wire", 5, False)
    tubes(g, [top + [.15, .1, .6]], [tip + d * .4 + u * .45 + [.1, 0, 0]], .014, "wire", 5, False)
    boxes(g, [hk + [0, 0, .55]], (.34, .62, 1.0), "crane_yellow"); boxes(g, [hk + [-.22, 0, .55], hk + [.22, 0, .55]], (.06, .75, 1.2), "crane_grey")
    t = np.linspace(-.35, 1.25, 20) * np.pi; pipe(g, np.c_[np.zeros(20), .2 * np.cos(t), -.42 + .2 * np.sin(t)] + hk, np.linspace(.03, .062, 20), "crane_grey", 10); tubes(g, [hk + [0, .0, .1]], [hk + [0, .02, -.2]], .05, "crane_grey", 10)
    # 표지판
    boxes(g, [[1.24, -2.9, .35]], (.02, 2.6, .5), cab); return g, M, hk


def cloth(g, a, b, z0, z1, n, m="acs_cloth", nu=7, nv=8, amp=.10, sag=.07, tear=.0):
    """비계에 묶은 천 한 폭. a→b 폭, n 바깥 방향. 묶은 점 사이가 처지고 구겨진다."""
    a, b, n = np.asarray(a, float), np.asarray(b, float), np.asarray(n, float); u, v = np.linspace(0, 1, nu), np.linspace(0, 1, nv); U, V = np.meshgrid(u, v)
    ph = rng.random(5) * 6.28; k = rng.uniform(2, 5, 3)
    w = amp * (np.sin(U * k[0] * 3 + V * k[1] * 2 + ph[0]) * .5 + np.sin(V * k[2] * 4 - U * 5 + ph[1]) * .3 + rng.normal(0, .16, U.shape)) * (4 * U * (1 - U)) ** .4
    w += -sag * np.abs(np.sin(U * np.pi * 3)) * (V > .8) * .6
    P = a[None, None] * (1 - U)[..., None] + b[None, None] * U[..., None] + n[None, None] * w[..., None]; z = z0 + (z1 - z0) * V - sag * np.sin(U * np.pi) * V * rng.uniform(.2, 1.2)
    sheet(g, np.dstack([P[..., 0], P[..., 1], z]), m, True, False, part=rng.random())


PADS = []                                                                   # 코어 윗면 안쪽 발판의 가운데 점들


def acs(z=100.0, tag=True, inside=True):
    """코어 자동상승 거푸집. z = 막 타설한 벽 윗면이 0이 되도록 만든다 (평면은 높이 z의 코어)."""
    g = Geo(); x0, y0, x1, y1 = T.core_box(z); off = 2.75; tiers = [(-11.6, -8.0), (-7.55, -3.9), (-3.45, .15), (.6, 4.1)]
    c = [np.array(p, float) for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]; nn = [np.array(v, float) for v in ((0, -1), (1, 0), (0, 1), (-1, 0))]
    for s in range(4):
        a, b, n = c[s], c[(s + 1) % 4], nn[s]; d = nrm(b - a); L = np.hypot(*(b - a)); e0, e1 = a - d * off + n * off, b + d * off + n * off; LL = L + 2 * off
        k = int(round(LL / 3.05)); w = LL / k; slots = {k // 3, 2 * k // 3}
        for t, (za, zb) in enumerate(tiers):
            for i in range(k):
                p, q = e0 + d * (i * w + (.3 if i in slots else .03)), e0 + d * ((i + 1) * w - (.3 if i + 1 in slots else .03)); f = np.r_[n, 0]
                cloth(g, p, q, za + rng.normal(0, .05), zb + rng.normal(0, .08), n, "acs_cloth" if rng.random() > .03 else "net_green")
            # 비계 파이프: 수평 두 줄, 수직 매 폭
            zz = np.array([za + .1, (za + zb) / 2, zb - .1]); tubes(g, np.c_[np.repeat([e0 - n * .1], 3, 0), zz], np.c_[np.repeat([e1 - n * .1], 3, 0), zz], .026, "galv", 6)
            v = e0 - n * .1 + d * (np.arange(k + 1) * w)[:, None]; tubes(g, np.c_[v, np.full(k + 1, za - .3)], np.c_[v, np.full(k + 1, zb + .25)], .026, "galv", 6)
            # 작업 발판과 받침 브래킷
            m0 = (e0 + e1) / 2 - n * (off / 2 - .1); ang = np.arctan2(d[1], d[0]); boxes(g, [[*m0, za - .32]], (LL - .2, off - .45, .06), "plywood", yaw=ang)
            j = e0 + d * (np.arange(0, k + 1, 1) * w)[:, None]; I = j - n * (off - .25); O = j - n * .15
            members(g, np.c_[I, np.full(len(j), za - .46)], np.c_[O, np.full(len(j), za - .46)], csec(.2, .08, .01), "acs_steel")
            if t < 3: members(g, np.c_[I, np.full(len(j), za - 1.7)], np.c_[O, np.full(len(j), za - .56)], csec(.12, .06, .008), "acs_steel")
            if t: # 층 사이 녹색 그물띠
                for i in range(k): cloth(g, e0 + d * i * w - n * .06, e0 + d * (i + 1) * w - n * .06, za - .75, za + .1, n, "net_green", 5, 3, .05, .05)
        # 맨 아래 녹색 치마 그물
        for i in range(k):
            p, q = e0 + d * i * w, e0 + d * (i + 1) * w; u = np.linspace(0, 1, 6)[:, None]; P = []
            for v in np.linspace(0, 1, 5): o = off * (1 - v) + .1; P.append(np.c_[p * (1 - u) + q * u - n * (off - o), np.full(6, -12.1 - 1.7 * np.sin(v * np.pi * .8) - .12 * rng.random(6))])
            sheet(g, np.array(P), "net_dark", True, True, part=rng.random())
        # 큰 벽 거푸집: 합판 + 띠장 (맨 위 단 안쪽)
        ang = np.arctan2(d[1], d[0]); fm = (a + b) / 2 + n * .16
        boxes(g, [[*fm, -1.95]], (L + .3, .05, 4.6), "form_face", yaw=ang)
        for z_ in np.linspace(-3.9, .1, 6): boxes(g, [[*(fm + n * .14), z_]], (L + .5, .16, .2), "acs_yellow", yaw=ang)
        j = a + d * np.arange(.6, L, 1.2)[:, None] + n * .33; members(g, np.c_[j, np.full(len(j), -4.2)], np.c_[j, np.full(len(j), .45)], csec(.14, .06, .01), "acs_steel", up=np.r_[d, 0])
        # 맨 위 난간, 투광등
        handrail(g, [[*(e0 - n * .1), 4.1], [*(e1 - n * .1), 4.1]], 1.0, 1.52, "galv", .024)
        lp = e0 - n * .1 + d * (np.arange(1.5, LL, 3.6))[:, None]; boxes(g, np.c_[lp, np.full(len(lp), 5.35)], (.34, .16, .24), "cw_dark", yaw=ang); boxes(g, np.c_[lp - n * .09, np.full(len(lp), 5.35)], (.28, .02, .18), "flood_face", yaw=ang)
        # 상부 작업대
        boxes(g, [[*((e0 + e1) / 2 - n * (off / 2 + .05)), .46]], (LL - .2, off - .3, .06), "plywood", yaw=ang)
        if tag and s in (0, 1): sign123(g, e0 + d * (LL * .56) + n * .16, d, 1.5, 2.35)
    if inside:
        W = T.core_walls(z)                                                                        # 코어 안쪽 발판과 거푸집
        for w in W:
            lx, ly = w[2] - w[0], w[3] - w[1]; cx, cy = (w[0] + w[2]) / 2, (w[1] + w[3]) / 2; along = lx > ly
            for sd in (-1, 1): boxes(g, [[cx, cy + sd * (ly / 2 + .08), -1.9] if along else [cx + sd * (lx / 2 + .08), cy, -1.9]], (lx, .1, 4.4) if along else (.1, ly, 4.4), "form_face")
        xs, ys = np.arange(x0 + 2.4, x1 - 1.5, 4.4), np.arange(y0 + 2.2, y1 - 1.5, 4.2); X, Y = np.meshgrid(xs, ys); q = np.c_[X.ravel(), Y.ravel()]; q = q[rng.random(len(q)) < .82]; PADS[:] = [q]
        boxes(g, np.c_[q, np.full(len(q), .44)], (3.5, 3.2, .06), "plywood"); boxes(g, np.c_[q, np.full(len(q), -3.6)], (3.7, 3.4, .06), "plywood")
        # 상부 철골 격자보 (거푸집을 매다는 보)
        for y in np.linspace(y0 - .5, y1 + .5, 6): members(g, [[x0 - 2.0, y, 1.75]], [[x1 + 2.0, y, 1.75]], hsec(.5, .3, .015, .025), "acs_yellow")
        for x in np.linspace(x0 + 1, x1 - 1, 7): members(g, [[x, y0 - 2.0, 1.3]], [[x, y1 + 2.0, 1.3]], hsec(.4, .25, .012, .02), "acs_yellow")
        # 자재: 철근 다발, 공구함, 물탱크
        for _ in range(16):
            p = rng.uniform((x0 + 1, y0 + 1), (x1 - 4, y1 - 4)); L = rng.uniform(4, 8); a = rng.choice([0, np.pi / 2]) + rng.normal(0, .06); d = np.array([np.cos(a), np.sin(a), 0]); o = np.array([-d[1], d[0], 0]); k = 14
            s = np.c_[rng.normal(0, .13, k), np.abs(rng.normal(0, .05, k))]; A = np.r_[p, 2.06] + o * s[:, :1] + Z * s[:, 1:]; tubes(g, A, A + d * L, .016, "rebar", 5)
        q = rng.uniform((x0 + 2, y0 + 2), (x1 - 3, y1 - 3), (9, 2)); boxes(g, np.c_[q, np.full(9, 1.25)], np.c_[rng.uniform(1.2, 3, 9), rng.uniform(1, 1.6, 9), rng.uniform(.9, 1.6, 9)], "tarp_blue", yaw=rng.random(9) * .3)
    return g


def sign123(g, p, d, z, h):
    """천에 칠한 숫자 123. 획을 이어 붙인 판."""
    seg = {"1": [[(.28, .82), (.5, 1), (.5, 0)]], "2": [[(.1, .8), (.25, .97), (.6, .97), (.78, .8), (.74, .58), (.12, .04), (.82, .04)]], "3": [[(.12, .94), (.76, .94), (.42, .58), (.72, .5), (.78, .26), (.58, .04), (.24, .03), (.08, .18)]]}
    x = 0.0; n = np.array([d[1], -d[0]])
    for ch in "123":
        for st in seg[ch]:
            q = np.array(st) * (h * .72, h); P = np.array([[*(p + d * (x + a)), z + b] for a, b in q]) + np.r_[n * .06, 0]
            members(g, P[:-1], P[1:], rect(h * .15, .012), "paint_black", up=np.cross(nrm(P[1:] - P[:-1]), np.r_[n, 0]) if False else np.r_[n, 0])
        x += h * .74


def screen(w=4.45, h=20.0, seed=0):
    """노란 타공 보호 스크린 한 장: 세로 골, 파란 띠쇠, 뒤쪽 레일과 아래 가설재. 원점은 아래 가운데, +y가 바깥."""
    g = Geo(); k = int(w / .16); u = np.linspace(-w / 2, w / 2, 2 * k + 1); d = np.where(np.arange(2 * k + 1) % 2 == 0, .0, .035)
    n = int(h / 3.33)
    for i in range(n):                                                                             # 한 단씩 겹쳐 단다
        z0, z1 = i * h / n + .015, (i + 1) * h / n; P = np.stack([np.c_[u, d + .02 * (i % 2), np.full(len(u), z)] for z in (z0, z1)]); sheet(g, P, "screen_yellow", False, True, part=rng.random())
        zm = z0 + (z1 - z0) * .5; a, c = w * .27, (z1 - z0) * .5; q = .07
        members(g, [[-a, q, zm]], [[a, q, zm]], rect(.10, .03), "strap_blue", up=np.array([0, 1.0, 0]))
        for sx in (-1, 1):
            for sz in (-1, 1): members(g, [[sx * a, q, zm]], [[sx * w * .47, q, zm + sz * c]], rect(.045, .02), "strap_blue", up=np.array([0, 1.0, 0]))
    for x in (-w * .33, w * .33): members(g, [[x, -.16, -1.1]], [[x, -.16, h + .5]], hsec(.2, .14, .01, .014), "galv", up=np.array([0, 1.0, 0]))
    z = np.arange(1.2, h, 1.66); members(g, np.c_[np.full(len(z), -w / 2), np.full(len(z), -.06), z], np.c_[np.full(len(z), w / 2), np.full(len(z), -.06), z], rect(.06, .06), "strap_blue")
    for x in np.linspace(-w * .42, w * .42, 5): tubes(g, [[x, -.2, -.9]], [[x, -.2, .1]], .024, "galv", 6)
    for zz in (-.85, -.35): tubes(g, [[-w * .44, -.2, zz]], [[w * .44, -.2, zz]], .024, "galv", 6)
    return g


def around(z, off=.55, step=4.62, seam=5.2):
    """외피를 따라 step 간격으로 놓는 자리: 위치 (N,3), 방위각, 면 번호."""
    out = []
    for s in (0, 1):
        q = T.shell(z, 361, s); d = nrm(np.gradient(q, axis=0)); n = np.c_[-d[:, 1], d[:, 0]]; L = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
        k = int((L[-1] - 2 * seam) / step); t = np.linspace(seam + step / 2, L[-1] - seam - step / 2, k); P = np.c_[np.interp(t, L, q[:, 0]), np.interp(t, L, q[:, 1])]; N = nrm(np.c_[np.interp(t, L, n[:, 0]), np.interp(t, L, n[:, 1])])
        out.append(np.c_[P + N * off, np.full(k, z), np.arctan2(-N[:, 0], N[:, 1]), np.full(k, s)])
    return np.vstack(out)


def hoist_tower(z0, z1, side=1, cars=True, bays=3, m="hoist_red"):
    """이음선 앞의 공용 호이스트 타워: 층마다 다리·난간·문, 양옆 랙 마스트. side 1 = 남동."""
    g = Geo(); o = np.r_[T.AX * (-1 if side else 1), 0]; l = np.r_[T.LAT, 0]; n0 = int(np.interp(z0, T._lz, np.arange(1, 124))); n1 = int(np.interp(z1, T._lz, np.arange(1, 124)))
    hw, dp = 6.2, 5.4; r0 = T.tip(0) + 1.0; C = o * r0
    F = lambda a, b, z: C + l * a + o * b + Z * z
    zs = [T.level(n) for n in range(max(n0, 1), n1 + 1)] + [z1]; xs = np.linspace(-hw, hw, bays + 1)
    for a in xs:
        for b in (0, dp): members(g, [F(a, b, z0)], [F(a, b, z1)], hsec(.35, .35, .012, .019), m, up=o)
    for k, z in enumerate(zs[:-1]):
        h = zs[k + 1] - z
        for b in (0, dp): members(g, [F(-hw, b, z)], [F(hw, b, z)], hsec(.3, .2, .009, .014), m)
        for a in xs: members(g, [F(a, 0, z)], [F(a, dp, z)], hsec(.25, .15, .008, .012), m)
        boxes(g, [F(0, dp / 2, z + .17)], (2 * hw, dp, .05), "plate_check", np.stack([l, o, Z], -1)[None] * [1, 1, 1])
        for i in range(bays):
            s = 1 if (k + i) % 2 else -1; tubes(g, [F(xs[i] if s > 0 else xs[i + 1], dp, z)], [F(xs[i + 1] if s > 0 else xs[i], dp, z + h)], .05, m, 8)
        for a in (-hw, hw): tubes(g, [F(a, 0 if k % 2 else dp, z)], [F(a, dp if k % 2 else 0, z + h)], .05, m, 8)
        # 층 연결 다리 (타워가 위로 갈수록 물러나므로 길어진다)
        L = r0 - (T.tip(z) - T.ret(z)); 
        if L > .5:
            members(g, [F(a, 0, z) for a in (-3.4, 0, 3.4)], [F(a, -L, z) for a in (-3.4, 0, 3.4)], hsec(.3, .15, .008, .012), m); boxes(g, [F(0, -L / 2, z + .17)], (6.9, L, .05), "plate_check", np.stack([l, o, Z], -1)[None])
            for a in (-3.45, 3.45): handrail(g, [F(a, 0, z + .2), F(a, -L, z + .2)], m="rail_yellow", post=2.0)
        for i in range(bays):                                                                      # 문
            c = (xs[i] + xs[i + 1]) / 2; boxes(g, [F(c - .75, dp - .06, z + 1.25), F(c + .75, dp - .06, z + 1.25)], (1.42, .05, 2.1), "gate_orange", np.repeat(np.stack([l, o, Z], -1)[None], 2, 0))
        q = [F(xs[0], dp, z + .2), F(xs[-1], dp, z + .2)]; handrail(g, q, m="rail_yellow", post=2.05)
    for a in np.r_[(xs[:-1] + xs[1:]) / 2]:
        for sd in (0,): lattice(g, F(a, dp + 1.35, z0), F(a, dp + 1.35, z1 + 4), .65, .65, bay=1.5, rc=.038, rl=.016, m="galv", up=o)
        zt = np.arange(z0 + min(6, (z1 - z0) * .5), z1, 9.0); members(g, np.array([F(a - .3, dp, z) for z in zt]), np.array([F(a - .3, dp + 1.1, z) for z in zt]), rect(.08, .08), "galv"); members(g, np.array([F(a + .3, dp, z) for z in zt]), np.array([F(a + .3, dp + 1.1, z) for z in zt]), rect(.08, .08), "galv")
    return g, F, (xs[:-1] + xs[1:]) / 2, dp


def hoist_car(m="car_red"):
    """호이스트 운반구 (1.5 × 3.6 × 2.6 m). 원점은 바닥 가운데."""
    g = Geo(); boxes(g, [[0, 0, .08], [0, 0, 2.62]], (1.6, 3.7, .12), m)
    for x in (-.78, .78):
        for y in (-1.8, -.6, .6, 1.8): boxes(g, [[x, y, 1.35]], (.06, .06, 2.5), m)
        boxes(g, [[x, 0, .55]], (.03, 3.6, .9), m); boxes(g, [[x, 0, 1.8]], (.012, 3.6, 1.55), "mesh_steel")
    for y in (-1.82, 1.82): boxes(g, [[0, y, 1.3]], (1.5, .04, 2.4), "mesh_steel")
    boxes(g, [[0, 0, 3.05]], (1.1, 1.7, .6), "crane_grey"); handrail(g, [[-.75, -1.8, 2.68], [.75, -1.8, 2.68], [.75, 1.8, 2.68], [-.75, 1.8, 2.68]], .9, 1.2, m, .018, closed=True); return g


def boom_placer(reach=(9.5, 9.0, 8.2), fold=(78, -38, -76), az=0.0, h=8.5, hose=True):
    """콘크리트 분배기(CPB): 기둥, 빨간 접이식 붐 세 마디, 회색 배관, 고무호스. 원점은 기둥 밑."""
    g = Geo(); c, s = np.cos(az), np.sin(az); f = np.array([c, s, 0]); r = np.array([s, -c, 0])
    members(g, [[0, 0, -3]], [[0, 0, h]], rect(.95, .95, c=.06), "acs_yellow"); revolve(g, [(0, h), (.95, h), (.95, h + .35), (.7, h + .4), (.7, h + 1.0), (0, h + 1.0)], None, "crane_grey", 32)
    p = np.array([0, 0, h + 1.2]); w = .62; path = [np.array([.42, 0, -2.5]), np.array([.42, 0, h + .7])]
    for i, (L, a) in enumerate(zip(reach, fold)):
        a = np.radians(a); d = f * np.cos(a) + Z * np.sin(a); u = np.cross(r, d); q = p + d * L; k = np.linspace(0, 1, 7)
        prof = np.stack([rect(w * (1 - .3 * t) * .62, w * (1.15 - .55 * t)) for t in (0, 1)]); A, B = p + r * .05 * i, q + r * .05 * i
        rr, uu = nrm(np.cross(d, u)), u
        V = np.vstack([A + rr * prof[0][:, :1] + uu * prof[0][:, 1:], B + rr * prof[1][:, :1] + uu * prof[1][:, 1:]]); g.add(V, np.array([[1, 0, 4, 5], [2, 1, 5, 6], [3, 2, 6, 7], [0, 3, 7, 4], [0, 1, 2, 3], [7, 6, 5, 4]]), "pump_red", rng.random((24, 2)) * 2)
        for e in (A, B): tubes(g, [e - rr * .42], [e + rr * .42], .16, "crane_grey", 18)
        off = rr * (.38 + .04 * i) + uu * .1; tubes(g, [A + off + d * .3], [B + off - d * .3], .066, "pipe_grey", 14); path += [A + off, B + off]
        for t in np.arange(.12, .95, .22): tubes(g, [A + off + d * L * t - d * .06], [A + off + d * L * t + d * .06], .082, "clamp", 14)
        if i < 2: tubes(g, [A + d * L * .12 - uu * .35], [A + d * L * .62 - uu * .12], .09, "crane_grey", 14); tubes(g, [A + d * L * .45 - uu * .2], [A + d * L * .8 - uu * .05], .045, "chrome", 12)
        p = q; w *= .74
    if not hose: return g, p + off
    t = np.linspace(0, 1, 18); hose = p + off + np.c_[f[0] * .5 * np.sin(t * 2.4), f[1] * .5 * np.sin(t * 2.4), -4.2 * t]; pipe(g, hose, .075, "rubber", 12); return g, hose[-1]


def net_fan(z, depth=3.2, rise=1.1, m="net_blue", step=4.6, off=.3):
    """층 바깥으로 벌린 낙하물 방지망: 브래킷과 처진 그물."""
    g = Geo(); S = around(z, off, step, 1.2)
    for s in (0, 1):
        Q = S[S[:, 4] == s]; N = np.c_[-np.sin(Q[:, 3]), np.cos(Q[:, 3])]; a = Q[:, :3]; b = np.c_[Q[:, :2] + N * depth, Q[:, 2] + rise]
        tubes(g, a, b, .035, "galv", 6); tubes(g, a - Z * 1.3, a + (b - a) * .55, .025, "galv", 6)
        for i in range(len(Q) - 1):
            u, v = np.meshgrid(np.linspace(0, 1, 8), np.linspace(0, 1, 7)); P = (a[i] * (1 - u)[..., None] + a[i + 1] * u[..., None]) * (1 - v)[..., None] + (b[i] * (1 - u)[..., None] + b[i + 1] * u[..., None]) * v[..., None]
            P[..., 2] -= .5 * np.sin(u * np.pi) * np.sin(v * np.pi) + rng.normal(0, .02, u.shape); sheet(g, P, m, True, True, part=rng.random())
        tubes(g, b[:-1], b[1:], .02, "wire", 5)
    return g


def net_band(z, h=1.5, m="net_green", off=.12, step=3.1, wave=.09):
    """슬래브 끝을 두르는 그물띠."""
    g = Geo()
    for s in (0, 1):
        q = T.shell(z, 361, s); d = nrm(np.gradient(q, axis=0)); n = np.c_[-d[:, 1], d[:, 0]]; L = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; t = np.arange(0, L[-1], .38); P = np.c_[np.interp(t, L, q[:, 0]), np.interp(t, L, q[:, 1])]; N = np.c_[np.interp(t, L, n[:, 0]), np.interp(t, L, n[:, 1])]
        sagz = .10 * np.abs(np.sin(t / step * np.pi)); R = [np.c_[P + N * (off + wave * np.sin(t * 2.3 + v * 3) * np.sin(v * np.pi) + rng.normal(0, .015, (len(t), 1))), z + h * v - sagz * v] if False else np.c_[P + N * (off + wave * (np.sin(t * 2.3 + v * 3) * np.sin(v * np.pi) + rng.normal(0, .15, len(t))))[:, None], z + h * v - sagz * v] for v in np.linspace(0, 1, 5)]
        sheet(g, np.array(R), m, True, False, part=rng.random())
        k = np.arange(0, len(t), 8); tubes(g, np.c_[P[k], np.full(len(k), z)], np.c_[P[k], np.full(len(k), z + h)], .024, "rail_orange", 6)
    return g


steady(globals())
