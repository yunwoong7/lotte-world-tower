"""서울. survey/seoul.py가 만든 자료로 땅·물·건물·나무·차·다리를 세운다."""
import math
from pathlib import Path
import bpy
import numpy as np
from . import looks, spec as T
from .kit import Geo, Z, aim, boxes, members, ngon, nrm, pipe, rect, revolve, rng, scatter, sheet, tubes, xf, yaw, steady, reseed

C = {}
WATER = dict(lake=-5.2, river=-9.0)


def data():
    if not C:
        d = np.load(looks.HOME / "cache/city.npz"); C.update({k: d[k] for k in d.files}); t = np.load(looks.HOME / "cache/terrain.npz"); C.update(E=t["elev"], Es=float(t["step"]), Er=float(t["radius"]))
    return C


def split(v, n):
    return np.split(v, np.cumsum(n)[:-1]) if len(n) else []


# ── 땅과 산 ───────────────────────────────────────────────────────────────
def hills(p):
    """산 높이. 도심 평지는 0으로 눕히고 해발 45 m 위부터 솟는다."""
    d = data(); u = (np.asarray(p) + d["Er"]) / d["Es"]; i, j = np.clip(np.floor(u[..., 1]).astype(int), 0, d["E"].shape[0] - 2), np.clip(np.floor(u[..., 0]).astype(int), 0, d["E"].shape[1] - 2); a, b = np.clip(u[..., 1] - i, 0, 1), np.clip(u[..., 0] - j, 0, 1); E = d["E"]
    e = E[i, j] * (1 - a) * (1 - b) + E[i + 1, j] * a * (1 - b) + E[i, j + 1] * (1 - a) * b + E[i + 1, j + 1] * a * b; r = np.hypot(p[..., 0], p[..., 1])
    return np.maximum(e - 45, 0) * np.clip((r - 1500) / 1200, 0, 1) * np.clip((e - 45) / 25, 0, 1)


def ground(step=80.0):
    d = data(); s = np.arange(-d["Er"], d["Er"] + 1, step); X, Y = np.meshgrid(s, s); P = np.stack([X, Y], -1); g = Geo(); z = hills(P); sheet(g, np.dstack([X, Y, z]), "ground", True, True, uv=P); o = g.obj("ground"); return o


def water(river=True, lake=True, detail=0):
    """물낯과 비탈진 물가."""
    d = data(); g = Geo(); b = Geo()
    for P in split(d["wv"], d["wn"]):
        P = P[:-1].astype(float); A = .5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]); P = P if A > 0 else P[::-1]; A = abs(A); rv = A > 6e5; z = WATER["river" if rv else "lake"]
        if A < 2500 or (rv and not river) or (not rv and not lake): continue
        k = len(P); g.add(np.c_[P, np.full(k, z)], np.arange(k)[None], "water" if rv else "water_lake", P); e = np.roll(P, -1, 0) - np.roll(P, 1, 0); n = nrm(np.c_[-e[:, 1], e[:, 0]]); w = 16 if rv else 7
        Q = [np.c_[P - n * 1.0, np.full(k, .05)], np.c_[P + n * w * .1, np.full(k, -.3)], np.c_[P + n * w * .55, np.full(k, z * .72)], np.c_[P + n * w * .62, np.full(k, z * .74)], np.c_[P + n * w * .8, np.full(k, z - .8)]]
        S = np.array(Q); sheet(b, np.concatenate([S, S[:, :1]], 1), "bank", False, True)
    g.obj("water"); b.obj("banks")


# ── 건물 ──────────────────────────────────────────────────────────────────
MAT = {0: "city_apt", 1: "city_villa", 2: "city_office", 3: "city_glass", 4: "city_retail", 5: "city_school"}
ROOF = {0: "roof_apt", 1: "roof_villa", 2: "roof_office", 3: "roof_office", 4: "roof_office", 5: "roof_school"}


def buildings(rmax=1e9, rmin=0.0, skip=(), roofs=3500.0):
    d = data(); B = split(d["bv"], d["bn"]); g = Geo(); rf = Geo()
    ctr = np.array([p.mean(0) for p in B]); r = np.hypot(*ctr.T); el = hills(ctr)
    for i in np.where((r < rmax) & (r >= rmin) & (d["bk"] != 7))[0]:
        if int(d["bid"][i]) in skip: continue
        reseed("bldg", int(i)); P = B[i].astype(float); k = len(P); h, lv, kd = float(d["bh"][i]), float(d["bl"][i]), int(d["bk"][i]); j = (np.arange(k) + 1) % k; L = np.hypot(*(P[j] - P[i * 0 + np.arange(k)]).T); s1 = np.cumsum(L); s0 = s1 - L; fh = h / lv; pr = 1.1 if h > 8 else .7; z0 = float(el[i]) - 1; pt = rng.random()
        V = np.vstack([np.c_[P, np.full(k, z0)], np.c_[P, np.full(k, z0 + 1 + h + pr)]]); a = np.arange(k); v1 = (h + pr) / fh
        uv = np.stack([np.c_[s0, 0 * L - 1 / fh], np.c_[s1, 0 * L - 1 / fh], np.c_[s1, 0 * L + v1], np.c_[s0, 0 * L + v1]], 1); g.add(V, np.stack([a, j, j + k, a + k], -1), MAT[kd], uv.reshape(-1, 2), pt, extra=dict(lv=lv, wl=L))
        zr = z0 + 1 + h; g.add(np.c_[P, np.full(k, zr)], a[None], ROOF[kd], P, pt)
        if r[i] < roofs:                               # 옥탑·기계실
            c = P.mean(0); q = P - c; w, U = np.linalg.eigh(q.T @ q); ax = U[:, 1]; an = math.atan2(ax[1], ax[0]); hl = np.abs(q @ ax).max(); hs = np.abs(q @ U[:, 0]).max()
            if kd == 0:
                m = max(int(hl / 13), 1); t = (np.arange(m) + .5) / m * 2 - 1; boxes(rf, np.c_[c + ax * (t * hl * .82)[:, None], np.full(m, zr + 2.5)], (min(6.5, hl), min(5.2, hs * 1.3), 5.0), "city_plain", yaw=an, part=pt); boxes(rf, np.c_[c + ax * (t * hl * .82)[:, None], np.full(m, zr + 5.2)], (min(7.3, hl), min(6, hs * 1.4), .4), "city_plain", yaw=an, part=pt)
            elif kd == 1: boxes(rf, [[*(c + ax * hl * .3 * rng.choice([-1, 1])), zr + 1.3]], (3.2, 3.4, 2.6), "city_plain", yaw=an, part=pt)
            else:
                boxes(rf, [[*(c + ax * hl * .15), zr + 2.2]], (hl * .8, hs * .7, 4.4), "city_plain", yaw=an, part=pt); m = rng.integers(2, 7); t = rng.uniform(-.7, .7, (m, 2)); boxes(rf, np.c_[c + ax * (t[:, :1] * hl) + U[:, 0] * (t[:, 1:] * hs), np.full(m, zr + 1.0)], (2.4, 1.8, 1.9), "galv", yaw=an)
    g.obj("buildings"); rf.obj("rooftops")


def _in(P, q):
    """점 q(m,2)가 다각형 P 안에 있는가."""
    a, b = P, np.roll(P, -1, 0); c = np.zeros(len(q), int)
    for (x0, y0), (x1, y1) in zip(a, b): c += ((y0 > q[:, 1]) != (y1 > q[:, 1])) & (q[:, 0] < (x1 - x0) * (q[:, 1] - y0) / (y1 - y0 + 1e-12) + x0)
    return c % 2 == 1


def _roofkit():
    """옥상 설비의 원본: 공조기, 냉각탑, 무동력 환기구, 물탱크, 태양광판, 배관, 덕트, 안테나."""
    fan = lambda g, x, y, z, r: (revolve(g, [(r, 0), (r + .07, 0), (r + .07, .30), (r, .30)], xf([[x, y, z]])[0], "galv", 18), g.add(np.c_[ngon(r, 18) + (x, y), np.full(18, z + .10)], np.arange(18)[None], "cw_dark"), boxes(g, [[x, y, z + .20]], (r * 2, .07, .04), "galv"), boxes(g, [[x, y, z + .20]], (.07, r * 2, .04), "galv")); L = []
    g = Geo(); boxes(g, [[0, 0, 1.05]], (4.2, 1.9, 1.7), "machine"); boxes(g, [[-1.6, 0, .1], [1.6, 0, .1]], (.25, 2.2, .2), "crane_grey"); boxes(g, [[x, s * .96, 1.0] for x in (-1.35, 0, 1.35) for s in (-1, 1)], (1.1, .03, 1.2), "cw_louver"); [fan(g, x, 0, 1.9, .62) for x in (-1.1, 1.1)]; L.append(g)
    g = Geo(); boxes(g, [[0, 0, 2.0]], (3.2, 3.2, 3.2), "steel_white"); boxes(g, [[0, s * 1.61, 1.3] for s in (-1, 1)], (2.8, .03, 1.4), "cw_louver"); boxes(g, [[s * 1.61, 0, 1.3] for s in (-1, 1)], (.03, 2.8, 1.4), "cw_louver"); boxes(g, [[x, y, .2] for x in (-1.3, 1.3) for y in (-1.3, 1.3)], (.2, .2, .4), "crane_grey"); fan(g, 0, 0, 3.6, 1.2); L.append(g)
    g = Geo(); revolve(g, [(.22, 0), (.22, .75), (.16, .8)], None, "galv", 12); revolve(g, [(.18, .78), (.36, .92), (.38, 1.08), (.26, 1.26), (0, 1.32)], None, "chrome", 14); L.append(g)
    g = Geo(); revolve(g, [(0, .5), (1.12, .5), (1.12, 2.5), (.8, 2.75), (0, 2.85)], None, "tank", 22); boxes(g, [[x, y, .25] for x in (-.7, .7) for y in (-.7, .7)], (.22, .22, .5), "counter"); L.append(g)
    g = Geo()
    for i in range(3):
        for j in range(2): c = np.array([(i - 1) * 2.05, (j - .5) * 2.6, .85]); R = np.array([[1, 0, 0], [0, .906, -.423], [0, .423, .906]]); boxes(g, [c], (1.95, 1.7, .05), "solar", R[None]); boxes(g, [c - [0, 0, .04]], (2.0, 1.75, .05), "galv", R[None]); boxes(g, [c + [x, .6, -.35] for x in (-.8, .8)], (.05, .05, 1.0), "galv")
    L.append(g); g = Geo(); [tubes(g, [[-4.5, y, .45]], [[4.5, y, .45]], r, m, 10) for y, r, m in ((-.38, .15, "pipe_grey"), (0, .10, "galv"), (.32, .13, "steel_white"))]; boxes(g, [[x, 0, .15] for x in (-3.6, -1.2, 1.2, 3.6)], (.18, 1.2, .3), "counter"); L.append(g)
    g = Geo(); boxes(g, [[0, 0, .9]], (8.0, .95, .75), "galv"); boxes(g, [[3.6, 0, 1.7]], (.9, .9, 1.2), "galv"); boxes(g, [[x, 0, .25] for x in (-3, 0, 3)], (.1, 1.0, .5), "crane_grey"); boxes(g, [[x, 0, .9] for x in (-2.4, -.8, .8, 2.4)], (.05, 1.02, .82), "steel_grey"); L.append(g)
    g = Geo(); tubes(g, [[0, 0, 0]], [[0, 0, 7.5]], .06, "galv", 8); tubes(g, [[0, 0, 5.2]] * 3, [[1.8, 0, 0], [-.9, 1.56, 0], [-.9, -1.56, 0]], .012, "wire", 4); [boxes(g, [[.22 * math.cos(a), .22 * math.sin(a), 6.3]], (.16, .28, 1.5), "cab_white", yaw=a) for a in (0, 2.1, 4.2)]; L.append(g)
    global _kits
    if not _kits or not _alive(_kits[0]): _kits = [g.obj(f"roofkit{i}", hide=True) for i, g in enumerate(L)]
    return [o.copy() for o in _kits]


_kits = []


def _alive(o):
    try: return bool(o.name)
    except ReferenceError: return False


REACH = np.array([(2.2, 1.2), (1.7, 1.7), (.45, .45), (1.2, 1.2), (3.2, 2.7), (4.6, .7), (4.2, .7), (1.9, 1.9)])               # 설비마다 차지하는 반폭


def rooftops(rmax=1500.0, seed=21, only=None):
    """건물 옥상마다 쓰임에 맞는 설비를 놓는다. 건물의 긴 축에 맞춰 줄을 서고, 네 귀가 모두 난간 안에 있을 때만 놓는다."""
    d = data(); B = split(d["bv"], d["bn"]); ctr = np.array([p.mean(0) for p in B]); r = np.hypot(*ctr.T); M, K, H = [], [], []
    for i in np.where(r < rmax)[0]:
        bid, kd = int(d["bid"][i]), int(d["bk"][i])
        if (bid not in only if only else bid in ROOFLESS) or (kd == 7 and bid not in SPECIAL): continue
        g = np.random.default_rng((seed, int(i)))
        P = B[i].astype(float); a = np.roll(P, -1, 0); A = abs(np.sum(P[:, 0] * a[:, 1] - a[:, 0] * P[:, 1])) / 2; big = kd == 7; c = P.mean(0); q = P - c; w, U = np.linalg.eigh(q.T @ q); ax, ay = U[:, 1], U[:, 0]; hl, hs = np.abs(q @ ax).max(), np.abs(q @ ay).max(); an = math.atan2(ax[1], ax[0]); z = (SPECIAL[bid][1] if bid in SPECIAL else float(d["bh"][i])) + .02
        n = int(np.clip(A / (105 if big else 70 if kd in (2, 3, 4) else 95), 1, 260 if big else 26)); t = g.uniform(-1, 1, (n * 5, 2)) * (max(hl - 2, .5), max(hs - 2, .5)); p = c + ax * t[:, :1] + ay * t[:, 1:]; kn = g.choice(8, len(p), p={0: (.08, 0, .42, .14, .16, .08, .02, .10), 1: (.10, 0, .30, .34, .10, .06, 0, .10), 5: (.2, 0, .3, .1, .3, .1, 0, 0)}.get(kd, (.34, .16, .10, .04, .06, .14, .12, .04))); tn = g.random(len(p)) < .25; e_ = REACH[kn] + .9; e_ = np.where(tn[:, None], e_[:, ::-1], e_); ok = np.all([_in(P, p + ax * e_[:, :1] * sx + ay * e_[:, 1:] * sy) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1), (0, 0))], 0)
        if bid == 26281660: v = p - (c + (6, 8)); e = np.array([.36, .933]) / np.hypot(.36, .933); ok &= (np.abs(v @ e) > 94) | (np.abs(v @ np.array([-e[1], e[0]])) > 38)
        keep, half, gap = [], [], .9 if big or kd in (2, 3, 4) else .5
        for q_ in np.where(ok)[0]:
            if len(keep) >= n: break
            u_ = np.array([(p[q_] - c) @ ax, (p[q_] - c) @ ay]); h_ = e_[q_] - .9
            if keep and np.any((np.abs(np.array(keep) - u_) < np.array(half) + h_ + gap).all(1)): continue          # 서로 겹치지 않게
            keep.append(u_); half.append(h_); M.append(xf([[*p[q_], z]], yaw(an + (np.pi / 2 if tn[q_] else 0)))[0]); K.append(kn[q_]); H.append(g.random())
    return scatter("roofkit" if not only else "roofkit_late", _roofkit(), np.array(M), np.array(K), attrs=dict(inst=np.array(H))) if M else None


def lots(key="lots", rmin=0, rmax=1e9, fine=True):
    """필지를 채운 저층 주택: 벽, 난간 있는 옥상, 옥탑."""
    d = data(); A = d[key].astype(float); r = np.hypot(A[:, 0], A[:, 1]); A = A[(r >= rmin) & (r < rmax)]; n = len(A)
    if not n: return
    c, s = np.cos(A[:, 4]), np.sin(A[:, 4]); u, v = np.c_[c, s], np.c_[-s, c]; K = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)]) / 2; P = A[:, None, :2] + u[:, None] * (K[:, 0] * A[:, 2:3])[..., None] + v[:, None] * (K[:, 1] * A[:, 3:4])[..., None]
    h = A[:, 5]; lv = np.round((h - 1) / 2.95); z0 = hills(A[:, :2]) - 1; top = z0 + 1 + h + .9; V = np.concatenate([np.dstack([P, np.repeat(z0[:, None], 4, 1)]), np.dstack([P, np.repeat(top[:, None], 4, 1)])], 1); a = np.arange(4); j = (a + 1) % 4
    F = (np.stack([a, j, j + 4, a + 4], -1)[None] + (np.arange(n) * 8)[:, None, None]).reshape(-1, 4); L = np.c_[A[:, 2], A[:, 3], A[:, 2], A[:, 3]]; o = rng.random((n, 1)) * 3; fh = h / lv; v1 = np.repeat(((h + .9) / fh)[:, None], 4, 1); vb = np.repeat((-1 / fh)[:, None], 4, 1)
    uv = np.stack([np.stack([0 * L + o, vb], -1), np.stack([L + o, vb], -1), np.stack([L + o, v1], -1), np.stack([0 * L + o, v1], -1)], 2); pt = rng.random(n); g = Geo()
    g.add(V.reshape(-1, 3), F, "city_villa", uv.reshape(-1, 2), np.repeat(pt, 4), extra=dict(lv=np.repeat(lv, 4), wl=L.ravel()))
    R = np.dstack([P, np.repeat((top - .9)[:, None], 4, 1)]); g.add(R.reshape(-1, 3), np.arange(4 * n).reshape(-1, 4), "roof_villa", P.reshape(-1, 2), pt)
    if fine:
        t = rng.uniform(-.25, .25, (n, 2)); boxes(g, np.c_[A[:, :2] + u * (t[:, :1] * A[:, 2:3]) + v * (t[:, 1:] * A[:, 3:4]), top + .35], np.c_[rng.uniform(2.6, 4.2, n), rng.uniform(2.6, 4.2, n), np.full(n, 2.5)], "city_plain", yaw=A[:, 4], part=pt)
        k = rng.random(n) < .55; boxes(g, np.c_[A[k, :2] - u[k] * (.32 * A[k, 2:3]) + v[k] * (.3 * A[k, 3:4]), top[k] + .2], (1.5, 1.5, 1.7), "tank", yaw=A[k, 4])
    g.obj(key)


ROOFLESS = set()                                                      # 설비를 놓지 않을 건물(공사 중인 쇼핑몰)
SPECIAL = {606461831: ("hotel", 129), 606461832: ("dept", 58), 26281660: ("lotteworld", 34), 357630220: ("mall", 61), 357630219: ("mall", 54)}


def landmarks(skip=()):
    """롯데월드몰·호텔·백화점·롯데월드 유리 돔. 층수와 윤곽은 지도, 겉모습은 사진."""
    d = data(); B = split(d["bv"], d["bn"]); g = Geo()
    for i in np.where(d["bk"] == 7)[0]:
        bid = int(d["bid"][i])
        if bid not in SPECIAL or bid in skip: continue
        reseed("landmark", bid); nm, h = SPECIAL[bid]; P = B[i].astype(float); k = len(P); a = np.arange(k); j = (a + 1) % k; L = np.hypot(*(P[j] - P).T); s1 = np.cumsum(L); s0 = s1 - L; pt = rng.random()
        def band(z0, z1, m, inset=0.0, lv=1.0):
            Q = P
            if inset: e = np.roll(P, -1, 0) - np.roll(P, 1, 0); Q = P + nrm(np.c_[-e[:, 1], e[:, 0]]) * inset
            V = np.vstack([np.c_[Q, np.full(k, z0)], np.c_[Q, np.full(k, z1)]]); uv = np.stack([np.c_[s0, 0 * L + z0], np.c_[s1, 0 * L + z0], np.c_[s1, 0 * L + z1], np.c_[s0, 0 * L + z1]], 1); g.add(V, np.stack([a, j, j + k, a + k], -1), m, uv.reshape(-1, 2), pt, extra=dict(lv=lv, wl=L)); return Q
        cap = lambda z, m, Q=None: g.add(np.c_[P if Q is None else Q, np.full(k, z)], a[None], m, P, pt)
        if nm == "mall":
            band(-1, 6.5, "mall_glass", 2.0); band(6.5, h * .46, "mall_glass", .8); cap(6.5, "mall_white"); band(h * .46, h + 1.2, "mall_panel"); g.add(np.c_[P, np.full(k, h * .46)], a[None, ::-1], "mall_white"); cap(h, "roof_office")
            c = P.mean(0); w = np.ptp(P, axis=0); boxes(g, np.c_[c + rng.uniform(-.3, .3, (26, 2)) * w, np.full(26, h + 1.6)], np.c_[rng.uniform(3, 14, 26), rng.uniform(3, 9, 26), rng.uniform(1.8, 4.2, 26)], "city_plain", yaw=.4)
        elif nm == "hotel": band(-1, h + 2, "hotel_wall"); cap(h, "roof_office")
        elif nm == "dept": band(-1, h + 1.5, "dept_wall"); cap(h, "roof_green")
        else:
            band(-1, h + 1.2, "dept_wall"); cap(h, "roof_green"); c = P.mean(0) + (6, 8); ax = np.array([.36, .933]); ax = ax / np.hypot(*ax); vv = np.array([-ax[1], ax[0]]); t = np.linspace(0, np.pi, 25); s = np.linspace(-1, 1, 31)   # 유리 볼트 지붕
            pf = np.sqrt(np.clip(1 - np.clip((np.abs(s) - .62) / .38, 0, 1) ** 2, 0, 1)); S = np.array([[np.r_[c + ax * a_ * 88 + vv * np.cos(b_) * 33 * max(p_, .05), h + 1 + 17 * np.sin(b_) * p_] for b_ in t] for a_, p_ in zip(s, pf)]); sheet(g, S, "vault_glass", True)
            for q in S[::2]: members(g, q[:-1], q[1:], rect(.3, .3), "cw_trim", caps=False)
    return g.obj("landmarks")


# ── 다리 ──────────────────────────────────────────────────────────────────
def bridges():
    d = data(); g = Geo(); R = split(d["rv"], d["rn"]); W = split(d["wv"], d["wn"]); big = [w for w in W if len(w) > 3 and abs(np.sum(w[:-1, 0] * w[1:, 1] - w[1:, 0] * w[:-1, 1])) / 2 > 2e4]
    def inside(p, poly):
        a, b = poly[:-1], poly[1:]; c = ((a[:, 1] > p[1]) != (b[:, 1] > p[1])) & (p[0] < (b[:, 0] - a[:, 0]) * (p[1] - a[:, 1]) / (b[:, 1] - a[:, 1] + 1e-9) + a[:, 0]); return c.sum() % 2 == 1
    for P, w in zip(R, d["rw"]):
        P = P.astype(float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        if s[-1] < 25: continue
        t = np.linspace(0, s[-1], max(int(s[-1] / 25), 1) + 1); Q = np.c_[np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])]; wet = np.array([any(inside(q, b) for b in big) for q in Q]); w = float(w) + 1.5
        if not wet.any(): continue
        z = np.full(len(Q), 4.2); A = np.c_[Q, z]; members(g, A[:-1], A[1:], rect(w, .5, 0, -.25), "road_deck", caps=False); members(g, A[:-1], A[1:], rect(w * .6, 1.9, 0, -1.4), "bridge_conc", caps=False)
        for sd in (-1, 1): members(g, A[:-1], A[1:], rect(.35, .95, sd * w / 2, .4), "bridge_conc", caps=False)
        i = np.where(wet)[0][::2]; T_ = nrm(np.gradient(Q, axis=0))[i]; boxes(g, np.c_[Q[i], np.full(len(i), -4.5)], (2.2, w * .55, 13.5), "bridge_conc", yaw=np.arctan2(T_[:, 1], T_[:, 0])); boxes(g, np.c_[Q[i], np.full(len(i), .9)], (3.0, w * .85, 2.0), "bridge_conc", yaw=np.arctan2(T_[:, 1], T_[:, 0]))
    # 올림픽대교 주탑: 네 다리가 모이는 88 m 콘크리트 탑과 케이블
    c = np.array([(127.10355 - 127.10266) * 88425, (37.53375 - 37.51255) * 110990]); an = math.radians(16); u, v = np.array([math.sin(an), math.cos(an)]), np.array([math.cos(an), -math.sin(an)])
    for a in (-1, 1):
        for b in (-1, 1): members(g, [[*(c + u * a * 14 + v * b * 17), -9]], [[*(c + u * a * 2.2 + v * b * 2.2), 78]], rect(4.2, 4.2, c=.5), "bridge_conc")
    revolve(g, [(4.4, 0), (4.8, 6), (3.6, 9), (0, 9)], xf([[*c, 74]])[0], "bridge_conc", 12)
    for k in range(12):
        for a in (-1, 1):
            for b in (-1, 1): tubes(g, [[*(c + v * b * 1.6), 76 - k * 2.6]], [[*(c + u * a * (150 - k * 11) + v * b * 11), 4.6]], .11, "bridge_conc", 6)
    g.obj("bridges")


# ── 나무 ──────────────────────────────────────────────────────────────────
def tree(h=9.0, r=3.4, leaves=2200, size=.34, kind="leaf", seed=0, trunk="bark", levels=3):
    """줄기에서 가지를 치고 끝에 잎 카드를 다는 나무."""
    rg = np.random.default_rng(seed); g = Geo(); tips = []
    def grow(p, d, L, rad, lv):
        n = 6; q = [p]; dd = d.copy()
        for _ in range(n): dd = nrm(dd + rg.normal(0, .10, 3) + Z * .05); q.append(q[-1] + dd * L / n)
        q = np.array(q); pipe(g, q, np.linspace(rad, rad * .55, n + 1), trunk, 7 if lv == 0 else 5, caps=False)
        if lv >= levels: tips.append(q[3:]); return
        for i in range(rg.integers(4, 7) if lv == 0 else rg.integers(3, 5)):
            t = rg.uniform(.42 if lv == 0 else .3, 1.0); k = min(int(t * n), n - 1); a = rg.random() * 6.28; o = nrm(np.cross(dd, [np.cos(a), np.sin(a), .3])); e = nrm(dd * rg.uniform(.35, .75) + o * rg.uniform(.7, 1.1) + Z * .15); grow(q[k] + (q[k + 1] - q[k]) * (t * n - k), e, L * rg.uniform(.52, .74), rad * .5 * (1 - .3 * t), lv + 1)
        if lv > 0: tips.append(q[4:])
    grow(np.zeros(3), Z.copy(), h * .42, h * .021, 0); P = np.vstack(tips); s = np.array([r / max(np.abs(P[:, :2]).max(), .1), 0, h / max(P[:, 2].max(), .1)])
    if leaves:
        k = rg.integers(0, len(P), leaves); c = P[k] + rg.normal(0, .10 * r, (leaves, 3)) * (1, 1, .8); a = nrm(rg.normal(0, 1, (leaves, 3)) + Z * .5); b = nrm(np.cross(a, rg.normal(0, 1, (leaves, 3)))); e = np.cross(a, b); w = size * rg.uniform(.6, 1.25, (leaves, 1)); V = np.stack([c - b * w - e * w * .55, c + b * w - e * w * .55, c + b * w + e * w * .55, c - b * w + e * w * .55], 1)
        g.add(V.reshape(-1, 3), np.arange(4 * leaves).reshape(-1, 4), kind, np.tile([(0, 0), (1, 0), (1, 1), (0, 1)], (leaves, 1)), rg.random(leaves))
    return g


def _clumps(q, r=21.0, cell=18.0):
    """가까이 선 네 그루씩 묶는다. 돌려주는 값: 덩이 (k, 4, 2)와 홀로 남은 나무 (n, 2)."""
    G = []
    for o in (0, 9, 4, 13, 6):
        k = np.floor((q - q.min(0) + o) / cell).astype(np.int64); m = np.zeros(len(q), np.int64)
        for b in range(14): m |= ((k[:, 0] >> b & 1) << 2 * b) | ((k[:, 1] >> b & 1) << 2 * b + 1)
        q = q[np.argsort(m, kind="stable")]; n = len(q) // 4 * 4; c = q[:n].reshape(-1, 4, 2); ok = np.sqrt(((c - c.mean(1, keepdims=True)) ** 2).sum(2).mean(1)) < r; G.append(c[ok]); q = np.vstack([c[~ok].reshape(-1, 2), q[n:]])
    return np.concatenate(G), q


def far_trees(q, leaves=260, mat="leaf_far"):
    """2.7 km 밖의 숲. 네 그루를 한 물체로 심어 물체 수를 줄인다. 덩이의 크기와 늘어선 방향은 실제 자리에서 잰다."""
    B = [tree(10, 4.6, leaves, 1.15, mat, 20 + i, levels=1) for i in range(3)]; src = [b.obj(f"far_tree{i}", hide=True) for i, b in enumerate(B)]; c, q = _clumps(q); m = c.mean(1); d = c - m[:, None]; s = np.sqrt((d ** 2).sum(2).mean(1)); xx, yy, xy = (d[..., 0] ** 2).mean(1), (d[..., 1] ** 2).mean(1), (d[..., 0] * d[..., 1]).mean(1); th = .5 * np.arctan2(2 * xy, xx - yy); k = np.sqrt((xx - yy) ** 2 + 4 * xy ** 2) / (xx + yy); R = np.array([4.5, 8, 11, 14, 17.5])
    for row in (0, 1):                                                       # 모여 선 숲, 한 줄로 선 가로수
        for i, rr in enumerate(R):
            g = Geo(); at = np.array([(-1.34, 0), (-.45, 0), (.45, 0), (1.34, 0)]) if row else np.array([(math.cos(a), math.sin(a)) for a in (.6, 2.3, 3.6, 5.4)]) * rng.uniform(.75, 1.2, (4, 1))
            for j, p in enumerate(at * rr / 1.3): b = B[(i + j) % 3]; b.X["mate"] = [(0, np.full(b.nf, j * .27))]; g.merge(b, xf([[*p, 0]], yaw(rng.random(1) * 6.28), rng.uniform(.8, 1.2, 1))[0])
            src.append(g.obj(f"far_wood{row}{i}", hide=True))
    n, u = len(m), len(q); pick = np.r_[rng.integers(0, 3, u), 3 + (k > .93) * 5 + np.abs(s[:, None] - R).argmin(1)]; a = np.r_[rng.random(u) * 6.28, np.where(k > .93, th, rng.random(n) * 6.28)]; P = np.vstack([q, m]); return scatter("far_trees", src, xf(np.c_[P, hills(P) - .5], yaw(a), rng.uniform(.9, 1.7, n + u)), pick)


def trees(rmax=2600, season="summer", far=True, keep=1.0, box=None, name="trees"):
    d = data(); t = d["trees"].astype(float); r = np.hypot(t[:, 0], t[:, 1]); t = t[(r < rmax) & (r > 58)]; t = t[rng.random(len(t)) < keep]
    if box is not None: t = t[box(t[:, :2])]
    K = {"summer": ("leaf", 1500), "spring": ("leaf_bud", 420), "autumn": ("leaf_gold", 1200), "winter": ("leaf", 0)}[season]
    src = [tree(9 + 1.2 * i, 3.1 + .35 * i, K[1], .42, K[0], i, levels=2).obj(f"{name}{i}", hide=True) for i in range(5)]
    n = len(t); sc = rng.uniform(.65, 1.2, n) * np.where(t[:, 2] > 0, 1.05, .85); ob = scatter(name, src, xf(np.c_[t[:, :2], hills(t[:, :2])], yaw(rng.random(n) * 6.28), sc), rng.integers(0, 5, n))
    if far:
        q = d["far_trees"].astype(float); far_trees(q[np.hypot(q[:, 0], q[:, 1]) < 14000], mat=(K[0] + "_far" if K[0] == "leaf" else K[0]) if K[1] else "bark")
    return ob


# ── 자동차 ────────────────────────────────────────────────────────────────
def car(kind="sedan", lights=True):
    """차체 단면을 폭 방향으로 만든 간단하지만 비례가 맞는 차. +x가 앞."""
    g = Geo(); S = dict(sedan=(4.7, 1.84, 1.45, [(-2.35, .35), (-2.35, .85), (-1.75, .98), (-1.05, 1.42), (.35, 1.45), (1.15, .98), (2.2, .80), (2.35, .55), (2.35, .3)]), suv=(4.7, 1.9, 1.7, [(-2.35, .35), (-2.35, .95), (-2.2, 1.62), (-1.9, 1.7), (.3, 1.68), (1.15, 1.08), (2.25, .92), (2.35, .6), (2.35, .32)]), bus=(11.0, 2.5, 3.2, [(-5.5, .4), (-5.5, 3.1), (-5.4, 3.2), (5.2, 3.2), (5.45, 3.0), (5.5, 1.2), (5.5, .4)]), truck=(6.8, 2.2, 2.5, [(-3.4, .8), (-3.4, 1.3), (1.6, 1.3), (1.7, 2.4), (2.9, 2.4), (3.35, 1.4), (3.4, .5)]))[kind]
    L, W, H, prof = S; q = np.array(prof); y = np.array([-W / 2, -W / 2 + .06, W / 2 - .06, W / 2]); taper = lambda z: np.where(z > .95, .10 if kind in ("sedan", "suv") else .02, 0); sheet(g, np.stack([np.c_[q[:, 0], np.full(len(q), yy) * (1 - taper(q[:, 1]) * 1.2), q[:, 1] - (.03 if abs(yy) == W / 2 else 0)] for yy in y]), "carpaint", True)
    for sd in (-1, 1): g.add(np.c_[q[:, 0], sd * W / 2 * (1 - taper(q[:, 1]) * 1.2), q[:, 1] - .03], np.arange(len(q))[None, ::-sd], "carpaint")
    if kind in ("sedan", "suv"):
        zt = H - .07
        for sd in (-1, 1): g.add([[-1.45 if kind == "sedan" else -2.05, sd * (W / 2 * .97 + .004), 1.0], [.95, sd * (W / 2 * .97 + .004), 1.0], [.30, sd * (W / 2 * .885 + .004), zt], [-.98 if kind == "sedan" else -1.9, sd * (W / 2 * .885 + .004), zt]], np.array([[0, 1, 2, 3]])[:, ::sd * -1], "carglass")
        g.add([[1.13, -W * .42, 1.0], [1.13, W * .42, 1.0], [.42, W * .38, zt + .035], [.42, -W * .38, zt + .035]], np.array([[0, 1, 2, 3]]), "carglass"); a, b = (-1.72, -1.1) if kind == "sedan" else (-2.36, -2.24); g.add([[a, W * .42, 1.02], [a, -W * .42, 1.02], [b, -W * .38, zt], [b, W * .38, zt]], np.array([[0, 1, 2, 3]]), "carglass")
    elif kind == "bus":
        for sd in (-1, 1): boxes(g, [[0, sd * (W / 2 + .004), 2.0]], (10.2, .01, .95), "carglass")
        boxes(g, [[5.48, 0, 2.0]], (.06, 2.3, 1.5), "carglass")
    else: boxes(g, [[-.9, 0, 1.7]], (4.9, 2.2, .9), "city_plain"); boxes(g, [[3.12, 0, 1.95]], (.3, 1.9, .7), "carglass")
    for x in (-L * .31, L * .31):
        for sd in (-1, 1): revolve(g, [(0, -.11), (.31, -.11), (.33, -.06), (.33, .06), (.31, .11), (0, .11)], xf([[x, sd * (W / 2 - .1), .33]], aim([[0, 1.0, 0]]))[0], "rubber", 14)
    e = L / 2 + .012
    for sd in (-1, 1): boxes(g, [[e, sd * W * .36, .68]], (.03, .34, .13), "headlamp"); boxes(g, [[-e, sd * W * .38, .82]], (.03, .28, .12), "taillamp")
    return g


def cars(rmax=9000, keep=1.0, speed=0.0):
    """도로 위 차. 반환된 오브젝트는 update로 움직일 수 있다."""
    d = data(); c = d["cars"].astype(float); r = np.hypot(c[:, 0], c[:, 1]); c = c[(r < rmax)]; c = c[np.sort(np.unique(np.floor(c[:, :2] / 5.5).astype(int), axis=0, return_index=True)[1])]; c = c[rng.random(len(c)) < keep]; n = len(c); z = np.where(c[:, 3] > 0, 4.25, .02) ; src = [car(k).obj("car_" + k, hide=True) for k in ("sedan", "suv", "bus", "truck")]; p = rng.choice(4, n, p=(.52, .33, .07, .08)); return scatter("cars", src, xf(np.c_[c[:, :2], z], yaw(c[:, 2])), p)


def drive(o, dist):
    """차를 제 방향으로 dist(m)만큼 보낸다. 60 m마다 되돌아와 길을 벗어나지 않는다."""
    if "base" not in o: k = len(o.data.vertices); m = np.empty(k * 16, np.float32); o.data.attributes["xf"].data.foreach_get("value", m); o["base"] = 1; C["cars_xf"] = m.reshape(-1, 4, 4).copy(); C["cars_ph"] = np.random.default_rng(6).random((k, 2))
    M = C["cars_xf"].copy(); ph = C["cars_ph"]; s = ((ph[:, 0] * 60 + dist * (.6 + .8 * ph[:, 1])) % 60 - 30)[:, None]; M[:, 3, :3] += M[:, 0, :3] * s; o.data.attributes["xf"].data.foreach_set("value", M.ravel()); o.data.vertices.foreach_set("co", M[:, 3, :3].ravel()); o.data.update()


def streetlights(rmax=2200, h=9.5):
    """가로등: 큰길 양쪽 36 m 간격. 밤에는 빛나는 등 머리만으로도 도로가 읽힌다."""
    d = data(); P, A = [], []
    for g, w, b in zip(split(d["mv"], d["mn"]), d["mw"], d["mb"]):
        g = g.astype(float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(g, axis=0).T))]
        for sd in (-1, 1):
            t = np.arange(8 + 18 * (sd > 0), s[-1], 36.0)
            if not len(t): continue
            q = np.c_[np.interp(t, s, g[:, 0]), np.interp(t, s, g[:, 1])]; q2 = np.c_[np.interp(t + 1, s, g[:, 0]), np.interp(t + 1, s, g[:, 1])]; u = nrm(q2 - q); P.append(np.c_[q + np.c_[-u[:, 1], u[:, 0]] * sd * (w / 2 + 1.2), np.full(len(t), 4.2 if b else 0)]); A.append(np.arctan2(u[:, 0] * sd, -u[:, 1] * sd))
    if not P: return
    P, A = np.vstack(P), np.concatenate(A); k = np.hypot(P[:, 0], P[:, 1]) < rmax; g = Geo(); tubes(g, [[0, 0, 0]], [[0, 0, h]], .09, "galv", 8); t = np.linspace(0, 1, 8); pipe(g, np.c_[-1.9 * t, 0 * t, h - .1 + .5 * np.sin(t * 1.5)], .05, "galv", 6); boxes(g, [[-2.1, 0, h + .38]], (.75, .26, .12), "machine"); boxes(g, [[-2.1, 0, h + .31]], (.6, .2, .03), "lamp_street"); return scatter("streetlights", g.obj("streetlight", hide=True), xf(P[k], yaw(A[k])))


def _clear(q, x, y, r, ax=None, ay=None, half=30, far=120):
    d = q - (x, y); m = np.hypot(*d.T); k = m < r
    if ax is not None: u = nrm(np.array([ax - x, ay - y])); k |= (m < far) & (d @ u > m * math.cos(math.radians(half)))
    return k


def all(season="summer", trees_=True, cars_=1.0, lights=False, rmax=1e9, skip=(), hero=(), clear=None):
    """clear: (x, y, 반경) 또는 (x, y, 반경, 바라보는 점 x, y, 반각°, 길이) — 카메라 앞의 나무를 비운다."""
    ground(); water(); buildings(rmax, skip=skip); lots(); lots("far", fine=False); landmarks(hero); bridges()
    if trees_: trees(season=season, box=None if clear is None else lambda q: ~_clear(q, *clear))
    if cars_: cars(6000, keep=cars_)
    if lights: streetlights()


steady(globals())
