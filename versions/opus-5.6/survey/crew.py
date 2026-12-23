"""작업자 만들기. Blender Studio Human Base Meshes(CC0)의 남성 인체에 일하는 동작을 주고, 작업복을 천 시뮬레이션으로 입힌다.

로컬: blender -b --factory-startup -P crew.py -- <인체 blend> <출력 폴더> [--draft] [동작 이름…]      # --draft: 천 계산 없이 동작만
AWS : run_script(script=crew.py, inputs=[human_base_meshes_bundle.blend], count=<동작 수>)   # INDEX번째 동작 하나

출력 crew_<동작>.npz
  fps, loop, joint (K,관절,3), rot (K,관절,3,3)   표본 K개의 뼈대
  <옷>.Q (K,점,3) uint16, <옷>.lo/.hi             시뮬레이션한 옷의 표본
  <부위>.F 사각형, .R 기본 자세 좌표(무늬의 기준), .W·.B 가중치 넷과 뼈 번호. 머리·목토시·장갑은 .R을 뼈대로 움직인다.
"""
import math, sys
from pathlib import Path
import bpy
import numpy as np

G = globals()
if "INPUT_DIR" in G: SRC, OUT, WANT, DRAFT = next(Path(INPUT_DIR).glob("*.blend")), Path(OUTPUT_DIR), None, False
else: a = sys.argv[sys.argv.index("--") + 1:]; DRAFT = "--draft" in a; a = [x for x in a if x != "--draft"]; SRC, OUT, WANT = Path(a[0]), Path(a[1]), a[2:]; OUT.mkdir(parents=True, exist_ok=True)

# ── 뼈대 (인체가 −Y를 보고 선 기본 자세, m) ─────────────────────────────────
L = {"clav": ("chest", (.03, .02, 1.355), (.175, .035, 1.325)), "uparm": ("clav", (.178, .035, 1.315), (.298, .010, 1.075)), "loarm": ("uparm", (.298, .010, 1.075), (.375, -.075, .875)), "hand": ("loarm", (.375, -.075, .875), (.405, -.095, .80)),
     "fing": ("hand", (.405, -.095, .80), (.43, -.115, .735)), "thigh": ("pelvis", (.095, .01, .88), (.15, .02, .43)), "shin": ("thigh", (.15, .02, .43), (.172, .05, .085)), "foot": ("shin", (.172, .05, .085), (.23, -.10, .02))}
BONES = {"pelvis": (None, (0, .03, .92), (0, .035, 1.02)), "spine": ("pelvis", (0, .035, 1.02), (0, .045, 1.18)), "chest": ("spine", (0, .045, 1.18), (0, .03, 1.39)), "neck": ("chest", (0, .03, 1.39), (0, -.005, 1.47)), "head": ("neck", (0, -.005, 1.47), (0, -.02, 1.66))}
for s, k in ((".L", 1), (".R", -1)):
    for n, (p, a, b) in L.items(): BONES[n + s] = ((p + s) if p in L else p, (a[0] * k, a[1], a[2]), (b[0] * k, b[1], b[2]))
NAMES = list(BONES); IDX = {n: i for i, n in enumerate(NAMES)}
nrm = lambda v: np.asarray(v, float) / max(np.linalg.norm(v), 1e-9)


def swing(a, b):
    """a를 b로 돌리는 최소 회전."""
    a, b = nrm(a), nrm(b); v, c = np.cross(a, b), a @ b
    if c < -.9999: v = nrm(np.cross(a, (1, 0, .1))); return 2 * np.outer(v, v) - np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)


def spin(ax, deg):
    ax, t = nrm(ax), np.radians(deg); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


def solve(P, t=1.0):
    """자세 P를 비율 t만큼 준 상태의 뼈 회전과 관절 위치. 손과 발은 목표 위치를 역운동학으로 맞춘다."""
    R, H = {}, {}; rest = {n: nrm(np.subtract(b, a)) for n, (_, a, b) in BONES.items()}
    mix = lambda n, d: nrm(rest[n] * (1 - t) + nrm(d) * t) if nrm(d) @ rest[n] > -.6 else nrm(spin(np.cross(rest[n], d) + 1e-6, np.degrees(np.arccos(np.clip(nrm(d) @ rest[n], -1, 1))) * t) @ rest[n])
    yaw = np.radians(P.get("turn", 0)); root = np.array(BONES["pelvis"][1]) * (1 - t) + np.asarray(P.get("root", BONES["pelvis"][1]), float) * t
    def put(n, d=None, tw=0.0):
        p = BONES[n][0]; Rp = R[p] if p else np.eye(3); H[n] = root if p is None else H[p] + R[p] @ np.subtract(BONES[n][1], BONES[p][1]); q = Rp if d is None else swing(Rp @ rest[n], d) @ Rp
        R[n] = (spin(R_ax(q, n), tw * t) @ q) if tw else q
    R_ax = lambda q, n: q @ rest[n]
    for n in ("pelvis", "spine", "chest", "neck", "head"):
        d = P.get(n); put(n, mix(n, d[:3]) if d is not None else None, d[3] if d is not None and len(d) > 3 else 0.0)
    for s in (".L", ".R"):
        put("clav" + s, mix("clav" + s, P["clav" + s]) if "clav" + s in P else None)
        for up, lo, end, key in (("uparm", "loarm", "hand", "arm"), ("thigh", "shin", "foot", "leg")):
            put(up + s); a = np.linalg.norm(np.subtract(BONES[up + s][2], BONES[up + s][1])); b = np.linalg.norm(np.subtract(BONES[lo + s][2], BONES[lo + s][1])); T0 = H[up + s] + R[up + s] @ np.subtract(BONES[lo + s][2], BONES[up + s][1]); tgt, hint = P[key + s][:2]
            W = T0 * (1 - t) + np.asarray(tgt, float) * t; d = W - H[up + s]; D = min(np.linalg.norm(d), (a + b) * .999); u = nrm(d); h0 = R[up + s] @ np.subtract(BONES[lo + s][1], BONES[up + s][1]); hv = nrm(h0 - u * (h0 @ u)) * (1 - t) + np.asarray(hint, float) * t; hv = nrm(hv - u * (hv @ u)); c = np.clip((a * a + D * D - b * b) / (2 * a * D), -1, 1); E = H[up + s] + (u * c + hv * np.sqrt(1 - c * c)) * a
            put(up + s, E - H[up + s]); put(lo + s, H[up + s] + u * D - E); e = P.get(end + s); put(end + s, mix(end + s, e[:3]) if e is not None else None, e[3] if e is not None and len(e) > 3 else 0.0)
            if key == "arm": f = P.get("fing" + s); put("fing" + s, mix("fing" + s, f[:3]) if f is not None else None)
    return R, H


def skin(V, W, B, RH):
    R, H = RH; M = np.stack([R[n] for n in NAMES]); h = np.stack([H[n] for n in NAMES]); r = np.array([BONES[n][1] for n in NAMES]); out = np.zeros_like(V)
    for k in range(W.shape[1]): b = B[:, k]; out += W[:, k:k + 1] * (np.einsum("nij,nj->ni", M[b], V - r[b]) + h[b])
    return out


# ── 자세. 손목·발목 위치(m)와 팔꿈치·무릎이 향하는 쪽. 발밑 z = 0 ─────────────────
UP, FL, FR = (0, .02, 1), (.10, -1, -.42), (-.10, -1, -.42); A_ = .088
stand = {"leg.L": ((.15, .04, A_), (.1, -1, 0)), "leg.R": ((-.15, .04, A_), (-.1, -1, 0)), "foot.L": (.28, -.92, -.40), "foot.R": (-.28, -.92, -.40)}
POSES = {
    "watch": {**stand, "root": (0, .03, .915), "spine": (0, .05, 1), "chest": (0, .10, 1), "neck": (0, .06, 1), "head": (0, .34, 1), "arm.L": ((.205, -.045, 1.005), (.8, .75, 0)), "arm.R": ((-.205, -.045, 1.005), (-.8, .75, 0)), "hand.L": (-.75, -.45, -.35), "hand.R": (.75, -.45, -.35), "fing.L": (-.95, -.1, -.1), "fing.R": (.95, -.1, -.1)},
    "signal": {**stand, "root": (.02, .03, .91), "spine": (.03, .02, 1), "chest": (.02, .03, 1), "neck": (0, 0, 1), "head": (0, .22, 1), "clav.R": (-.85, .1, .35), "arm.R": ((-.30, -.12, 1.76), (-1, .1, .1)), "hand.R": (-.05, -.12, 1), "fing.R": (.0, -.15, 1), "arm.L": ((.13, -.22, 1.36), (.9, .1, -.6)), "hand.L": (-.55, -.1, .55), "fing.L": (-.9, .3, .1)},
    "tag": {"root": (0, .12, .84), "pelvis": (0, .16, 1), "spine": (0, .24, 1), "chest": (.10, .26, 1), "neck": (0, .05, 1), "head": (0, .12, 1), "leg.L": ((.17, -.30, A_), (.25, -1, .3)), "leg.R": ((-.20, .30, A_ + .015), (-.35, -1, .1)), "foot.L": (.10, -1, -.42), "foot.R": (-.55, -.85, -.42), "arm.L": ((.04, -.50, 1.24), (.7, -.1, -.8)), "arm.R": ((-.08, -.26, 1.12), (-.9, .2, -.5)), "hand.L": (-.1, -.85, .25), "hand.R": (.05, -.85, .25), "fing.L": (-.75, -.2, -.6), "fing.R": (.75, -.2, -.6)},
    "kneel": {"root": (0, .10, .50), "pelvis": (0, -.18, 1), "spine": (0, -.42, 1), "chest": (0, -.55, 1), "neck": (0, -.75, .8), "head": (0, -.35, 1), "leg.L": ((.17, -.22, A_), (.25, -1, .7)), "leg.R": ((-.15, .42, .115), (-.15, -1, -.6)), "foot.L": (.12, -1, -.42), "foot.R": (-.05, -.35, -1), "arm.L": ((.10, -.52, .56), (.8, -.1, -.5)), "arm.R": ((-.07, -.46, .62), (-.9, .1, -.4)), "hand.L": (-.35, -.8, -.45), "hand.R": (.3, -.85, -.35), "fing.L": (-.8, -.3, -.5), "fing.R": (.8, -.3, -.4)},
    "squat": {"root": (0, .16, .40), "pelvis": (0, -.35, 1), "spine": (0, -.55, 1), "chest": (0, -.62, 1), "neck": (0, -.70, .8), "head": (0, -.42, 1), "leg.L": ((.20, .0, A_), (.55, -1, .5)), "leg.R": ((-.20, .03, A_), (-.55, -1, .5)), "foot.L": (.35, -.92, -.42), "foot.R": (-.35, -.92, -.42), "arm.L": ((.12, -.58, .42), (.9, 0, -.2)), "arm.R": ((-.10, -.52, .46), (-.9, 0, -.2)), "hand.L": (-.35, -.8, -.45), "hand.R": (.35, -.8, -.45), "fing.L": (-.7, -.4, -.5), "fing.R": (.7, -.4, -.5)},
    "walk": {"root": (0, .0, .905), "pelvis": (0, -.02, 1), "spine": (0, -.05, 1), "chest": (0, -.08, 1), "neck": (0, -.18, 1), "head": (0, -.10, 1), "leg.L": ((.10, -.27, .105), (0, -1, .2)), "leg.R": ((-.10, .34, .17), (0, -1, 0)), "foot.L": (.05, -1, -.18), "foot.R": (-.05, -.72, -.85), "arm.L": ((.27, .17, .92), (.25, 1, 0)), "arm.R": ((-.26, -.24, .97), (-.3, 1, 0)), "hand.L": (.05, -.15, -1), "hand.R": (-.02, -.55, -.75), "fing.L": (-.1, -.35, -.9), "fing.R": (.1, -.6, -.5)},
    "lean": {**stand, "root": (0, .10, .895), "pelvis": (0, -.12, 1), "spine": (0, -.30, 1), "chest": (0, -.38, 1), "neck": (0, -.30, 1), "head": (0, .02, 1), "leg.R": ((-.13, .20, A_), (-.1, -1, 0)), "arm.L": ((.27, -.43, 1.075), (.8, .2, -.6)), "arm.R": ((-.27, -.43, 1.075), (-.8, .2, -.6)), "hand.L": (.05, -.95, -.1), "hand.R": (-.05, -.95, -.1), "fing.L": (0, -.55, -.85), "fing.R": (0, -.55, -.85)},
    "reach": {**stand, "root": (0, .02, .915), "spine": (0, .02, 1), "chest": (0, .06, 1), "neck": (0, .12, 1), "head": (0, .42, 1), "clav.L": (.85, 0, .45), "clav.R": (-.85, 0, .45), "arm.L": ((.17, -.30, 1.68), (.9, -.2, -.2)), "arm.R": ((-.20, -.26, 1.70), (-.9, -.2, -.2)), "hand.L": (0, -.35, 1), "hand.R": (0, -.35, 1), "fing.L": (0, -.35, 1), "fing.R": (0, -.35, 1)},
    "sit": {"root": (0, .06, .56), "pelvis": (0, .12, 1), "spine": (0, -.10, 1), "chest": (0, -.22, 1), "neck": (0, -.22, 1), "head": (0, -.02, 1), "leg.L": ((.14, -.40, .10), (.1, -.6, 1)), "leg.R": ((-.13, -.36, .07), (-.1, -.6, 1)), "foot.L": (.1, -1, -.55), "foot.R": (-.1, -1, -.6), "arm.L": ((.13, -.33, .69), (.9, .4, -.2)), "arm.R": ((-.13, -.33, .69), (-.9, .4, -.2)), "hand.L": (-.4, -.8, -.4), "hand.R": (.4, -.8, -.4), "fing.L": (-.8, -.3, -.5), "fing.R": (.8, -.3, -.5)},
    "point": {**stand, "root": (.03, .03, .91), "spine": (.02, .02, 1), "chest": (0, .02, 1, -12), "neck": (0, -.03, 1), "head": (0, .04, 1, -10), "arm.R": ((-.30, -.50, 1.42), (-.7, 0, -.8)), "hand.R": (-.15, -1, .12), "fing.R": (-.15, -1, .10), "arm.L": ((.205, -.045, 1.005), (.8, .75, 0)), "hand.L": (-.75, -.45, -.35), "fing.L": (-.95, -.1, -.1)},
}
wide = {"leg.L": ((.23, -.06, A_), (.2, -1, 0)), "leg.R": ((-.23, .14, A_), (-.2, -1, 0)), "foot.L": (.22, -.94, -.40), "foot.R": (-.42, -.86, -.40)}
POSES.update({
    "push": {**wide, "root": (0, .07, .875), "pelvis": (0, -.05, 1), "spine": (0, -.12, 1), "chest": (0, -.17, 1), "neck": (0, -.10, 1), "head": (0, .08, 1), "arm.L": ((.19, -.47, 1.27), (.9, .3, -.7)), "arm.R": ((-.21, -.46, 1.15), (-.9, .3, -.7)), "hand.L": (-.05, -.50, 1), "hand.R": (.05, -.50, 1), "fing.L": (-.05, -.18, 1), "fing.R": (.05, -.18, 1)},
    "bolt": {**wide, "root": (0, .07, .875), "pelvis": (0, -.02, 1), "spine": (0, -.08, 1), "chest": (.02, -.14, 1), "neck": (0, -.30, 1), "head": (0, -.12, 1), "arm.L": ((.05, -.47, 1.22), (.9, .1, -.6)), "arm.R": ((-.12, -.30, 1.17), (-.9, .4, -.5)), "hand.L": (-.55, -.80, .05), "hand.R": (.30, -.95, 0), "fing.L": (-.9, -.25, -.3), "fing.R": (.75, -.45, -.35)},
    "bend": {"leg.L": ((.23, -.04, A_), (.3, -1, .1)), "leg.R": ((-.23, .06, A_), (-.3, -1, .1)), "foot.L": (.22, -.94, -.40), "foot.R": (-.30, -.92, -.40), "root": (0, .25, .82), "pelvis": (0, -.52, 1), "spine": (0, -1, .62), "chest": (0, -1, .25), "neck": (0, -1, .12), "head": (0, -.92, .55), "arm.L": ((.11, -.27, .56), (.9, .2, .2)), "arm.R": ((-.09, -.23, .58), (-.9, .2, .2)), "hand.L": (-.2, -.35, -1), "hand.R": (.2, -.35, -1), "fing.L": (-.55, -.25, -1), "fing.R": (.55, -.25, -1)},
    "hose": {**wide, "root": (0, .08, .865), "pelvis": (0, .05, 1), "spine": (0, .0, 1), "chest": (0, -.05, 1), "neck": (0, -.18, 1), "head": (0, -.22, 1), "arm.L": ((.12, -.37, 1.17), (.9, .2, -.5)), "arm.R": ((-.12, -.35, .95), (-.9, .3, -.2)), "hand.L": (-.45, -.85, 0), "hand.R": (.45, -.85, 0), "fing.L": (-1, -.15, 0), "fing.R": (1, -.15, 0)},
    "poke": {**wide, "root": (0, .11, .86), "pelvis": (0, -.14, 1), "spine": (0, -.30, 1), "chest": (0, -.38, 1), "neck": (0, -.55, 1), "head": (0, -.42, 1), "arm.L": ((.07, -.45, 1.05), (.9, .2, -.4)), "arm.R": ((-.07, -.40, .84), (-.9, .3, -.1)), "hand.L": (-.45, -.75, -.4), "hand.R": (.45, -.75, -.4), "fing.L": (-.9, -.25, -.3), "fing.R": (.9, -.25, -.3)},
})


# ── 동작. 시간(초) → 자세. 표본 간격마다 뼈대를 풀고, 그 위에서 옷을 계산한다 ─────────
S = lambda t, T, ph=0.0: math.sin(2 * math.pi * (t / T + ph))
ss = lambda x: (lambda u: u * u * (3 - 2 * u))(min(max(x, 0.0), 1.0))


def nudge(P, **d):
    """자세 P의 목표점·방향을 조금 옮긴다. 이름의 _는 .으로 읽는다."""
    Q = dict(P)
    for k, v in d.items():
        k = k.replace("_", "."); a = Q.get(k)
        if a is None: a = tuple(nrm(np.subtract(BONES[k][2], BONES[k][1])))
        if isinstance(a[0], (tuple, list, np.ndarray)): Q[k] = (tuple(np.add(a[0], v)), a[1])
        else: a, v = np.r_[np.asarray(a, float), np.zeros(4 - len(a) if k != "root" else 0)], np.r_[np.asarray(v, float), np.zeros(4 - len(v) if k != "root" else 0)]; Q[k] = tuple(a + v)
    return Q


def walk(t, T=26 / 24, load=False):
    f = t / T
    def leg(p, sx):
        p %= 1.0
        if p < .6: s = p / .6; up = max(0.0, (s - .60) / .40) ** 1.4; y = -.33 + .64 * s; z = A_ + .078 * up; q = -22.8 + 15 * max(0.0, .14 - s) / .14 - 44 * up
        else: s = (p - .6) / .4; e = ss(s); y = .31 - .64 * e; z = A_ + .078 * (1 - s) ** 1.3 + .075 * math.sin(math.pi * s) ** .9; q = -66.8 + 59 * ss(s * 1.15)
        q = math.radians(q); return ((sx * .105, y, z), (sx * .12, -1, .25)), (sx * .09, -math.cos(q), math.sin(q))
    (R, fr), (Lg, fl) = leg(f, -1), leg(f + .5, 1); c = math.cos(2 * math.pi * f); sw = lambda sg, sx: ((sx * .265, .02 + sg * .20 * c, .935 + .03 * abs(c)), (sx * .35, 1, 0))
    P = {"root": (-.017 * S(t, T), .02, .893 - .017 * math.cos(4 * math.pi * f)), "pelvis": (0, -.03, 1, 5 * c), "spine": (0, -.06, 1, -6 * c), "chest": (0, -.09, 1, -6 * c), "neck": (0, -.18, 1, 4 * c), "head": (0, -.09, 1, 3 * c), "leg.R": R, "leg.L": Lg, "foot.R": fr, "foot.L": fl, "arm.R": sw(1, -1), "arm.L": sw(-1, 1), "hand.L": (.02, -.25 - .1 * c, -1), "hand.R": (-.02, -.25 + .1 * c, -1), "fing.L": (-.12, -.40, -.9), "fing.R": (.12, -.40, -.9)}
    if load: P.update({"arm.R": ((-.215, -.15, 1.40 - .012 * math.cos(4 * math.pi * f)), (-1, -.35, -.75)), "hand.R": (.25, .15, 1), "fing.R": (.75, .35, .55), "clav.R": (-.85, .05, .10), "head": (.10, -.09, 1, 3 * c), "chest": (.03, -.08, 1, -3 * c)})
    return P


def pull(t):
    """줄을 번갈아 고쳐 잡으며 당긴다."""
    p = (t / 2.5) % 1; far, near = np.array([.0, -.52, 1.27]), np.array([.0, -.26, 1.10]); u = ss(p / .5) if p < .5 else 1 - ss((p - .5) / .5); lift = lambda v: .06 * math.sin(math.pi * v)
    a, b = far * (1 - u) + near * u, near * (1 - u) + far * u; P = nudge(POSES["tag"], root=(0, .03 * S(t, 2.5, .1), .008 * S(t, 1.25)), chest=(0, .05 * S(t, 2.5, .1), 0, 7 * S(t, 2.5)), head=(0, 0, 0, -5 * S(t, 2.5)))
    P["arm.L"] = (tuple(a + (.06, 0, lift(p * 2 - 1) if p > .5 else 0)), (.7, -.1, -.8)); P["arm.R"] = (tuple(b + (-.06, 0, lift(p * 2) if p < .5 else 0)), (-.9, .2, -.5)); return P


def bolting(t):
    k = [0, .10, .20, .10, 0, 0]; i = min(int(t / 1.25), 4); u = ss((t - i * 1.25) / .42); z = (k[i - 1] if i else 0) * (1 - u) + k[i] * u; mv = math.sin(math.pi * u); push = .018 * (1 - mv)
    return nudge(POSES["bolt"], arm_L=(0, -push + .03 * mv, z), arm_R=(0, -push + .03 * mv, z), root=(0, -.012 * (1 - mv), .02 * z), head=(0, .25 * z, 0, 2 * S(t, 3.1)), chest=(0, .15 * z, 0, 2 * S(t, 2.6)))


def welding(t): u = t / 5; j = .003 * S(t, .7) + .002 * S(t, .31); return nudge(POSES["squat"], arm_R=(-.05 + .11 * u + j, .0, .04), arm_L=(.02 + .05 * u, .02, .0), head=(.03 * (u - .5), 0, 0, 3 * (u - .5)), chest=(0, .01 * S(t, 2.4), 0, 0))


def tying(t):
    """철근 교차점을 갈고리로 감아 묶고 옆으로 옮긴다."""
    i = int(t / 1.7); u = ss((t - i * 1.7) / .5); X = [-.06, .10, -.02, .08]; x = X[max(i - 1, 0)] * (1 - u) + X[i % 4] * u; w = (1 - ss(abs((t - i * 1.7) - 1.1) / .5)); a = 2 * math.pi * t * 2.6
    return nudge(POSES["bend"], arm_L=(x * .8, 0, .04 * math.sin(math.pi * u)), arm_R=(x + .018 * w * math.cos(a), .018 * w * math.sin(a), .06 * math.sin(math.pi * u)), root=(x * .3, 0, .006 * S(t, 1.7)), chest=(x * .5, 0, 0, 14 * x), head=(x, 0, 0, 0))


def hosing(t): s = .75 * S(t, 3.4) + .25 * S(t, 1.5, .2); d = .5 * S(t, 2.3, .3); return nudge(POSES["hose"], arm_L=(.13 * s, .04 * d, .015 * S(t, .9)), arm_R=(.10 * s, .05 * d, .015 * S(t, .9)), root=(.045 * s, .015 * d, .0), chest=(.07 * s, .02 * d, 0, 9 * s), head=(.05 * s, 0, 0, 7 * s), spine=(.04 * s, 0, 0, 3 * s))


def poking(t): u = .5 + .5 * S(t, 1.9, -.25); z = .20 * u; return nudge(POSES["poke"], arm_L=(.02 * S(t, 4.1), .02 * u, z), arm_R=(.02 * S(t, 4.1), .03 * u, z), root=(0, .012 * u, .02 * u), chest=(0, .12 * u, 0, 3 * S(t, 3.8)), spine=(0, .06 * u, 0, 0), head=(0, .10 * u, 0, 2 * S(t, 3)))


def sipping(t):
    u = ss((t - .9) / 1.0) * (1 - ss((t - 3.0) / 1.1)); A, B = np.array([-.13, -.33, .69]), np.array([-.075, -.235, 1.085]); P = nudge(POSES["sit"], head=(0, .16 * u, 0, 9 * (1 - u) * S(t, 6.0)), chest=(0, .05 * u, 0, 2 * S(t, 5)), arm_L=(0, .01, .01))
    P["arm.R"] = (tuple(A * (1 - u) + B * u + (-.05 * math.sin(math.pi * u), -.04 * math.sin(math.pi * u), 0)), tuple(np.array([-.9, .4, -.2]) * (1 - u) + np.array([-.9, -.3, -.8]) * u)); P["hand.R"] = tuple(np.array([.4, -.8, -.4]) * (1 - u) + np.array([.45, .10, .9]) * u); P["fing.R"] = tuple(np.array([.8, -.3, -.5]) * (1 - u) + np.array([.95, .25, .35]) * u); return P


def pointing(t):
    u = ss((t - .3) / .9); lo = {"arm.R": ((-.26, -.05, .90), (-.35, 1, 0)), "hand.R": (0, -.25, -1), "fing.R": (.1, -.4, -.9)}; P = nudge(POSES["point"], chest=(0, 0, 0, 12 * (1 - u) + 1.5 * S(t, 3)), head=(0, 0, 0, 22 * (1 - u) + 5 * S(t, 4)))
    for k, v in lo.items(): b = POSES["point"][k]; P[k] = tuple(tuple(np.multiply(x, 1 - u) + np.multiply(y, u)) for x, y in zip(v, b)) if k == "arm.R" else tuple(np.multiply(v, 1 - u) + np.multiply(b, u))
    return nudge(P, arm_R=(.012 * S(t, 1.7), 0, .01 * S(t, 1.1)))


ring = lambda t, T, r: (r * math.cos(2 * math.pi * t / T), r * math.sin(2 * math.pi * t / T), 0)
# 이름: (길이 초, 표본 간격 프레임, 반복 여부, 함수)
ACTS = {
    "walk": (26 / 24, 1, True, walk), "carry": (26 / 24, 1, True, lambda t: walk(t, load=True)),
    "watch": (6, 2, False, lambda t: nudge(POSES["watch"], root=(.022 * S(t, 6), 0, 0), pelvis=(.03 * S(t, 6), 0, 0, 0), chest=(0, .008 * S(t, 3), 0, 3 * S(t, 6.5)), head=(0, .05 * S(t, 5, .1), 0, 20 * S(t, 7.5, .05)))),
    "signal": (5, 2, False, lambda t: nudge(POSES["signal"], arm_R=ring(t, 1.25, .085), head=(0, .03 * S(t, 2.5), 0, 6 * S(t, 5)), chest=(0, 0, 0, 2 * S(t, 2.5)), arm_L=(0, 0, .008 * S(t, 1.6)), root=(.012 * S(t, 5), 0, 0))),
    "pull": (5, 2, False, pull), "bolt": (6.25, 2, False, bolting), "weld": (5, 2, False, welding), "tie": (5.1, 2, False, tying), "hose": (6.8, 2, False, hosing), "poke": (5.7, 2, False, poking), "sip": (6, 2, False, sipping), "point": (5, 2, False, pointing),
    "push": (6, 2, False, lambda t: (lambda d, h: nudge(POSES["push"], arm_L=(.03 * h, d, .02 * h), arm_R=(.03 * h, d, -.01 * h), root=(.02 * h, .55 * d, -.01 * abs(d) * 4), chest=(.02 * h, .5 * d, 0, 4 * h), head=(0, .2 * d, 0, 6 * h)))(.055 * S(t, 3.0) + .02 * S(t, 1.3, .2), S(t, 4.3, .1))),
    "kneel": (5, 2, False, lambda t: nudge(POSES["kneel"], arm_R=(.05 * S(t, 1.25), .02, .07 * S(t, 1.25, .25)), arm_L=(0, 0, .006 * S(t, 1.25)), chest=(0, .02 * S(t, 1.25), 0, 5 * S(t, 1.25)), head=(0, 0, 0, 3 * S(t, 2.5)))),
    "reach": (5, 2, False, lambda t: nudge(POSES["reach"], arm_L=(.05 * S(t, 2.5), .02 * S(t, 1.7), .015 * S(t, 1.25)), arm_R=(.05 * S(t, 2.5), .02 * S(t, 1.7), .015 * S(t, 1.25, .5)), root=(.015 * S(t, 2.5), 0, 0), chest=(.02 * S(t, 2.5), 0, 0, 3 * S(t, 2.5)), head=(.02 * S(t, 2.5), 0, 0, 4 * S(t, 5)))),
    "lean": (6, 2, False, lambda t: nudge(POSES["lean"], root=(.01 * S(t, 6), .01 * S(t, 4), 0), chest=(0, .015 * S(t, 3), 0, 2 * S(t, 6)), head=(0, .04 * S(t, 6), 0, 16 * S(t, 8)))),
}
if WANT is None: WANT = [list(ACTS)[INDEX]]
elif not WANT: WANT = list(ACTS)


# ── 인체와 가중치 ─────────────────────────────────────────────────────────
def body():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(SRC), link=False) as (a, b): b.objects = ["GEO-body_male_realistic"]
    o = b.objects[0]; o.modifiers.clear(); o.matrix_world.identity(); sc = bpy.context.scene; sc.collection.objects.link(o)
    ar = bpy.data.armatures.new("rig"); ao = bpy.data.objects.new("rig", ar); sc.collection.objects.link(ao); bpy.context.view_layer.objects.active = ao; ao.select_set(True); bpy.ops.object.mode_set(mode="EDIT")
    for n, (p, a, b) in BONES.items():
        e = ar.edit_bones.new(n); e.head, e.tail = a, b
        if p: e.parent = ar.edit_bones[p]
    bpy.ops.object.mode_set(mode="OBJECT"); bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); ao.select_set(True); bpy.context.view_layer.objects.active = ao; bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    n = len(o.data.vertices); V = np.empty(n * 3); o.data.vertices.foreach_get("co", V); V = V.reshape(-1, 3); W = np.zeros((n, len(NAMES))); gi = {g.index: IDX[g.name] for g in o.vertex_groups}
    for v in o.data.vertices:
        for g in v.groups: W[v.index, gi[g.group]] = g.weight
    miss = W.sum(1) < 1e-4
    if miss.any(): mid = np.array([(np.array(a) + b) / 2 for _, a, b in BONES.values()]); W[miss, np.argmin(np.linalg.norm(V[miss][:, None] - mid[None], axis=2), 1)] = 1
    F = np.array([list(p.vertices) for p in o.data.polygons if len(p.vertices) == 4]); N = np.empty(n * 3); o.data.vertices.foreach_get("normal", N); return V, F, N.reshape(-1, 3), W / W.sum(1, keepdims=True)


def top4(W): B = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, B, 1); return w / w.sum(1, keepdims=True), B


def take(F, keep):
    """남길 점으로 된 면만 골라 새 번호를 매긴다."""
    f = F[keep[F].all(1)]; u = np.unique(f); m = np.full(len(keep), -1); m[u] = np.arange(len(u)); return u, m[f]


def smooth(V, F, it, lam=.5, hold=None):
    E = np.unique(np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1), axis=0); d = np.zeros(len(V)); np.add.at(d, E[:, 0], 1); np.add.at(d, E[:, 1], 1)
    for _ in range(it):
        s = np.zeros_like(V); np.add.at(s, E[:, 0], V[E[:, 1]]); np.add.at(s, E[:, 1], V[E[:, 0]]); q = V + lam * (s / d[:, None] - V); V = q if hold is None else np.where(hold[:, None], V, q)
    return V


def finer(F, *A):
    """사각형 하나를 넷으로 나눈다. 점마다의 값(좌표·가중치…)은 평균으로 채운다."""
    E = np.sort(np.stack([F, np.roll(F, -1, 1)], -1), 2).reshape(-1, 2); U, inv = np.unique(E, axis=0, return_inverse=True); n, e = len(A[0]), inv.reshape(-1, 4) + len(A[0]); c = np.arange(len(F)) + n + len(U)
    out = [np.concatenate([a, (a[U[:, 0]] + a[U[:, 1]]) / 2, a[F].mean(1)]) for a in A]; G_ = np.stack([np.stack([F[:, k], e[:, k], c, e[:, k - 1]], 1) for k in range(4)], 1).reshape(-1, 4); return (G_, *out)


def main():
    V, F, N, W = body(); w4, b4 = top4(W); g = lambda *n: W[:, [IDX[k] for k in n]].sum(1); z, ax = V[:, 2], np.abs(V[:, 0])
    arm, leg, torso = g(*[k + s for k in ("uparm", "loarm") for s in (".L", ".R")]), g(*[k + s for k in ("thigh", "shin") for s in (".L", ".R")]), g("pelvis", "spine", "chest", "clav.L", "clav.R"); hand = g(*[k + s for k in ("hand", "fing") for s in (".L", ".R")]); hd = g("head", "neck")
    # 팔을 따라 잰 위치: 손목 0
    wr = np.array(BONES["hand.L"][1]); el = np.array(BONES["loarm.L"][1]); u = nrm(el - wr); q = np.c_[ax, V[:, 1:]]; along = (q - wr) @ u; inarm = (ax > .2) & (arm + hand > .5); cl = lambda a, b: np.clip((z - a) / (b - a), 0, 1)
    parts = {
        "jacket": dict(keep=(torso + arm > .35) & (z > .915) & (z < 1.432) & ~(inarm & (along < .012)) & (hand < .5), off=.020 + .012 * cl(1.16, .96) * (arm < .4) + .010 * (arm > .5), pin=(inarm & (along < .065)) | (z > 1.405) | ((z < .975) & (arm < .3)), grow=-.12),
        "trousers": dict(keep=(leg + g("pelvis", "spine") > .4) & (z > .15) & (z < 1.01) & (arm < .3) & (hand < .3), off=.020 + .016 * cl(.80, .50) * (z < .97) + .010 * cl(.34, .24), pin=(z > .955) | (z < .185), grow=-.10, full=(z > .74) & (z < 1.02)),
        "vest": dict(keep=(torso > .30) & (z > .945) & (z < 1.405) & (ax < .205 - .043 * cl(1.17, 1.25)), off=.040 + .008 * cl(1.12, .92), pin=z > 1.36, grow=-.05)}
    fixed = {}                                                                                        # 뼈대로만 움직이는 부위 (기본 자세에서 만든다)
    idx, f = take(F, (hd > .2) & (z > 1.36)); fixed["head"] = (V[idx], f, idx)
    idx, f = take(F, (z > 1.375) & (z < 1.535) & (torso + hd > .5) & ~((z > 1.50) & (V[:, 1] > -.02)) & (arm < .2)); fixed["scarf"] = (smooth(V[idx] + N[idx] * .010, f, 5), f, idx)
    idx, f = take(F, inarm & (along < .075)); fixed["glove"] = (V[idx] + N[idx] * (.0035 + .006 * np.clip((along[idx, None] - .01) / .05, 0, 1)), f, idx)
    for name in WANT:
        T, df, loop, fn = ACTS[name]; k = int(round(T * 24 / df)) + (0 if loop else 1); act = [solve(fn(i * df / 24), 1.0) for i in range(k)]; pre = [solve(fn(0), t) for t in np.linspace(0, 1, 15)]; keys = [(1 + 4 * i, s) for i, s in enumerate(pre)]; f0 = 57 + (0 if loop else 22)
        if not loop: keys.append((f0, pre[-1]))
        for c in range(3 if loop else 1): keys += [(f0 + (c * k + i) * df, s) for i, s in enumerate(act) if c + i > 0]
        want = [f0 + ((k if loop else 0) + i) * df for i in range(k)]; last = max(want); sc = bpy.context.scene
        out = dict(bones=np.array(NAMES), parent=np.array([IDX[BONES[n][0]] if BONES[n][0] else -1 for n in NAMES]), rest=np.array([BONES[n][1] for n in NAMES], np.float32), fps=24 / df, loop=loop, joint=np.stack([np.stack([H[n] for n in NAMES]) for _, H in act]).astype(np.float32), rot=np.stack([np.stack([R[n] for n in NAMES]) for R, _ in act]).astype(np.float32))
        for nm, (v, f, idx) in fixed.items(): out.update({nm + ".F": f.astype(np.int32), nm + ".R": v.astype(np.float32), nm + ".W": w4[idx].astype(np.float32), nm + ".B": b4[idx].astype(np.int8)})
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        sc.frame_start, sc.frame_end = 1, last
        def animated(nm, V0, F_, W_):
            me = bpy.data.meshes.new(nm); me.from_pydata(V0.tolist(), [], F_.tolist()); o = bpy.data.objects.new(nm, me); sc.collection.objects.link(o); o.shape_key_add(name="Basis"); ww, bb = top4(W_); sk = {}
            for i, (fr, s) in enumerate(keys[1:], 1):
                j = id(s)
                if j not in sk: sk[j] = o.shape_key_add(name=f"s{i}"); sk[j].data.foreach_set("co", skin(V0, ww, bb, s).astype(np.float32).ravel()); sk[j].slider_max = 1
                k_ = sk[j]; nxt = keys[i + 1][0] if i + 1 < len(keys) else fr + 1; same = i + 1 < len(keys) and keys[i + 1][1] is s
                for f_, v in ((keys[i - 1][0], 0 if keys[i - 1][1] is not s else 1), (fr, 1), (nxt, 1 if same or i + 1 == len(keys) else 0)): k_.value = v; k_.keyframe_insert("value", frame=f_)
            for fc in curves(o.data.shape_keys):
                for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
            return o
        obs = {}; full = None
        if not DRAFT: B_ = animated("body", V + N * .001, F, W); B_.modifiers.new("c", "COLLISION"); B_.collision.thickness_outer = .004; B_.collision.cloth_friction = 12
        for nm, p in parts.items():
            idx, f = take(F, p["keep"]); V0 = V[idx] + N[idx] * p["off"][idx, None]; V0 = smooth(V0, f, 3 if nm != "vest" else 8, .5); V0 = smooth(V0, f, 26, .5, hold=~p["full"][idx]) if "full" in p else V0; f, V0, w_, pw, r_ = finer(f, V0, W[idx], p["pin"][idx].astype(float), V[idx]); V0 = smooth(V0, f, 1, .5); ww, bb = top4(w_)
            out.update({nm + ".F": f.astype(np.int32), nm + ".R": r_.astype(np.float32), nm + ".W": ww.astype(np.float32), nm + ".B": bb.astype(np.int8)})
            if DRAFT: obs[nm] = (None, f, np.stack([skin(V0, ww, bb, s) for s in act])); continue
            o = animated(nm, V0, f, w_); vg = o.vertex_groups.new(name="pin"); vg.add(np.nonzero(pw > .99)[0].tolist(), 1.0, "REPLACE")
            c = o.modifiers.new("cloth", "CLOTH"); s = c.settings; s.quality = 7; s.mass = .30; s.shrink_min = p["grow"]; s.air_damping = 2; s.tension_stiffness = s.compression_stiffness = 22 if nm != "vest" else 34; s.shear_stiffness = 9; s.bending_stiffness = .22 if nm != "vest" else 1.6; s.tension_damping = s.compression_damping = 12; s.vertex_group_mass = "pin"; s.pin_stiffness = 1.0
            c.collision_settings.distance_min = .005 if nm != "vest" else .012; c.collision_settings.collision_quality = 4; c.collision_settings.use_self_collision = False; c.point_cache.frame_start, c.point_cache.frame_end = 1, last; obs[nm] = (o, f, [])
        if not DRAFT:
            for fr in range(1, last + 1):
                sc.frame_set(fr)
                if fr in want:
                    dg = bpy.context.evaluated_depsgraph_get()
                    for nm, (o, f, L_) in obs.items(): e = o.evaluated_get(dg); v = np.empty(len(e.data.vertices) * 3); e.data.vertices.foreach_get("co", v); L_.append(smooth(v.reshape(-1, 3), f, 1, .25))
        for nm, (o, f, L_) in obs.items():
            A = np.asarray(L_); lo, hi = A.min((0, 1)), A.max((0, 1)); mv = np.abs(np.diff(A, axis=0)).max() if len(A) > 1 else 0; print(name, nm, A.shape, "range", np.round(hi - lo, 2), "step", round(float(mv), 3), flush=True); out.update({nm + ".Q": np.round((A - lo) / (hi - lo) * 65535).astype(np.uint16), nm + ".lo": lo.astype(np.float32), nm + ".hi": hi.astype(np.float32)})
        np.savez_compressed(OUT / f"crew_{name}.npz", **out); print("SAVED", name, k, "samples", (OUT / f"crew_{name}.npz").stat().st_size // 1024, "KB", flush=True)


def curves(k):
    a = k.animation_data.action
    if hasattr(a, "fcurves"): return list(a.fcurves)
    return [fc for l in a.layers for st in l.strips for cb in st.channelbags for fc in cb.fcurves]


main()
