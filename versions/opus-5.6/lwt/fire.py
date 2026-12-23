"""불꽃. 2017년 4월 2일 개장 전야의 불꽃처럼 탑의 층마다 바깥으로 쏘고, 하늘에서 터진다. 불티 하나하나를 저항이 있는 포물선으로 계산해 선으로 세운다."""
import math
import bpy
import numpy as np
from . import looks, spec as T, world
from .kit import Geo, Z, nrm

G = np.array([0, 0, -9.8])


def _path(p, v, tau, k):
    """공기저항 k를 받는 불티의 위치."""
    e = (1 - np.exp(-k * tau)) / k; return p + v * e[..., None] + G / k * (tau - e)[..., None]


class Shell:
    """불티 n개. p·v: (n,3) 처음 위치와 속도, life: 불티의 수명, tail: 꼬리의 길이(초), size: 굵기(m)."""
    def __init__(s, t0, p, v, color, life=2.2, tail=.28, k=1.3, size=.20, power=1.0, fade=1.6, twinkle=0.0, seed=0):
        s.t0, s.v = t0, np.atleast_2d(np.asarray(v, float)); s.p = np.broadcast_to(np.asarray(p, float), s.v.shape); s.c, s.tail, s.k, s.size, s.power, s.fade, s.tw = color, tail, k, size, power, fade, twinkle; r = np.random.default_rng(seed); s.life = life * r.uniform(.8, 1.08, len(s.v)); s.ph = r.random(len(s.v))

    def light(s, t):
        """이 껍질이 내는 빛의 세기와 중심."""
        u = t - s.t0
        if u <= 0 or u > s.life.max(): return 0.0, None
        f = np.clip(1 - u / s.life, 0, 1) ** s.fade; return float(f.sum()) * s.power, _path(s.p, s.v, np.full(len(s.v), u), s.k).mean(0)

    def draw(s, g, t, eye, m=5):
        u = t - s.t0
        if u <= 0 or u > s.life.max(): return
        a = u < s.life; n = int(a.sum())
        if not n: return
        p, v, L = s.p[a], s.v[a], s.life[a]; tt = np.clip(u - s.tail * np.linspace(1, 0, m)[None] * np.minimum(1, .25 + u / .5), 0, None); tt = np.broadcast_to(tt, (n, m)); X = np.stack([_path(p, v, tt[:, i], s.k) for i in range(m)], 1)
        d = X[:, -1] - X[:, 0] + 1e-6; w = nrm(np.cross(d, eye - X[:, -1])); r = s.size * np.linspace(.25, 1, m); A = X + w[:, None] * r[:, None]; B = X - w[:, None] * r[:, None]; V = np.concatenate([A, B], 1).reshape(-1, 3); i = np.arange(m - 1)
        F = (np.stack([i, i + 1, i + 1 + m, i + m], -1)[None] + (np.arange(n) * 2 * m)[:, None, None]).reshape(-1, 4); f = np.clip(1 - u / L, 0, 1) ** s.fade * s.power
        if s.tw: f = f * (1 - s.tw + s.tw * 2 * ((np.floor((u + s.ph[a]) * 14) * 7.77 + s.ph[a] * 91) % 1.0))
        g.add(V, F, "spark:" + s.c, None, (f[:, None] * np.linspace(.12, 1, m - 1)).ravel())


def sphere(n, r):
    i = np.arange(n) + .5; z = 1 - 2 * i / n; a = i * 2.39996 + r.random() * 6; q = np.sqrt(1 - z * z); return np.c_[q * np.cos(a), q * np.sin(a), z]


class Show:
    def __init__(s, shells, eye, lights=14):
        s.sh, s.eye = shells, np.asarray(eye, float); s.o = None; s.l = [world.lamp("POINT", (0, 0, -999), 0, "#ffffff", 6.0, name=f"burst{i}") for i in range(lights)]; s.smoke = None

    def at(s, t):
        g = Geo(); [q.draw(g, t, s.eye) for q in s.sh]; old = s.o
        if g.V:
            me = g.mesh("sparks")
            if s.o is None: s.o = bpy.data.objects.new("sparks", me); bpy.context.scene.collection.objects.link(s.o); s.o.visible_shadow = False
            else: k = s.o.data; s.o.data = me; bpy.data.meshes.remove(k)
        if s.o: s.o.hide_render = not g.V
        L = sorted(((e, c, q) for q in s.sh for e, c in (q.light(t),) if e > .5), key=lambda x: -x[0])[:len(s.l)]
        for i, o in enumerate(s.l):
            if i < len(L): e, c, q = L[i]; o.location = c; o.data.energy = e * 5200; o.data.color = looks.srgb(q.c.split(",")[0])[:3]
            else: o.data.energy = 0.0
        return s


GOLD, SILV, RED, BLUE, GREEN, VIOL = "#ffb657", "#fff0dc", "#ff4a36", "#5c8cff", "#6dff9a", "#c77dff"


def opening(t0, seed=11):
    """개장 불꽃의 짧은 재구성: 이음선을 따라 치솟는 금빛 → 층마다 바깥으로 쏘는 나선 → 하늘에서 터지는 꽃 → 정상의 버드나무."""
    r = np.random.default_rng(seed); S = []; rot = lambda q: T.true(q)
    def ring(z, t, n, sp, el, c, **k):
        a = np.linspace(0, 2 * np.pi, n, endpoint=False) + r.random() * .3; w = float(T.width(z)) / 2 * .96 if z < 500 else 9.0; d = np.c_[np.cos(a), np.sin(a)]; p = np.c_[d * w, np.full(n, z)]; v = np.c_[d * math.cos(math.radians(el)), np.full(n, math.sin(math.radians(el)))] * sp * r.uniform(.93, 1.07, (n, 1)); S.append(Shell(t, p, v, c, seed=int(r.integers(1e6)), **k)); return p, v
    # 층마다 바깥으로: 나선을 그리며 올라간다
    Zs = [T.level(n) for n in (44, 52, 60, 68, 76, 84, 92, 100, 107, 114, 121)]
    for lap in range(2):
        for i, z in enumerate(Zs):
            for j in range(6):
                t = t0 + .25 + lap * 2.05 + i * .11 + j * .05; a = i * .52 + j * np.pi / 3 + lap; w = float(T.width(z)) / 2 * .95; m = 16; th = a + r.normal(0, .06, m); el = np.radians(r.uniform(24, 58, m)); sp = r.uniform(38, 58, m); v = np.c_[np.cos(th) * np.cos(el), np.sin(th) * np.cos(el), np.sin(el)] * sp[:, None]
                S.append(Shell(t, [math.cos(a) * w, math.sin(a) * w, z], v, (GOLD, SILV)[lap] if (i + j) % 5 else (RED, BLUE)[lap], life=1.9, tail=.42, k=1.15, size=.17, power=.8, seed=int(r.integers(1e6))))
    # 하늘에서 터지는 꽃
    C = [GOLD, RED, SILV, BLUE, VIOL, GREEN, GOLD, SILV, RED, GOLD]
    for i in range(26):
        t = t0 + 1.5 + i * .165 + r.normal(0, .05); a = r.random() * 6.28; d = r.uniform(62, 135); z = r.uniform(290, 640) if i % 4 else r.uniform(560, 690); c = np.array([math.cos(a) * d, math.sin(a) * d, z]); n = int(r.integers(110, 190)); u = sphere(n, r); sp = r.uniform(44, 64); col = C[i % 10]
        S.append(Shell(t, c, u * sp * r.uniform(.94, 1.04, (n, 1)), col, life=r.uniform(1.7, 2.5), tail=.30, k=1.45, size=.20, power=1.0, seed=i, twinkle=.35 if i % 3 == 0 else 0))
        if i % 2: S.append(Shell(t, c, sphere(60, r) * sp * .52, C[(i + 3) % 10], life=1.6, tail=.2, k=1.5, size=.18, power=.9, seed=i + 500))
        S.append(Shell(t - .02, c, sphere(24, r) * 26, SILV, life=.13, tail=.05, size=.42, power=5.0, fade=1.0, seed=i + 900))
        S.append(Shell(t - 1.15, [math.cos(a) * 18, math.sin(a) * 18, min(z - 120, 480)], ((c - np.array([math.cos(a) * 18, math.sin(a) * 18, min(z - 120, 480)])) / .62 + [0, 0, 5.6])[None], GOLD, life=1.25, tail=.3, k=.75, size=.22, power=1.2, fade=.4, seed=i + 1300))
    # 정상의 버드나무: 두 번, 두 번째가 가장 크다
    for t, n, sp, L in ((t0 + 2.3, 190, 52, 2.6), (t0 + 4.65, 330, 72, 4.2), (t0 + 4.85, 220, 50, 3.8)):
        a = r.random(n) * 6.28; el = np.radians(r.uniform(22, 88, n)); v = np.c_[np.cos(a) * np.cos(el), np.sin(a) * np.cos(el), np.sin(el)] * (sp * r.uniform(.6, 1.06, n))[:, None]; S.append(Shell(t, [0, 0, 556], v, GOLD, life=L, tail=.75, k=.95, size=.18, power=1.15, fade=1.2, seed=n, twinkle=.3))
    for s_ in S: s_.p, s_.v = np.c_[rot(s_.p[:, :2]), s_.p[:, 2]], np.c_[rot(s_.v[:, :2]), s_.v[:, 2]]
    return S


class Smoke:
    """불꽃 뒤에 남는 연기: 카메라를 보는 얇은 판에 잡음으로 짙기를 그리고, 불꽃의 밝기만큼 물든다."""
    def __init__(s, eye, n=34, seed=5):
        r = np.random.default_rng(seed); eye = np.asarray(eye, float); g = Geo(); s.o = None
        for i in range(n):
            a = r.random() * 6.28; d = r.uniform(20, 150); z = r.uniform(230, 660); c = np.array([math.cos(a) * d, math.sin(a) * d, z]); f = nrm(eye - c); u = nrm(np.cross(Z, f)); v = np.cross(f, u); w = r.uniform(55, 120); h = w * r.uniform(.5, .8); g.add([c - u * w - v * h, c + u * w - v * h, c + u * w + v * h, c - u * w + v * h], np.array([[0, 1, 2, 3]]), "smoke", [(0, 0), (1, 0), (1, 1), (0, 1)], r.random())
        s.o = g.obj("smoke"); s.o.visible_shadow = False
