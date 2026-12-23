"""정상부와 특수층. 107층부터 랜턴 꼭대기까지의 다이아그리드, 두 벨트트러스와 아웃리거, 인양하는 A형 프레임.

마디 층은 구조설계 발표 30쪽(파일 32쪽)의 구조 모델 그림에서 화면 높이를 재어 층 표고와 맞춰 읽었다.
외피 한 장은 날개 끝 상자기둥 사이가 네 칸이고, 전체 마디 단과 반 칸 어긋난 마디 단이 번갈아 온다.
"""
import numpy as np
from . import spec as T
from .kit import Geo, Z, aim, boxes, frames, hollow, hsec, members, ngon, nrm, pipe, plate, rect, revolve, rng, sheet, tubes, xf, steady

FULL = (107, 113, 118, 123, 125, 127, 129, 131, 133)
HALF = (110, 116, 121, 124, 126, 128, 130, 132)
NODES = tuple(sorted(FULL + HALF))
P610, P406 = .305, .1625                     # P-610×60(도면), 랜턴 강관은 시공 사진의 비례로 약 P-325


def rad(n): return P610 if n < 123 else P406


def spot(n, side, t, inset=.95, trim=.62, drop=.45):
    """n단 다이아그리드 곡선 위의 점. t: 상자기둥(0)에서 상자기둥(1)까지의 호 길이 비율."""
    z = T.level(n); q = T.shell(min(z, T.TOP), 721, side, inset if n < 123 else .72); L = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    s = trim + np.atleast_1d(np.asarray(t, float)) * (L[-1] - 2 * trim); P = np.c_[np.interp(s, L, q[:, 0]), np.interp(s, L, q[:, 1])]
    return np.c_[P, np.minimum(z - (.15 + .30 if n < 123 else 0), T.top(P) - drop)]


def normal(n, side, t):
    d = nrm(spot(n, side, np.asarray(t) + .004)[:, :2] - spot(n, side, np.asarray(t) - .004)[:, :2]); return np.c_[-d[:, 1], d[:, 0], np.zeros(len(d))]


def chord(n, side, s):
    """랜턴 안쪽 평평한 면: 두 상자기둥을 잇는 직선 위의 점."""
    a, b = spot(n, side, [0, 1]); s = np.atleast_1d(np.asarray(s, float))[:, None]; P = a * (1 - s) + b * s; P[:, 2] = np.minimum(T.level(n), T.TOP - .45); return P


# ── 작은 부속 ─────────────────────────────────────────────────────────────
def bolts(g, P, N, r=.018, h=.022, m="galv", nut=False):
    """육각 머리와 와셔. P (N,3), 방향 N."""
    P = np.atleast_2d(np.asarray(P, float)); N = np.broadcast_to(nrm(N), P.shape)
    if not len(P): return g
    members(g, P, P + N * .005, ngon(r * 1.7, 8), m, caps=True); members(g, P + N * .005, P + N * (.005 + h), ngon(r * 1.12, 6), m, caps=True)
    if nut: members(g, P + N * (.005 + h), P + N * (.022 + h), ngon(r * .62, 8), m, smooth=True, caps=True)
    return g


def plate3(g, c, ax, ay, n, w, h, t, m, grid=None, r=.016, both=False, mb="galv"):
    """중심 c, 축 ax·ay, 두께 방향 n의 판과 볼트 격자 (nx, ny, 가장자리)."""
    ax, ay, n = nrm(ax), nrm(ay), nrm(n); c = np.asarray(c, float); boxes(g, [c + n * t / 2], (w, h, t), m, np.stack([ax, ay, n], -1)[None])
    if grid:
        nx, ny, e = grid; u, v = np.meshgrid(np.linspace(-w / 2 + e, w / 2 - e, nx), np.linspace(-h / 2 + e, h / 2 - e, ny)); bolts(g, c + n * t + ax * u.reshape(-1, 1) + ay * v.reshape(-1, 1), n, r, m=mb)
    return g


def lugs(g, P, D, r, m="steel_grey", k=4, L=.62, h=.17, ph=.78):
    """강관 현장 이음의 세워 붙인 귀판: 두 장이 맞물리고 볼트로 조인다."""
    for p, d in zip(np.atleast_2d(P), nrm(np.atleast_2d(D))):
        u, v = (x[0] for x in frames(d[None])); a = ph + np.arange(k) * 2 * np.pi / k
        for t in a:
            o = u * np.cos(t) + v * np.sin(t); w = np.cross(d, o)
            for s in (-1, 1): boxes(g, [p + o * (r + h / 2) + w * s * .017 + d * s * .02], (L, h, .016), m, np.stack([d, o, w], -1)[None])
            q = p + o * (r + h * .55) + d * np.linspace(-L * .36, L * .36, 4)[:, None]; bolts(g, q + w * .026, w, .013); bolts(g, q - w * .026, -w, .013)
        rr = np.linspace(r, r + .012, 3); tubes(g, [p - d * .012], [p + d * .012], r + .008, "weld", 28, caps=False)
    return g


def ladder(g, A, B, out, w=.36, sp=.33, m="steel_white", r=.011, depth=.17):
    """기둥에 바로 붙인 ㄷ자 발디딤."""
    A, B, out = np.asarray(A, float), np.asarray(B, float), nrm(out); L = np.linalg.norm(B - A); d = (B - A) / L; s = np.cross(d, out); k = np.arange(.4, L - .2, sp)[:, None]; p = A + d * k
    a, b = p - s * w / 2, p + s * w / 2; tubes(g, a, a + out * depth, r, m, 5, False); tubes(g, b, b + out * depth, r, m, 5, False); tubes(g, a + out * depth, b + out * depth, r, m, 5); return g


def stanchions(g, path, step=2.2, h=1.25, m="rail_orange", rope="rope_white"):
    """보 위 안전기둥과 늘어진 구명줄."""
    P = np.asarray(path, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; k = max(int(L[-1] / step), 1); s = np.linspace(.25, L[-1] - .25, k + 1); q = np.stack([np.interp(s, L, P[:, i]) for i in range(3)], 1)
    top = q + np.c_[rng.normal(0, .025, (k + 1, 2)), h + rng.normal(0, .02, k + 1)]; tubes(g, q, top, .024, m, 14); boxes(g, q + Z * .03, (.14, .14, .06), m)
    for f in (.97, .55):
        for i in range(k):
            t = np.linspace(0, 1, 25)[:, None]; a, b = q[i] * (1 - f) + top[i] * f, q[i + 1] * (1 - f) + top[i + 1] * f; c = a * (1 - t) + b * t; c[:, 2] -= .16 * rng.uniform(.5, 1.4) * 4 * (t * (1 - t))[:, 0]; pipe(g, c, .007, rope, 7)
    return g


# ── 상자 단면 부재와 이음 ─────────────────────────────────────────────────
def boxbeam(g, A, B, h, w, m, up=Z, splice=(), ms="steel_grey", t=.012, grid=(4, 3, .07), sl=.62):
    """상자보 + 이음판. splice: 길이 비율 목록."""
    A, B = np.asarray(A, float), np.asarray(B, float); members(g, [A], [B], rect(w, h, c=.006), m, up=up); d = nrm(B - A); r, u = (x[0] for x in frames(d[None], up))
    for f in splice:
        c = A + (B - A) * f
        for s in (-1, 1): plate3(g, c + r * s * w / 2, d, u, r * s, sl, h * .84, t, ms, grid); plate3(g, c + u * s * h / 2, d, r, u * s, sl, w * .84, t, ms, (grid[0], 2, .07))
    return g


def boxcols(g, n0, n1, side, m=None, detail=1, ends=(0, 1)):
    """날개 끝 상자기둥. 랜턴에서는 희고, 층마다 이음판과 발디딤이 있다."""
    for t in ends:
        for n in range(n0, n1):
            a, b = spot(n, side, t)[0], spot(n + 1, side, t)[0]; w = n >= 123; c = m or ("steel_white" if w else "primer_new"); ax = np.r_[T.AX * (1 if (t == 0) ^ bool(side) else -1), 0]; hh, ww = (.62, .46) if w else (1.0, .60)
            members(g, [a], [b], rect(ww, hh, c=.008), c, up=ax)
            if detail and w:
                d = nrm(b - a); r = np.cross(d, ax); q = a + d * .95
                for s in (-1, 1): plate3(g, q + r * s * ww / 2, d, ax, r * s, .66, hh * .8, .014, "steel_grey", (4, 3, .07), .014); plate3(g, q + ax * s * hh / 2, d, r, ax * s, .66, ww * .78, .014, "steel_grey", (4, 2, .07), .014)
                ladder(g, a + ax * hh / 2, b + ax * hh / 2, ax)
    return g


# ── 다이아그리드 ──────────────────────────────────────────────────────────
def legs(n0, n1, side):
    """이웃한 두 마디 단을 잇는 대각재의 (아래, 위) 비율 쌍."""
    f = np.arange(5) / 4; h = (np.arange(4) + .5) / 4
    P = [(a, b) for a in f for b in h if abs(a - b) < .13]
    return P if n0 in FULL else [(b, a) for a, b in P]


def joint(g, p, dirs, n, r, m, flange=True):
    """X 마디: 짧은 관 토막이 만나는 자리의 링 플랜지와 사이판."""
    n = nrm(n)
    if flange: Mx = xf([p], aim(np.array([0, 0, 1.0])[None] + 0 * p))[0]; revolve(g, [(r * .7, -.03), (r + .15, -.03), (r + .15, .03), (r * .7, .03)], Mx, "embed" if m.startswith("primer") else m, 36, False)
    for d in dirs:
        d = nrm(d); L = r * 3.1; o = nrm(np.cross(d, n))
        for s in (-1, 1): plate(g, [(0, 0), (L, 0), (L * .92, .10), (r * 1.2, r * .95), (0, r * 1.05)], .025, _mat(p + o * s * r * .92 - n * .0125, d, o * s, n), m)
        for s in (-1, 1): boxes(g, [p + d * (L + .25) + n * s * (r + .06)], (.32, .02, .14), m, np.stack([d, np.cross(n, d), n], -1)[None])
    return g


def _mat(o, x, y, z):
    M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = nrm(x), nrm(y), nrm(z), o; return M


def diagrid(n0=107, n1=133, sides=(0, 1), m=None, detail=1, skip=()):
    """n0단에서 n1단까지의 대각재. skip: 비워 둘 (아래 단, 면, A형 번호) — 아래 단이 전체 마디일 때 A형 하나는 두 다리."""
    g = Geo(); L = [n for n in NODES if n0 <= n <= n1]
    for side in sides:
        for a, b in zip(L[:-1], L[1:]):
            r = rad(a); c = m or ("steel_white" if a >= 123 else "primer_new"); k = np.array([q for q in legs(a, b, side) if (a, side, int((q[1] if a in FULL else q[0]) * 4)) not in skip])
            if not len(k): continue
            A, B = spot(a, side, k[:, 0]), spot(b, side, k[:, 1]); d = nrm(B - A); tubes(g, A + d * r * .4, B - d * r * .4, r, c, 28, False)
            if not detail: continue
            wt = a >= 123; N = normal(a, side, k[:, 0]); ln = np.linalg.norm(B - A, axis=1)[:, None]
            lugs(g, A + d * (1.25 if ln.max() < 8 else 2.1), d, r, "steel_grey" if wt else c, 4, *((.46, .13) if wt else ()))
            lugs(g, B - d * (1.05 if ln.max() < 8 else 1.7), d, r, "steel_grey" if wt else c, 4, *((.46, .13) if wt else ()))
        for n in L:
            c = m or ("steel_white" if n >= 123 else "primer_new"); ts = (np.arange(1, 4) / 4) if n in FULL else (np.arange(4) + .5) / 4
            for t in ts:
                p = spot(n, side, t)[0]; nn = normal(n, side, [t])[0]; up_ = NODES.index(n) + 1; dn = NODES.index(n) - 1; D = []
                for q, lo in ((up_, L[0]), (dn, L[0])):
                    if 0 <= q < len(NODES) and L[0] <= NODES[q] <= L[-1]: D += [spot(NODES[q], side, t + e)[0] - p for e in (-.125, .125)]
                if D and detail: joint(g, p, D, nn, rad(n), c, n < 123)
    return g


def rings(n0, n1, sides=(0, 1), m=None, detail=1):
    """층마다 다이아그리드를 묶는 테두리보. 랜턴에서는 흰 상자보와 가로보, 단 중간의 강관 띠."""
    g = Geo(); t = np.linspace(0, 1, 17)
    for side in sides:
        for n in range(n0, n1 + 1):
            c = m or ("steel_white" if n >= 123 else "primer_new"); q = spot(n, side, t)
            if n <= 123: members(g, q[:-1], q[1:], hsec(.6, .3, .014, .024), c); continue
            members(g, q[:-1], q[1:], rect(.26, .34, c=.006), c); f = chord(n, side, [0, 1]); boxbeam(g, f[0], f[1], .36, .30, c, splice=(.15, .42, .85) if detail else (), sl=.5, grid=(4, 2, .06))
            h = n - .5; p = spot(h, side, t); tubes(g, p[:-1], p[1:], .11, c, 18, False); e = chord(h, side, [0, 1]); tubes(g, e[:1], e[1:], .11, c, 18)
            if detail:
                for k in (.22, .62): i = int(k * 16); lugs(g, [(p[i] + p[i + 1]) / 2], [p[i + 1] - p[i]], .11, "steel_grey", 4, .42, .11)
                lugs(g, [e[0] * .62 + e[1] * .38], [e[1] - e[0]], .11, "steel_grey", 4, .42, .11)
            o = np.r_[T.LAT * (-1 if side else 1), 0]; at = np.array([.10, .30, .50, .70, .90]); a = chord(n, side, at); pts = spot(n, side, np.linspace(0, 1, 361)); b = []       # 가로보와 수평 가새
            for w in a: k = np.argmin(np.abs((pts[:, :2] - w[:2]) @ T.AX) + 1e3 * ((pts[:, :2] - w[:2]) @ o[:2] < .3)); b.append(np.r_[pts[k, :2], w[2]])
            b = np.array(b); members(g, a, b, hsec(.25, .15, .008, .012), c); members(g, a[:-1:2], b[1::2], rect(.10, .10), c); members(g, (a[:-1] + b[:-1]) / 2, (a[1:] + b[1:]) / 2, hsec(.18, .12, .007, .010), c)
    return g


def inner(n0=123, n1=133, sides=(0, 1), detail=1):
    """랜턴 안쪽 평평한 면의 대각재: 가운데 한 마디, 1/4·3/4에 발."""
    g = Geo(); L = [n for n in NODES if n0 <= n <= n1]
    for side in sides:
        for a, b in zip(L[:-1], L[1:]):
            pr = [(0, .25), (.5, .25), (.5, .75), (1, .75)]; pr = pr if a in FULL else [(y, x) for x, y in pr]
            A = np.vstack([chord(a, side, p[0]) for p in pr]); B = np.vstack([chord(b, side, p[1]) for p in pr]); d = nrm(B - A); tubes(g, A + d * .2, B - d * .2, P406 * .92, "steel_white", 28, False)
            if detail: lugs(g, A + d * 1.0, d, P406 * .92, "steel_grey", 4, .46, .13); lugs(g, B - d * .95, d, P406 * .92, "steel_grey", 4, .46, .13)
    return g


def lantern(n0=123, n1=133, sides=(0, 1), detail=1):
    g = Geo(); g.merge(diagrid(n0, n1, sides, detail=detail)); g.merge(rings(n0, n1, sides, detail=detail)); g.merge(inner(n0, n1, sides, detail))
    for s in sides: boxcols(g, n0, n1, s, detail=detail)
    return g


# ── 그물 ──────────────────────────────────────────────────────────────────
def drape(g, top, a, b, m="net_yellow", folds=5, out=(0, 0, 0), nu=60, nv=26, amp=.32):
    """한 점에 묶어 늘어뜨린 그물: 위는 모이고 아래는 퍼지며 주름이 굵어진다."""
    top, a, b, out = (np.asarray(v, float) for v in (top, a, b, out)); u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv)); ph = rng.random(4) * 6.3
    s = .5 + (u - .5) * (.10 + .90 * v ** .75); base = a * (1 - s)[..., None] + b * s[..., None]; P = top * (1 - v)[..., None] + base * v[..., None]
    n = nrm(np.cross(b - a, Z)); f = np.sin(u * folds * 6.283 + ph[0] + .8 * np.sin(v * 3 + ph[1])) * (.25 + .75 * v) + .4 * np.sin(u * folds * 13.1 + ph[2] + v * 2)
    P = P + n * (amp * f * np.sqrt(v + .02) * .5)[..., None] + out * (np.sin(v * np.pi) * .6)[..., None]; P[..., 2] -= .28 * np.sin(u * np.pi * 2 + ph[3]) ** 2 * v
    sheet(g, P, m, True, False, part=rng.random()); return g


def wrap(g, n0, n1, side, m="net_yellow", off=.62, flat=True, seed=0):
    """랜턴 아래쪽을 감싼 노란 그물. 단마다 끈에 묶여 배가 부르고, 이음매가 겹쳐 처진다."""
    rg = np.random.default_rng(seed + side * 7)
    for n in range(n0, n1):
        t = np.linspace(-.01, 1.01, 121); Q0, Q1 = spot(n, side, np.clip(t, 0, 1)), spot(n + 1, side, np.clip(t, 0, 1)); N = np.vstack([normal(n, side, [np.clip(x, .01, .99)]) for x in t])
        runs = [(Q0, Q1, N)]
        if flat: s = np.linspace(-.02, 1.02, 91); o = np.r_[-T.LAT * (-1 if side else 1), 0]; runs.append((chord(n, side, s), chord(n + 1, side, s), np.broadcast_to(o, (91, 3))))
        for A, B, M in runs:
            k = len(A); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))]; ph = rg.random(6) * 6.3; R = []
            for v in np.linspace(0, 1, 15):
                bl = .55 * np.sin(np.pi * v) ** .8 * (.7 + .5 * np.sin(L * .55 + ph[0]) + .25 * np.sin(L * 1.9 + ph[1] + v * 3)); wr = .07 * np.sin(L * 5.2 + ph[2] + 2.2 * np.sin(v * 4 + ph[3])) + .05 * np.sin(L * 9 + ph[4] - v * 5)
                z = A[:, 2] * (1 - v) + B[:, 2] * v - .32 * np.abs(np.sin(L / 2.6 * np.pi + ph[5])) * (1 - v) ** 2 - (.25 if v < .01 else 0); P = A * (1 - v) + B * v + M * (off + bl + wr)[:, None]; P[:, 2] = z; R.append(P)
            sheet(g, np.array(R), m, True, False, part=rg.random()); e = np.array(R[-1]) + M * .02; pipe(g, e[::2], .012, "rope_white", 5, False)
    return g


# ── 벨트트러스, 아웃리거 ──────────────────────────────────────────────────
def belt_points(z, C):
    """벨트트러스 마디: 메가기둥 양옆 두 줄, 모서리 구간 가운데 하나, 넓은 면 구간에 둘. 반환 [(점, 종류)]."""
    from .skin import floorplate
    P = floorplate(1, 1.05, z); P = np.vstack([P, P[:1]]); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; k = np.linspace(0, L[-1], 4001)[:-1]; Q = np.c_[np.interp(k, L, P[:, 0]), np.interp(k, L, P[:, 1])]
    at = lambda s: Q[int(round((s % L[-1]) / L[-1] * 4000)) % 4000]
    c = sorted((float(k[np.argmin(np.hypot(*(Q - q[:2]).T))]), i) for i, q in enumerate(C)); out = []
    for j, (s, i) in enumerate(c):
        n = c[(j + 1) % 8][0] + (L[-1] if j == 7 else 0); h = C[i][2] / 2 + .45; same = (abs(C[i][0]) > abs(C[i][1])) == (abs(C[c[(j + 1) % 8][1]][0]) > abs(C[c[(j + 1) % 8][1]][1])); out.append((at(s - h), "a")); out.append((at(s + h), "b")); w = n - s - 2 * h
        for f in ((1 / 3, 2 / 3) if same else (.5,)): out.append((at(s + h + w * f), "f" if same else "m"))
    return out


def belt(n0, n1, C=None, detail=1, m="primer"):
    """벨트트러스: 상·하현재 □800×400, 수직재, 기둥에서 가운데 아래로 모이는 V 사재."""
    g = Geo(); z0, z1 = T.level(n0) - .15, T.level(n1) - .15; C = T.columns(min(z0, 320)) if C is None else C; a, b = belt_points(z0, C), belt_points(z1, C); k = len(a); A = np.array([[*p, z0 - .4] for p, _ in a]); B = np.array([[*p, z1 - .4] for p, _ in b]); kd = [q for _, q in a]; i = np.arange(k); j = (i + 1) % k; up = nrm(np.c_[A[:, :2], np.zeros(k)])
    S = rect(.40, .80, c=.008); members(g, A, A[j], S, m); members(g, B, B[j], S, m); V = rect(.45, .50, c=.006); members(g, A, B, V, m, up=up)
    pr = []
    for q in range(k):
        r = (q + 1) % k; x, y = kd[q], kd[r]
        if x == "a": continue                                                     # 기둥 폭 안에는 사재가 없다
        if y == "m" or x == "m": pr.append((B[q], A[r]) if y == "m" else (A[q], B[r]))
        else: pr.append((B[q], A[r]) if (x == "b" or (x == "f" and y == "a")) else (A[q], B[r]))
    P, Q = np.array([p for p, _ in pr]), np.array([q for _, q in pr]); d = nrm(Q - P); members(g, P + d * .7, Q - d * .7, rect(.42, .55, c=.006), m)
    if detail:
        n = nrm(np.c_[-(Q - P)[:, 1], (Q - P)[:, 0], np.zeros(len(P))])
        for p, q, dd, nn in zip(P, Q, d, n):
            u = np.cross(nn, dd)
            for f, e in ((p + dd * 1.35, 1), (q - dd * 1.35, -1)):
                for s in (-1, 1): plate3(g, f + nn * s * .21, dd, u, nn * s, .95, .42, .02, "embed", (6, 3, .07), .017); plate3(g, f + u * s * .275, dd, nn, u * s, .95, .34, .02, "embed", (6, 2, .07), .017)
        for E in (A, B):                                                          # 마디 덧판, 스티프너
            for q in range(k):
                nn = up[q]; t = np.cross(Z, nn)
                for s in (-1, 1): boxes(g, [E[q] + nn * s * .215], (1.7, 1.05, .03), m, np.stack([t, Z, nn], -1)[None]); boxes(g, E[q] + nn * s * .26 + t * np.array([-.5, 0, .5])[:, None], (.02, .78, .07), m, np.broadcast_to(np.stack([t, Z, nn], -1), (3, 3, 3)))
    return g


def outriggers(n0=72, n1=76, C=None, detail=1, m="primer", only=None):
    """아웃리거 사재 □1600×500: 코어 위쪽에서 메가기둥 밑으로 내려간다. 코어 쪽에 묻힌 머리와 덧판을 붙인다."""
    g = Geo(); z0, z1 = T.level(n0), T.level(n1); C = T.columns(z0) if C is None else C; x0, y0, x1, y1 = T.core_box(z1)
    for i, c in enumerate(C):
        if only is not None and i not in only: continue
        ew = abs(c[0]) > abs(c[1]); o = np.array([np.sign(c[0]), 0]) if ew else np.array([0, np.sign(c[1])]); w = np.array([np.clip(c[0], x0 + .5, x1 - .5), np.clip(c[1], y0 + .5, y1 - .5)]); w = np.array([(x1 if c[0] > 0 else x0), w[1]]) if ew else np.array([w[0], (y1 if c[1] > 0 else y0)])
        a = np.r_[w + o * .1, z1 - 1.1]; b = np.r_[c[:2] - o * (c[2] / 2 + .05), z0 + .75]; d = nrm(b - a); s = np.r_[-o[1], o[0], 0]; u = nrm(np.cross(s, d)); u = u * np.sign(u[2]); L = np.linalg.norm(b - a)
        members(g, [a + d * .9], [b - d * .2], rect(.50, 1.30, c=.01), m, up=u)
        for e in np.arange(1.6, L - .8, .92):                                     # 안쪽 다이아프램 위치의 바깥 리브
            boxes(g, [a + d * e + s * .285, a + d * e - s * .285], (.018, .07, 1.22), m, np.broadcast_to(np.stack([d, s, u], -1), (2, 3, 3)))
        boxbeam(g, a - np.r_[o, 0] * .4, a + np.r_[o, 0] * 2.3 + Z * .0, 1.45, .56, m, splice=())     # 코어에서 나온 머리
        for sd in (-1, 1):
            plate3(g, a + d * 3.1 + s * sd * .25, d, u, s * sd, 1.25, 1.0, .03, "embed", (8, 5, .09), .019); plate3(g, a + d * 3.1 + u * sd * .65, d, s, u * sd, 1.25, .42, .03, "embed", (8, 2, .08), .019)
            for e in np.linspace(.35, 2.1, 7): boxes(g, [a + np.r_[o, 0] * e + s * sd * .32], (.025, .10, 1.3), m, np.stack([np.r_[o, 0], s, Z], -1)[None])
        bp = np.r_[w + o * .02, z1 - 1.1]; boxes(g, [bp], (.06, 1.5, 2.3), "embed", np.stack([np.r_[o, 0], s, Z], -1)[None]); boxes(g, [np.r_[c[:2] - o * (c[2] / 2 + .02), z0 + .6]], (.06, 1.4, 2.1), "embed", np.stack([np.r_[o, 0], s, Z], -1)[None])
        # 하부 수평 타이
        q0, q1 = np.r_[w, z0 - .55], np.r_[c[:2] - o * c[2] / 2, z0 - .55]; members(g, [q0], [q1], rect(.4, .8, c=.008), m)
    return g


def plated(n0, n1, C=None, m="primer_dark"):
    """강판으로 싼 메가기둥 윗부분: 촘촘한 가로 리브와 모서리 앵글."""
    g = Geo(); z0, z1 = T.level(n0) - .4, T.level(n1) - .1; C = T.columns(z0) if C is None else C
    for c in C:
        s = c[2] + .06; boxes(g, [[c[0], c[1], (z0 + z1) / 2]], (s, s, z1 - z0), m); z = np.arange(z0 + .2, z1, .28)
        for k in range(4):
            a = k * np.pi / 2; n = np.array([np.cos(a), np.sin(a)]); boxes(g, np.c_[np.broadcast_to(c[:2] + n * (s / 2 + .035), (len(z), 2)), z], (.07, s * .82, .016), m, yaw=a)
            for e in (-.41, .41): t = np.array([-n[1], n[0]]); boxes(g, [[*(c[:2] + n * (s / 2 + .04) + t * s * e), (z0 + z1) / 2]], (.09, .02, z1 - z0), m, yaw=a)
    return g


# ── 인양하는 A형 프레임 ──────────────────────────────────────────────────
def aframe(side=0, i=1, n=107, m="primer_new", cage=True, detail=1, foot=.55):
    """n단(전체 마디) 위에 서는 i번째 A형 프레임. 원점은 꼭지 마디. 반환 (Geo, 꼭지 위치, 두 발 위치)."""
    g = Geo(); b = NODES[NODES.index(n) + 1]; t = (i + .5) / 4; p = spot(b, side, t)[0]; F = np.vstack([spot(n, side, i / 4), spot(n, side, (i + 1) / 4)]); r = rad(n); nn = normal(b, side, [t])[0]
    A = F - p; d = nrm(-A); tubes(g, A + d * foot, -d * r * .3, r, m, 40, False); hollow(g, A + d * (foot - .05), A + d * (foot + .07), ngon(r, 40), ngon(r - .06, 40), "embed", smooth=True)
    joint(g, np.zeros(3), [A[0], A[1], Z * 1.0 + nrm(-A[0]), Z + nrm(-A[1])], nn, r, m)
    for a in A: e = nrm(-a); tubes(g, [e * 0], [e * 1.15], r, m, 40, False); hollow(g, [e * 1.12], [e * 1.2], ngon(r, 40), ngon(r - .06, 40), "embed", smooth=True)      # 위로 뻗은 토막
    lugs(g, A + d * (foot + .45), d, r, m, 4); lugs(g, np.array([nrm(-a) * .95 for a in A]), np.array([nrm(-a) for a in A]), r, m, 4, .4)
    for k in range(n + 1, b):                                                     # 다리를 잇는 층 테두리보
        f = (T.level(k) - .45 - F[0, 2]) / (p[2] - F[0, 2]); u, v = A[0] * (1 - f), A[1] * (1 - f); w = nrm(v - u); members(g, [u + w * r * .8], [v - w * r * .8], hsec(.6, .3, .014, .024), m)
        for q, s in ((u + w * (r + .55), 1), (v - w * (r + .55), -1)):
            for e in (-1, 1): plate3(g, q + np.cross(w, Z) * e * .007, w, Z, np.cross(w, Z) * e, .62, .44, .014, "embed", (5, 4, .07), .014)
    if cage: work_cage(g, np.zeros(3), nn, nrm(np.cross(Z, nn)))
    if detail:
        for a, e in zip(A, d): s = nrm(np.cross(e, nn)); ladder(g, a + e * (foot + .65) + nn * r, -e * 1.4 + nn * r, nn, .34, .36, "rail_yellow", .010, .15)
    return g, p, F


def work_cage(g, c, n, t, w=3.4, dp=1.25):
    """마디 둘레의 노란 작업대: 발판, 난간, 노란 천을 댄 옆판."""
    for sd in (1, -1):
        o = c + n * sd * (.38 + dp / 2) - Z * 1.05; R = np.stack([t, n * sd, Z], -1)[None]; boxes(g, [o], (w, dp, .05), "plate_check", R); q = [o + t * sx * w / 2 + n * sd * sy * dp / 2 for sx, sy in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
        for a, b in zip(q[:-1], q[1:]):
            L = np.linalg.norm(b - a); k = np.linspace(0, 1, max(int(L / .85), 1) + 1)[:, None]; P = a * (1 - k) + b * k; tubes(g, P, P + Z * 1.3, .021, "rail_yellow", 8)
            for h in (.12, .62, 1.28): tubes(g, [a + Z * h], [b + Z * h], .019, "rail_yellow", 8)
        u, v = np.meshgrid(np.linspace(0, 1, 40), np.linspace(0, 1, 12)); P = (q[1] * (1 - u)[..., None] + q[2] * u[..., None]) + Z * (v * 1.22 + .04)[..., None] + n * sd * (.03 + .018 * np.sin(u * 40 + 3 * np.sin(v * 5)) * np.sin(v * np.pi) + .012 * rng.random(u.shape))[..., None]; sheet(g, P, "tarp_yellow", True, True, part=rng.random())
        for sx in (-1, 1): members(g, [o + t * sx * (w / 2 - .4) - n * sd * dp / 2 - Z * .06], [o + t * sx * (w / 2 - .4) + n * sd * dp / 2 - Z * .06], hsec(.1, .06, .006, .008), "rail_yellow")
        members(g, [o - t * (w / 2) - n * sd * dp / 2 - Z * .06], [o + t * (w / 2) - n * sd * dp / 2 - Z * .06], hsec(.1, .06, .006, .008), "rail_yellow")
    return g


def sling(hook, pts, r=.016):
    """후크에서 여러 점으로 벌어지는 와이어 슬링과 샤클."""
    g = Geo(); hook = np.asarray(hook, float)
    for p in np.atleast_2d(pts):
        d = nrm(p - hook); tubes(g, [hook], [p], r, "wire", 7, False); tubes(g, [p - d * .75], [p - d * .35], r * 2.0, "galv", 8); a = np.linspace(-.2, 1.2, 12) * np.pi; s = nrm(np.cross(d, Z + 1e-3)); pipe(g, p - d * .12 + (s * np.cos(a)[:, None] - d * np.sin(a)[:, None]) * .085, .017, "galv", 8); tubes(g, [p - s * .12], [p + s * .12], .02, "galv", 8)
    return g


steady(globals())
