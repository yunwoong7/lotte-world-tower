"""커튼월. 외피 한 장 74칸 × 133단, 두 칸마다 깊은 흰 핀, 한 층은 비전·스팬드럴 두 판(저층은 세 판).

루버·이음선 베이·흰 띠의 위치는 2016년 현장 사진의 카메라를 역산해 읽은 값이다(survey/solve.py).
"""
import numpy as np
from . import spec as T
from .kit import Geo, members, rect, sheet, boxes, nrm, rng, plate, steady, reseed

M = T.MODULES
ROWS = 132                      # 123층 위로 지붕·랜턴 단까지
LANTERN = 125                   # 이 단부터 열린 랜턴
LOUVER = {20: .2, 21: .2, 22: .2, 39: .2, 40: .2, 41: .2, 58: .2, 59: .2, 72: .2, 73: .2, 74: .2, 75: .2, 78: .2, 83: .2, 84: .2, 104: .15, 105: .15, 106: .15, 107: .15, 115: .15}
L0, L1 = 11, 27                 # 루버가 놓이는 칸 (날개 끝에서)
FRIT = {8, 9}
ML = 18                         # 랜턴은 넓은 칸의 스틱 방식


def cap(P):
    """랜턴 윗면의 경사로 z를 자른다."""
    P = P.copy(); P[..., 2] = np.minimum(P[..., 2], T.top(P[..., :2])); return P


def lines(n, side, m=M + 1):
    """n단 바닥의 유닛 경계점 (m,3)과 바깥 법선."""
    z = min(T.level(n), T.TOP); q = T.shell(z, m, side); t = np.gradient(q, axis=0); t = nrm(t)
    return np.c_[q, np.full(m, z)], np.c_[-t[:, 1], t[:, 0], np.zeros(m)]


def _quad(g, a, b, c, d, mat, part, mullion=0.0):
    """바깥에서 보아 왼아래 b, 오른아래 a. UV는 판 중심이 원점."""
    a, b, c, d = (np.asarray(v).reshape(-1, 3) for v in (a, b, c, d)); n = len(a)
    if not n: return
    w = np.linalg.norm(b - a, axis=1) / 2; h = np.linalg.norm(c - a, axis=1) / 2
    uv = np.stack([np.c_[-w, -h], np.c_[w, -h], np.c_[w, h], np.c_[-w, h]], 1)
    V = np.stack([b, a, c, d], 1).reshape(-1, 3)
    g.add(V, np.arange(4 * n).reshape(-1, 4), mat, uv.reshape(-1, 2), part)


def splits(n):
    """한 단을 가로로 나누는 위치 (0–1)."""
    return (0, .42, .70, 1) if n < 12 else (0, .64, 1)


def facade(rows=(1, ROWS + 1), sides=(0, 1), detail=0, mods=(0, M), skip=None, lit=None):
    """외피. detail 0: 원경, 1: 유닛 줄눈과 개스킷까지. skip(n, side, i) → True면 그 유닛은 비운다."""
    g = Geo()
    for s in sides:
        P0, N0 = lines(rows[0], s)
        for n in range(*rows):
            lantern = n >= LANTERN; i0, i1 = (0, ML) if lantern else mods
            if lantern: P0, N0 = lines(n, s, ML + 1)
            P1, N1 = lines(n + 1, s, ML + 1 if lantern else M + 1); C1 = cap(P1)
            i = np.arange(i0, i1); U = lambda q: np.random.default_rng((n, s, q)).random(M + 2)          # 층·면·칸마다 정해진 값: 어디서부터 만들어도 같은 유리판이 된다
            bar = lambda q, k_, *a_, **o_: members(g, *a_, part=U(q)[k_], uvo=np.c_[U(q + 100)[k_], U(q + 200)[k_]] * 37, **o_)
            keep = C1[i, 2] - P0[i, 2] > .6
            if skip is not None: keep &= ~np.array([bool(skip(n, s, k)) for k in i])
            i = i[keep]
            if len(i):
                sp = (0, 1) if lantern else splits(n)
                for k in range(len(sp) - 1):
                    f0, f1 = sp[k], sp[k + 1]
                    A, B = P0 * (1 - f0) + C1 * f0, P0 * (1 - f1) + C1 * f1
                    dg = .055
                    a, b, c, d = A[i] - N0[i] * dg, A[i + 1] - N0[i + 1] * dg, B[i] - N1[i] * dg, B[i + 1] - N1[i + 1] * dg
                    part = U(k)[i]; spandrel = k == len(sp) - 2 and not lantern
                    tip = np.minimum(i, i1 - 1 - i) if lantern else np.minimum(i, M - 1 - i)
                    edge = tip == 0; lou = spandrel & (n in LOUVER) & (tip >= L0) & (tip < L1)
                    mat = "cw_spandrel" if spandrel else "cw_glass"
                    if n in FRIT and k == 0: mat = "cw_frit"
                    if lantern: mat = "cw_lantern"
                    q = ~edge & ~lou
                    _quad(g, a[q], b[q], c[q], d[q], mat, part[q])
                    _quad(g, a[edge] + N0[i[edge]] * .06, b[edge] + N0[i[edge] + 1] * .06, c[edge] + N1[i[edge]] * .06, d[edge] + N1[i[edge] + 1] * .06, "cw_white", part[edge])
                    if lou.any():
                        _quad(g, a[lou] - N0[i[lou]] * .22, b[lou] - N0[i[lou] + 1] * .22, c[lou] - N1[i[lou]] * .22, d[lou] - N1[i[lou] + 1] * .22, "cw_dark", part[lou])
                        for t in np.linspace(.07, .93, 7):
                            u = a[lou] * (1 - t) + c[lou] * t; v = b[lou] * (1 - t) + d[lou] * t
                            bar(10 + round(t * 50), i[lou], u, v, [(-.075, -.06), (-.062, -.068), (.075, .056), (.062, .064)], "cw_louver", up=N0[i[lou]] + np.array([0, 0, .8]), caps=False)
                    # 가로대: 아래쪽(층 줄눈)은 넓고, 중간은 가늘다
                    if k == 0:
                        if detail:
                            for dz, h in ((.055, .07), (-.045, .05)):
                                bar(3 + int(dz > 0), i, a + N0[i] * .02 + [0, 0, dz], b + N0[i + 1] * .02 + [0, 0, dz], rect(h, .13), "cw_white", up=N0[i], caps=False)
                            bar(5, i, a + N0[i] * -.01 + [0, 0, .003], b + N0[i + 1] * -.01 + [0, 0, .003], rect(.045, .06), "cw_gasket", up=N0[i], caps=False)
                        else: bar(3, i, a + N0[i] * .02, b + N0[i + 1] * .02, rect(.11, .10), "cw_white", up=N0[i], caps=False)
                    else: bar(6 + k, i, a + N0[i] * .015, b + N0[i + 1] * .015, rect(.06, .09), "cw_white", up=N0[i], caps=False)
                if lantern:
                    for t in np.linspace(.11, .89, 7):
                        u = P0[i] * (1 - t) + C1[i] * t; v = P0[i + 1] * (1 - t) + C1[i + 1] * t
                        bar(70 + round(t * 9), i, u, v, rect(.06, .17), "cw_white", up=N0[i], caps=False)
            # 세로대: 짝수 줄은 깊은 핀
            j = np.arange(i0, i1 + 1); j = j[C1[j, 2] - P0[j, 2] > .6]
            if skip is not None: j = np.array([k for k in j if not (skip(n, s, min(k, M - 1)) and skip(n, s, max(k - 1, 0)))], int)
            if len(j):
                fin = (j % 2 == 0) & (not lantern)
                gap_ = .012 if detail else 0
                lo, hi = P0[j] + [0, 0, gap_], C1[j] - [0, 0, gap_]
                if detail:
                    for sx in (-1, 1): bar(82 + sx, j, lo, hi, rect(.032, .16, sx * .021, -.055), "cw_white", up=N0[j], caps=True)
                    bar(84, j, lo, hi, rect(.012, .14, 0, -.065), "cw_gasket", up=N0[j], caps=False)
                else: bar(82, j, lo, hi, rect(.075, .16, 0, -.055), "cw_white", up=N0[j], caps=False)
                F = j[fin]
                if len(F): bar(85, F, P0[F] + [0, 0, gap_], C1[F] - [0, 0, gap_], [(-.06, .02), (.06, .02), (.045, .42), (-.045, .42)], "cw_fin", up=N0[F], caps=bool(detail))
            P0, N0 = P1, N1
    return g.obj("skin")


BAY = (478.0, 491.8); SLOT = (462.6, 475.0); SEAM_TOP = 514.25


def seam(rows=(1, 128), sides=(0, 1), detail=0):
    """이음선: 물러난 유리벽, 양쪽 흰 되돌림면, 상부의 볼록한 유리 베이와 그 아래 어두운 홈."""
    g = Geo(); cols = 4
    zs = sorted({T.level(n) for n in range(*rows)} | {T.level(rows[1])} | ({*BAY, *SLOT, SEAM_TOP} if rows[1] > 118 else set()))
    zs = [z for z in zs if z <= SEAM_TOP + .01]
    k = 1
    while k < len(zs):                    # 너무 얇은 단은 합친다 (베이·홈 경계는 남긴다)
        if zs[k] - zs[k - 1] < 1.2 and k < len(zs) - 1: zs.pop(k if zs[k] not in (*BAY, *SLOT) else k - 1)
        else: k += 1
    bulge = np.array([0, 1.75, 2.35, 1.75, 0])
    for s in sides:
        o = np.r_[T.AX * (-1 if s else 1), 0]; f = np.linspace(0, 1, cols + 1)[:, None]
        wall = lambda z, off=0.0: np.c_[T.seam(z, s)[0] * (1 - f) + T.seam(z, s)[1] * f, np.full(cols + 1, z)] + o * np.broadcast_to(np.asarray(off, float), cols + 1)[:, None]
        for z0, z1 in zip(zs[:-1], zs[1:]):
            reseed("seam", s, round(z0, 1)); zm = (z0 + z1) / 2; bay = BAY[0] < zm < BAY[1]; slot = SLOT[0] < zm < SLOT[1]; off = bulge if bay else -3.2 if slot else 0.0
            P, Q = wall(z0, off), wall(z1, off); sp = (0, .64, 1)
            for k in range(2):
                a, b = P * (1 - sp[k]) + Q * sp[k], P * (1 - sp[k + 1]) + Q * sp[k + 1]
                _quad(g, a[1:], a[:-1], b[1:], b[:-1], "cw_dark" if slot else "cw_seam" if k == 0 or bay else "cw_seam_sp", rng.random(cols))
                if not slot: members(g, a[:-1], a[1:], rect(.10 if k == 0 else .06, .12), "cw_white" if bay else "cw_trim", up=o, caps=False)
            if not slot: members(g, P, Q, rect(.07, .16), "cw_white" if bay else "cw_trim", up=o, caps=False)
            # 되돌림면: 날개 끝에서 유리벽까지, 가운데 줄눈 하나
            for w, e in ((s, 0), (1 - s, 2)):
                j = 0 if e == 0 else 1; p0, p1 = T.shell(z0, 3, w)[e], T.shell(z1, 3, w)[e]; q0, q1 = T.seam(z0, s)[j], T.seam(z1, s)[j]
                if slot: q0, q1 = q0 - o[:2] * 3.2, q1 - o[:2] * 3.2
                for u, v in ((0, .5), (.5, 1)):
                    c = [np.r_[p0 * (1 - u) + q0 * u, z0], np.r_[p0 * (1 - v) + q0 * v, z0], np.r_[p1 * (1 - u) + q1 * u, z1], np.r_[p1 * (1 - v) + q1 * v, z1]]
                    c = [x[None] for x in c]; _quad(g, *(c if e == 0 else (c[1], c[0], c[3], c[2])), "cw_white", rng.random(1))
                d = nrm(np.r_[q0 - p0, 0]); members(g, [np.r_[p0, z0]], [np.r_[q0, z0]], rect(.03, .03), "cw_gasket", caps=False)
                members(g, [np.r_[p0, z0]], [np.r_[p1, z1]], rect(.16, .16), "cw_white", caps=False)
            for z, x, y in ((BAY[0], bulge, 0.0), (BAY[1], bulge, 0.0), (SLOT[0], 0.0, -3.2), (SLOT[1], 0.0, -3.2)):
                if abs(z0 - z) < .01:     # 베이의 위·아래 판, 홈의 바닥·천장
                    A, B = wall(z, x), wall(z, y); I = np.arange(cols)
                    for dz in (.0, .34): g.add(np.vstack([A, B]) + [0, 0, dz - .17], np.stack([I, I + 1, I + 2 + cols, I + 1 + cols], -1), "cw_white" if z in BAY else "cw_trim")
                    members(g, A[:-1], A[1:], rect(.36, .16), "cw_white" if z in BAY else "cw_trim", up=o, caps=False)
        if zs[-1] > SEAM_TOP - .5: A = wall(SEAM_TOP); members(g, A[:1], A[-1:], rect(1.2, .5), "cw_trim", up=o)
    return g.obj("seam")


def ribbon():
    """현관 위를 도는 흰 리본 캐노피."""
    g = Geo()
    for s in (0, 1):
        q = T.shell(3.0, 121, s)[7:-7]; t = nrm(np.gradient(q, axis=0)); n = np.c_[-t[:, 1], t[:, 0]]
        u = np.linspace(0, 1, len(q)); w = 3.6 * np.sin(np.pi * np.clip(u * 1.06, 0, 1)) ** .5 + .5; z = 6.2 + 1.2 * np.sin(np.pi * u)
        prof = [(-.4, .5), (.55, .62), (1.0, .28), (1.0, -.06), (.55, -.34), (-.4, -.5), (-.4, .5)]
        P = np.stack([np.c_[q + n * (w * a)[:, None], z + b] for a, b in prof], 1)
        sheet(g, P, "cw_white", True, False)
    return g.obj("ribbon")


def floorplate(n, inset=.32, z=None, back=0.0):
    """n층 바닥 윤곽: 외피 두 장과 이음선 벽을 잇는 닫힌 다각형 (위에서 보아 반시계). 되돌림면 뒤로 물려 밖으로 나오지 않게 한다."""
    z = T.level(n) if z is None else z; g = float(T.gap(z)) + .34; w = T.tip(z) - T.ret(z) - inset - back; out = []
    for s in (0, 1):
        q = T.shell(z, 61, s, inset); sg = -1 if s else 1; v = q @ T.LAT * sg; q = q[v > g]; u = [np.sign(p @ T.AX) for p in (q[0], q[-1])]
        for k, i in ((0, 0), (1, -1)):                                  # 날개 끝: 이음선에서 34 cm 안쪽
            a = min(abs(q[i] @ T.AX) + .3, T.tip(z) - .34); p = T.AX * u[k] * a + T.LAT * sg * g; m = T.AX * u[k] * w + T.LAT * sg * g; c = T.AX * u[k] * w + T.LAT * sg * (g - .34) * .98
            q = np.vstack([c, m, p, q]) if k == 0 else np.vstack([q, p, m, c])
        out.append(q)
    return np.vstack(out)[::-1]


def interior(rows=(1, 124), night=False, step=1, blinds=(13, 100)):
    """유리 너머: 바닥판·천장·코어벽·조명줄·블라인드."""
    g = Geo()
    for n in range(rows[0], rows[1], step):
        z0, z1 = T.level(n), T.level(n + 1); P = floorplate(n, back=3.5 if SLOT[0] - 2 < z0 < BAY[1] + 2 else 0); K = len(P); h = z1 - z0; f = np.arange(K)
        reseed("interior", n); lit = rng.random()
        g.add(np.c_[P, np.full(K, z0 + .02)], f[None], "in_floor", P, lit)
        g.add(np.c_[P, np.full(K, z0 - .32)], f[None, ::-1], "in_slab", P[::-1], lit)
        i, j = f, (f + 1) % K
        V = np.vstack([np.c_[P, np.full(K, z0 - .32)], np.c_[P, np.full(K, z0 + .02)]])
        g.add(V, np.stack([i, j, j + K, i + K], -1), "in_slab", None, lit)
        if n < 123:
            zc = z0 + .665 * h
            Pc = floorplate(n, 1.0, back=3.5 if SLOT[0] - 2 < z0 < BAY[1] + 2 else 0); g.add(np.c_[Pc, np.full(len(Pc), zc)], np.arange(len(Pc))[None, ::-1], "in_ceiling", Pc[::-1], lit)
            x0, y0, x1, y1 = T.core_box(z0); c = np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]) * .94
            for k in range(4):
                a, b = c[k], c[(k + 1) % 4]; w = np.hypot(*(b - a))
                g.add([[*a, z0], [*b, z0], [*b, zc], [*a, zc]], np.array([[0, 1, 2, 3]]), "in_core", [(0, 0), (w, 0), (w, h), (0, h)], lit)
            for s in (0, 1):
                q = T.shell(z0, M + 1, s); t = nrm(np.gradient(q, axis=0)); inn = np.c_[t[:, 1], -t[:, 0]]
                m = (q[:-1] + q[1:]) / 2; mi = (inn[:-1] + inn[1:]) / 2; tm = (t[:-1] + t[1:]) / 2
                # 천장 조명줄: 창에서 1.8·4.6·7.4 m
                for dd in (1.8, 4.6, 7.4):
                    o = np.arange(1, M - 1, 2); R = np.stack([np.c_[tm[o], np.zeros(len(o))], np.c_[-mi[o], np.zeros(len(o))], np.broadcast_to([0, 0, 1.0], (len(o), 3))], -1)
                    boxes(g, np.c_[m[o] + mi[o] * dd, np.full(len(o), zc - .015)], (1.25, .16, .03), "in_light", R, part=lit)
                # 롤 블라인드
                b = np.where(rng.random(M) < (.26 if blinds[0] <= n < blinds[1] else 0))[0]; b = b[(b > 0) & (b < M - 1)]
                if len(b):
                    dr = rng.choice([.25, .4, .55, .8, .97], len(b)) * .64 * h; A = np.c_[q[b] + inn[b] * .2, np.full(len(b), zc)]; B = np.c_[q[b + 1] + inn[b + 1] * .2, np.full(len(b), zc)]
                    D = np.c_[np.zeros((len(b), 2)), dr]
                    _quad(g, A - D, B - D, A, B, "in_blind", rng.random(len(b)))
    return g.obj("interior")


def seam_lights(sides=(0, 1), z0=5.0, z1=513.0):
    """이음선 양쪽 되돌림면 안에 숨긴 선형 조명. 재질 seam_light의 조절값 seam_z까지 켜진다."""
    g = Geo(); z = np.r_[np.arange(z0, z1, 6.0), z1]
    for s in sides:
        o = np.r_[T.AX * (-1 if s else 1), 0]
        for j in (0, 1):
            P = np.array([[*(T.seam(v, s)[j] + (T.seam(v, s)[1 - j] - T.seam(v, s)[j]) * .045), v] for v in z]) + o * .42; members(g, P[:-1], P[1:], rect(.16, .10), "seam_light", up=o)
    return g.obj("seam_lights")


steady(globals())
