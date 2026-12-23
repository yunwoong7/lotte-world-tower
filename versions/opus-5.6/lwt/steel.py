"""골조. 코어벽·메가기둥·철골보·데크·아웃리거·벨트트러스. 배치는 업무층 구조평면(118 m)에서 재고, 높이에 따라 외피 폭과 코어 크기에 맞춰 줄인다."""
import numpy as np
from . import spec as T
from .kit import Geo, Z, boxes, hollow, hsec, members, nrm, plate, rect, revolve, rng, sheet, tubes, xf, aim, ngon, lsec, csec, steady

K = .08871                                            # 구조평면 1 px = 0.08871 m
_px = lambda X, Y: (((X / 4 + 400) - 420.5) * K, (412 - Y / 4) * K)
NX = [_px(x, 0)[0] for x in (78, 218, 358, 494, 642, 778)]      # 북쪽 보의 x (동반부)
EY = [_px(0, y)[1] for y in (957, 1093, 1233, 1373, 1513, 1657)]  # 동쪽 보의 y (북반부)
DG = [_px(785, 300), _px(785, 530), _px(785, 760), _px(900, 862), _px(1030, 957), _px(1240, 957), _px(1445, 957)]  # 45° 보의 시작점


def hit(o, d, poly):
    """점 o에서 d 방향으로 나가 다각형과 만나는 가장 가까운 점."""
    a = poly; b = np.roll(poly, -1, 0); e = b - a; w = a - o
    den = d[0] * e[:, 1] - d[1] * e[:, 0]; den = np.where(np.abs(den) < 1e-9, 1e-9, den)
    t = (w[:, 0] * e[:, 1] - w[:, 1] * e[:, 0]) / den; u = (w[:, 0] * d[1] - w[:, 1] * d[0]) / den
    ok = (t > .05) & (u >= -1e-6) & (u <= 1 + 1e-6)
    return o + d * t[ok].min() if ok.any() else None


def framing(z):
    """높이 z의 보 배치. 반환: radial, diag (쌍 목록), girder, edge (꺾은선 목록), cols."""
    from .skin import floorplate
    if z > 325: return _framing_hi(z)
    r = float(T.width(z) / T.width(118.0)); C = T.columns(min(z, 323)); x0, y0, x1, y1 = T.core_box(z)
    out = floorplate(1, .30, z); inn = floorplate(1, 1.15, z)
    R, D = [], []
    top = max(c[1] for c in C) + C[0][2] / 2 + .35; rgt = max(c[0] for c in C) + C[0][2] / 2 + .35
    bot = -(min(c[1] for c in C) - C[0][2] / 2 - .35); lft = -(min(c[0] for c in C) - C[0][2] / 2 - .35)
    kx, ky = min(r, (min(x1, -x0) - .5) / NX[-1]), min(r, (min(y1, -y0) - .5) / max(EY)); xs = [x * kx for x in NX]; ys = [y * ky for y in EY]
    for x in xs + [-x - .1 for x in xs]:
        if abs(x) < .3: continue
        for s, lim, y in ((1, top, y1), (-1, bot, y0)):
            R.append(((x, y), (x, s * lim), hit(np.array([x, s * lim]), np.array([0, float(s)]), out)))
    for y in ys + [-y for y in ys]:
        for s, lim, x in ((1, rgt, x1), (-1, lft, x0)):
            R.append(((x, y), (s * lim, y), hit(np.array([s * lim, y]), np.array([float(s), 0]), out)))
    G, E = [], []
    cn = sorted(C, key=lambda c: np.arctan2(c[1], c[0]))
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        lx, ly = (rgt if sx > 0 else lft), (top if sy > 0 else bot); cx = max(abs(c[0]) for c in C if c[0] * sx > 0 and abs(c[1]) > abs(c[0])) + C[0][2] / 2; cy = max(abs(c[1]) for c in C if c[1] * sy > 0 and abs(c[0]) > abs(c[1])) + C[0][2] / 2
        a, b = np.array([cx * sx, ly * sy]), np.array([lx * sx, cy * sy])
        if sx == sy:                                   # 배가 부른 모서리: 가운데에서 한 번 꺾는다
            m = hit(np.zeros(2), np.array([sx, sy]) / 2 ** .5, inn); G.append(np.array([a, m, b]))
        else:                                          # 이음선 모서리: 물러난 유리벽을 따라
            s = 0 if sx < 0 else 1; e = T.seam(z, s) - (T.AX if s == 0 else -T.AX) * .8
            if np.hypot(*(e[0] - a)) > np.hypot(*(e[1] - a)): e = e[::-1]
            G.append(np.array([a, e[0], e[1], b]))
        g = G[-1]
        for (ox, oy) in DG:
            o = np.array([ox * r * sx, oy * r * sy]); lim = np.array([(x1 if sx > 0 else -x0), (y1 if sy > 0 else -y0)])
            if abs(abs(ox) - DG[3][0]) < .01: o = np.array([lim[0] * sx, lim[1] * sy])
            d = np.array([sx, sy]) / 2 ** .5; e = hit(o, d, out)
            if e is None: continue
            k = None
            for p, q in zip(g[:-1], g[1:]):            # 주보와 만나는 점
                M = np.stack([d, p - q], 1)
                if abs(np.linalg.det(M)) < 1e-6: continue
                t, u = np.linalg.solve(M, p - o)
                if t > 0 and -1e-3 <= u <= 1.001 and (k is None or t < k): k = t
            D.append((tuple(o), tuple(o + d * k) if k else tuple(e), e))
    G += [np.array([(-max(abs(c[0]) for c in C if c[1] * s > 0 and abs(c[1]) > abs(c[0])) - 1.6, s * (top if s > 0 else bot)), (max(abs(c[0]) for c in C if c[1] * s > 0 and abs(c[1]) > abs(c[0])) + 1.6, s * (top if s > 0 else bot))]) for s in (1, -1)]
    G += [np.array([(s * (rgt if s > 0 else lft), -max(abs(c[1]) for c in C if c[0] * s > 0 and abs(c[0]) > abs(c[1])) - 1.6), (s * (rgt if s > 0 else lft), max(abs(c[1]) for c in C if c[0] * s > 0 and abs(c[0]) > abs(c[1])) + 1.6)]) for s in (1, -1)]
    return dict(radial=R, diag=D, girder=G, edge=out, cols=C, core=(x0, y0, x1, y1), r=r)


def _framing_hi(z):
    """메가기둥이 끝난 76층 위: 코어에서 둘레 기둥(또는 다이아그리드)으로 바로 뻗는 보. 모서리는 부채꼴."""
    from .skin import floorplate
    out = floorplate(1, .30, z); x0, y0, x1, y1 = T.core_box(z); R, D = [], []
    for o0, d, n in (((x0, y1), (0, 1), 0), ((x0, y0), (0, -1), 0), ((x1, y0), (1, 0), 1), ((x0, y0), (-1, 0), 1)):
        L = (x1 - x0) if n == 0 else (y1 - y0)
        for f in np.linspace(.04, .96, max(int(L / 2.9), 3)):
            o = np.array([o0[0] + (L * f if n == 0 else 0), o0[1] + (L * f if n == 1 else 0)]); e = hit(o, np.array(d, float), out)
            if e is not None: R.append((tuple(o), tuple(e - np.array(d) * .5), e))
    for c, a0 in (((x1, y1), 0), ((x0, y1), 90), ((x0, y0), 180), ((x1, y0), 270)):
        for a in (18, 36, 54, 72):
            d = np.array([np.cos(np.radians(a0 + a)), np.sin(np.radians(a0 + a))]); e = hit(np.array(c), d, out)
            if e is not None and np.hypot(*(e - c)) > 1.0: D.append((tuple(c), tuple(e - d * .4), e))
    G = [np.vstack([p, p[:1]]) for p in (floorplate(1, 1.05, z),)]
    return dict(radial=R, diag=D, girder=G, edge=out, cols=np.zeros((0, 3)), core=(x0, y0, x1, y1), r=1.0)


def sizes(n):
    """층별 보 단면 (보, 주보)."""
    return ((.48, .35, .020, .040), (1.2, .55, .025, .050)) if n < 46 else ((.48, .30, .015, .030), (.65, .60, .020, .080)) if n < 77 else ((.45, .20, .009, .014), (.60, .30, .014, .024))


def floor_steel(n, z=None, detail=0, m="primer", birth=None):
    """한 층의 철골. 윗면이 z − 0.15 (슬래브 밑)."""
    g = Geo(); z = T.level(n) if z is None else z; f = framing(z); (h, b, tw, tf), (H, B, Tw, Tf) = sizes(n); t = z - .15
    A, M_, E = [np.array([(*q[k], 0) for q in f["radial"] + f["diag"] if q[2] is not None]) for k in range(3)]
    zb, zg = t - h / 2, t - H / 2
    prof = hsec(h, b, tw, tf, .012 if detail else 0)
    members(g, A + [0, 0, zb], M_ + [0, 0, zb], prof, m)
    ok = np.hypot(*(E - M_)[:, :2].T) > .25
    members(g, M_[ok] + [0, 0, t - .2], E[ok] + [0, 0, t - .2], hsec(.4, .2, .012, .02), m)          # 캔틸레버 토막
    for P in f["girder"]:
        Q = np.c_[P, np.full(len(P), zg)]; members(g, Q[:-1], Q[1:], hsec(H, B, Tw, Tf, .015 if detail else 0), m)
        for a, q in zip(Q[:-1], Q[1:]):                                                             # 스티프너와 현장 이음
            L = np.linalg.norm(q - a); d = (q - a) / L; s = np.arange(.8, L - .4, 1.55); nn = np.array([-d[1], d[0], 0])
            R = np.broadcast_to(np.stack([d, nn, Z], -1), (len(s), 3, 3))
            for sd in (1, -1): boxes(g, a + d * s[:, None] + nn * sd * (Tw / 2 + (B - Tw) / 4), (.014, (B - Tw) / 2 - .01, H - 2 * Tf), m, R)
            if L > 9:
                c = a + d * L * .33; R1 = R[:1]
                for sd in (1, -1): boxes(g, [c + nn * sd * (Tw / 2 + .012)], (.62, .02, H - 2 * Tf - .12), "primer_dark", R1)
                boxes(g, [c + Z * (H / 2 + .01), c - Z * (H / 2 + .01)], (.9, B, .02), "primer_dark", np.repeat(R1, 2, 0))
    e = f["edge"]; q = np.c_[e, np.full(len(e), t - .10)]; members(g, q, np.roll(q, -1, 0), csec(.2, .09, .008), m)
    if detail:                                                                                       # 이음 덧판, 볼트
        pass
    return g


def slab(n, z=None, t=.15, m="slab", edge="slab_edge", hole=True):
    """데크 위 콘크리트 바닥판: 윗면·밑면·가장자리. 코어 자리는 비운다."""
    from .skin import floorplate
    g = Geo(); z = T.level(n) if z is None else z; P = floorplate(1, .28, z); k = len(P)
    c = T.core_box(z); Q = np.array([(c[0], c[1]), (c[2], c[1]), (c[2], c[3]), (c[0], c[3])])
    # 코어를 도려낸 고리: 바깥 점마다 코어 둘레의 가장 가까운 점과 잇는다
    a = np.arctan2(P[:, 1], P[:, 0]); o = np.argsort(a); P = P[o]; a = a[o]
    s = np.maximum(np.abs(np.cos(a)) / np.where(np.cos(a) > 0, c[2], -c[0]), np.abs(np.sin(a)) / np.where(np.sin(a) > 0, c[3], -c[1])); I = np.c_[np.cos(a) / s, np.sin(a) / s]
    i = np.arange(k); j = (i + 1) % k; F = np.stack([i, j, j + k, i + k], -1)
    uv = lambda V: V[F].reshape(-1, 2)
    V = np.vstack([P, I])
    g.add(np.c_[V, np.full(2 * k, z)], F[:, ::-1][:, [2, 3, 0, 1]] if False else F, m, uv(V), rng.random(), False)
    g.add(np.c_[V, np.full(2 * k, z - t)], F[:, ::-1], "deck_under", V[F[:, ::-1]].reshape(-1, 2), rng.random())
    q0, q1 = np.c_[P, np.full(k, z - t)], np.c_[P, np.full(k, z)]
    g.add(np.vstack([q0, q1]), np.stack([i, j, j + k, i + k], -1), edge)
    return g


def prism(g, A, B, z0, z1, m, part=None, caps=True):
    """평면 다각형 (N,K,2)을 z0에서 z1로 세운다. UV = (둘레, 실제 높이) — 거푸집 무늬가 층마다 이어진다."""
    A, B = np.asarray(A, float), np.asarray(B, float); N, k = A.shape[:2]
    V = np.concatenate([np.dstack([A, np.full((N, k), z0)]), np.dstack([B, np.full((N, k), z1)])], 1).reshape(-1, 3)
    i = np.arange(k); j = (i + 1) % k; b = (np.arange(N) * 2 * k)[:, None, None]; F = (np.stack([i, j, j + k, i + k], -1)[None] + b).reshape(-1, 4)
    e = np.linalg.norm(A[:, j] - A[:, i], axis=2); s1 = np.cumsum(e, 1); s0 = s1 - e
    uv = np.stack([np.stack([s0, np.full_like(e, z0)], -1), np.stack([s1, np.full_like(e, z0)], -1), np.stack([s1, np.full_like(e, z1)], -1), np.stack([s0, np.full_like(e, z1)], -1)], 2)
    pt = rng.random(N) if part is None else np.broadcast_to(part, N)
    g.add(V, F, m, uv.reshape(-1, 2), np.repeat(pt, k))
    if caps:
        g.add(np.zeros((0, 3)), (i + k)[None] + b[:, :, 0], m + "_top" if m == "cast" else m, B.reshape(-1, 2), pt, at=g.n - len(V))
    return g


def _rects(W): return np.stack([W[:, [0, 1]], W[:, [2, 1]], W[:, [2, 3]], W[:, [0, 3]]], 1)


def core(n0, n1, top=None, m="cast", detail=0):
    """코어벽 n0–n1층. 한 층이 한 번의 타설 단위라 층마다 색이 다르다."""
    g = Geo()
    for n in range(n0, n1):
        z0, z1 = T.level(n), T.level(n + 1) if top is None or n + 1 < n1 else top
        W0, W1 = T.core_walls(z0 if n != 70 else z0 + 1), T.core_walls(z1 - .01 if n != 70 else z0 + 1)
        if len(W0) != len(W1): W1 = W0
        prism(g, _rects(W0), _rects(W1), z0, z1, m, part=(n * .618) % 1)
        # 문·덕트 개구부 위의 인방(코어벽 사이 빈 곳을 잇는 보)
        x0, y0, x1, y1 = T.core_box(z0); h = z1 - z0; th = .8 if n < 71 else .5
        gaps = _openings(W0, (x0, y0, x1, y1), th)
        for (a, b) in gaps:
            a, b = np.array(a), np.array(b); d = (b - a) / max(np.hypot(*(b - a)), 1e-6); nn = np.array([d[1], -d[0]])
            Q = np.array([[a, b, b - nn * th, a - nn * th]]); prism(g, Q, Q, z1 - .32 * h, z1, m, part=(n * .618) % 1)
            if detail or True:                                                                        # 녹색 막
                q = np.array([[*(a + nn * .02), z0 + .1], [*(b + nn * .02), z0 + .1], [*(b + nn * .02), z1 - .32 * h], [*(a + nn * .02), z1 - .32 * h]])
                g.add(q, np.array([[0, 1, 2, 3]]), "net_mint" if rng.random() < .8 else "cw_dark", [(0, 0), (2, 0), (2, 3), (0, 3)])
        # 매입철판: 보가 붙을 자리
        f = [q for q in framing(z1)["radial"]]
        P = np.array([[*q[0], z1 - .42] for q in f]); dx = np.array([np.sign(q[1][0] - q[0][0]) if abs(q[1][0] - q[0][0]) > 1 else 0 for q in f]); dy = np.array([np.sign(q[1][1] - q[0][1]) if abs(q[1][1] - q[0][1]) > 1 else 0 for q in f])
        yw = np.arctan2(dy, dx); boxes(g, P + np.c_[dx, dy, 0 * dx] * .012, (.03, .5, .72), "embed", yaw=yw)
        boxes(g, P + np.c_[dx, dy, 0 * dx] * .10, (.16, .016, .42), "primer", yaw=yw)
    return g


def _openings(W, box, th):
    """외벽 네 면에서 벽이 비는 구간."""
    x0, y0, x1, y1 = box; out = []
    for side in range(4):
        if side == 0: S = sorted([(w[0], w[2]) for w in W if w[1] < y0 + .1]); lo, hi, mk = x0, x1, lambda u, v: ((u, y0), (v, y0))
        elif side == 1: S = sorted([(w[1], w[3]) for w in W if w[2] > x1 - .1]); lo, hi, mk = y0, y1, lambda u, v: ((x1, u), (x1, v))
        elif side == 2: S = sorted([(w[0], w[2]) for w in W if w[3] > y1 - .1]); lo, hi, mk = x0, x1, lambda u, v: ((v, y1), (u, y1))
        else: S = sorted([(w[1], w[3]) for w in W if w[0] < x0 + .1]); lo, hi, mk = y0, y1, lambda u, v: ((x0, v), (x0, u))
        c = lo
        for a, b in S:
            if a - c > .5: out.append(mk(c, a))
            c = max(c, b)
        if hi - c > .5: out.append(mk(c, hi))
    return out


def columns(n0, n1, m="cast", top=None):
    """메가기둥 8개. 모서리는 면접기."""
    g = Geo()
    for n in range(n0, n1):
        z0, z1 = T.level(n), T.level(n + 1)
        if top is not None: z1 = min(z1, top)
        A, B = T.columns(z0), T.columns(z1)
        P = np.stack([rect(1, 1, c=.02) * c[2] + c[:2] for c in A]); Q = np.stack([rect(1, 1, c=.02) * c[2] + c[:2] for c in B])
        prism(g, P, Q, z0, z1, m, part=(n * .377 + np.arange(8) * .21) % 1)
    return g


def starters(P, z, h=1.6, r=.02, m="rebar"):
    """이음 철근: 점 (N,2) 위로 솟은 철근. 높이와 기울기가 조금씩 다르다."""
    g = Geo(); P = np.asarray(P, float); n = len(P); H = h * (.86 + .2 * (np.arange(n) % 2)) + rng.normal(0, .03, n)
    A = np.c_[P, np.full(n, z - .1)]; B = A + np.c_[rng.normal(0, .012, (n, 2)), H]
    members(g, A, B, ngon(r, 6), m, smooth=True, caps=True); return g


def wall_starters(z, sp=.2, h=1.8):
    """코어벽 위 두 줄 철근."""
    W = T.core_walls(z); out = []
    for x0, y0, x1, y1 in W:
        lx, ly = x1 - x0, y1 - y0
        if lx > ly:
            x = np.arange(x0 + .1, x1 - .05, sp); out += [np.c_[x, np.full(len(x), y0 + .07)], np.c_[x, np.full(len(x), y1 - .07)]]
        else:
            y = np.arange(y0 + .1, y1 - .05, sp); out += [np.c_[np.full(len(y), x0 + .07), y], np.c_[np.full(len(y), x1 - .07), y]]
    return starters(np.vstack(out), z, h)


steady(globals())
