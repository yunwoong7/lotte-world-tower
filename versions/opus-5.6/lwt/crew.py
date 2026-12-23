"""작업자. survey/crew.py가 굽고 survey/tailor.py가 손질한 동작(천 시뮬레이션을 마친 옷 + 뼈대)을 불러와 시간에 맞춰 움직인다."""
import bpy
import numpy as np
from . import looks
from .kit import Geo, boxes, members, ngon, nrm, pipe, rect, revolve, rng, scatter, sheet, tubes, xf, Z, steady

_cache = {}
CLOTH, SKIN = ("jacket", "trousers", "vest", "harness"), ("head", "scarf", "glove")
# 동작마다 두 손이 감아쥐는 반지름(m): (왼손, 오른손). None은 힘을 뺀 손, 0은 편 손
GRIP = {"bolt": (.021, .021), "weld": (None, .016), "hose": (.064, .064), "poke": (.018, .018), "pull": (.009, .009), "signal": (.024, None), "sip": (None, .037), "carry": (None, .030), "lean": (.026, .026), "tie": (.012, .013), "kneel": (.012, .018), "push": (0, 0), "reach": (0, 0), "point": (None, 0)}


def act(name):
    if name not in _cache:
        d = dict(np.load(looks.HOME / "cache" / f"crew_{name}.npz")); d["J"] = {str(n): i for i, n in enumerate(d["bones"])}; _cache[name] = d
    return _cache[name]


# ── 손. 기본 자세의 손가락을 원통에 감는다 ─────────────────────────────────
_K = np.array([.405, -.095, .80]); _D = nrm(np.array([.254, -.230, -.939])); _T = np.array([-.097, -.972, .212]); _T = nrm(_T - _D * (_T @ _D)); _N = np.cross(_D, _T)      # 왼손: 손가락 뿌리, 손가락 쪽, 엄지 쪽, 손바닥 쪽
_ease = lambda u: u * u * (3 - 2 * u)


def curl(V, rho):
    """장갑의 점 V(기본 자세, 양손)를 감아쥔 모양으로 바꾼다. rho: (왼손, 오른손)."""
    V = V.copy()
    for sx, r in ((1, rho[0]), (-1, rho[1])):
        m = V[:, 0] * sx > 0; q = V[m] * (sx, 1, 1) - _K; s, t, h = q @ _D, q @ _T, q @ _N; g = 0.0 if r == 0 else .22 if r is None else 1.0; c = {0: .40}.get(r, .075) if not r else .011 + r
        th = np.clip((t - .044 - .382 * (s + .0238) + .004) / .026, 0, 1) * (s < .014) * _ease(np.clip((s + .078) / .022, 0, 1)); th = _ease(th); s0 = .004; u = np.maximum(s - s0, 0) * (th < .5); ph = np.minimum(u / c, 3.9); ex = np.maximum(u - 3.9 * c, 0)                 # 네 손가락
        s2 = np.where(u > 0, s0 + (c - h) * np.sin(ph) + ex * np.cos(ph), s); h2 = np.where(u > 0, c - (c - h) * np.cos(ph) + ex * np.sin(ph), h); t2 = t - (t - .002) * .20 * g * np.clip(u / .03, 0, 1)
        a, b = np.radians(8 + 52 * g) * th, np.radians(4 + 34 * g) * th; ps, pt, pn = -.058, .036, .008; ds, dt, dn = s2 - ps, t2 - pt, h2 - pn; dt, dn = dt * np.cos(a) - dn * np.sin(a), dt * np.sin(a) + dn * np.cos(a); ds, dt = ds * np.cos(b) + dt * np.sin(b), -ds * np.sin(b) + dt * np.cos(b); w = th > 0        # 엄지
        s2, t2, h2 = np.where(w, ps + ds, s2), np.where(w, pt + dt, t2), np.where(w, pn + dn, h2); V[m] = (_K + s2[:, None] * _D + t2[:, None] * _T + h2[:, None] * _N) * (sx, 1, 1)
    return V


# ── 몸에 걸치는 것들. 모두 기본 자세(−Y를 보고 선 자세)의 좌표로 만든다 ───────────────
def _surf(P, a, z, dz=.009, da=.10):
    """머리 겉면의 반지름: 세로축 (0, −.03)에서 방위 a(0 = 앞)로 z 높이에서."""
    r = np.hypot(P[:, 0], P[:, 1] + .03); an = np.arctan2(P[:, 0], -(P[:, 1] + .03)); k = (np.abs(P[:, 2] - z) < dz) & (np.abs((an - a + np.pi) % (2 * np.pi) - np.pi) < da); return np.percentile(r[k], 85) if k.any() else .092


def helmet(g, m, P=None, c=(0, -.030, 1.634), tilt=.10):
    """안전모: 앞챙, 정수리 골, 내피, 옆 고리, 턱끈."""
    n0 = g.n; k0 = len(g.V); u, v = np.linspace(0, 2 * np.pi, 49)[:-1], np.linspace(0, np.pi / 2, 14); U, V_ = np.meshgrid(u, v); co, s = np.cos(U), np.sin(U); c = np.array(c)
    rx, ry = .104, .131; ridge = .0055 * np.exp(-(co / .15) ** 2) + .0035 * np.exp(-((np.abs(co) - .5) / .08) ** 2)
    Q = np.stack([rx * np.cos(V_) ** .80 * co, ry * np.cos(V_) ** .80 * s, .105 * np.sin(V_) ** .90 + ridge * np.sin(V_ * 1.5).clip(0)], -1); fr = np.clip((-s[:1] - .25) / .75, 0, 1) ** .75
    brim = Q[:1] * [1.05, 1.05, 0] + np.stack([0 * fr, -.046 * fr, -.010 - .014 * fr], -1); lip = brim - [0, 0, .005]; sheet(g, np.vstack([lip, brim, Q]), m, True, True, wrap=True, part=.5); sheet(g, Q * [.955, .955, .93], "cw_dark", True, False, wrap=True, part=.5); a = np.linspace(0, 2 * np.pi, 37)[:-1]; sheet(g, np.array([np.c_[.092 * k * np.cos(a), .118 * k * np.sin(a), np.full(36, z)] for k, z in ((1.0, -.012), (1.02, .012))]), "strap_black", True, True, wrap=True, part=.5)
    for x in (-1, 1): boxes(g, [[x * .1035, .012, .010]], (.006, .030, .018), "cw_dark", part=.5)
    cs, sn = np.cos(tilt), np.sin(tilt)
    for i in range(k0, len(g.V)): W = g.V[i]; g.V[i] = np.c_[W[:, 0], W[:, 1] * cs - W[:, 2] * sn, W[:, 1] * sn + W[:, 2] * cs] + c
    if P is not None:                                                          # 귀 앞을 지나 턱 밑으로
        for x in (-1, 1):
            t = np.linspace(0, 1, 17); a = x * (1.62 - 1.05 * t ** 1.3); z = 1.622 - .150 * t; r = np.array([_surf(P, a_, z_) for a_, z_ in zip(a, z)]); r = np.convolve(np.r_[r[0], r[0], r, r[-1], r[-1]], np.ones(5) / 5, "valid") + .0045; q = np.c_[r * np.sin(a), -.03 - r * np.cos(a), z]; f = nrm(np.gradient(q, axis=0)); n = nrm(q * [1, 1, 0] - [0, -.03, 0]); w = np.cross(f, n) * .0068; sheet(g, np.stack([q - w, q + n * .0010, q + w]), "strap_black", True, x > 0, part=.5)


def goggles(g, m="lens_dark"):
    """보안경: 얼굴을 감싸는 한 장 렌즈와 코 받침, 다리."""
    a = np.linspace(-1.28, 1.28, 33); up = 1.6000 - .005 * np.abs(a) ** 2; lo = 1.5490 + .0150 * np.exp(-(a / .16) ** 2) + .016 * np.abs(a / 1.28) ** 3; v = np.linspace(0, 1, 7)[:, None]; z = lo + (up - lo) * v; k = 1 - .10 * (2 * v - 1) ** 2 * .3; Q = np.stack([.1005 * np.sin(a) * k, -.018 - .143 * np.cos(a) * k, z], -1); sheet(g, Q, m, True, True, part=.5); sheet(g, Q * [.975, .985, 1], m, True, False, part=.5); pipe(g, Q[-1] + [0, 0, .001], .0024, "strap_black", 6, True, .5)
    for x in (-1, 1): members(g, [[x * .0960, -.062, 1.584]], [[x * .0965, -.010, 1.586]], rect(.004, .009), "strap_black", part=.5)


# 밑창의 윤곽: 굽 끝에서 앞코까지 (앞뒤 u, 반폭)
_SOLE = np.array([(-.071, 0), (-.069, .011), (-.062, .0225), (-.049, .0315), (-.030, .0362), (-.005, .0362), (.022, .0345), (.050, .0355), (.080, .0410), (.108, .0466), (.132, .0485), (.154, .0462), (.174, .0396), (.190, .0290), (.201, .0160), (.206, .0070), (.2075, 0)])


def boots(g, sx, m="boot"):
    """안전화 한 짝: 발끝에서 발목까지 단면을 이어 만든 갑피, 앞코 덧댐, 아치와 굽이 있는 두 겹 밑창, 끈."""
    f = nrm(np.array([sx * .30, -1.0, 0])); r = np.array([-f[1], f[0], 0]) * 1.0; o = np.array([sx * .172, .050, 0]); toe = lambda u: .011 * np.clip((u - .125) / .083, 0, 1) ** 2; W = lambda u, w, z: o + f * u + r * w + Z * (z + toe(u)); hw = lambda u: np.interp(u, _SOLE[:, 0], _SOLE[:, 1])
    # 단면: (앞뒤 중심 u, 높이 z, 반폭 a, 반높이 b, 기운 각°)
    R = [(.2020, .044, .0004, .0004, 90), (.200, .044, .018, .013, 90), (.191, .045, .032, .023, 90), (.165, .049, .044, .036, 90), (.145, .0515, .0475, .0395, 89), (.120, .055, .0495, .043, 88), (.080, .062, .049, .050, 82), (.040, .070, .045, .060, 70), (.008, .078, .042, .072, 50), (-.010, .098, .041, .068, 30), (-.014, .130, .041, .056, 12), (-.014, .160, .041, .051, 2), (-.014, .186, .043, .052, 0), (-.014, .188, .037, .046, 0), (-.014, .160, .036, .045, 0)]
    t = np.arange(24) / 24 * 2 * np.pi; Q = []
    for u, z, a, b, an in R:
        an = np.radians(an); q = np.c_[u + b * np.cos(t) * np.cos(an), a * np.sin(t), np.maximum(z + b * np.cos(t) * np.sin(an), .024)]; low = np.clip((.072 - q[:, 2]) / .044, 0, 1); q[:, 0] -= low * np.clip((.03 - q[:, 0]) / .055, 0, 1) * .0325      # 뒤꿈치와 옆은 밑창까지 곧게 내려온다
        lim = np.maximum(hw(q[:, 0]) - .0025, 0); w = np.abs(q[:, 1]); q[:, 1] = np.sign(q[:, 1]) * np.where(low > 0, np.minimum(w * (1 + .55 * low), np.maximum(lim, w * (1 - low))), w); Q.append(q)
    Q = np.array(Q); sheet(g, W(Q[..., :1], Q[..., 1:2], Q[..., 2:3]), m, True, sx > 0, wrap=True, part=.5)
    C = Q[:5].copy(); C[..., 1] *= 1.035; C[..., 2] = .050 + (C[..., 2] - .050) * 1.045; C[..., 0] += .0012; C = np.concatenate([C, Q[4:5] * [1, .99, .99]]); sheet(g, W(C[..., :1], C[..., 1:2], C[..., 2:3]), "boot_cap", True, sx > 0, wrap=True, part=.4)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(_SOLE, axis=0).T))]; k = np.linspace(0, s[-1], 27); u, h = np.interp(k, s, _SOLE[:, 0]), np.interp(k, s, _SOLE[:, 1]); u, h = np.r_[u, u[-2:0:-1]], np.r_[h, -h[-2:0:-1]]; n = len(u); arch = .010 * np.exp(-((u - .030) / .021) ** 2)
    def ring(d, z, k=0.0): return W((.068 + (u - .068) * (1 + d / .138))[:, None], (h * (1 + d / .046))[:, None], (z + k * arch)[:, None])
    out, mid = [ring(-.0035, .0, 1), ring(0, .003, 1), ring(0, .0125, .5), ring(-.0018, .0140), ring(-.0018, .0155)], [ring(-.0018, .0155), ring(.0004, .0165), ring(.0010, .0250), ring(-.0003, .0275), ring(-.0060, .0282)]
    sheet(g, np.array(out), "rubber", True, sx < 0, wrap=True, part=.5); sheet(g, np.array(mid), "boot_mid", True, sx < 0, wrap=True, part=.5); g.add(out[0], np.arange(n)[None, ::-1 if sx > 0 else 1], "rubber")
    for i in range(6): u, z = .078 - .017 * i, .108 + .012 * i; pipe(g, np.array([W(u + .004 * np.cos(x * 40), x, z + .006 * (1 - (x / .03) ** 2)) for x in np.linspace(-.026, .026, 7)]), .0024, "lace", 5, False)


# 각반을 찬 다리: 기본 높이 z에서 바짓가랑이의 반지름 (좌우, 앞뒤). 무릎 밑은 정강이에 붙고, 각반 위에서 한 번 부풀었다가 허벅지로 이어진다
_LEG = np.array([(.140, .0455, .0585), (.190, .0450, .0560), (.240, .0485, .0565), (.300, .0560, .0610), (.318, .0585, .0630), (.338, .0725, .0760), (.370, .0780, .0815), (.430, .0785, .0820), (.500, .0840, .0870), (.580, .0920, .0940), (.680, .1000, .1010)])
_legs = {}


def legs(name):
    """바지의 점을 두 가랑이로 나누고, 높이마다 얼마나 줄일지 한 번 계산해 둔다."""
    if not _legs:
        R = act(name)["trousers.R"]; c = lambda z, a, b: _ease(np.clip((z - a) / (b - a), 0, 1))[:, None]
        for sd, sx in ((".L", 1), (".R", -1)): k = np.flatnonzero((R[:, 0] * sx > 0) & (R[:, 2] < .68)); z = R[k, 2]; v = np.where(z < .20, .185 + (z - .155) * .33, z); b = ((z - .15) / .022).astype(int); _legs[sd] = dict(k=k, z=z, f=nrm(np.array([sx * .30, -1.0, 0])), s=((.43 - v) / .244)[:, None], w=c(z, .68, .52), low=c(z, .40, .33), up=c(z, .39, .49), a=np.interp(v, *_LEG.T[[0, 1]]), b=np.interp(v, *_LEG.T[[0, 2]]), bin=b, n=np.maximum(np.bincount(b), 1), fold=.0042 * np.exp(-((z - .375) / .042) ** 2) + .0016 * np.exp(-((z - .50) / .06) ** 2), mid=.161 + .022 * np.arange(b.max() + 1))
    return _legs


def fit(T, H, M, J, L):
    """시뮬레이션한 바짓가랑이 T를 다리에 맞춘다: 고리마다 평균 반지름만 줄이고 주름은 남긴다. 축은 엉덩이, 무릎, 안전화 목의 가운데를 잇는다."""
    for sd in (".L", ".R"):
        q = L[sd]; p = T[q["k"]]; Q = M[J["shin" + sd]]; f = Q @ q["f"]; hip, kn, an = H[J["thigh" + sd]], H[J["shin" + sd]], H[J["foot" + sd]] - f * .014 + Q[:, 2] * .101; d = nrm(an - kn); near = lambda a, b: a + np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)[:, None] * (b - a)
        c = near(kn, an) * (1 - q["up"]) + near(hip, kn) * q["up"]; r = p - c; r = r - q["low"] * (r @ d)[:, None] * d; m = np.linalg.norm(r, axis=1); u = r / np.maximum(m, 1e-6)[:, None]; ring = np.interp(q["z"], q["mid"], np.bincount(q["bin"], m) / q["n"]); e = np.clip(u @ f, -1, 1); t = np.sqrt((q["b"] * e) ** 2 + (q["a"] ** 2) * (1 - e * e))
        n = np.minimum(t, ring) + (m - ring) * (.55 - .45 * q["low"][:, 0]) + q["fold"] * np.sin(q["z"] * 150 + 1.6 * np.sin(2 * np.arctan2(u @ np.cross(d, f), e) + 1)); c = c * (1 - q["low"]) + (kn + (an - kn) * q["s"]) * q["low"]; T[q["k"]] = p * (1 - q["w"]) + (c + u * n[:, None]) * q["w"]


def gaiter(g, sx):
    """각반: 바짓단과 안전화 목을 한데 묶는 두꺼운 천. 바깥쪽에서 여미고 위아래 단은 고무줄로 조인다."""
    f = nrm(np.array([sx * .30, -1.0, 0])); r = np.array([-f[1], f[0], 0]); K, A = np.array([sx * .15, .02, .43]), np.array([sx * .172, .050, .186]) - f * .014; n = 48          # 무릎과 안전화 목의 가운데
    def ring(z, d, t, w=0.0): a, b = (np.interp(z, _LEG[:, 0], _LEG[:, i]) + d for i in (1, 2)); return K + (A - K) * min((.43 - z) / .244, 1) + Z * min(z - .186, 0) + (f * (np.cos(t) * b)[:, None] + r * (np.sin(t) * a)[:, None]) * (1 + w * np.sin(3 * t + z * 90 + sx) * np.sin(2 * t - z * 47))[:, None]
    t = np.arange(n) / n * 2 * np.pi; Z_ = [(.1535, -.0015, 0), (.1500, .0030, 0), (.1510, .0062, 0), (.1580, .0068, 0), (.1610, .0050, .010), *((z, .0052, .022) for z in np.linspace(.172, .300, 11)), (.3080, .0050, .010), (.3110, .0066, 0), (.3190, .0062, 0), (.3205, .0040, 0), (.3180, .0005, 0)]
    sheet(g, np.array([ring(z, d, t, w) for z, d, w in Z_]), "gaiter", True, True, wrap=True, part=.5); o = sx * (np.pi / 2 + .42); a = o - sx * np.linspace(0, .85, 9); h = np.linspace(.1525, .3170, 15)          # 여밈: 바깥 뒤쪽에서 앞으로 덮는 자락
    sheet(g, np.array([ring(z, .0082, a, .022) - 0 for z in h]), "gaiter", True, sx < 0, part=.7); pipe(g, np.array([ring(z, .0078, a[-1:], .022)[0] for z in h]), .0016, "strap_black", 6, True, .5)


def mask(g):
    """용접면: 굽은 앞판과 검은 유리창."""
    u, v = np.meshgrid(np.linspace(-1.2, 1.2, 19), np.linspace(-.135, .070, 9)); P = np.stack([.112 * np.sin(u), -.040 - .140 * np.cos(u) - .030 * np.clip((.02 - v) / .15, 0, 1), v + 1.555], -1); sheet(g, P, "hat_black", True, True, part=.5); sheet(g, P * [.985, 1, 1] + [0, .004, 0], "hat_black", True, False, part=.5); boxes(g, [[0, -.184, 1.578]], (.106, .012, .046), "carglass"); boxes(g, [[0, -.182, 1.578]], (.122, .010, .062), "cw_dark")


# ── 안전그네의 쇠붙이와 허리에 찬 공구. 좌표: x 옆, y 바깥, z 위 ───────────────────
def _loop(P, r, m, g, n=8): Q = np.vstack([P, P[:2]]); pipe(g, Q, r, m, n, False, .5)


def fittings(tools, kit):
    """자리마다의 부속 [(자리 번호, Geo)]: 등 D링, 가슴 버클, 허리 버클, 양 허리의 D링과 공구."""
    out = []; a = np.linspace(-.5, 1.5, 22) * np.pi; D = lambda w, h: np.c_[w * np.cos(a), 0 * a, h * np.where(np.sin(a) > 0, np.sin(a), .35 * np.sin(a))]
    g = Geo(); boxes(g, [[0, .012, 0]], (.078, .006, .092), "rubber", part=.5); _loop(D(.030, .034) @ np.array([[1, 0, 0], [0, .80, -.6], [0, .6, .80]]).T + [0, .024, -.030], .0042, "chrome", g); boxes(g, [[0, .018, .018]], (.060, .008, .014), "chrome", part=.5); out.append((0, g))
    g = Geo(); boxes(g, [[-.012, .013, 0], [.014, .013, 0]], [(.024, .007, .042), (.020, .009, .034)], "chrome", part=.5); out.append((1, g)); g = Geo(); boxes(g, [[0, .016, 0]], (.052, .009, .050), "chrome", part=.5); boxes(g, [[0, .0215, 0]], (.030, .004, .028), "cw_dark", part=.5); out.append((2, g))
    if tools:
        g = Geo(); _loop(D(.024, .026) * [1, 1, 1] @ np.array([[1, 0, 0], [0, .9, -.43], [0, .43, .9]]).T + [0, .020, -.026], .0036, "chrome", g); t = np.linspace(0, np.pi, 20)       # 죔줄: 허리에 걸어 둔 고리와 줄
        pipe(g, np.c_[-.055 + .11 * t / np.pi + .008 * np.sin(3 * t), .034 + .012 * np.sin(2 * t), -.035 - .235 * np.sin(t) ** .7], .0062, "rope_white", 8, True, .5); pipe(g, np.c_[-.050 + .10 * t / np.pi, .046 + .008 * np.sin(t), -.03 - .190 * np.sin(t) ** .7], .0062, "rope_white", 8, True, .5)
        h = np.linspace(-.35, 1.45, 20) * np.pi; pipe(g, np.c_[.058 + .021 * np.cos(h), np.full(20, .045), -.045 + .034 * np.sin(h)], .0055, "chrome", 8, True, .5); boxes(g, [[.040, .045, -.052]], (.010, .012, .060), "galv", part=.5); out.append((3, g))
        g = Geo(); s = lambda w, d, z, y0=.012: np.c_[w * np.sign(np.cos(b)) * np.abs(np.cos(b)) ** .45, y0 + d * (.5 + .5 * np.sign(np.sin(b)) * np.abs(np.sin(b)) ** .5), np.full(24, z)]; b = np.arange(24) / 24 * 2 * np.pi                      # 공구집
        sheet(g, np.array([s(.040, .032, -.170), s(.047, .046, -.155), s(.052, .056, -.08), s(.056, .060, -.022), s(.052, .056, -.022), s(.045, .045, -.09)]), "leather", True, False, wrap=True, part=.4); g.add(s(.040, .032, -.170), np.arange(24)[None, ::-1], "leather", None, .4); sheet(g, np.array([s(.026, .020, -.150, .058), s(.030, .026, -.10, .058), s(.031, .026, -.055, .058), s(.027, .022, -.055, .058)]), "leather", True, False, wrap=True, part=.6); boxes(g, [[0, .010, .004]], (.100, .006, .052), "leather", part=.4)
        for x, y, h_, r_, m_ in ((-.026, .030, .095, .0085, "#b3281d,0.4"), (-.010, .036, .085, .0085, "#b3281d,0.4"), (.016, .030, .075, .0060, "chrome"), (.030, .040, .060, .0095, "#d9a41e,0.45")): members(g, [[x, y, -.06]], [[x * 1.25, y + .008, -.022 + h_]], ngon(r_, 9), m_, smooth=True, part=.5)
        boxes(g, [[0, .084, -.095]], (.040, .012, .044), "#d9a41e,0.4", part=.5)
        out.append((4, g))
    return out


_waist = {}


def waist(name):
    """작업복 밑단의 점과, 같은 방향에 있는 바지 허리의 두 점과 비율."""
    if not _waist:
        d = act(name)
        def loops(F):
            H = np.sort(np.stack([F, np.roll(F, -1, 1)], -1), 2).reshape(-1, 2); E, c = np.unique(H, axis=0, return_counts=True); nb = {}
            for a, b in E[c == 1]: nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
            L, seen = [], set()
            for q in nb:
                l = []
                while q is not None and q not in seen: seen.add(q); l.append(q); q = next((k for k in nb[q] if k not in seen), None)
                if l: L.append(np.array(l))
            return L
        RJ, RT = d["jacket.R"], d["trousers.R"]; mid = lambda R: lambda l: abs(R[l, 0].mean()) < .05; hem = min(filter(mid(RJ), loops(d["jacket.F"])), key=lambda l: RJ[l, 2].mean()); top = max(filter(mid(RT), loops(d["trousers.F"])), key=lambda l: RT[l, 2].mean()); an = lambda R: np.arctan2(R[:, 0], .02 - R[:, 1])
        a, b = an(RJ[hem]), an(RT[top]); o = np.argsort(b); b, top = b[o], top[o]; i = np.searchsorted(b, a) % len(b); j = (i - 1) % len(b); span = (b[i] - b[j]) % (2 * np.pi); _waist.update(hem=hem, i=top[i], j=top[j], u=(((b[i] - a) % (2 * np.pi)) / span)[:, None], a=a)
        for k, x in ((3, 1), (4, -1)): _waist[k] = np.argsort(np.linalg.norm(RT - (x * .165, .02, .925), axis=1))[:14]
    return _waist


def _smooth(level):
    """옷 주름을 한 번 더 나누는 노드. SUBSURF 모디파이어와 결과는 같지만 계산이 끝나면 메모리를 돌려준다(한 사람에 약 0.2GB)."""
    name = f"cloth_{level}"; ng = bpy.data.node_groups.get(name)
    if ng: return ng
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree"); [ng.interface.new_socket("Geometry", in_out=k, socket_type="NodeSocketGeometry") for k in ("INPUT", "OUTPUT")]
    a, n, b = (ng.nodes.new(k) for k in ("NodeGroupInput", "GeometryNodeSubdivisionSurface", "NodeGroupOutput")); n.inputs["Level"].default_value = level; n.inputs["Quality"].default_value = 1; n.inputs["Boundary Smooth"].default_value = "Keep Corners"          # 한 번만 나누므로 Quality 1과 3의 결과가 같고, 메모리는 넷 중 하나다
    ng.links.new(a.outputs[0], n.inputs["Mesh"]); ng.links.new(n.outputs[0], b.inputs[0]); return ng


class Worker:
    """한 사람. play(t)로 동작의 t초를 보인다. at·yaw는 발밑 위치와 바라보는 방향(0 = −Y)."""
    def __init__(s, name, at=(0, 0, 0), yaw=0.0, vest="vest_lime", hat="hat_white", jacket="work_navy", trousers="work_grey", scale=1.045, weld=False, glasses="lens_dark", tools=True, parent=None, detail=1, t0=0.0, glove="glove_red", coll=None, grip="auto", kit=0):
        d = s.d = act(name); g = Geo(); s.J = d["J"]; s.t0 = t0; mats = dict(jacket=jacket, trousers=trousers, vest=vest, harness="harness" if vest else None, head="skin", scarf="scarf", glove=glove); s.cl, s.fx, R, C = [], [], [], []; s.rho = GRIP.get(name, (None, None)) if isinstance(grip, str) else grip
        for k in CLOTH:
            if mats[k]: s.cl.append((g.n, len(d[k + ".R"]), k)); g.add(d[k + ".R"], d[k + ".F"], mats[k], None, .3, True); R.append(d[k + ".R"]); C.append(d.get(k + ".cut", np.ones(len(d[k + ".R"]))))
        if vest:
            for site, q in fittings(tools, kit): q.V = [v - [0, {3: .002, 4: .011}.get(site, 0), 0] for v in q.V]; a = g.n; g.merge(q); v = np.concatenate(g.V)[a:]; s.fx.append((a, len(v), site, v)); R.append(v); C.append(np.ones(len(v)))
        s.w, s.leg = waist(name), legs(name); s.at = {k: a for a, n, k in s.cl}; h = len(s.w["hem"]); s.tuck = g.n; F = np.arange(6 * h).reshape(6, h); F = np.stack([F[:-1], F[1:], np.roll(F[1:], -1, 1), np.roll(F[:-1], -1, 1)], -1).reshape(-1, 4); p = d["trousers.R"][s.w["i"]] - [0, 0, .06]; q = d["jacket.R"][s.w["hem"]]; k = np.linspace(0, 1, 6)[:, None, None]; v = (q * (1 - k) + p * k).reshape(-1, 3); g.add(v, F, jacket, None, .3, True); R.append(v); C.append(np.ones(len(v)))      # 바지 속으로 들어가는 작업복 자락
        V, W, B = [], [], []; n0 = g.n; s.sk = {}
        for k in SKIN: s.sk[k] = slice(g.n, g.n + len(d[k + ".R"])); v = d[k + ".R"] if k != "glove" else curl(d["glove.R"], s.rho); g.add(v, d[k + ".F"], mats[k], None, .3, True); V.append(v); W.append(d[k + ".W"]); B.append(d[k + ".B"].astype(int)); R.append(d[k + ".R"]); C.append(np.ones(len(v)))
        def fixed(make, w):
            a = g.n; make(); v = np.concatenate(g.V)[a:]; ww, bb = w(v); V.append(v); W.append(ww); B.append(bb); R.append(v); C.append(np.ones(len(v)))
        one = lambda b: lambda v: (np.tile([1.0, 0, 0, 0], (len(v), 1)), np.tile([s.J[b], 0, 0, 0], (len(v), 1))); face = np.vstack([d["head.R"], d["scarf.R"]])
        if hat: fixed(lambda: helmet(g, hat, face), one("head"))
        if weld: fixed(lambda: mask(g), one("head"))
        elif glasses: fixed(lambda: goggles(g, glasses if isinstance(glasses, str) else "lens_dark"), one("head"))
        for sd, sx in ((".L", 1), (".R", -1)): fixed(lambda: (boots(g, sx), gaiter(g, sx)), lambda v: (lambda k: (np.c_[1 - k, k, 0 * k, 0 * k], np.tile([s.J["foot" + sd], s.J["shin" + sd], 0, 0], (len(v), 1))))(np.clip((v[:, 2] - .10) / .09, 0, 1)))
        s.n0 = n0; s.V, s.W, s.B = np.concatenate(V), np.vstack(W), np.vstack(B); s.o = g.obj("worker", coll); s.N = g.n; at_ = s.o.data.attributes; a = at_.new("rest", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", np.vstack(R).astype(np.float32).ravel()); a = at_.new("cut", "FLOAT", "POINT"); a.data.foreach_set("value", np.concatenate(C).astype(np.float32))
        if detail: s.o.modifiers.new("sub", "NODES").node_group = _smooth(detail)
        s.o.location = at; s.o.rotation_euler[2] = yaw; s.o.scale = (scale,) * 3; s.scale = scale
        if parent: s.o.parent = parent
        s.play(0.0)

    def _at(s, t):
        d = s.d; k = len(d["joint"]); x = (t + s.t0) * float(d["fps"])
        if d["loop"]: x %= k; i = int(x); return i, (i + 1) % k, x - i
        p = 2 * (k - 1); x = x % p; x = p - x if x > k - 1 else x; i = min(int(x), k - 2); return i, i + 1, x - i              # 반복하지 않는 동작은 왔다 갔다

    def frame(s, t):
        """그 순간의 관절 위치와 회전."""
        i, j, u = s._at(t); d = s.d; return d["joint"][i] * (1 - u) + d["joint"][j] * u, d["rot"][i] * (1 - u) + d["rot"][j] * u

    def play(s, t):
        i, j, u = s._at(t); d = s.d; out = np.empty((s.N, 3)); H, Rm = s.frame(t); s.H, s.Rm = H, Rm
        for a, n, k in s.cl: q = d[k + ".Q"]; out[a:a + n] = (q[i] * (1 - u) + q[j] * u) / 65535 * (d[k + ".hi"] - d[k + ".lo"]) + d[k + ".lo"]
        fit(out[s.at["trousers"]:], H, Rm, s.J, s.leg); w, T_, M = s.w, out[s.at["trousers"]:], Rm[s.J["pelvis"]]; A, B = out[s.at["jacket"]:][w["hem"]], T_[w["i"]] * (1 - w["u"]) + T_[w["j"]] * w["u"]; r_ = B - B.mean(0); r_ = nrm(r_ - np.outer(r_ @ M[:, 2], M[:, 2])); B = B - r_ * .015 - M[:, 2] * .06; k = np.linspace(0, 1, 6)[:, None, None]; out[s.tuck:s.tuck + 6 * len(A)] = (A * (1 - k) + B * k + r_ * np.sin(np.pi * k) * (.004 + .0035 * np.sin(w["a"] * 9 + 1)[:, None])).reshape(-1, 3)
        for a, n, k, v in s.fx:                                                # 허리의 연장은 골반을 따라, 나머지 쇠붙이는 조끼를 따라
            q = d["site"][i, k] * (1 - u) + d["site"][j, k] * u if k < 3 else np.vstack([T_[w[k]].mean(0), M[:, 1] * (-1 if k == 3 else 1), M[:, 0] * (1 if k == 3 else -1), M[:, 2]]); out[a:a + n] = q[0] + v @ q[1:]
        v = np.zeros_like(s.V); r = d["rest"]
        for k in range(4):
            w = s.W[:, k]; m = w > 0
            if m.any(): b = s.B[m, k]; v[m] += w[m, None] * (np.einsum("nij,nj->ni", Rm[b], s.V[m] - r[b]) + H[b])
        out[s.n0:] = v; s.P = out; return s._put(out)

    def _put(s, P): s.o.data.vertices.foreach_set("co", P.astype(np.float32).ravel()); s.o.data.update(); return s

    def lean(s, d):
        """발은 두고 몸만 앞으로 기울인다. d는 가슴 높이에서 나아가는 거리(m)."""
        P = s.P.copy(); P[:, 1] -= d / s.scale * np.clip((P[:, 2] - .08) / 1.2, 0, 1.4); return s._put(P)

    def world(s, p):
        """기본 배율의 몸 좌표 → 부모 좌표."""
        p = np.asarray(p, float) * s.scale; c, q = np.cos(s.o.rotation_euler[2]), np.sin(s.o.rotation_euler[2]); return np.stack([p[..., 0] * c - p[..., 1] * q, p[..., 0] * q + p[..., 1] * c, p[..., 2]], -1) + np.array(s.o.location)

    def palm(s, side="R"):
        """감아쥔 손 안: (가운데, 손가락 쪽, 엄지 쪽, 손바닥 쪽). 손잡이의 축은 엄지 쪽을 향한다."""
        sx = 1 if side == "L" else -1; r = s.rho[side == "R"]; r = .03 if r is None else r; p = (_K + _D * .004 + _T * .002 + _N * (.011 + r)) * (sx, 1, 1); i = s.J["fing." + side]; R = s.Rm[i]; q = R @ (p - s.d["rest"][i]) + s.H[i]; c, n = np.cos(s.o.rotation_euler[2]), np.sin(s.o.rotation_euler[2]); Y = np.array([[c, -n, 0], [n, c, 0], [0, 0, 1.0]]); return (s.world(q), *(nrm(Y @ R @ (v * (sx, 1, 1))) for v in (_D, _T, _N)))

    def grip(s, side="R", k=.5, out=0.0):
        """쥔 것이 놓일 자리 (이 사람의 부모 좌표). 감아쥔 손은 그 한가운데, 편 손은 손목 0 → 손가락 시작 1의 k."""
        if s.rho[side == "R"]: return s.palm(side)[0]
        a, b = s.H[s.J["hand." + side]], s.H[s.J["fing." + side]]; return s.world(a * (1 - k) + b * k)


def sources(acts=("walk", "watch", "point", "tie", "carry", "signal"), phases=2):
    """멀리 보이는 작업자의 원본: 동작마다 몇 순간을 굳힌 것."""
    src = []; V = ("vest_lime", "vest_orange", "vest_lime"); H = ("hat_white", "hat_yellow", "hat_white", "hat_blue", "hat_red")
    for i, p in enumerate(acts):
        for j in range(phases): k = i * phases + j; w = Worker(p, vest=V[k % 3], hat=H[k % 5], jacket=("work_navy", "work_grey", "work_khaki")[k % 3], detail=0, t0=.55 * j + .2 * i); bpy.context.scene.collection.objects.unlink(w.o); w.o.location = (0, 0, 0); src.append(w.o)
    return src


def crowd(name, M, seed=5, **k):
    src = sources(**k); return scatter(name, src, M, pick=np.random.default_rng(seed).integers(0, len(src), len(M)))


steady(globals())
