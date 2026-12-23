"""손에 쥐는 것과 발밑에 놓인 것. 임팩트 렌치, 진동기, 결속 갈고리, 무전기, 종이컵, 용접 토치, 늘어지는 줄과 호스, 용접 불티, 작업장의 잡동사니."""
import math
import bpy
import numpy as np
from mathutils import Matrix
from . import looks
from .kit import Geo, Z, aim, boxes, hsec, members, ngon, nrm, pipe, plate, rect, revolve, rng, sheet, tubes, xf, yaw, steady


# ── 손에 붙이기 ───────────────────────────────────────────────────────────
def facing(w):
    """작업자의 (앞, 왼쪽, 위) 단위 벡터. 부모 좌표."""
    a = w.o.rotation_euler[2]; return np.array([math.sin(a), -math.cos(a), 0]), np.array([math.cos(a), math.sin(a), 0]), Z


def place(o, p, x, y, z): o.matrix_local = Matrix([[x[0], y[0], z[0], p[0]], [x[1], y[1], z[1], p[1]], [x[2], y[2], z[2], p[2]], [0, 0, 0, 1]])


def hold(o, w, side="R", pitch=0.0, k=.7, off=(0, 0, 0), yaw_=0.0):
    """공구 o를 손에 쥐인다. 공구 좌표: +x 앞, +y 왼쪽, +z 위, 원점이 손잡이."""
    f, l, u = facing(w); c, s = math.cos(pitch), math.sin(pitch); cy, sy = math.cos(yaw_), math.sin(yaw_); f2 = f * cy + l * sy; l2 = l * cy - f * sy; x = f2 * c + u * s; z = u * c - f2 * s; place(o, w.grip(side, k) + f * off[0] + l * off[1] + u * off[2], x, l2, z)


def grasp(o, w, side="R", at=(0, 0, 0), aim=None, roll=0.0):
    """감아쥔 손 안에 공구를 쥐인다. 공구 좌표: 손잡이의 축이 z(엄지 쪽), 앞이 x. at: 손바닥 가운데에 올 공구의 점. aim: 앞이 향할 쪽(없으면 손가락 뿌리가 향하는 쪽)."""
    p, d, t, n = w.palm(side); x = np.asarray(d if aim is None else aim, float); x = nrm(x - t * (x @ t)); y = np.cross(t, x); c, s = math.cos(roll), math.sin(roll); x, y = x * c + y * s, y * c - x * s; at = np.asarray(at, float); place(o, p - x * at[0] - y * at[1] - t * at[2], x, y, t); return o


def both(o, w, a, b, up=Z):
    """두 손으로 드는 공구: 공구의 점 a가 오른손, b가 왼손 안에 오도록 놓는다. up은 공구의 z가 따를 쪽."""
    P, Q = w.palm("R")[0], w.palm("L")[0]; a, b = np.asarray(a, float), np.asarray(b, float); f = lambda u, v: (lambda e: np.stack([e, nrm(np.cross(v, e)), np.cross(e, nrm(np.cross(v, e)))], -1))(nrm(u)); R = f(Q - P, np.asarray(up, float)) @ f(b - a, Z).T; m = (P + Q) / 2 - R @ ((a + b) / 2); place(o, m, R[:, 0], R[:, 1], R[:, 2]); return m, R


def stick(o, w, bone="head"):
    """뼈에 붙인 채 함께 움직인다(기본 자세의 좌표로 만든 물체)."""
    i = w.J[bone]; R = w.Rm[i]; h = w.H[i] - R @ w.d["rest"][i]; a = w.o.rotation_euler[2]; c, s = math.cos(a), math.sin(a); Q = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]) @ R * w.scale; t = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]) @ h * w.scale + np.array(w.o.location); place(o, t, Q[:, 0], Q[:, 1], Q[:, 2])


# ── 공구 ──────────────────────────────────────────────────────────────────
WR, WL, SOCKET = (-.006, 0, -.045), (.158, .150, .018), np.array([.312, 0, .055])          # 렌치를 쥐는 두 자리와 소켓 끝


def wrench(m="#c8281e,0.38"):
    """전동 전단 렌치: 권총 손잡이와 방아쇠, 굵은 몸통, 앞의 소켓, 왼손이 잡는 옆 손잡이, 전선."""
    g = Geo(); z = .055; M = lambda x: xf([[x, 0, z]], aim([[1.0, 0, 0]]))[0]
    revolve(g, [(0, -.12), (.042, -.118), (.050, -.105), (.053, -.05), (.055, .02), (.055, .07), (.050, .085), (.050, .11)], M(0), m, 32); revolve(g, [(.050, .11), (.056, .115), (.056, .170), (.046, .196), (.034, .212), (.026, .216)], M(0), "#2b2d30,0.35", 32); revolve(g, [(.026, .210), (.028, .216), (.028, .240), (.033, .246), (.034, .308), (.028, .312), (.022, .308), (.022, .27)], M(0), "chrome", 28)
    q = rect(.036, .046, c=.012); members(g, [[.010, 0, .02]], [[-.020, 0, -.112]], q, "#26282b,0.6"); boxes(g, [[-.022, 0, -.118]], (.066, .046, .016), "#26282b,0.5"); members(g, [[.032, 0, -.010]], [[.024, 0, -.042]], rect(.012, .014), "#1b1c1e,0.4"); boxes(g, [[-.05, 0, z + .056]], (.10, .030, .006), "#e6e6e2,0.4")
    a = np.linspace(0, 1, 9)[:, None]; arm = np.array([.150, .040, z]) * (1 - a) + np.array([.158, .088, .030]) * a; pipe(g, arm, .010, "crane_grey", 10); tubes(g, [[.158, .150, -.045]], [[.158, .150, .078]], .0165, "#26282b,0.7", 18); boxes(g, [[.158, .118, .030]], (.020, .066, .018), "crane_grey"); revolve(g, [(.057, -.014), (.064, -.014), (.064, .014), (.057, .014)], M(.150), "crane_grey", 28)
    pipe(g, [[-.022, 0, -.125], [-.030, .004, -.20], [-.09, .02, -.34], [-.20, .05, -.52], [-.26, .10, -.80]], .0062, "rubber", 8)
    for i in range(6): boxes(g, [[-.092 + .013 * i, 0, z]], (.004, .110, .05), "#26282b,0.6")
    return g


def cutter():
    """결속 갈고리: 빨간 손잡이와 끝이 굽은 강선. 갈고리는 새끼손가락 쪽(−z)으로 나온다."""
    g = Geo(); tubes(g, [[0, 0, -.055]], [[0, 0, .055]], .0125, "#b32a1c,0.45", 14); pipe(g, [[0, 0, -.055], [0, 0, -.13], [.006, 0, -.158], [.020, 0, -.166], [.030, 0, -.152]], .0036, "chrome", 8); return g


def radio():
    g = Geo(); boxes(g, [[0, 0, .02]], (.034, .055, .115), "#1b1c1e,0.45"); tubes(g, [[0, .016, .075]], [[0, .017, .20]], .005, "#1b1c1e,0.6", 8); boxes(g, [[.018, 0, .04]], (.002, .040, .020), "carglass"); boxes(g, [[.018, 0, -.005]], (.002, .040, .034), "#3a3c40,0.6"); tubes(g, [[0, -.014, .077]], [[0, -.014, .092]], .007, "#c86a1c,0.4", 10); return g


def cup():
    """종이컵과 커피."""
    g = Geo(); revolve(g, [(0, -.045), (.025, -.045), (.026, -.044), (.035, .042), (.0365, .043), (.0365, .046), (.034, .046), (.0335, .03)], None, "#f0ece4,0.6", 28); revolve(g, [(.0335, .03), (0, .03)], None, "#2a170d,0.05", 28); return g


TIP = np.array([.150, 0, .205])                                                              # 용접봉 끝


def torch():
    """용접봉 홀더: 손잡이(z)와 집게, 비스듬히 물린 용접봉, 뒤로 처진 케이블."""
    g = Geo(); tubes(g, [[0, 0, -.075]], [[0, 0, .060]], .0155, "#2b2d30,0.6", 14); boxes(g, [[.004, 0, .085]], (.030, .024, .055), "#c0691c,0.5"); boxes(g, [[.016, 0, .118]], (.018, .016, .040), "#8a5a2a,0.5"); tubes(g, [[.004, 0, .112]], [TIP], .0021, "#a8a49a,0.6", 8); pipe(g, [[0, 0, -.075], [-.004, 0, -.14], [-.03, .02, -.24], [-.10, .05, -.36]], .0085, "rubber", 8); return g


def clipboard():
    g = Geo(); boxes(g, [[0, 0, 0]], (.006, .225, .315), "#7a5a3a,0.6"); boxes(g, [[.004, 0, -.008]], (.002, .205, .285), "#f2f0ea,0.7"); boxes(g, [[.006, 0, .145]], (.008, .09, .022), "chrome"); return g


def suction():
    """유리 흡착기: 손잡이와 고무 컵 두 개. +x가 유리 쪽."""
    g = Geo()
    for z in (-.10, .10): revolve(g, [(0, -.030), (.040, -.030), (.044, -.022), (.058, -.004), (.060, 0), (.050, .001)], xf([[-.0, 0, z]], aim([[1.0, 0, 0]]))[0], "rubber", 28); revolve(g, [(0, -.045), (.022, -.045), (.024, -.030)], xf([[0, 0, z]], aim([[1.0, 0, 0]]))[0], "#c8202a,0.35", 20)
    pipe(g, [[-.040, 0, -.115], [-.075, 0, -.085], [-.082, 0, 0], [-.075, 0, .085], [-.040, 0, .115]], .014, "#c8202a,0.35", 14); boxes(g, [[-.05, .02, .10], [-.05, .02, -.10]], (.012, .035, .020), "chrome"); return g


# ── 줄과 호스: 매 프레임 모양이 바뀐다 ───────────────────────────────────
class Line:
    """점들을 지나는 매끈한 관. set(P)로 다시 놓는다."""
    def __init__(s, k, r, m, parent=None, sides=8, name="line"):
        s.k, s.n, s.r = k, sides, r; g = Geo(); t = np.linspace(0, 1, k); pipe(g, np.c_[t, 0 * t, 0 * t], r, m, sides, False); s.o = g.obj(name); s.o.parent = parent

    def set(s, P):
        """P: 지나는 점들. Catmull–Rom으로 k개로 나눈다."""
        P = np.asarray(P, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; u = np.linspace(0, L[-1], s.k); i = np.clip(np.searchsorted(L, u, "right") - 1, 0, len(P) - 2); f = ((u - L[i]) / np.maximum(L[i + 1] - L[i], 1e-9))[:, None]; e = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); a, b, c, d = e[i], e[i + 1], e[i + 2], e[i + 3]
        q = .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3); s.path = q; T = nrm(np.gradient(q, axis=0)); U = np.zeros_like(q); v = Z if abs(T[0, 2]) < .9 else np.array([1.0, 0, 0]); U[0] = nrm(v - T[0] * (v @ T[0]))
        for j in range(1, s.k): v = U[j - 1] - T[j] * (U[j - 1] @ T[j]); U[j] = nrm(v)
        W = np.cross(T, U); t = np.arange(s.n) / s.n * 2 * np.pi; r = np.broadcast_to(np.asarray(s.r, float), s.k); V = q[:, None] + (U[:, None] * np.cos(t)[:, None] + W[:, None] * np.sin(t)[:, None]) * r[:, None, None]; s.o.data.vertices.foreach_set("co", V.astype(np.float32).ravel()); s.o.data.update(); return s


def sag(a, b, d, k=9):
    """a에서 b까지 가운데가 d만큼 처진 점들."""
    t = np.linspace(0, 1, k)[:, None]; P = np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t; P[:, 2] -= 4 * d * (t * (1 - t))[:, 0]; return P


def lifeline(w, anchor, slack=.5):
    """등의 D링에서 걸이줄까지의 점들."""
    f, l, u = facing(w); i = w.J["chest"]; p = np.array([w.H[i][0], w.H[i][1], w.H[i][2]]) * w.scale; a = w.o.rotation_euler[2]; c, s = math.cos(a), math.sin(a); p = np.array([p[0] * c - p[1] * s, p[0] * s + p[1] * c, p[2]]) + np.array(w.o.location) - f * .17 + u * .16; return sag(p, anchor, slack)


# ── 용접 불티 ─────────────────────────────────────────────────────────────
class Sparks:
    """아크에서 튀는 쇳물방울. 바닥(floor)에서 튀어 오르며 식는다."""
    def __init__(s, n=900, rate=160.0, speed=(1.2, 4.6), life=(.35, 1.1), floor=0.0, seed=3, size=.0011, spread=1.0, up=.5):
        r = np.random.default_rng(seed); s.n, s.T = n, n / rate; s.t0 = np.sort(r.random(n)) * s.T; a = r.random(n) * 2 * np.pi; el = r.normal(up, .75, n) * spread; sp = r.uniform(*speed, n) * r.random(n) ** .35; s.v = np.c_[np.cos(a) * np.cos(el), np.sin(a) * np.cos(el), np.sin(el)] * sp[:, None]; s.life = r.uniform(*life, n); s.floor, s.size, s.o = floor, size, None; s.b = r.uniform(.22, .5, n)

    def _pos(s, p0, v, tau, b):
        """한 번 튀는 궤적."""
        g = 9.8; h = p0[:, 2] - s.floor; tb = (v[:, 2] + np.sqrt(np.maximum(v[:, 2] ** 2 + 2 * g * h, 0))) / g; k = tau > tb; q = p0 + v * tau[:, None]; q[:, 2] -= .5 * g * tau ** 2; vz = (g * tb - v[:, 2]) * b; u = tau - tb; q2 = p0 + v * tb[:, None] + v * (.55 * u)[:, None]; q2[:, 2] = s.floor + np.maximum(vz * u - .5 * g * u ** 2, .002); return np.where(k[:, None], q2, q)

    def at(s, t, src, on=True, eye=None, shutter=1 / 40):
        """src: 그 순간의 아크 위치. eye: 카메라 위치(띠를 세울 쪽)."""
        src = np.asarray(src, float); u = (t - s.t0) % s.T; a = (u < s.life) & on; g = Geo()
        if a.any():
            v, b, u, L = s.v[a], s.b[a], u[a], s.life[a]; p0 = np.broadcast_to(src, v.shape); A, B = s._pos(p0, v, np.maximum(u - shutter, 0), b), s._pos(p0, v, u, b); f = np.clip(1 - u / L, 0, 1) ** 1.3; d = B - A + 1e-6; w = nrm(np.cross(d, (np.asarray(eye, float) - B) if eye is not None else Z)) * s.size * (.6 + .8 * s.b[a] / .5)[:, None]
            V = np.stack([A - w * .5, A + w * .5, B + w, B - w], 1).reshape(-1, 3); g.add(V, np.arange(4 * len(A)).reshape(-1, 4), "weld_spark", None, f)
        me = g.mesh("weldsparks") if g.V else bpy.data.meshes.new("weldsparks")
        if s.o is None: s.o = bpy.data.objects.new("weldsparks", me); bpy.context.scene.collection.objects.link(s.o); s.o.visible_shadow = False
        else: k = s.o.data; s.o.data = me; bpy.data.meshes.remove(k)
        return s


def arc(t, seed=2):
    """용접 아크의 세기 0–1: 빠르게 떨고, 가끔 끊긴다."""
    r = np.random.default_rng(int(t * 48) * 7 + seed).random(3); on = 0.0 if (math.sin(t * 1.9 + seed) > .93) else 1.0; return on * (.55 + .45 * r[0]) * (1.0 if r[1] > .06 else .15)


# ── 발밑의 물건 ───────────────────────────────────────────────────────────
def loose(P, seed=0, z=0.0, r=.011, L=.085):
    """바닥에 흩어진 고장력 볼트와 너트, 와셔. P: 자리 (N,2), z: 바닥 높이."""
    q = np.random.default_rng(seed); P = np.asarray(P, float); n = len(P); a, k = q.random(n) * 2 * np.pi, q.random(n); d = np.c_[np.cos(a), np.sin(a), 0 * a]; g = Geo(); at = lambda m, h: np.c_[P[m], np.full(m.sum(), z + h)]
    b = k < .60; A = at(b, .0172); B = A + d[b] * L - [0, 0, .0172 - r]; tubes(g, A, B, r, "galv", 14); tubes(g, A + (B - A) * .56, B + (B - A) * .004, r * 1.04, "steel_grey", 14); members(g, A - d[b] * .0135, A, ngon(.0198, 6), "galv")      # 몸통, 나사산, 육각 머리
    b = (k >= .60) & (k < .84); members(g, at(b, 0), at(b, .018), ngon(.0198, 6), "galv"); tubes(g, at(b, .0170), at(b, .0183), .0112, "cw_dark", 14); b = k >= .84; tubes(g, at(b, 0), at(b, .0036), .0215, "galv", 20); tubes(g, at(b, .003), at(b, .0039), .0120, "cw_dark", 14); return g


def cable(P, r=.008, m="#c2571c,0.5", wig=.12, seed=0, z=None):
    """바닥에 구불구불 놓인 전선. P: 지나는 점 (N,2 또는 3)."""
    z = r + .001 if z is None else z; q = np.random.default_rng(seed); P = np.asarray(P, float); P = np.c_[P, np.full(len(P), z)] if P.shape[1] == 2 else P; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; k = max(int(L[-1] / .09), 6); s = np.linspace(0, L[-1], k); Q = np.stack([np.interp(s, L, P[:, i]) for i in range(3)], 1); a = q.random(6) * 6.3
    Q[:, 0] += wig * (np.sin(s * 1.7 + a[0]) + .6 * np.sin(s * 3.9 + a[1])); Q[:, 1] += wig * (np.sin(s * 2.1 + a[2]) + .6 * np.sin(s * 4.4 + a[3])); g = Geo(); pipe(g, Q, r, m, 8); return g


def coil(r=.18, n=6, w=.0045, m="wire", h=.05, seed=0):
    """둥글게 감아 둔 줄·철선."""
    q = np.random.default_rng(seed); t = np.linspace(0, 2 * np.pi * n, n * 30); R = r * (1 + .07 * np.sin(t * .37 + 1) + .03 * np.sin(t * 1.3)); g = Geo(); pipe(g, np.c_[R * np.cos(t), R * np.sin(t), w + h * t / t[-1] * .8 + .006 * np.sin(t * 2.7)], w, m, 6); return g


def bucket(m="#d8d9d6,0.45", fill="#6f6a60,0.9"):
    g = Geo(); revolve(g, [(0, .004), (.125, .004), (.13, .01), (.155, .30), (.160, .302), (.160, .312), (.150, .312), (.146, .22)], None, m, 32); revolve(g, [(.146, .22), (.08, .235), (0, .245)], None, fill, 32); a = np.linspace(0, np.pi, 14); pipe(g, np.c_[.158 * np.cos(a), .16 * np.sin(a) * .85, .29 - .10 * np.sin(a)], .003, "galv", 6); return g


def jug():
    """생수통."""
    g = Geo(); revolve(g, [(0, 0), (.125, 0), (.135, .012), (.135, .12), (.128, .135), (.135, .15), (.135, .29), (.11, .34), (.035, .37), (.030, .40), (0, .40)], None, "#7fb2d8,0.15", 28); return g


def toolbox(m="#b8261c,0.35"):
    g = Geo(); boxes(g, [[0, 0, .09]], (.46, .20, .18), m); boxes(g, [[0, 0, .185]], (.47, .21, .02), "#26282b,0.5"); pipe(g, [[-.12, 0, .195], [-.10, 0, .24], [.10, 0, .24], [.12, 0, .195]], .010, "chrome", 8); boxes(g, [[x, -.105, .165] for x in (-.13, .13)], (.03, .01, .04), "chrome"); return g


def extinguisher():
    g = Geo(); revolve(g, [(0, 0), (.055, 0), (.06, .01), (.06, .36), (.045, .41), (.018, .43), (.018, .46), (0, .46)], None, "#b51a16,0.25", 28); boxes(g, [[.02, 0, .475]], (.10, .022, .02), "#1b1c1e,0.5"); pipe(g, [[-.02, 0, .46], [-.07, 0, .43], [-.085, 0, .30], [-.08, 0, .16]], .009, "rubber", 8); return g


def generator():
    """용접기·발전기 상자."""
    g = Geo(); boxes(g, [[0, 0, .36]], (.95, .52, .52), "#c8561c,0.45"); boxes(g, [[0, 0, .63]], (.97, .54, .02), "#2b2d30,0.5"); boxes(g, [[.482, y, .34] for y in np.linspace(-.18, .18, 7)], (.008, .035, .34), "#1b1c1e,0.6"); boxes(g, [[-.2, -.264, .45]], (.32, .008, .20), "#d9d9d4,0.4"); boxes(g, [[-.28 + .1 * i, -.272, .46] for i in range(3)], (.03, .02, .03), "#1b1c1e,0.5"); tubes(g, [[.1 + .12 * i, -.262, .33] for i in range(3)], [[.1 + .12 * i, -.30, .33] for i in range(3)], .018, "#b32a1c,0.5", 12)
    for x in (-.36, .36):
        for y in (-.27, .27): revolve(g, [(0, -.02), (.085, -.02), (.09, -.012), (.09, .012), (.085, .02), (0, .02)], xf([[x, y, .09]], aim([[0, 1.0, 0]]))[0], "rubber", 20)
    pipe(g, [[-.44, 0, .64], [-.44, 0, .80], [.44, 0, .80], [.44, 0, .64]], .014, "galv", 8, False); return g


def rebar_bundle(L=6.0, n=22, r=.016, seed=0):
    """받침목 위에 놓인 철근 다발과 묶은 철선. x 방향."""
    q = np.random.default_rng(seed); g = Geo(); k = 0; P = []
    for row in range(6):
        for i in range(max(8 - row, 2)): P.append(((i - (7 - row) / 2) * 2.1 * r + q.normal(0, .003), .075 + r + row * 1.85 * r))
    P = np.array(P[:n]); d = q.normal(0, .06, len(P)); members(g, np.c_[np.full(len(P), -L / 2) + d, P], np.c_[np.full(len(P), L / 2) + d, P + q.normal(0, .006, P.shape)], ngon(r, 10), "rebar_rib", smooth=True); boxes(g, [[x, 0, .036] for x in (-L * .33, 0, L * .33)], (.09, .6, .072), "timber", part=q.random(3))
    for x in (-L * .36, L * .3): a = np.linspace(0, 2 * np.pi, 22); pipe(g, np.c_[np.full(22, x), .20 * np.cos(a), .15 + .085 * np.sin(a)], .003, "wire", 5, False)
    return g


def studs(P, h=.115, r=.0095):
    """데크에 용접한 스터드 볼트."""
    P = np.asarray(P, float); g = Geo(); tubes(g, P, P + Z * h, r, "steel_grey", 10); tubes(g, P + Z * (h - .010), P + Z * h, r * 1.7, "steel_grey", 12); tubes(g, P, P + Z * .008, r * 1.6, "weld", 10); return g


def sign(text, size=.30, m="#f4f4f0,0.5", bg=None, pad=.10, border=None, depth=.004):
    """한글 표지판. 원점은 가운데, 글자는 −y를 본다. 글꼴은 Blender에 들어 있는 것을 쓴다."""
    c = bpy.data.curves.new("txt", "FONT"); c.body = text; c.size = size; c.align_x = "CENTER"; c.align_y = "CENTER"; c.extrude = .001; o = bpy.data.objects.new("txt", c); bpy.context.scene.collection.objects.link(o); dg = bpy.context.evaluated_depsgraph_get(); me = o.evaluated_get(dg).to_mesh(); V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3); F = [list(p.vertices) for p in me.polygons]; g = Geo(); W = np.c_[V[:, 0], -depth - V[:, 2], V[:, 1]]; g.add(W, F, m); w, h = np.ptp(V[:, 0]) + 2 * pad, np.ptp(V[:, 1]) + 2 * pad; bpy.data.objects.remove(o); bpy.data.curves.remove(c)
    if bg: boxes(g, [[0, 0, 0]], (w, .006, h), bg)
    if border: [boxes(g, [[0, -.004, s * (h / 2 - .02)]], (w, .003, .03), border) for s in (-1, 1)]; [boxes(g, [[s * (w / 2 - .02), -.004, 0]], (.03, .003, h), border) for s in (-1, 1)]
    return g


steady(globals())
