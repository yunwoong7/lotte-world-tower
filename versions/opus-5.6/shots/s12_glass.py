"""12. 마지막 유리. 한 칸 남은 외피에 유닛이 내려와 앉는다. 유리에는 한강과 서울이, 유리 너머에는 손을 뻗은 사람이 비친다. 8초."""
import math
import numpy as np
from lwt import city, crew, gear, glass, looks, near, plant, site, skin, spec as T, steel, world
from lwt.kit import Geo, Z, boxes, hsec, members, nrm, pipe, rect, revolve, tubes, xf, yaw
from mathutils import Matrix

BACK = glass.FACE - 2 * glass.PANE - glass.GAP - .0035                         # 안쪽 유리의 실내 쪽 면 (유닛 좌표 y)
F = (1, 192); N, S, I = 62, 0, 44                                             # 북동쪽 모서리: 오전 해가 유리를 지나 사람에게 닿고, 유리에는 한강과 아차산이 비친다


class Shot:
    frames = F; grade = dict(exposure=.42, bloom_=.045, vignette=.22); render = dict(bounces=(16, 3, 10, 16, 0, 32), clamp=(0, 14))
    def update(s, f):
        t = (f - 1) / 24
        for w, o in s.men: w.play(t + o)
        u = world.ease(t / 6.0, 1.7); y = .235 * (1 - world.ease((t - 2.8) / 3.2, 1.8)); z = 1.02 * (1 - u); a = .035 * math.sin(t * 1.15) * (1 - u) ** .8 + .02 * (1 - u); L = np.eye(4); c, q = math.cos(a), math.sin(a); L[:3, :3] = np.array([[c, -q, 0], [q, c, 0], [0, 0, 1.0]]); L[:3, 3] = (.012 * math.sin(t * .9) * (1 - u), y, z + .004 * math.sin(t * 3.0) * (1 - u)); s.u.matrix_local = Matrix((s.M @ L).tolist()); K = np.linalg.inv(s.M @ L)
        for w in s.push: p = w.P[w.sk["glove"]]; q = w.world(p) @ K[1, :3] + K[1, 3]; d = ((BACK - q) / np.clip((p[:, 2] - .08) / 1.2, .1, 1.4)).min(); w.lean(-.02 * math.log(math.exp(-.07 / .02) + math.exp(-d / .02)))          # 손바닥은 유리 안쪽 면에 닿는 데까지만 나간다. 유리가 들어오면 그만큼 몸을 세운다
        gear.grasp(s.rad, s.boss, "L", (0, 0, 0), -gear.facing(s.boss)[0]); looks.turn("wave_t", t)


def build(A):
    az = A.get("sun", 96); looks.set_haze(13500, 800, near=(.42, .52, .66), sun=(1.05, .98, .88), sun_dir=world.direction(az), sky=.82, ring=.065, power=3.0); world.hdri(A.get("hdri", "kloofendal_48d_partly_cloudy_puresky"), sun_az=az, strength=A.get("sky", .80)); city.all(rmax=A.get("rmax", 1e9)); s = Shot(); e = site.root(); r = np.random.default_rng(4); M, w, h = glass.frame(N, S, I); s.M = M; z0 = T.level(N); print("unit", round(w, 3), round(h, 3), "at", M[:3, 3].round(2))
    def add(o, loc=None, a=None):
        o.parent = e
        if loc is not None: o.location = loc
        if a is not None: o.rotation_euler[2] = a
        return o
    C0, C1 = I - 6, I + 9; add(glass.wall((N - 1, N + 2), S, (C0, C1), skip={(N, I)}).obj("near")); near_ = lambda n, sd, i: sd == S and N - 1 <= n < N + 2 and C0 <= i < C1
    O = [skin.facade((N - 14, N + 12), skip=near_), skin.interior((N - 14, N - 1)), skin.interior((N + 2, N + 12))]; [add(o) for o in O if o]
    s.u = add(glass.unit(w, h, (False, I % 2 == 0), seed=5, fresh=True).obj("unit"))
    # 달아 내리는 줄
    g = Geo(); ym = glass.FACE + .012 - .0825; bar = h + 1.05
    for x in (-w * .27, w * .27): tubes(g, [[x, ym, h + .10]], [[x * .92, ym, bar]], .0065, "wire", 7, False); tubes(g, [[x * .92, ym, bar + .02]], [[0, ym, bar + .85]], .0065, "wire", 7, False); boxes(g, [[x, ym, h + .125]], (.03, .03, .06), "galv")
    members(g, [[-w * .38, ym, bar]], [[w * .38, ym, bar]], rect(.06, .08, c=.008), "crane_yellow"); g.merge(hookblock(), xf([[0, ym, bar + .85]])[0]); tubes(g, [[0, ym, bar + 1.25]], [[0, ym + .02, 60]], .007, "wire", 7, False); q = g.obj("rig"); q.parent = s.u
    # 실내: 내화 피복한 보, 맨바닥, 조명, 코어
    g = Geo(); [g.merge(steel.slab(n)) for n in range(N - 1, N + 3)]; add(g.obj("slabs")); g = Geo(); [g.merge(steel.floor_steel(n, detail=1, m="fireproof")) for n in (N, N + 1, N + 2)]; add(g.obj("steel")); add(steel.columns(N - 1, N + 2).obj("cols")); add(steel.core(N - 1, N + 2).obj("core")); from lwt.rise import lamps, clutter; add(lamps(N).obj("lamps")); add(lamps(N + 1).obj("lamps1")); add(clutter(N, 3, 16, True).obj("clutter")); add(clutter(N + 1, 4, 14).obj("clutter1"))
    g = Geo(); P, Q = skin.lines(N, S); P1, Q1 = skin.lines(N + 1, S)                      # 슬래브 끝의 고정 철물
    for L_, NN in ((P, Q), (P1, Q1)):
        for j in range(C0, C1 + 1): n_ = NN[j]; x_ = np.cross(n_, Z); R = np.stack([x_, n_, Z], -1)[None]; boxes(g, [L_[j] - n_ * .36 + Z * .012], (.20, .30, .018), "steel_grey", R); boxes(g, [L_[j] - n_ * .24 + Z * .10], (.012, .09, .16), "steel_grey", R); tubes(g, [L_[j] - n_ * .40 + x_ * d + Z * .02 for d in (-.06, .06)], [L_[j] - n_ * .40 + x_ * d + Z * .055 for d in (-.06, .06)], .014, "galv", 6)
    add(g.obj("brackets"))
    # 사람: 문턱에 선 두 사람과 뒤에서 무전하는 사람
    s.men = []; n_ = M[:3, 1] * [1, 1, 0]; n_ = nrm(n_); x_ = M[:3, 0]; face = math.atan2(n_[0], -n_[1]); o = M[:3, 3]
    def man(act, dx, back, da, t0=0.0, **k_): p = o + x_ * dx - n_ * back; w_ = crew.Worker(act, (p[0], p[1], z0 + .02), face + da, parent=e, detail=1, **k_); s.men.append((w_, t0)); return w_
    s.push = [man("push", .355, .70, .03, .2, vest="vest_lime", hat="hat_yellow", jacket="work_khaki", trousers="work_grey", glove="glove_red"), man("push", -.365, .71, -.04, 2.1, vest="vest_orange", hat="hat_white", jacket="work_grey", trousers="work_navy")]; s.boss = man("signal", -1.9, 2.3, -.5, .4, vest="vest_lime", hat="hat_red", jacket="work_khaki", trousers="work_grey"); man("watch", 1.93, 2.55, .35, 0, vest="vest_lime", hat="hat_white", jacket="work_navy"); s.rad = add(gear.radio().obj("radio"))
    p = o + x_ * 1.6 - n_ * 1.7; add(gear.toolbox().obj("tb"), (p[0], p[1], z0), .8); p = o - x_ * 1.3 - n_ * 1.5; add(gear.bucket().obj("bk"), (p[0], p[1], z0)); p = o + x_ * .2 - n_ * 2.6; add(gear.coil().obj("cl"), (p[0], p[1], z0))
    for dx, bk, zz, en in ((-1.3, 2.6, 3.05, 120), (1.5, 2.8, 3.05, 120), (.2, 5.6, 3.05, 150), (-3.6, 4.8, 3.05, 110), (3.8, 5.0, 3.05, 110)): q = o + x_ * dx - n_ * bk + Z * (z0 - o[2] + zz); l = world.lamp("AREA", q, en * A.get("room", 1.5), size=1.2, size_y=.16, temp=5200, target=q - Z + n_ * .25); l.parent = e          # 실내 작업등
    W = lambda v: np.r_[T.true(v[:2]), v[2]]; D = lambda dx, out, z: W(o + x_ * dx + n_ * out + Z * z)
    def cam(t, f): k = world.ease(t, 1.3); return dict(eye=D(1.95 - .75 * k, 4.55 - 1.25 * k, 1.66 - .05 * k), at=D(-.22 + .10 * k, -.15, 1.72 - .22 * k), focus=4.7 - 1.3 * k)
    world.Cam(23, fstop=7).move(range(F[0], F[1] + 1), cam, shake=.10); return s


def hookblock():
    from lwt.kit import revolve
    g = Geo(); boxes(g, [[0, 0, .24]], (.10, .16, .26), "crane_yellow"); a = np.linspace(-.35, 1.25, 20) * np.pi; pipe(g, np.c_[np.zeros(20), .050 * np.cos(a), .045 + .050 * np.sin(a)], np.linspace(.008, .017, 20), "crane_grey", 10); tubes(g, [[0, 0, .12]], [[0, 0, .08]], .02, "crane_grey", 12); return g
