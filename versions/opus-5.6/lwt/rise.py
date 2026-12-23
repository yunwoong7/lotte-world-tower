"""시간 속의 타워. 진행값 N(코어 윗면이 와 있는 층)을 주면 그 순간의 현장을 보인다.

코어가 앞서고 철골·데크·타설·스크린·외장이 site.LAG만큼 뒤따른다. 123층 위로는 N이 계속 커지며 랜턴(~138), 장비 철거(~146), 이음선 유리(~152)로 이어진다.
부재는 저마다 태어나는 N과 사라지는 N을 갖고, 거푸집·크레인·스크린처럼 오르는 것은 매 프레임 옮긴다.
"""
import math
import bpy
import numpy as np
from . import crown, plant, site, skin, spec as T, steel
from .kit import Geo, Z, aim, boxes, hsec, members, ngon, nrm, pipe, rect, revolve, rng, scatter, sheet, tubes, xf, yaw, steady, reseed

LAG, BASE = site.LAG, {1: 0.0, 0: -6.6, -1: -13.2, -2: -18.6, -3: -23.0, -4: -27.4, -5: -31.6, -6: -38.1}
DONE = 152.0


def lev(n):
    """층 바닥 높이. 0 아래는 지하층, 소수는 사이를 잇는다."""
    k = math.floor(n); f = n - k; z = lambda i: BASE[max(i, -6)] if i < 1 else T.level(i); return z(k) * (1 - f) + z(k + 1) * f if f else z(k)


def cut(g, k, key):
    """Geo를 k개로 나눈다. key(면 중심 (n,3), part (n,)) → 0…k−1. 부재 하나는 part가 같으므로 함께 간다."""
    out = [Geo() for _ in range(k)]
    for V, L, Tn, M, S, P, U, b in zip(g.V, g.L, g.T, g.M, g.S, g.P, g.U, np.cumsum([0] + [len(v) for v in g.V[:-1]])):
        s = np.r_[0, np.cumsum(Tn)]; l = L - b; ow = l.min() if len(l) else 0
        A = np.concatenate(g.V); C = np.add.reduceat(A[L], s[:-1], 0) / Tn[:, None]; q = key(C, P)
        for i in range(k):
            f = np.where(q == i)[0]
            if not len(f): continue
            for n in np.unique(Tn[f]):
                h = f[Tn[f] == n]; I = s[h][:, None] + np.arange(n); u, inv = np.unique(L[I], return_inverse=True)
                for m in np.unique(M[h]):
                    r = M[h] == m; out[i].add(np.zeros((0, 3)), np.zeros((0, n), int), g.names[m]); j = inv.reshape(-1, n)[r]; w, jj = np.unique(j, return_inverse=True); out[i].add(A[u[w]], jj.reshape(-1, n), g.names[m], U[I[r]].reshape(-1, 2), P[h[r]], S[h[r]])
    return out


def sector(k, seed=0):
    """부재(part)마다 평균 방향으로 k개 구역에 나눈다."""
    def f(C, P):
        u, i = np.unique(P, return_inverse=True); c = np.zeros((len(u), 3)); np.add.at(c, i, C); a = np.arctan2(c[:, 1], c[:, 0]); return (np.floor((a / (2 * np.pi) + .5 + seed * .137) * k).astype(int) % k)[i]
    return f


def wedge(k, seed=0):
    return lambda C, P: np.floor((np.arctan2(C[:, 1], C[:, 0]) / (2 * np.pi) + .5 + seed * .137) * k).astype(int) % k


# ── 가설과 자재 ───────────────────────────────────────────────────────────
def form_box(side, h=8.6):
    """메가기둥 거푸집 상자: 황토색 천을 두른 비계, 위아래 흰 방지천, 난간. 원점은 막 친 기둥 윗면."""
    g = Geo(); r = side / 2 + 1.35; q = np.array([(-r, -r), (r, -r), (r, r), (-r, r)]); z0, z1 = -h + 2.2, 2.2
    for i in range(4):
        a, b = q[i], q[(i + 1) % 4]; d = nrm(b - a); n = np.array([d[1], -d[0]])
        for j in range(2): u, v = a + (b - a) * j / 2, a + (b - a) * (j + 1) / 2; [plant.cloth(g, u, v, z0 + k * (z1 - z0) / 2 + .05, z0 + (k + 1) * (z1 - z0) / 2, n, "acs_cloth", 6, 6, .07, .06) for k in range(2)]
        for z in (z0 - .1, (z0 + z1) / 2, z1 + .05): tubes(g, [[*a, z]], [[*b, z]], .03, "galv", 6)
        for t in (0, .5, 1): p = a + (b - a) * t; tubes(g, [[*p, z0 - .6]], [[*p, z1 + 1.1]], .028, "galv", 6)
        tubes(g, [[*a, z1 + 1.05]], [[*b, z1 + 1.05]], .024, "rail_orange", 6); plant.cloth(g, a, b, z0 - 1.1, z0 - .1, n, "net_white", 8, 4, .05, .1)
    boxes(g, [[0, 0, z0 - .12], [0, 0, z1 - .4]], (2 * r - .1, 2 * r - .1, .06), "plywood"); a = np.linspace(-side / 2 + .12, side / 2 - .12, 7); P = np.vstack([np.c_[a, np.full(7, s * (side / 2 - .1))] for s in (-1, 1)] + [np.c_[np.full(7, s * (side / 2 - .1)), a] for s in (-1, 1)]); tubes(g, np.c_[P, np.full(28, 0)], np.c_[P, 3.2 + .5 * (np.arange(28) % 2)], .022, "rebar", 5); return g


def draped(g, o, R, size, r, m="tarp_blue"):
    """천을 씌워 묶은 짐: 모서리는 둥글게 눌리고, 아래로 갈수록 주름이 벌어지고, 줄 두 가닥이 허리를 조인다."""
    w, d, h = size; n = 168; t = np.linspace(0, 2 * np.pi, n, endpoint=False); e = .16; c, s = np.cos(t), np.sin(t); P = np.c_[np.sign(c) * np.abs(c) ** e, np.sign(s) * np.abs(s) ** e]; N = np.c_[c, s]; N = N / np.linalg.norm(N, axis=1)[:, None]; f = [r.uniform(5, 9), r.uniform(11, 17), r.uniform(23, 31)]; ph = r.random(3) * 6.28; fold = sum(np.sin(t * round(a) + b) / (1 + i) for i, (a, b) in enumerate(zip(f, ph))); V = []
    for k in (0, .35, .7, .92, .99): V.append(np.c_[P * [w / 2, d / 2] * k, np.full(n, h + .035 * (1 - k) * np.sin(t * 2 + ph[0]) + .012 * fold * k * (1 - k))])
    for z in np.linspace(.96, .015, 12): q = 1 - z; tie = .030 * np.exp(-((z - .62) / .05) ** 2) + .030 * np.exp(-((z - .28) / .05) ** 2); V.append(np.c_[P * [w / 2 + .01, d / 2 + .01] + N * ((.018 + .055 * q) * fold + .06 * q ** 2 - tie)[:, None], np.full(n, h * z)])
    V = np.array(V); K = len(V); W = V.reshape(-1, 3) @ R.T + o; i, j = np.meshgrid(np.arange(K - 1), np.arange(n), indexing="ij"); i, j = i.ravel(), j.ravel(); u = (j + 1) % n; F = np.stack([i * n + j, (i + 1) * n + j, (i + 1) * n + u, i * n + u], -1); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(V[-1], axis=0, append=V[-1][:1]), axis=1))]; H = np.linspace(0, h + w / 2, K); uv = np.stack([np.c_[L[j], H[i]], np.c_[L[j], H[i + 1]], np.c_[L[j + 1], H[i + 1]], np.c_[L[j + 1], H[i]]], 1).reshape(-1, 2); g.add(W, F, m, uv, r.random(), True)
    for z in (.62, .28): q = V[np.argmin(np.abs(np.linspace(.96, .015, 12) - z)) + 5].copy(); q[:, :2] += N * .012; q = q @ R.T + o; tubes(g, q, np.roll(q, -1, 0), .007, "rope_white", 5)
    return g


def clutter(n, seed=0, k=26, fine=False):
    """바닥에 놓인 자재: 거푸집 더미, 철근 다발, 파란 천을 덮은 짐, 단열재, 이동식 비계, 화장실."""
    r = np.random.default_rng(seed * 77 + n); g = Geo(); z = T.level(n); P = skin.floorplate(n, 3.0); P = np.vstack([P, P[:1]]); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; x0, y0, x1, y1 = T.core_box(z)
    for _ in range(k):
        s = r.uniform(0, L[-1]); p = np.array([np.interp(s, L, P[:, 0]), np.interp(s, L, P[:, 1])]) * r.uniform(.72, 1.0)
        if x0 - 1.5 < p[0] < x1 + 1.5 and y0 - 1.5 < p[1] < y1 + 1.5: continue
        a = r.choice([0, np.pi / 2]) + r.normal(0, .08); t = r.integers(0, 7); R = yaw(a)[0]; o = np.r_[p, z]
        if t == 0: boxes(g, [o + Z * (.09 + .18 * i) + R @ np.r_[r.normal(0, .05, 2), 0] for i in range(r.integers(3, 9))], (2.4, 1.2, .16), "plywood", R[None])
        elif t == 1:
            m = 18; q = np.c_[r.normal(0, .16, m), np.abs(r.normal(0, .08, m)) + .1]; A = o + (R @ np.c_[np.full(m, -3.4), q].T).T; tubes(g, A, A + R @ np.array([6.8, 0, 0]), .015, "rebar", 5)
        elif t == 2 and fine: draped(g, o, R, (1.9, 1.3, 1.3), r)
        elif t == 2: boxes(g, [o + Z * .65], (1.9, 1.3, 1.3), "tarp_blue", R[None])
        elif t == 3: boxes(g, [o + Z * (.35 + .62 * i) for i in range(2)], (1.25, 1.0, .58), "foam_white", R[None])
        elif t == 4:
            for sx in (-.9, .9):
                for sy in (-.6, .6): q = o + R @ np.array([sx, sy, 0]); tubes(g, [q], [q + Z * 1.9], .024, "galv", 6)
            boxes(g, [o + Z * 1.75], (1.9, 1.3, .05), "plywood", R[None])
        elif t == 5: boxes(g, [o + Z * 1.15], (1.1, 1.1, 2.3), "tarp_blue", R[None]); boxes(g, [o + Z * 2.33], (1.16, 1.16, .08), "crane_white", R[None])
        else: A = o + (R @ np.c_[np.full(5, -2.2), np.linspace(-.6, .6, 5), np.full(5, .3)].T).T; members(g, A, A + R @ np.array([4.4, 0, 0]), hsec(.3, .15, .008, .012), "primer")
    return g


def lamps(n):
    """층을 밝히는 작업등: 보 밑에 매단 형광등과 전선."""
    g = Geo(); z = T.level(n + 1) - 1.05; P = skin.floorplate(n, 3.4); P = np.vstack([P, P[:1]]); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; s = np.arange(0, L[-1], 6.2); q = np.c_[np.interp(s, L, P[:, 0]), np.interp(s, L, P[:, 1])]; q = np.vstack([q, q * .74]); boxes(g, np.c_[q, np.full(len(q), z)], (1.15, .07, .06), "site_lamp", yaw=rng.random(len(q)) * 3); return g


def load(kind):
    """크레인에 매단 짐. 원점은 후크."""
    g = Geo()
    if kind == 0: g.merge(crown.sling([0, 0, 0], [[-2.6, 0, -4.2], [2.6, 0, -4.2]])); members(g, [[-5.2, y, -4.5] for y in (-.2, .2)], [[5.2, y, -4.5] for y in (-.2, .2)], hsec(.5, .3, .015, .025), "primer")
    elif kind == 1: g.merge(crown.sling([0, 0, 0], [[-2.5, 0, -4.0], [2.5, 0, -4.0]])); k = 46; q = np.c_[rng.normal(0, .2, k), rng.normal(-4.3, .13, k)]; tubes(g, np.c_[np.full(k, -4.5), q], np.c_[np.full(k, 4.5), q], .016, "rebar", 5)
    elif kind == 2: g.merge(crown.sling([0, 0, 0], [[-1, -1, -3.4], [1, 1, -3.4], [-1, 1, -3.4], [1, -1, -3.4]])); boxes(g, [[0, 0, -4.7]], (2.3, 2.3, 2.6), "acs_yellow"); boxes(g, [[0, 0, -4.7]], (2.36, 1.0, .2), "crane_grey")
    else: g.merge(crown.sling([0, 0, 0], [[-1.5, 0, -3.8], [1.5, 0, -3.8]])); boxes(g, [[0, y, -5.8] for y in np.linspace(-.5, .5, 5)], (3.2, .09, 3.9), "cw_white"); boxes(g, [[0, 0, -7.8], [0, 0, -3.8]], (3.6, 1.3, .14), "steel_grey")
    return g


CRANES = (("red", -19.9, -7.5, 66, 60, 24, 46, 200), ("red", 20.1, 6.5, 58, 60, 22, 46, 60), ("orange", 7.5, 19.3, 70, 52, 17, 40, 335), ("yellow", -7.5, -19.6, 64, 52, 19, 40, 140))
smooth = lambda x: (lambda u: u * u * (3 - 2 * u))(min(max(x, 0.0), 1.0))


def climb(N, ph=0.0, step=1.0, share=.45):
    """한 층씩 멈췄다 오르는 걸음."""
    x = N / step - ph; k = math.floor(x); return (k + ph + smooth((x - k) / share)) * step


class Rise:
    """e: 부모(타워 좌표). n0–n1: 이 컷에서 N이 움직이는 범위. near: 구역을 잘게 나누고 자재·작업등을 넣는다."""
    def __init__(s, e, n0, n1, near=False, seed=4, hoist=True, seam=True, cranes=True, people=True, crowd=None):
        s.e, s.items, s.t, s.near = e, [], 0.0, near; r = np.random.default_rng(seed); s.r = r; s.n0, s.n1 = n0, n1; g17 = LAG["glass"]; done = int(np.clip(math.floor(n0 - g17 - 2.4), 1, 134)); K = 6 if near else 3; ref = 100.0; s.ref = ref
        # 이미 끝난 아래층
        if done > 1:
            s.add(skin.facade((1, done))); s.add(skin.interior((1, min(done, 124)))); dg = 1 + 3 * ((done - 1) // 3); s.add(skin.seam((1, min(dg, 128)), sides=(0,))) if dg > 1 else None
        s.add(skin.ribbon(), 40)
        # 지하
        if n0 < 5:
            for n in range(-5, 2):
                reseed("base", n)
                if n < 1: g = Geo(); W = steel._rects(T.core_walls(0)); steel.prism(g, W, W, lev(n), lev(n + 1), "cast"); C = T.columns(0); P = np.stack([rect(1, 1, c=.02) * c[2] + c[:2] for c in C]); s.add(g.obj(f"b_core{n}"), n + 1, 24); g = Geo(); steel.prism(g, P, P, lev(n), lev(n + 1), "cast"); s.add(g.obj(f"b_col{n}"), n + 1.8, 24)
                if n > -5: g = Geo(); a, b = 46.0 if n < 1 else 57.6, T.core_box(0); z = lev(n) - .25 + .04 * (n == 1); boxes(g, [[0, (a + b[3]) / 2, z], [0, -(a - b[1]) / 2, z], [(a + b[2]) / 2, 0, z], [-(a - b[0]) / 2, 0, z]], [(2 * a, a - b[3], .5), (2 * a, a + b[1], .5), (a - b[2], b[3] - b[1], .5), (a + b[0], b[3] - b[1], .5)], "slab"); [s.add(q.obj(f"b_slab{n}_{i}"), n + 2.2 + .5 * i / 4, 24 if n < 1 else 1e9) for i, q in enumerate(cut(g, 4, wedge(4)))]
        # 층마다
        top = int(min(n1, 123)); lo = 1 if n0 < 1 else max(done - 2, 1)
        for n in range(lo, top + 1):
            r = np.random.default_rng((seed, n)); reseed("rise", n)                                # 층마다 제 난수: 컷을 나눠 찍어도 이어진다
            if n < 123 and n + 1 <= n1: s.add(steel.core(n, n + 1).obj(f"core{n}"), n + 1)
            if n < 76 and n + LAG["steel"] + 3 <= n1:
                for i, q in enumerate(cut(steel.columns(n, n + 1), 4 if near else 2, wedge(4 if near else 2))): s.add(q.obj(f"col{n}"), n + LAG["steel"] + 3 + .22 * i)
            if n > 1 and n + LAG["steel"] <= n1:
                for i, q in enumerate(cut(steel.floor_steel(n, m="primer_new" if r.random() < .3 else "primer"), K, sector(K, n))): s.add(q.obj(f"st{n}"), n + LAG["steel"] + (i + r.random() * .5) / K)
            if n > 1 and n + LAG["deck"] <= n1:
                for i, q in enumerate(cut(steel.slab(n, m="deck_under"), K, wedge(K, n))): b = n + LAG["deck"] + (i + r.random() * .4) / K; s.add(q.obj(f"dk{n}"), b, b + 1.1)
                for i, q in enumerate(cut(steel.slab(n), K, wedge(K, n))): s.add(q.obj(f"sl{n}"), n + LAG["deck"] + 1.1 + (i + 0.2) / K)
            if 77 <= n < 107 and n + 8 <= n1: g = Geo(); z = T.level(n); A, B = T.hotel_columns(z), T.hotel_columns(T.level(n + 1)); members(g, np.c_[A, np.full(len(A), z)], np.c_[B, np.full(len(B), T.level(n + 1))], rect(.4, .4, c=.01), "primer"); s.add(g.obj(f"hc{n}"), n + 8)
            if n > 1 and n + 7 <= n1:
                s.add(plant.net_band(T.level(n) - .3, 1.5, ("net_green", "net_blue", "net_green", "net_yellow", "net_green")[n % 5]).obj(f"n{n}"), n + 7.4, n + 11); s.add(plant.net_band(T.level(n) - .1, 1.15, "net_green" if n % 2 else "net_orange").obj(f"m{n}"), n + 11.5, n + g17 - .4)
            if near and n > 1 and n + 9 <= n1: s.add(clutter(n, seed).obj(f"cl{n}"), n + 10.3, n + 15.5)
            if n + 9 <= n1 and n < 123: s.add(lamps(n).obj(f"lp{n}"), n + 10.2, n + g17 + 1)
        # 특수층의 붉은 상자 트러스
        for a, b in ((40, 44), (72, 76), (104, 107)):
            if n0 - g17 < b and a + 8 <= n1 and a < 100: g = crown.belt(a, b, T.columns(T.level(a) - .15), detail=int(near)); [s.add(q.obj(f"belt{a}"), a + 8 + 4 * i / 6) for i, q in enumerate(cut(g, 6, sector(6)))]; s.add(crown.outriggers(a, b, detail=int(near)).obj(f"out{a}"), b + 5)
        # 다이아그리드와 랜턴
        L = crown.NODES
        for a, b in zip(L[:-1], L[1:]):
            bt = b + 5.5 if b <= 123 else 128.6 + (b - 123) * .85
            if bt > n1: continue
            for sd in (0, 1):
                g = crown.diagrid(a, b, (sd,), detail=int(near)); g.merge(crown.rings(a, b - 1, (sd,), detail=int(near)))
                if b > 123: g.merge(crown.inner(a, b, (sd,), int(near)))
                crown.boxcols(g, a, b, sd, detail=int(near)); s.add(g.obj(f"dg{a}_{sd}"), bt - .5 + sd * .5)
        # 외장: 한 층을 열 묶음으로 나누어 올린다
        for n in range(max(done, 1), 134):
            bt = n + g17 if n < 107 else 124 + (n - 107) * .82 if n < 124 else 139.5 + (n - 124) * .55
            if bt > n1 + 2: continue
            r = np.random.default_rng((seed, 3000 + n))
            if n >= skin.LANTERN: s.add(skin.facade((n, n + 1), (0,)), bt); s.add(skin.facade((n, n + 1), (1,)), bt + .3); continue
            for sd in (0, 1):
                for k, (a, b) in enumerate(((0, 15), (15, 30), (30, 44), (44, 59), (59, 74))): s.add(skin.facade((n, n + 1), (sd,), mods=(a, b)), bt + r.random() * (1.9 if (k + n // 7) % 3 else .7))
            if n < 124: s.add(skin.interior((n, n + 1)), bt)
        if seam:
            for n in range(1 if done < 2 else dg, 127, 3):
                bt = n + g17 + 2.5 if n < 107 else 126 + (n - 107) * .8
                if bt <= n1 + 2: s.add(skin.seam((n, min(n + 3, 128)), sides=(0,)), bt)
            for n in range(1, 127, 3):
                bt = 143.5 + n * .055
                if bt <= n1 + 2: s.add(skin.seam((n, min(n + 3, 128)), sides=(1,)), bt)
        # 공용 호이스트
        if hoist:
            _, F, xs, dp = plant.hoist_tower(.01, 5.4, 1)
            for n in range(1, 122):
                if n + 8 > n1: break
                g, *_ = plant.hoist_tower(T.level(n) + .01, T.level(n + 1) - .02, 1); s.add(g.obj(f"ho{n}"), n + 8, 141 + (122 - n) * .02)
            s.hF, s.hx, s.hd = F, xs, dp; s.cars = []
            for i in range(3): o = plant.hoist_car().obj(f"car{i}"); o.rotation_euler[2] = math.atan2(-T.AX[1], -T.AX[0]) + math.pi / 2; s.cars.append(s.add(o, 10, 141))
        # 오르는 것들
        reseed("climb")
        s.acs = s.add(plant.acs(ref).obj("acs"), 2.0, 124.6); s.acs0 = T.core_box(ref); s.star = s.add(steel.wall_starters(0).obj("starters"), 1.0, 122.5); s.pump = []
        for i, (x, y, fold) in enumerate(((-6, 5, (74, -30, -70)), (7, -5, (80, -52, -84)))): q, _ = plant.boom_placer(az=0, fold=fold); s.pump.append((s.add(q.obj(f"cpb{i}"), 6, 124.2), x, y))
        s.scr = []; p = plant.screen().obj("screen", hide=True); M = site.screens(60, p, seed); M[:, 2, 3] -= T.level(60); a = np.arctan2(M[:, 1, 3], M[:, 0, 3])
        for i in range(4): k = np.floor((a / (2 * np.pi) + .5) * 8).astype(int) % 4 == i; s.scr.append(s.add(scatter(f"screens{i}", p, M[k]), 14, 121)) if k.any() else None
        s.fan = [s.add(plant.net_fan(T.level(60) * 0 + 118.0).obj("fan0"), 14, 121), s.add(plant.net_fan(118.0, m="net_green", depth=2.6).obj("fan1"), 20, 136)]
        s.form = []; c = T.columns(118.0)
        for i, q in enumerate(c): s.form.append(s.add(form_box(q[2]).obj(f"form{i}"), 6, 82))
        s.crane = []
        if cranes:
            for k, (sch, x, y, lf, bm, up, mast, az) in enumerate(CRANES):
                g, m, hk = plant.crane(boom=bm, scheme=sch, luff=lf, hook=20 + 6 * k, mast=mast); end = (139, 141, 143, 137)[k]; o, om = s.add(g.obj(f"crane{k}"), -9, end), s.add(m.obj(f"mast{k}"), -9, end); L_ = []
                for j in range(4): q = load(j).obj(f"load{k}{j}"); q.parent = o; q.location = hk - [0, 0, .5]; L_.append(q)
                s.crane.append((o, om, L_, x, y, up, az, np.random.default_rng((seed, 9000 + k)).random(8)))
        # 사람들: 바닥 위 자리 잡기 여러 벌을 번갈아 보인다
        s.men, s.deck = [], []
        if people:
            from . import crew
            n = crowd if crowd is not None else 90 if near else 36
            for i in range(6): s.men.append(s._crowd(crew, i, n))
            for i in range(5): s.deck.append(s._deck(crew, i, max(n // 2, 12)))
            for q in s.men + s.deck:
                if q: q[0].parent = s.e                                          # 자리는 탑 좌표로 잡았으므로 탑과 함께 돈다
        # 밤 조명
        s.lights = []
        from . import looks, world
        if looks.NIGHT["on"]:
            x0, y0, x1, y1 = s.acs0; w = 6.5
            for x, y in ((x0 - w, y0 - w), (x1 + w, y0 - w), (x1 + w, y1 + w), (x0 - w, y1 + w), (0, y0 - w), (0, y1 + w), (x0 - w, 0), (x1 + w, 0)): d = nrm(np.array([x, y])); o = world.lamp("SPOT", (0, 0, 0), 1.0, "#fff0dc", .45, None, 158, 1.0); o.rotation_euler = __import__("mathutils").Vector((d[0] * .75, d[1] * .75, -1)).to_track_quat("-Z", "Y").to_euler(); o.parent = e; s.lights.append((o, x, y))
        s.state, s.flood = {}, 1.0

    def add(s, o, birth=-99.0, death=1e9):
        if o is None: return None
        if o.parent is None: o.parent = s.e
        s.items.append((o, birth, death)); return o

    def _crowd(s, crew, i, n):
        """층 가장자리의 사람들. 자리는 (둘레의 비율, 중심에서의 비율, 몇 번째 층, 방향)으로 두고, 층이 정해질 때마다 그 층의 윤곽 위에 놓는다."""
        r = np.random.default_rng(900 + i); M = np.c_[r.random(n), r.uniform(.66, 1.0, n), r.choice([0, 0, 1, 2], n), r.random(n) * 6.28]
        if not hasattr(s, "msrc"): s.msrc = crew.sources()
        return (scatter(f"men{i}", s.msrc, xf(np.zeros((n, 3)), yaw(M[:, 3])), pick=r.integers(0, len(s.msrc), n)), M) if n else None

    def _seat(s, M, zd):
        """사람마다 선 자리. 메가기둥과 겹치면 안쪽으로 물린다."""
        Q = xf(np.zeros((len(M), 3)), yaw(M[:, 3]))
        for k, z in enumerate(zd):
            j = M[:, 2] == k; P = skin.floorplate(1, 1.6, z); P = np.vstack([P, P[:1]]); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; u = M[j, 0] * L[-1]; p = np.c_[np.interp(u, L, P[:, 0]), np.interp(u, L, P[:, 1])] * M[j, 1:2]; C = np.array([c[:3] for c in T.columns(z)]) if z < T.level(76) else np.zeros((0, 3))
            for c in C: h = np.abs(p - c[:2]).max(1) < c[2] / 2 + .4; p[h] *= 1 - (c[2] + 1.0) / np.hypot(*c[:2])
            Q[j, :2, 3], Q[j, 2, 3] = p, z + .02
        return Q

    def _deck(s, crew, i, n):
        """코어 윗면 작업대 위의 사람들: 벽 바깥 통로와 안쪽 발판. 머리 높이를 지나는 격자보에서는 비켜선다."""
        r = np.random.default_rng(700 + i); x0, y0, x1, y1 = s.acs0; M = []; pads = plant.PADS[0]; bars = np.linspace(x0 + 1, x1 - 1, 7), np.linspace(y0 - .5, y1 + .5, 6)
        for k in range(n):
            if k % 2: sd = r.integers(0, 4); u = r.random(); o = r.uniform(.8, 2.1); p = ((x0 + (x1 - x0) * u, y0 - o), (x1 + o, y0 + (y1 - y0) * u), (x0 + (x1 - x0) * u, y1 + o), (x0 - o, y0 + (y1 - y0) * u))[sd]
            else:
                p = pads[r.integers(len(pads))] + r.uniform((-1.5, -1.35), (1.5, 1.35))
                for c in (0, 1): d = p[c] - bars[c][np.abs(bars[c] - p[c]).argmin()]; p[c] += (math.copysign(.6, d) - d) if abs(d) < .6 else 0
            M.append(xf([[*p, .48]], yaw(r.random() * 6.28))[0])
        return scatter(f"deckmen{i}", s.msrc, np.array(M), pick=r.integers(0, len(s.msrc), n)), np.array(M)

    def _put(s, o, Q): o.data.attributes["xf"].data.foreach_set("value", Q.transpose(0, 2, 1).astype(np.float32).ravel()); o.data.vertices.foreach_set("co", Q[:, :3, 3].astype(np.float32).ravel()); o.data.update()

    def at(s, N, t=0.0, frame=0, night=0.0):
        """진행값 N, 흐른 시간 t(초), 밤의 정도."""
        for i, (o, a, b) in enumerate(s.items):
            v = a <= N < b
            if s.state.get(i) != v: o.hide_render = o.hide_viewport = not v; s.state[i] = v
        Nc = min(N, 123.0); C = climb(Nc, .1) if Nc < 123 else 123.0; zc = lev(C); bx = T.core_box(max(zc, 0)); sc = lambda k: ((bx[2] - bx[0] + 2 * k) / (s.acs0[2] - s.acs0[0] + 2 * k), (bx[3] - bx[1] + 2 * k) / (s.acs0[3] - s.acs0[1] + 2 * k)); a, b = sc(2.75)
        s.acs.location = ((bx[0] + bx[2]) / 2 - (s.acs0[0] + s.acs0[2]) / 2 * a, (bx[1] + bx[3]) / 2 - (s.acs0[1] + s.acs0[3]) / 2 * b, zc); s.acs.scale = (a, b, 1); s.star.location[2] = zc; k0 = T.core_box(0); s.star.scale = ((bx[2] - bx[0]) / (k0[2] - k0[0]), (bx[3] - bx[1]) / (k0[3] - k0[1]), 1)
        for i, (o, x, y) in enumerate(s.pump): o.location = (x * a, y * b, zc + 2.2); o.rotation_euler[2] = 1.9 * i + 2.2 + 1.5 * math.sin(t * (1.7 + .4 * i) + i) + .6 * math.sin(t * 3.9 + 2 * i)
        W = lambda z: float(T.width(z))
        for i, o in enumerate(s.scr): z = lev(climb(N - LAG["screen"], .22 * i, 2.0, .3)); w = W(z - 10) / W(T.level(60) - 10); o.location[2] = z; o.scale = (w, w, 1)
        for i, o in enumerate(s.fan): z = lev(climb(N - (LAG["screen"] + 3 if i == 0 else LAG["glass"] - 1), .3 * i, 4.0, .15) - 3) + .4; w = W(z) / W(118.0); o.location[2] = z - 118.0 * 1; o.scale = (w, w, 1)
        z = [lev(min(climb(N - LAG["steel"] - 2, .13 * i, 1.0, .5), 76)) for i in range(8)]
        for i, o in enumerate(s.form): c = T.columns(max(z[i], 0))[i]; o.location = (c[0], c[1], z[i]); k = (c[2] + 2.7) / (T.columns(118.0)[i][2] + 2.7); o.scale = (k, k, 1)
        for i, (o, om, L_, x, y, up, az, q) in enumerate(s.crane):
            kx = (bx[2] - bx[0]) / (s.acs0[2] - s.acs0[0]); zb = max(lev(min(climb(Nc, .25 * i, 3.0, .35), 123)), 6 if N > 0 else -4) + up; o.location = om.location = (x * kx ** .7, y * kx ** .7, zb); u = t * .85 + q[0] * 9; j = math.floor(u); f = smooth((u - j) / .72); h = lambda m: (np.random.default_rng(int(m) * 13 + i).random() - .5) * 210; o.rotation_euler[2] = math.radians(az + h(j) * (1 - f) + h(j + 1) * f)
            w = int(np.random.default_rng(int(j // 2) * 7 + i).integers(0, 6))
            for m, ld in enumerate(L_): v = m == w and s.state[[k for k, it in enumerate(s.items) if it[0] is o][0]]; ld.hide_render = ld.hide_viewport = not v
        if getattr(s, "cars", None):
            for i, o in enumerate(s.cars): hi = lev(min(max(N - 9, 2), 121)) - 4; z = (.5 - .5 * math.cos(t * (.9 + .23 * i) + 2.1 * i)) * max(hi, 0) + .2; o.location = s.hF(s.hx[i], s.hd + 2.6, z)
        zd = [lev(int(min(max(N - LAG["deck"] - d, 1), 123))) for d in (1.0, 1.6, 2.6)]          # 데크가 다 깔린 층부터. 123층 위로는 바닥이 없다
        for i, m in enumerate(s.men):
            if m is None: continue
            o, M = m; v = (frame // 3) % len(s.men) == i and N > 4.5; o.hide_render = o.hide_viewport = not v
            if v: s._put(o, s._seat(M, zd))
        for i, (o, M) in enumerate(s.deck):
            v = (frame // 3 + 2) % len(s.deck) == i and N < 124.6; o.hide_render = o.hide_viewport = not v
            if v: Q = M.copy(); c0 = np.array([(s.acs0[0] + s.acs0[2]) / 2, (s.acs0[1] + s.acs0[3]) / 2]); c1 = np.array([(bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2]); Q[:, :2, 3] = (Q[:, :2, 3] - c0) * (a, b) + c1; Q[:, 2, 3] += zc; s._put(o, Q)
        for o, x, y in s.lights: o.location = (x * a, y * b, zc + 5.6); o.data.energy = 26000 * night * s.flood if N < 124 else 0
        return s


steady(globals())
