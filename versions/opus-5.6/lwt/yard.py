"""터와 지하. 흙막이 구덩이, 매트 기초의 철근과 콘크리트, 펌프카와 레미콘, 투광등, 울타리와 현장 사무실, 함께 올라가던 쇼핑몰.

매트는 72 × 72 × 6.5 m, 2011년 6월 4~5일 32시간 동안 31,203 m³를 이어 쳤다. 구덩이의 폭과 흙막이 방식, 장비의 수는 사진을 보고 정한 추정이다.
"""
import math
import bpy
import numpy as np
from . import city, spec as T, steel
from .kit import Geo, Z, aim, boxes, csec, hsec, members, ngon, nrm, pipe, plate, rect, revolve, rng, scatter, sheet, tubes, xf, yaw, steady, reseed

PIT, FLOOR, MAT, BOT = 58.0, -31.6, 36.0, -38.1
BLOCK = np.array([(-158, 30), (-160, 48), (-146, 78), (-100, 100), (-10, 136), (100, 180), (213, 231), (225, 226), (262, 106), (274, 84), (270, 70), (230, 40), (65, -54), (-60, -119), (-95, -76), (-130, -12)], float)      # 실제 방위의 부지 둘레


def inside(P, poly):
    P = np.atleast_2d(P); a, b = poly, np.roll(poly, -1, 0); c = np.zeros(len(P), int)
    for (x0, y0), (x1, y1) in zip(a, b): c += ((y0 > P[:, 1]) != (y1 > P[:, 1])) & (P[:, 0] < (x1 - x0) * (P[:, 1] - y0) / (y1 - y0 + 1e-12) + x0)
    return c % 2 == 1


# ── 구덩이 ────────────────────────────────────────────────────────────────
def pit(detail=1):
    """흙막이벽: 엄지말뚝과 토류판, 띠장, 어스앵커 머리. 바닥과 매트 자리."""
    g = Geo(); h = PIT; c = [(-h, -h), (h, -h), (h, h), (-h, h)]
    for i in range(4):
        a, b = np.array(c[i], float), np.array(c[(i + 1) % 4], float); d = nrm(b - a); n = np.array([-d[1], d[0]]); u, z = np.linspace(0, 2 * h, 59), np.linspace(FLOOR, .1, 24); U, V = np.meshgrid(u, z); w = rng.normal(0, .035, U.shape); P = a + d * U[..., None] - n * (.35 + w)[..., None]; sheet(g, np.dstack([P, V]), "lagging", False, True)
        s = np.arange(1.0, 2 * h, 2.0); q = a + d * s[:, None] - n * .12; members(g, np.c_[q, np.full(len(s), FLOOR)], np.c_[q, np.full(len(s), .5)], hsec(.35, .30, .012, .019), "pile_rust", up=np.r_[n, 0])
        for k, zz in enumerate(np.arange(-2.6, FLOOR + 2, -3.4)):
            for o in (.0, .42): members(g, [[*(a - n * -.22), zz - o]], [[*(b - n * -.22), zz - o]], hsec(.3, .3, .010, .015), "pile_rust", up=np.r_[n, 0])
            t = np.arange(2.0, 2 * h, 4.0) + (k % 2) * 1.0; t = t[t < 2 * h - .5]; q = a + d * t[:, None] + n * .46; boxes(g, np.c_[q, np.full(len(t), zz - .21)], (.36, .16, .36), "embed", yaw=math.atan2(d[1], d[0])); tubes(g, np.c_[q, np.full(len(t), zz - .21)], np.c_[q + n * .42, np.full(len(t), zz - .33)], .055, "galv", 7)
        if detail: q = np.array([[*(a + d * v + n * .05), .5] for v in (0, 2 * h)]); from .plant import handrail; handrail(g, q, 1.15, 2.0, "rail_yellow")
    m = MAT + .8; F = FLOOR
    for (x, y, sx, sy) in ((0, (h + m) / 2, 2 * h, h - m), (0, -(h + m) / 2, 2 * h, h - m), ((h + m) / 2, 0, h - m, 2 * m), (-(h + m) / 2, 0, h - m, 2 * m)): boxes(g, [[x, y, F - .25]], (sx, sy, .5), "pit_floor")
    for (x, y, sx, sy) in ((0, m, 2 * m, .1), (0, -m, 2 * m, .1), (m, 0, .1, 2 * m), (-m, 0, .1, 2 * m)): boxes(g, [[x, y, (F + BOT) / 2]], (sx + .1, sy + .1, F - BOT), "form_face")
    boxes(g, [[0, 0, BOT - .1]], (2 * m, 2 * m, .2), "pit_floor"); r = np.linspace(0, 1, 9); W = 9.0      # 진입 경사로
    P = np.stack([np.c_[-h + .6 + 2 * h * .97 * r, np.full(9, y), F + .1 - F * r * .0 + (-F) * r ** 1.0 * 1.0] for y in (h - .6, h - .6 - W)]); sheet(g, P, "pit_floor", False, True); sheet(g, np.stack([P[1], P[1] * [1, 1, 0] + [0, 0, F]]), "lagging", False, True, uv=np.stack([np.c_[P[1][:, 0], P[1][:, 2] - F], np.c_[P[1][:, 0], 0 * r]])); return g


def rebar_mat(sp=.24, r=.027, layers=2):
    """매트 상부근: 두 방향 두 겹, 받침, 코어벽과 메가기둥의 이음근 숲."""
    g = Geo(); s = np.arange(-MAT + .15, MAT, sp); n = len(s); zt = FLOOR - .10; J = lambda: rng.normal(0, .012, n)
    for k in range(layers):
        z = zt - .32 * k
        tubes(g, np.c_[np.full(n, -MAT + .1), s + J(), np.full(n, z)], np.c_[np.full(n, MAT - .1), s + J(), np.full(n, z)], r, "rebar_new", 6, False); tubes(g, np.c_[s + J(), np.full(n, -MAT + .1), np.full(n, z - 2 * r)], np.c_[s + J(), np.full(n, MAT - .1), np.full(n, z - 2 * r)], r, "rebar_new", 6, False)
    q = np.arange(-MAT + 1.2, MAT, 2.4); X, Y = np.meshgrid(q, q); X, Y = X.ravel(), Y.ravel(); tubes(g, np.c_[X, Y, np.full(len(X), BOT)], np.c_[X, Y, np.full(len(X), zt - .4)], .03, "rebar_new", 6, False)
    P = []
    for x0, y0, x1, y1 in T.core_walls(0):
        lx, ly = x1 - x0, y1 - y0
        for o in (.09, .3): P += ([np.c_[np.arange(x0 + .1, x1, .22), np.full(len(np.arange(x0 + .1, x1, .22)), y)] for y in (y0 + o, y1 - o)] if lx > ly else [np.c_[np.full(len(np.arange(y0 + .1, y1, .22)), x), np.arange(y0 + .1, y1, .22)] for x in (x0 + o, x1 - o)])
    P = np.vstack(P); h = 3.4 + 1.5 * (np.arange(len(P)) % 2) + rng.normal(0, .05, len(P)); A = np.c_[P, np.full(len(P), BOT + 1)]; tubes(g, A, np.c_[P + rng.normal(0, .03, P.shape), FLOOR + h], .019, "rebar", 5)
    for x0, y0, x1, y1 in T.core_walls(0):
        for z in np.arange(FLOOR + .3, FLOOR + 3.2, .42):
            for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))): tubes(g, [[*a, z]], [[*b, z]], .012, "rebar", 5, False)
    for x, y, w in T.columns(0):
        a = np.arange(-w / 2 + .12, w / 2, .24); k = len(a); Q = np.vstack([np.c_[a, np.full(k, e)] for e in (-w / 2 + .1, w / 2 - .1, -w / 2 + .34, w / 2 - .34)] + [np.c_[np.full(k, e), a] for e in (-w / 2 + .1, w / 2 - .1)]) + (x, y); h = 5.2 + 1.6 * (np.arange(len(Q)) % 2); tubes(g, np.c_[Q, np.full(len(Q), BOT + 1)], np.c_[Q + rng.normal(0, .03, Q.shape), FLOOR + h], .025, "rebar", 6)
        for z in np.arange(FLOOR + .25, FLOOR + 5.2, .30): c = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)]) * w / 2 * .97 + (x, y); tubes(g, np.c_[c, np.full(4, z)], np.c_[np.roll(c, -1, 0), np.full(4, z)], .012, "rebar", 5, False)
    return g


class Pour:
    """밀려드는 콘크리트. 토출점마다 봉긋한 더미에서 완만한 경사로 퍼진다."""
    def __init__(s, spots, radius, top=FLOOR - .045, n=300, slope=.13, deep=1.5, parent=None):
        s.p, s.r, s.top, s.sl, s.deep = np.asarray(spots, float), np.asarray(radius, float), top, slope, deep; q = np.linspace(-MAT, MAT, n); s.X, s.Y = np.meshgrid(q, q); g = Geo(); sheet(g, np.dstack([s.X, s.Y, s.z(0)]), "wet_concrete", True, True, uv=np.dstack([s.X, s.Y])); s.o = g.obj("pour"); s.o.parent = parent
    def z(s, grow):
        f = lambda k, a, b: np.sin(s.X * k + a + 1.7 * np.sin(s.Y * k * .6 + b)) * np.sin(s.Y * k * 1.1 + b + 1.3 * np.sin(s.X * k * .7 + a)); h = np.full(s.X.shape, -9.0); wob = 2.2 * f(.23, 1, 2) + 1.0 * f(.7, 3, 1)
        for (x, y), r in zip(s.p, s.r):
            d = np.hypot(s.X - x, s.Y - y) + wob; e = (r + grow) - d; z = np.where(e > 0, -.02 + .24 * np.exp(-(np.hypot(s.X - x, s.Y - y) / 1.3) ** 2), e * s.sl * (1 + .6 * np.clip(-e / 12, 0, 1))); h = np.maximum(h, z)
        return np.maximum(s.top + h, s.top - s.deep + .10 * f(.9, 2, 3)) + .022 * f(2.1, .5, 1.5) + .010 * f(5.3, 2.5, .5)
    def at(s, grow): v = np.dstack([s.X, s.Y, s.z(grow)]).astype(np.float32); s.o.data.vertices.foreach_set("co", v.ravel()); s.o.data.update()


# ── 차량. +x가 앞, 원점은 바닥 ───────────────────────────────────────────
def _wheels(g, xs, r=.52, dual=()):
    for x in xs:
        for sd in (-1, 1):
            w = .30 if x not in dual else .58; y = sd * (1.24 - w / 2); M = xf([[x, y, r]], aim([[0, 1.0, 0]]))[0]; revolve(g, [(0, -w / 2 + .05), (.22, -w / 2 + .05), (.28, -w / 2), (r - .05, -w / 2), (r, -w / 2 + .06), (r, w / 2 - .06), (r - .05, w / 2), (.28, w / 2), (.22, w / 2 - .05), (0, w / 2 - .05)], M, "rubber", 24); revolve(g, [(0, -w / 2 + .02), (.27, -w / 2 + .02)], M, "machine", 16); revolve(g, [(.27, w / 2 - .02), (0, w / 2 - .02)], M, "machine", 16)


def _cab(g, x0, m, tall=3.05):
    """앞이 평평한 대형 트럭의 운전실."""
    q = np.array([(x0 - 1.75, .95), (x0 - 1.75, tall - .1), (x0 - 1.6, tall), (x0 - .35, tall - .03), (x0 - .18, tall - .22), (x0, 1.75), (x0, .62), (x0 - .9, .58)]); y = np.array([-1.24, -1.20, 1.20, 1.24]); sheet(g, np.stack([np.c_[q[:, 0] - (.04 if abs(v) > 1.22 else 0) * (q[:, 0] > x0 - .5), np.full(8, v), q[:, 1] - (.03 if abs(v) > 1.22 else 0)] for v in y]), m, False)
    for sd in (-1, 1): g.add(np.c_[q[:, 0], np.full(8, sd * 1.24), q[:, 1] - .02], np.arange(8)[None, ::-sd], m); g.add([[x0 - 1.35, sd * 1.247, 1.75], [x0 - .22, sd * 1.247, 1.72], [x0 - .40, sd * 1.247, tall - .32], [x0 - 1.35, sd * 1.247, tall - .3]], np.array([[0, 1, 2, 3]])[:, ::-sd], "carglass"); boxes(g, [[x0 - .05, sd * 1.42, 2.25]], (.10, .22, .62), "cw_dark"); boxes(g, [[x0 + .01, sd * .95, .92]], (.04, .42, .20), "headlamp")
    nn = lambda t: (x0 - .18 * t + .012, 1.75 + (tall - .22 - 1.75) * t); a, b = nn(.10), nn(.97); g.add([[a[0], -1.1, a[1]], [a[0], 1.1, a[1]], [b[0], 1.05, b[1]], [b[0], -1.05, b[1]]], np.array([[0, 1, 2, 3]]), "carglass"); boxes(g, [[x0 + .02, 0, 1.28]], (.04, 1.7, .34), "cw_dark"); boxes(g, [[x0 + .06, 0, .62]], (.22, 2.4, .32), "machine"); boxes(g, [[x0 - .5, 0, tall + .06]], (.12, 1.2, .10), "lamp_amber")


def mixer(color="#e4e3dc", band="#1f6f9e", spin=0.0):
    """레미콘. 반환 (차체, 드럼) — 드럼은 자기 축(z)으로 돌린다."""
    g = Geo(); _wheels(g, (3.45, 1.75, -2.15, -3.50), dual=(-2.15, -3.5)); boxes(g, [[-.2, sd * .43, .95] for sd in (-1, 1)], (8.3, .10, .28), "crane_grey"); boxes(g, [[x, 0, .95] for x in (-3.9, -1.0, 1.0)], (.12, .85, .22), "crane_grey"); _cab(g, 4.35, color + ",0.3")
    for sd in (-1, 1): boxes(g, [[-2.82, sd * 1.02, 1.18], [2.6, sd * 1.05, 1.16]], [(2.9, .42, .05), (1.3, .40, .05)], "cw_dark"); boxes(g, [[.1, sd * 1.02, .78]], (1.6, .42, .6), "machine")
    M = xf([[2.15, 0, 2.05]], aim([[0, 1.0, 0]]))[0]; revolve(g, [(0, -.9), (.36, -.9), (.36, .9), (0, .9)], M, "#dcdcd8,0.35", 20)
    for sx, x in ((-.95, -3.6), (.95, -3.6), (-.95, 1.55), (.95, 1.55)): members(g, [[x, sx, 1.05]], [[x + (.25 if x < 0 else 0), sx * .55, 2.6 if x < 0 else 1.75]], rect(.14, .14), "crane_grey")
    H = np.array([[-3.85, 3.55], [-4.35, 3.95]]); boxes(g, [[-4.25, 0, 3.85]], (.9, 1.0, .7), "crane_grey"); t = np.linspace(0, np.pi, 9); P = np.stack([np.c_[np.full(9, x), .24 * np.cos(t), z - .24 * np.sin(t)] for x, z in ((-4.45, 2.75), (-4.8, 2.1), (-5.35, 1.35))]); sheet(g, P, "crane_grey", True); boxes(g, [[-4.42, 0, 2.1]], (.08, .12, 1.5), "crane_grey"); from .plant import handrail
    boxes(g, [[-4.1, .98, 2.6]], (.6, .5, .04), "grating"); boxes(g, [[-4.42, sd * 1.05, 1.0] for sd in (-1, 1)], (.05, .34, .14), "taillamp")
    d = Geo(); revolve(d, [(0, 0), (.62, 0), (.70, .12), (1.02, .75), (1.18, 1.55), (1.20, 2.35), (1.12, 3.2), (.95, 4.15), (.74, 5.05), (.60, 5.55), (.62, 5.62), (.52, 5.66), (.42, 5.3)], None, f"drum:{color}:{band}", 40); return g, d


DRUM = (np.array([1.75, 0, 1.72]), nrm(np.array([-5.4, 0, 1.55])))       # 드럼 앞 축의 위치와 방향


def pumpcar(reach=(12.5, 10.5, 10.5, 9.5, 7.5), fold=(72, 18, -22, -52, -84), az=0.0, color="#e4e3dc", boom="pump_red"):
    """펌프카: 벌린 아웃트리거, 다섯 마디 붐, 끝의 고무호스. 반환 (Geo, 호스 끝)."""
    g = Geo(); _wheels(g, (4.6, 2.9, -2.3, -3.65, -5.0), dual=(-2.3, -3.65, -5.0)); _cab(g, 5.6, color + ",0.3"); boxes(g, [[-.6, sd * .45, 1.0] for sd in (-1, 1)], (10.6, .12, .32), "crane_grey"); boxes(g, [[-1.6, 0, 1.55]], (6.4, 2.45, .5), boom); boxes(g, [[-1.6, 0, 1.83]], (6.4, 2.4, .05), "plate_check"); boxes(g, [[-6.1, 0, 1.15]], (1.2, 1.7, .75), "crane_grey"); g.add([[-6.75, -.95, 1.75], [-5.55, -.95, 1.75], [-5.55, .95, 1.75], [-6.75, .95, 1.75], [-6.5, -.6, 1.2], [-5.75, -.6, 1.2], [-5.75, .6, 1.2], [-6.5, .6, 1.2]], np.array([[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]), boom); boxes(g, [[-6.15, 0, 1.62]], (1.0, 1.6, .05), "wet_concrete")
    for sx, x0, L, a in ((1, 2.2, 5.0, 40), (-1, -4.3, 4.4, 158)):
        for sd in (-1, 1): r = math.radians(a) * sd; d = np.array([math.cos(r), math.sin(r), 0]); p = np.array([x0, sd * .9, 1.15]); q = p + d * L; members(g, [p], [q], rect(.32, .38), boom); tubes(g, [q + Z * .35], [q - Z * 1.0], .09, "chrome", 14); boxes(g, [q - Z * 1.08], (.75, .75, .09), "plywood", yaw=r)
    p = np.array([2.1, 0, 2.05]); revolve(g, [(0, 0), (.85, 0), (.85, .35), (.62, .45), (.62, 1.3), (0, 1.3)], xf([p])[0], boom, 28); c, s = math.cos(az), math.sin(az); f, r = np.array([c, s, 0]), np.array([s, -c, 0]); p = p + Z * 1.55; w = .58; pth = []
    for i, (L, a) in enumerate(zip(reach, fold)):
        a = math.radians(a); d = f * math.cos(a) + Z * math.sin(a); u = np.cross(r, d); q = p + d * L; A, B = p + r * .06 * i, q + r * .06 * i; k0, k1 = rect(w * .58, w * 1.1), rect(w * .40, w * .72); rr = np.cross(d, u)
        V = np.vstack([A + rr * k0[:, :1] + u * k0[:, 1:], B + rr * k1[:, :1] + u * k1[:, 1:]]); g.add(V, np.array([[1, 0, 4, 5], [2, 1, 5, 6], [3, 2, 6, 7], [0, 3, 7, 4], [0, 1, 2, 3], [7, 6, 5, 4]]), boom, rng.random((24, 2)) * 2)
        for e in (A, B): tubes(g, [e - rr * w * .62], [e + rr * w * .62], .13, "crane_grey", 16)
        o = rr * (w * .5 + .05) + u * .05; tubes(g, [A + o + d * .2], [B + o - d * .2], .07, "pipe_grey", 12); tubes(g, [A + o + d * L * t - d * .06 for t in np.arange(.1, .95, .2)], [A + o + d * L * t + d * .06 for t in np.arange(.1, .95, .2)], .088, "clamp", 12)
        if i < 4: tubes(g, [A + d * L * .10 - u * w * .55], [A + d * L * .52 - u * w * .30], .075, "crane_grey", 12); tubes(g, [A + d * L * .40 - u * w * .38], [A + d * L * .74 - u * w * .28], .04, "chrome", 10)
        p = q; w *= .80
    t = np.linspace(0, 1, 16); hose = p + o + np.c_[f[0] * .35 * np.sin(t * 2.2), f[1] * .35 * np.sin(t * 2.2), -3.6 * t]; pipe(g, hose, .078, "rubber", 12); return g, hose[-1]


def floodmast(h=14.0, n=8):
    g = Geo(); from .plant import lattice; lattice(g, [0, 0, 0], [0, 0, h], .5, .5, bay=1.0, rc=.03, rl=.014, m="galv"); boxes(g, [[0, 0, .25]], (1.8, 1.8, .5), "counter")
    for i in range(n): x = (i % 4 - 1.5) * .72; z = h + .3 + .62 * (i // 4); boxes(g, [[x, .12, z]], (.62, .22, .5), "cw_dark"); boxes(g, [[x, .24, z - .02]], (.54, .02, .42), "flood_big")
    boxes(g, [[0, 0, h + .6]], (3.0, .08, 1.3), "galv"); return g


# ── 지상의 터 ─────────────────────────────────────────────────────────────
def crawler(boom=46.0, a=68.0, seed=0):
    """크롤러 크레인."""
    from .plant import lattice
    g = Geo()
    for sd in (-1, 1): boxes(g, [[0, sd * 2.6, .62]], (8.6, 1.1, 1.05), "crane_grey"); boxes(g, [[0, sd * 2.6, .62]], (9.2, 1.0, .8), "rubber")
    boxes(g, [[-.8, 0, 1.35]], (4, 4.6, .6), "crane_grey"); boxes(g, [[-2.4, 0, 2.6]], (6.6, 3.0, 1.9), "crane_red"); boxes(g, [[-5.9, 0, 2.4]], (1.2, 4.4, 1.7), "counter"); boxes(g, [[1.6, 1.4, 2.7]], (1.9, 1.2, 1.9), "carglass"); d = np.array([math.cos(math.radians(a)), 0, math.sin(math.radians(a))]); t = np.array([1.2, 0, 2.0]) + d * boom; lattice(g, [1.2, 0, 2.0], t, 1.7, 1.7, bay=1.9, rc=.07, rl=.03, m="crane_red", up=np.array([0, 1.0, 0]), end=.08); members(g, [[-3.6, y, 3.4] for y in (-.6, .6)], [[-4.6, y * .6, 9.5] for y in (-.6, .6)], rect(.2, .2), "crane_red"); tubes(g, [[-4.6, y, 9.5] for y in (-.3, .3)], [t + [0, y, 0] for y in (-.3, .3)], .02, "wire", 5); tubes(g, [t], [[t[0] + .3, 0, 7.0]], .02, "wire", 5); boxes(g, [[t[0] + .3, 0, 6.6]], (.5, .35, 1.0), "crane_yellow"); return g


def digger():
    g = Geo()
    for sd in (-1, 1): boxes(g, [[0, sd * 1.25, .48]], (4.2, .6, .85), "rubber")
    boxes(g, [[-.3, 0, 1.65]], (3.6, 2.7, 1.3), "crane_yellow"); boxes(g, [[.9, .85, 2.3]], (1.5, .95, 1.5), "carglass"); P = [np.array(p, float) for p in ((1.2, -.2, 1.9), (3.9, -.2, 4.6), (6.6, -.2, 3.0), (6.9, -.2, .9))]; members(g, [P[0], P[1], P[2]], [P[1], P[2], P[3]], rect(.42, .6), "crane_yellow"); boxes(g, [[6.7, -.2, .55]], (1.1, 1.3, .9), "crane_grey"); return g


STAGES = 10


def order(p):
    """현장이 치워지는 차례: 서쪽에서 동쪽으로 가되 26 m 구역마다 조금씩 이르거나 늦다."""
    c = np.floor(p[:, :2] / 26); h = np.modf(np.sin(c[:, 0] * 12.99 + c[:, 1] * 78.23) * 43758.5)[0] % 1; return np.clip((((p[:, 0] + 150) / 415) * .62 + .38 * h) * STAGES, 0, STAGES - 1).astype(int)


def yard(near=False, seed=2):
    """부지: 다진 흙과 철판길, 흰 울타리, 컨테이너 사무실, 자재 야적장, 장비. 실제 방위 좌표."""
    r = np.random.default_rng(seed); g = Geo(); P = BLOCK; k = len(P); q = []
    s = np.arange(-170, 285, 5.0); X, Y = np.meshgrid(s, np.arange(-125, 240, 5.0)); C = np.c_[X.ravel(), Y.ravel()]; c, sn = math.cos(T.ROT), math.sin(T.ROT); L = np.c_[C[:, 0] * c + C[:, 1] * sn, -C[:, 0] * sn + C[:, 1] * c]; ok = inside(C, P) & (np.abs(L).max(1) > PIT + 2.6); hv = .05 + .10 * np.abs(np.sin(X * .11 + 1.3 * np.sin(Y * .07))) * np.abs(np.sin(Y * .13 + np.sin(X * .05))); V = np.c_[C, hv.ravel()]; I = np.arange(len(C)).reshape(X.shape); F = np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], -1).reshape(-1, 4); F = F[ok[F].any(1) & (np.abs(L[F]).max(2) > PIT - .1).all(1)]; g.add(V, F, "yard_soil", V[F][..., :2].reshape(-1, 2), .5, True)
    a, b = P, np.roll(P, -1, 0)
    for p, w in zip(a, b):                                                    # 가림막: 6 m 판
        d = w - p; Ln = np.hypot(*d); n_ = max(round(Ln / 6), 1)
        for i in range(n_): boxes(g, [[*(p + d * (i + .5) / n_), 2.1]], (Ln / n_, .08, 4.2), "fence_white", yaw=math.atan2(d[1], d[0]))
    def free(n, m=8.0, far=PIT + 14):
        out = []
        while len(out) < n:
            p = r.uniform((-150, -110), (265, 225)); l = np.array([p[0] * c + p[1] * sn, -p[0] * sn + p[1] * c])
            if inside(p, P * .97)[0] and np.abs(l).max() > far and all(np.hypot(*(p - o)) > m for o in out): out.append(p)
        return np.array(out)
    O = np.array([(-120, 40), (-108, 62), (-60, -98)], float)                                          # 사무실 컨테이너
    for i, p in enumerate(O):
        for z in range(3):
            for j in range(5): boxes(g, [[*(p + np.array([math.cos(.4), math.sin(.4)]) * (j * 3.1 - 6)), 1.35 + 2.65 * z]], (3.0, 6.2, 2.55), ("#d9dcdc,0.5", "#4f7fae,0.5", "#c9ccca,0.5")[(z + i) % 3], yaw=.4); boxes(g, [[*(p + np.array([math.cos(.4), math.sin(.4)]) * (j * 3.1 - 6) + np.array([math.sin(.4), -math.cos(.4)]) * 3.12), 1.5 + 2.65 * z]], (1.5, .05, 1.0), "carglass", yaw=.4)
    for p in free(26, 13):
        t = r.integers(0, 5); an = T.ROT + r.choice([0, np.pi / 2]) + r.normal(0, .05); R = yaw(an)[0]; o = np.r_[p, .1]
        if t == 0:
            for u in range(3): A = o + (R @ np.c_[np.full(8, -4.5), np.linspace(-1.6, 1.6, 8) + u * .1, np.full(8, .25 + .55 * u)].T).T; members(g, A, A + R @ np.array([9.0, 0, 0]), hsec(.5, .3, .015, .022), "primer_new" if r.random() < .5 else "primer")
        elif t == 1: m = 60; q = np.c_[r.uniform(-1.4, 1.4, m), np.abs(r.normal(0, .28, m)) + .1]; A = o + (R @ np.c_[np.full(m, -5.0), q].T).T; tubes(g, A, A + R @ np.array([10.0, 0, 0]), .03, "rebar", 5)
        elif t == 2: boxes(g, [o + R @ np.array([x, y, .55 + 1.05 * z]) for x in (-2, 0, 2) for y in (-1, 1) for z in range(r.integers(1, 3))], (1.8, 1.7, 1.0), "tarp_blue", R[None])
        elif t == 3: boxes(g, [o + R @ np.array([0, y, .14 * z + .1]) for y in (-1.4, 1.4) for z in range(12)], (2.5, 1.3, .12), "plywood", R[None])
        else: n = 26; th = r.random(n) * 6.28; rr = np.sqrt(r.random(n)) * 5; q = np.c_[rr * np.cos(th), rr * np.sin(th)]; s_ = np.linspace(0, 5.5, 10); a_ = np.linspace(0, 2 * np.pi, 25)[:-1]; H = np.stack([np.c_[p[0] + (6.5 - s_[i]) * 1.1 * np.cos(a_) * (1 + .1 * np.sin(3 * a_)), p[1] + (6.5 - s_[i]) * np.sin(a_), np.full(24, .1 + 4.2 * np.sin(s_[i] / 5.5 * np.pi / 2) ** 1.2)] for i in range(10)]); sheet(g, H, "yard_soil", True, True, wrap=True)
    [q_.obj(f"yard{i}") for i, q_ in enumerate(g.split(order, STAGES)) if q_.V]; O = []
    cr = crawler().obj("crawler", hide=True); dg = digger().obj("digger", hide=True); m, d = mixer(); d_ = xf([DRUM[0]], aim(DRUM[1][None]))[0]; m.merge(d, d_); mx = m.obj("mixer0", hide=True); m, d = mixer("#d9a41e", "#22262b"); m.merge(d, d_); my = m.obj("mixer1", hide=True); tk = city.car("truck").obj("yardtruck", hide=True)
    q = free(114, 7.5, PIT + 7).reshape(3, 38, 2).transpose(1, 0, 2); a_ = T.ROT + r.choice([0, np.pi / 2, np.pi, -np.pi / 2], (38, 3)) + r.normal(0, .15, (38, 3)); pk = r.choice(5, 38, p=(.06, .24, .24, .24, .22)); M = xf(np.c_[q[:, 0], np.full(38, .12)], yaw(a_[:, 0])); o = scatter("machines", [cr, dg, mx, my, tk], M, pk); _spots[o.name] = (q, a_, pk, r.random((38, 2))); O.append(o); return O


_spots = {}


def _set(o, M): o.data.attributes["xf"].data.foreach_set("value", M.transpose(0, 2, 1).astype(np.float32).ravel()); o.data.vertices.foreach_set("co", M[:, :3, 3].astype(np.float32).ravel()); o.data.update()


def shuffle(o, t):
    """빠르게 감은 시간 속의 장비: 저마다 다른 박자로 자리를 옮기고, 굴착기는 돌면서 파고, 크레인은 천천히 돈다."""
    q, a, pk, ph = _spots[o.name]; i = np.arange(len(q)); x = t * np.where(pk == 0, .02, .30 + .6 * ph[:, 0]) + 3 * ph[:, 1]; k = np.floor(x).astype(int); f = np.clip((x - k) / .16, 0, 1); f = f * f * (3 - 2 * f); A, B = q[i, (k - 1) % 3], q[i, k % 3]; d = B - A; an = np.where((f < 1) & (pk > 0), np.arctan2(d[:, 1], d[:, 0]), a[i, k % 3]); an = an + np.where(pk == 1, 1.1 * np.sin(t * (5 + 4 * ph[:, 0]) + 6 * ph[:, 1]) * (f == 1), 0) + np.where(pk == 0, .9 * np.sin(t * .9 + 6 * ph[:, 1]), 0); _set(o, xf(np.c_[A + d * f[:, None], np.full(len(q), .12)], yaw(an)))


class Folk:
    """현장 마당의 사람들. 자리 잡기 여러 벌을 번갈아 보여 시간이 빨리 흐르게 한다."""
    def __init__(s, src, P, n, z=.12, k=5, seed=0, name="folk", keep=None):
        r = np.random.default_rng(seed); lo, hi = P.min(0), P.max(0); s.o = []; s.z = z
        for i in range(k):
            q = r.uniform(lo, hi, (n * 6, 2)); q = q[inside(q, P)]; q = (q[keep(q)] if keep else q)[:n]; M = xf(np.c_[q, np.full(len(q), z)], yaw(r.random(len(q)) * 6.28)); s.o.append((scatter(f"{name}{i}", src, M, r.integers(0, len(src), len(q))), M))

    def at(s, frame, z=None, on=True, step=3):
        for i, (o, M) in enumerate(s.o):
            v = on and (frame // step) % len(s.o) == i; o.hide_render = o.hide_viewport = not v
            if v and z is not None and abs(z - M[0, 2, 3]) > 1e-3: M[:, 2, 3] = z; _set(o, M)


def podium(e, seed=6):
    """탑 둘레의 1층 바닥: 임시 도로와 자재, 가설 창고. 탑 좌표."""
    r = np.random.default_rng(seed); g = Geo(); boxes(g, [[0, 0, -.10]], (2 * PIT + 1.2, 2 * PIT + 1.2, .28), "slab"); q = []
    while len(q) < 70:
        p = r.uniform(-PIT + 3, PIT - 3, 2)
        if abs(p[0]) < 35 and abs(p[1]) < 35: continue
        if abs(abs(p[0]) - 44) < 3.4 or abs(abs(p[1]) - 44) < 3.4 or any(np.hypot(*(p - o)) < 4.6 for o in q): continue
        q.append(p); an = r.choice([0, np.pi / 2]); R = yaw(an)[0]; o = np.r_[p, .04]; t = r.integers(0, 7)
        if t == 0: A = o + (R @ np.c_[np.full(6, -4.0), np.linspace(-1.2, 1.2, 6), np.full(6, .3)].T).T; members(g, A, A + R @ np.array([8.0, 0, 0]), hsec(.5, .3, .015, .022), "primer_new" if r.random() < .5 else "primer")
        elif t == 1: m = 40; w = np.c_[r.uniform(-1.0, 1.0, m), np.abs(r.normal(0, .22, m)) + .1]; A = o + (R @ np.c_[np.full(m, -4.5), w].T).T; tubes(g, A, A + R @ np.array([9.0, 0, 0]), .028, "rebar", 5)
        elif t == 2: boxes(g, [o + R @ np.array([x, y, .6 + 1.15 * z]) for x in (-1.6, .2) for y in (-.9, .9) for z in range(r.integers(1, 3))], (1.6, 1.6, 1.1), "tarp_blue", R[None])
        elif t == 3: boxes(g, [o + R @ np.array([0, y, .14 * z + .1]) for y in (-1.2, 1.2) for z in range(r.integers(6, 14))], (2.4, 1.2, .12), "plywood", R[None])
        elif t == 4: boxes(g, [o + Z * 1.35], (6.0, 2.5, 2.6), ("#d9dcdc,0.5", "#4f7fae,0.5", "#b5622c,0.5")[r.integers(0, 3)], R[None])
        elif t == 5: boxes(g, [o + R @ np.array([x, 0, 2.1]) for x in np.linspace(-1.2, 1.2, 6)], (.12, 1.55, 3.9), "cw_white", R[None]); boxes(g, [o + Z * .1, o + Z * 4.1], (3.0, 1.7, .14), "steel_grey", R[None])
        else: boxes(g, [o + R @ np.array([x, 0, .45 + .62 * z]) for x in (-1.3, 0, 1.3) for z in range(3)], (1.2, 1.0, .6), "foam_white", R[None])
    c, s_ = math.cos(T.ROT), math.sin(T.ROT); O = {}
    for i, q_ in enumerate(g.split(lambda p: order(p[:, :2] @ np.array([[c, s_], [-s_, c]])), STAGES)):
        if q_.V: O[i] = q_.obj(f"podium{i}"); O[i].parent = e
    return O


# ── 함께 올라간 쇼핑몰 ────────────────────────────────────────────────────
class Mall:
    """에비뉴엘동과 쇼핑몰동. 골조가 층마다 오르고 외장이 구역별로 붙는다. at(N)."""
    def __init__(s, n0=-9.0, n1=200.0, src=None):
        from .rise import cut, wedge
        from . import plant
        s.top, s.crane, s.folk, s.src = [], [], [], src; reseed("mall")
        d = city.data(); B = city.split(d["bv"], d["bn"]); s.items = []; r = np.random.default_rng(8)
        for bid, h, t0 in ((357630220, 61, 9.0), (357630219, 54, 13.0)):
            P = B[int(np.where(d["bid"] == bid)[0][0])].astype(float); P = P[:-1] if np.allclose(P[0], P[-1]) else P; k = len(P); a = np.arange(k); e = np.roll(P, -1, 0) - np.roll(P, 1, 0); In = P + nrm(np.c_[-e[:, 1], e[:, 0]]) * 1.2; nf = 10; fh = h / nf; lo, hi = P.min(0), P.max(0); X, Y = np.meshgrid(np.arange(lo[0], hi[0], 9.0), np.arange(lo[1], hi[1], 9.0)); G_ = np.c_[X.ravel(), Y.ravel()]; ctr = G_.mean(0); R = yaw(T.ROT)[0, :2, :2]; G_ = (G_ - ctr) @ R.T + ctr; G_ = G_[inside(G_, In * .96 + In.mean(0) * .04)]
            tops = []; reseed("mall", bid)
            for i in range(nf):                                             # 거푸집 바닥 → 콘크리트 → 자재와 안전망
                z = fh * (i + 1); j = (a + 1) % k; g = Geo(); g.add(np.c_[In, np.full(k, z - .04)], a[None], "deck_ply", In); s._add(g.obj(f"mall_p{i}"), t0 + 2.6 * i + .55, n0, n1, t0 + 2.6 * i + 1.2); g = Geo(); q = In + nrm(np.c_[-e[:, 1], e[:, 0]]) * -.12; V = np.vstack([np.c_[q, np.full(k, z + .05)], np.c_[q, np.full(k, z + 1.35)]]); g.add(V, np.stack([a, j, j + k, a + k], -1), ("net_green", "net_blue", "net_orange")[i % 3], np.tile([(0, 0), (6, 0), (6, 1.3), (0, 1.3)], (k, 1))); s._add(g.obj(f"mall_n{i}"), t0 + 2.6 * i + 1.3, n0, n1, t0 + 2.6 * i + 8.5)
                g = Geo(); m = int(len(G_) * .30); o_ = G_[r.permutation(len(G_))[:m]] + 4.5 + r.normal(0, .8, (m, 2)); o_ = o_[inside(o_, In * .95 + In.mean(0) * .05)]; tp = r.integers(0, 6, len(o_)); an = T.ROT + r.choice([0, np.pi / 2], len(o_))
                for u_, (S, mt) in enumerate((((2.4, 1.2, 1.5), "plywood"), ((6.0, 1.0, .7), "rebar"), ((1.8, 1.5, 1.3), "tarp_blue"), ((4.0, 1.6, 1.0), "galv"), ((1.3, 1.3, 1.6), "foam_white"), ((2.6, 2.2, 2.4), "#c9ccca,0.5"))): w_ = o_[tp == u_]; boxes(g, np.c_[w_, np.full(len(w_), z + S[2] / 2 + .02)], S, mt, yaw=an[tp == u_])
                s._add(g.obj(f"mall_m{i}"), t0 + 2.6 * i + 1.7, n0, n1, t0 + 2.6 * i + 3.9 if i < nf - 1 else 60)
                tops.append((t0 + 2.6 * i + 1.2, z))
            if src: s.folk.append((Folk(src, In * .96 + In.mean(0) * .04, 60 if bid == 357630220 else 150, seed=bid % 97, name=f"mallmen{bid % 10}"), tops, t0))
            for c_ in ((In.mean(0),) if bid == 357630220 else (In.mean(0) * .45 + In[np.argmin(In @ [1.0, .4])] * .55, In.mean(0) * .5 + In[np.argmax(In @ [1.0, .4])] * .5)):   # 쇼핑몰의 타워크레인
                w = len(s.crane); g, m, hk = plant.crane(boom=(46, 52, 50)[w], scheme=("orange", "yellow", "red")[w], luff=(58, 52, 62)[w], hook=(24, 30, 18)[w], mast=86); o, om = g.obj(f"mcrane{w}"), m.obj(f"mmast{w}"); s.items += [(o, -9.0 + 14 * (t0 > 10), 58 + 3 * w), (om, -9.0 + 14 * (t0 > 10), 58 + 3 * w)]; s.crane.append((o, om, c_, fh, t0, h, r.random(3)))
            for i in range(nf):
                g = Geo(); z = fh * (i + 1); g.add(np.c_[In, np.full(k, z)], a[None], "slab", In); g.add(np.c_[In, np.full(k, z - .3)], a[None, ::-1], "deck_under", In[::-1]); V = np.vstack([np.c_[In, np.full(k, z - .3)], np.c_[In, np.full(k, z)]]); j = (a + 1) % k; g.add(V, np.stack([a, j, j + k, a + k], -1), "slab_edge"); s._add(g.obj(f"mall_s{i}"), t0 + 2.6 * i + 1.2, n0, n1); g = Geo(); boxes(g, np.c_[G_, np.full(len(G_), z - fh / 2 - .15)], (.8, .8, fh - .3), "cast"); s._add(g.obj(f"mall_c{i}"), t0 + 2.6 * i, n0, n1)
        o = city.landmarks(skip=[q for q in city.SPECIAL if q not in (357630220, 357630219)]); o.name = "mall_done"; s._reveal(o)
    def _add(s, o, birth, n0, n1, death=1e9): s.items.append((o, birth, death)) if o else None
    def _reveal(s, o):
        """외장은 조절값 mall_n으로 드러난다: 재질을 바꾸지 않고 구역마다 떼어 낸 오브젝트를 켠다."""
        import bmesh
        me = o.data; bm = bmesh.new(); bm.from_mesh(me); K = 9; parts = [[] for _ in range(K)]
        for f in bm.faces: c = f.calc_center_median(); parts[int((c.x + 120) / 380 * K) % K if f.normal.z < .9 else (int((c.x + 120) / 380 * K) % K)].append(f.index)
        bm.free(); r = np.random.default_rng(3)
        for i, L in enumerate(parts):
            if not L: continue
            b2 = bmesh.new(); b2.from_mesh(me); b2.faces.ensure_lookup_table(); st = set(L); bmesh.ops.delete(b2, geom=[f for f in b2.faces if f.index not in st], context="FACES"); m2 = me.copy(); b2.to_mesh(m2); b2.free(); q = bpy.data.objects.new(f"mall_f{i}", m2); bpy.context.scene.collection.objects.link(q); s.items.append((q, 44 + 4.2 * i + 3 * r.random(), 1e9))
        bpy.data.objects.remove(o)
    def at(s, N, t=0.0, frame=0):
        for o, b, e in s.items:
            v = b <= N < e
            if o.hide_render == v: o.hide_render = o.hide_viewport = not v
        for i, (o, om, c, fh, t0, h, q) in enumerate(s.crane):
            z = min(h + 20, 26 + fh * 2 * math.floor(max(N - t0, 0) / 5.2)); o.location = om.location = (*c, z); u = t * .8 + q[0] * 9; j = math.floor(u); f = min((u - j) / .7, 1.0); f = f * f * (3 - 2 * f); w = lambda m: (np.random.default_rng(int(m) * 17 + i + 40).random() - .5) * 260; o.rotation_euler[2] = math.radians(w(j) * (1 - f) + w(j + 1) * f)
        for f_, tops, t0 in s.folk: z = [z for b, z in tops if N >= b]; f_.at(frame, z[-1] + .02 if z else None, bool(z) and N < 62)


steady(globals())
