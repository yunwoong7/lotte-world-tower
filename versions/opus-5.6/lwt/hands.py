"""가까이서 찍는 컷의 뼈대: 탑 좌표의 부모, 물건 놓기, 사람 세우기, 구명줄, 연기. 작업등·가스통·체인블록·이동식 비계 같은 큰 도구도 여기에 있다."""
import math
import bpy
import numpy as np
from . import crew, gear, looks, site, spec as T, world
from .kit import Geo, Z, aim, boxes, hsec, members, nrm, pipe, rect, revolve, tubes, xf, yaw, steady


class Stage:
    """층 하나의 무대. 원점은 그 층 바닥, 축은 탑 좌표."""
    def __init__(s, z): s.e = site.root(); s.e.location[2] = s.z = z; s.men, s.lines, s.up = [], [], []

    def add(s, o, loc=None, a=None, dz=0.0):
        if o is None: return None
        o.parent = s.e
        if loc is not None: o.location = loc
        if dz: o.location[2] += dz
        if a is not None: o.rotation_euler[2] = a
        return o

    def lift(s, g, name):
        """건물 높이로 만든 부재를 이 층의 좌표로 내린다. 딛고 선 바닥판(slab)의 윗면은 10 mm 높여 사람과 물건이 뜨지 않게 한다."""
        return s.add(g.obj(name), dz=-s.z + (.010 if name == "slab" else 0))

    def man(s, act, x, y, a, t0=0.0, z=.012, anchor=None, vel=None, slack=.35, warp=None, **k):
        """사람 하나. anchor: 구명줄을 거는 점, vel: 걷는 속도, warp: 동작의 시간을 바꾸는 함수."""
        w = crew.Worker(act, (x, y, z), a, parent=s.e, detail=k.pop("detail", 1), **k); s.men.append((w, t0, None if vel is None else (np.array([x, y, z], float), np.array(vel, float)), warp))
        if anchor is not None: s.lines.append((w, gear.Line(26, .0065, "rope_white", s.e, 7, "lanyard"), np.array(anchor, float), slack))
        return w

    def play(s, t):
        for w, o, v, f in s.men:
            w.play(f(t) if f else t + o)
            if v is not None: w.o.location = v[0] + v[1] * t
        for w, l, an, sl in s.lines: l.set(gear.lifeline(w, an, sl))

    def C(s, p): p = np.asarray(p, float); return np.r_[T.true(p[:2]), p[2] + s.z]          # 탑 좌표 → 세계 좌표

    def lamp(s, *a, **k): o = world.lamp(*a, **k); o.parent = s.e; return o

    def scatter(s, L):
        """[(만드는 함수, x, y, 돌림)…]을 바닥에 놓는다."""
        for f, x, y, a in L: s.add(f().obj(f.__name__), (x, y, .012), a)


def tip(o, p):
    """물건 좌표의 점 p가 지금 놓인 자리(부모 좌표)."""
    M = np.array(o.matrix_basis); return M[:3, :3] @ np.asarray(p, float) + M[:3, 3]


# ── 큰 도구 ───────────────────────────────────────────────────────────────
def tripod(h=2.1):
    """삼각대에 올린 LED 작업등 두 개. −y를 비춘다. 불빛의 자리는 (±.24, −.10, h)."""
    g = Geo(); tubes(g, [[0, 0, .45]], [[0, 0, h - .1]], .017, "crane_yellow", 12); tubes(g, [[0, 0, .95]] * 3, [[.62 * math.cos(a), .62 * math.sin(a), .008] for a in (.5, 2.6, 4.7)], .013, "crane_yellow", 10); F = np.array([[.625 * math.cos(a), .625 * math.sin(a), 0] for a in (.5, 2.6, 4.7)]); tubes(g, F + [0, 0, -.012], F + [0, 0, .026], .021, "rubber", 12); tubes(g, [[0, 0, .50]] * 3, [[.36 * math.cos(a), .36 * math.sin(a), .42] for a in (.5, 2.6, 4.7)], .008, "crane_yellow", 8); tubes(g, [[-.36, 0, h - .1]], [[.36, 0, h - .1]], .014, "crane_yellow", 10)
    for x in (-.24, .24): boxes(g, [[x, -.045, h]], (.30, .07, .24), "#1f2124,0.5"); boxes(g, [[x, -.083, h]], (.26, .006, .20), "flood_face"); boxes(g, [[x + .035 * i, .005, h] for i in range(-3, 4)], (.006, .05, .20), "#2b2d30,0.5")
    return g


def bottles():
    """손수레에 세운 산소(초록)와 아세틸렌(노랑), 압력계와 두 줄 호스."""
    g = Geo()
    for x, r, h, m in ((-.14, .115, 1.42, "#2f7a45,0.4"), (.15, .125, 1.12, "#d2a21c,0.4")): revolve(g, [(0, .06), (r, .06), (r, h - .22), (r * .8, h - .08), (.045, h), (.045, h + .10), (0, h + .10)], xf([[x, 0, 0]])[0], m, 28); boxes(g, [[x, 0, h + .12]], (.05, .05, .06), "chrome"); revolve(g, [(0, 0), (.032, 0), (.032, .025), (0, .025)], xf([[x + .05, -.05, h + .15]], aim([[0, -1.0, 0]]))[0], "#e8e8e4,0.3", 16)
    for x in (-.30, .30): tubes(g, [[x, .17, .05]], [[x, .17, 1.25]], .013, "crane_grey", 10); revolve(g, [(0, -.03), (.13, -.03), (.14, 0), (.13, .03), (0, .03)], xf([[x * 1.1, .19, .14]], aim([[1.0, 0, 0]]))[0], "rubber", 22)
    boxes(g, [[0, .05, .04]], (.62, .36, .02), "crane_grey"); [tubes(g, [[-.30, .17, z]], [[.30, .17, z]], .011, "crane_grey", 8) for z in (.35, .85, 1.25)]; pipe(g, [[-.31, -.13, .72], [0, -.15, .70], [.31, -.13, .72]], .006, "chrome", 6); return g


def chainblock(a, b, seed=0):
    """체인블록: 위의 몸통, 부하 사슬, 늘어진 손사슬, 아래 갈고리."""
    a, b = np.asarray(a, float), np.asarray(b, float); d = nrm(b - a); L = np.linalg.norm(b - a); g = Geo(); s = nrm(np.cross(d, [.3, 1.0, .1])); R = np.stack([s, np.cross(d, s), d], -1); revolve(g, [(0, -.07), (.105, -.065), (.12, -.03), (.12, .05), (.10, .075), (0, .08)], xf([a + d * .22], aim(s[None]))[0], "#c9541a,0.4", 26); pipe(g, [a, a + d * .05 + s * .02, a + d * .12], .012, "chrome", 8)
    n = int((L - .45) / .045); k = np.arange(n); P = a + d * (.34 + .045 * k)[:, None]; e = np.where((k % 2)[:, None] == 0, s, np.cross(d, s)); boxes(g, P + e * .010, (.007, .007, .040), "galv", np.broadcast_to(R, (n, 3, 3))); boxes(g, P - e * .010, (.007, .007, .040), "galv", np.broadcast_to(R, (n, 3, 3)))
    t = np.linspace(0, 1, 40)[:, None]; q = np.random.default_rng(seed); w = min(1.6, L * .6); H = a + d * .22 + s * .11 + np.c_[.05 * np.sin(t * 5 + q.random() * 6), .05 * np.cos(t * 4), -w * np.sin(t * np.pi) ** .55]; H += (t - .5) * .12 * R[:, 1]; pipe(g, H, .006, "galv", 5, False); u = np.linspace(-.3, 1.3, 16) * np.pi; pipe(g, b - d * .08 + s * (.045 * np.cos(u))[:, None] + d * (.045 * np.sin(u))[:, None], np.linspace(.010, .016, 16), "crane_grey", 8); boxes(g, [b - d * .13], (.05, .05, .07), "#c9541a,0.4", R[None]); return g


def scaffold(w=1.8, d=.9, h=1.9, bays=1):
    """바퀴 달린 이동식 비계: 틀, 가새, 발판, 난간."""
    g = Geo()
    for x in (-w / 2, w / 2):
        for y in (-d / 2, d / 2): tubes(g, [[x, y, .16]], [[x, y, h * bays + 1.05]], .021, "galv", 12); revolve(g, [(0, -.02), (.07, -.02), (.075, 0), (.07, .02), (0, .02)], xf([[x, y, .076]], aim([[0, 1.0, 0]]))[0], "rubber", 18); boxes(g, [[x, y, .14]], (.06, .05, .06), "crane_yellow")
        for z in np.arange(.35, h * bays + 1.1, .38): tubes(g, [[x, -d / 2, z]], [[x, d / 2, z]], .016, "galv", 10)
    for b in range(bays):
        for y in (-d / 2, d / 2): tubes(g, [[-w / 2, y, h * b + .35], [w / 2, y, h * b + .35]], [[w / 2, y, h * (b + 1) - .1], [-w / 2, y, h * (b + 1) - .1]], .012, "galv", 8)
        for y in (-.22, .22): boxes(g, [[0, y, h * (b + 1)]], (w - .02, .40, .045), "deck_galv")
    for z in (h * bays + .5, h * bays + 1.0):
        for y in (-d / 2, d / 2): tubes(g, [[-w / 2, y, z]], [[w / 2, y, z]], .017, "galv", 10)
    return g


class Fume:
    """용접 연기: 카메라를 보는 얇은 판이 차례로 피어올라 흩어진다. 밝기는 아크가 정한다."""
    def __init__(s, S, eye, n=12, rise=.55, size=.55, seed=1, drift=(.10, .04)):
        s.S, s.eye, s.n, s.rise, s.size, s.dr = S, np.asarray(eye, float), n, rise, size, drift; s.r = np.random.default_rng(seed).random((n, 4)); s.o = None

    def at(s, t, src, glow, tint=(.62, .74, 1.0), k=.20):
        g = Geo(); src = np.asarray(src, float)
        for i in range(s.n):
            u = (t * .42 + i / s.n + .05 * s.r[i, 0]) % 1.0; z = s.rise * 4.0 * u ** .85; c = src + np.array([s.dr[0] * 6 * u ** 1.4 + .16 * u * math.sin(3 * u + 6 * s.r[i, 1]), s.dr[1] * 6 * u ** 1.4 + .16 * u * math.cos(3 * u + 6 * s.r[i, 2]), z]); w = s.size * (.22 + 1.5 * u); f = nrm(s.eye - c); a = nrm(np.cross(Z, f)); b = np.cross(f, a); q = 6.28 * s.r[i, 3] + u; a, b = a * math.cos(q) + b * math.sin(q), b * math.cos(q) - a * math.sin(q); g.add([c - a * w - b * w, c + a * w - b * w, c + a * w + b * w, c - a * w + b * w], np.array([[0, 1, 2, 3]]), "fume", [(0, 0), (1, 0), (1, 1), (0, 1)], min(u * 9, 1) * (1 - u) ** 1.3)
        me = g.mesh("fume"); looks.turn("fume_c", tuple(np.array(tint) * glow)); looks.turn("fume", k)
        if s.o is None: s.o = bpy.data.objects.new("fume", me); bpy.context.scene.collection.objects.link(s.o); s.o.parent = s.S.e; s.o.visible_shadow = s.o.visible_diffuse = False
        else: m = s.o.data; s.o.data = me; bpy.data.meshes.remove(m)


steady(globals())
