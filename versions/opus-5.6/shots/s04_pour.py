"""4. 코어 윗면. 34층 높이, 아침 해를 안고 벽을 친다. 호스를 든 사람, 진동기를 넣는 사람, 철근을 묶는 사람, 어깨에 메고 가는 사람. 6초."""
import math
import numpy as np
from lwt import city, crew, gear, looks, near, plant, site, spec as T, steel, world
from lwt.kit import Geo, Z, boxes, members, nrm, pipe, rect, revolve, tubes, xf, yaw

F = (1, 144); N = 34; HX = -7.2                                             # 타설 지점의 x


class Shot:
    frames = F; grade = dict(exposure=.35, bloom_=.06, vignette=.24); render = dict(bounces=(8, 4, 5, 6, 0, 24))
    def update(s, f):
        t = (f - 1) / 24
        for w, o, v in s.men:
            w.play(t + o)
            if v is not None: w.o.location = v[0] + v[1] * t
        h, p, st, g1 = s.hose_man, s.poke_man, s.sig, s.tie
        a, b = h.grip("L", .8), h.grip("R", .8); f1, l1, u1 = gear.facing(h); c = (a + b) / 2 + f1 * .05; tip = s.tip + np.array([.10 * math.sin(t * 1.1), .06 * math.sin(t * .8 + 1), .03 * math.sin(t * 2.3)]); dn = np.array([c[0] + .02 * math.sin(t * 5), 16.80, -.04]); s.hose.set([tip, tip + [0, .02, -.9], (tip + a) / 2 + [.02, .13, .1], a + f1 * .04 + Z * .25, a + f1 * .04, b + f1 * .05, b + f1 * .20 - Z * .42, dn])
        a, b = p.grip("L", .8), p.grip("R", .8); f1, l1, u1 = gear.facing(p); q = b + f1 * .10 - Z * .25; s.vib.set([[-3.2, 19.2, .06], [-5.4, 18.7, .03], [-7.2, 19.0, .03], [-8.0, 18.75, .03], [-8.38, 18.48, .16], [-8.50, 18.22, .55], a + l1 * .16 - f1 * .04 - Z * .10, a, b, q, [q[0], 16.98, -.05]]); d = nrm(np.array([q[0], 16.98, -.05]) - q); gear.place(s.head, np.array([q[0], 16.98, -.12]), nrm(np.cross(d, Z + .1)), nrm(np.cross(d, np.cross(d, Z + .1))), d)
        w = s.puller; a, b = w.grip("L", .8), w.grip("R", .8); j = s.hose.path[int(len(s.hose.path) * .52)]; s.rope.set(np.vstack([gear.sag(j, a, .10, 6), [b], [b + [-.05, -.05, -.45]], [[-8.22, 14.34, .25]], [[-8.28, 14.02, .02]]]))
        gear.grasp(s.rad, st, "L", (0, 0, 0), -gear.facing(st)[0]); gear.grasp(s.cut, g1, "R")
        c = (np.array(s.lads[0].o.location) + np.array(s.lads[1].o.location)) / 2; q = s.lads[0].grip("R"); s.bars[0].location = (q[0] + .04, c[1], q[2] - .012)
        looks.turn("wave_t", t)


def build(A):
    looks.set_haze(7600, 420, near=(.50, .56, .64), sun=(1.25, .92, .62), sun_dir=world.direction(A.get("sun", 104)), sky=.85, ring=.075, power=3.0); world.hdri(A.get("hdri", "evening_road_01_puresky"), sun_az=A.get("sun", 104), strength=A.get("sky", .54), tint=(1.04, 1.0, .97)); world.sun(A.get("sun", 104), 14.5, 7.0, "#ffcf98", .6); city.all(rmax=A.get("rmax", 1e9)); s = Shot(); e = site.root(); e.location[2] = T.level(N) + .3; r = np.random.default_rng(4)
    def add(o, loc=None, a=None):
        o.parent = e
        if loc is not None: o.location = loc
        if a is not None: o.rotation_euler[2] = a
        return o
    x0, y0, x1, y1 = T.core_box(T.level(N)); wy = 16.8; th = .8
    # 북쪽 외벽: 앞쪽은 치는 중, 뒤쪽은 철근을 엮는 중
    a_, m_, b_ = np.array([x0 - .2, wy]), np.array([-1.2, wy]), np.array([x1 + .2, wy])
    add(near.wall_rebar(a_, m_, th, -.28, 1.05, rows=(.42,), seed=1, lap=.55, skip=((abs(HX - .34 - a_[0]), abs(HX + .34 - a_[0])),)).obj("cage0")); add(near.wall_rebar(m_, b_, th, -.28, 2.0, rows=np.arange(.30, 2.05, .20), seed=2, lap=.8).obj("cage1")); add(near.forms(a_, b_, th).obj("forms"))
    u, v = np.meshgrid(np.linspace(0, m_[0] - a_[0], 260), np.linspace(-th / 2, th / 2, 14)); X = a_[0] + u; q = np.random.default_rng(3); bump = .02 * np.sin(X * 7 + v * 9) + .014 * np.sin(X * 17 + 3 * np.sin(v * 14)) + .010 * np.sin(X * 31 - v * 21); zc = -.07 + .13 * np.exp(-((X - HX) / .55) ** 2) + .05 * np.exp(-((X - HX - .9) / 1.3) ** 2) - .42 * np.clip((X - HX - 1.0) / 3.6, 0, 1) + bump; g = Geo(); from lwt.kit import sheet; sheet(g, np.dstack([X, wy + v, zc]), "wet_concrete", True, True, uv=np.dstack([X, v])); add(g.obj("fresh"))
    # 나머지 벽의 이음 철근과 거푸집 윗단
    W = [w for w in T.core_walls(T.level(N)) if w[1] < 16.0]; P, S = [], []
    for k, w in enumerate(W):
        lx, ly = w[2] - w[0], w[3] - w[1]
        if lx > ly: c = (w[1] + w[3]) / 2; add(near.wall_rebar((w[0], c), (w[2], c), max(ly, .3), -.28, 1.5, rows=(.35, .55) if k % 2 else (), seed=20 + k, lap=.8, r=.014).obj(f"w{k}")); boxes_ = [((w[0] + w[2]) / 2, c + sd * (ly / 2 + .03), -.6) for sd in (-1, 1)]; P += boxes_; S += [(lx, .06, 1.4)] * 2
        else: c = (w[0] + w[2]) / 2; add(near.wall_rebar((c, w[1]), (c, w[3]), max(lx, .3), -.28, 1.5, rows=(.35, .55) if k % 2 else (), seed=20 + k, lap=.8, r=.014).obj(f"w{k}")); P += [(c + sd * (lx / 2 + .03), (w[1] + w[3]) / 2, -.6) for sd in (-1, 1)]; S += [(.06, ly, 1.4)] * 2
    g = Geo(); boxes(g, P, S, "form_face"); add(g.obj("inner_forms"))
    # 작업대: 벽 사이 칸마다 널판
    X_, Y_ = np.arange(x0 + .95, x1 - .5, 2.44), np.arange(y0 + .95, 16.0, 1.22); blk = lambda x, y, w_, h_: any(x < w[2] + .12 and x + w_ > w[0] - .12 and y < w[3] + .12 and y + h_ > w[1] - .12 for w in W); R = []
    for y in Y_:
        for x in X_:
            if not blk(x, y, 2.44, 1.22): R.append((x, y, min(x + 2.44, x1 - .95), min(y + 1.22, 16.12)))
            else: R += [(xx, y, xx + .61, min(y + 1.22, 16.12)) for xx in np.arange(x, x + 2.4, .61) if not blk(xx, y, .61, 1.22) and xx + .61 < x1 - .9]
    g = near.planks(R, 0.0, 5); g.merge(near.planks([(x0 - 2.9, 17.62, x1 + 2.9, 19.78), (x0 - 2.9, 16.1, x0 - 1.0, 17.62), (x1 + 1.0, -12, x1 + 2.9, 17.62)], 0.0, 6)); add(g.obj("deck"))
    add(near.guard([[x0 - 2.9, 8, 0], [x0 - 2.9, 19.75, 0], [x1 + 2.9, 19.75, 0], [x1 + 2.9, -12, 0]], 1.25, "net_green", seed=3).obj("guard"))
    g = Geo()                                                                     # 아래 단의 천막
    for i in range(14): x = x0 - 2.9 + i * 2.99; [plant.cloth(g, (x + .04, 19.86), (x + 2.95, 19.86), z, z + 3.4, np.array([0, 1.0]), "acs_cloth", 8, 8, .10, .07) for z in (-3.7, -7.4, -11.1)]
    add(g.obj("skirt"))
    # 분배기: 지금 치는 붐과 저쪽에서 쉬는 붐
    base = np.array([-3.0, 9.0]); tgt = np.array([HX + .1, 16.55]); az = math.atan2(*(tgt - base)[::-1]); q_, tip = plant.boom_placer(reach=(9.0, 8.6, 6.4), fold=(86, -34, -80), az=az, h=6.6, hose=False); D = np.hypot(tip[0], tip[1]); az2 = math.atan2(*(tgt - base)[::-1]); k = np.hypot(*(tgt - base)) / D; o = add(q_.obj("cpb"), (*(tgt - np.array([math.cos(az2), math.sin(az2)]) * D), -.6)); s.tip = np.array([o.location[0] + tip[0], o.location[1] + tip[1], tip[2] - .6]); print("boom tip", s.tip.round(2), "base", np.array(o.location).round(2)); s.hose = gear.Line(90, .066, "rubber", e, 16, "hose")
    q_, _ = plant.boom_placer(az=2.4, fold=(74, -20, -78)); add(q_.obj("cpb2"), (9.5, -7.5, -1.5))
    # 크레인: 북쪽과 동쪽
    for k, (sch, x, y, lf, bm, up, a) in enumerate((("orange", 11.5, 23.4, 68, 52, 19, 300), ("red", 26.5, 4.5, 62, 58, 26, 30))): g, m, hk = plant.crane(boom=bm, scheme=sch, luff=lf, hook=24, mast=42); add(g.obj(f"cr{k}"), (x, y, up), math.radians(a)); add(m.obj(f"ms{k}"), (x, y, up)); g = Geo(); members(g, [[x - 1.2, y - 1.2, -1.5], [x + 1.2, y - 1.2, -1.5]], [[x - 2.4, 19.9 if k == 0 else y, -1.5], [x + 2.4, 19.9 if k == 0 else y, -1.5]], hsec_(), "crane_white"); add(g.obj(f"tie{k}"))
    # 사람
    s.men = []; pi = math.pi
    def man(act, x, y, a, t0=0.0, vel=None, **k_): w = crew.Worker(act, (x, y, 0), a, parent=e, detail=1, **k_); s.men.append((w, t0, None if vel is None else (np.array([x, y, 0.0]), np.array(vel, float)))); return w
    s.hose_man = man("hose", HX, 16.10, pi, .4, vest="vest_orange", hat="hat_yellow", jacket="work_navy", trousers="work_black", glove="glove_red"); s.poke_man = man("poke", -9.15, 17.98, 0, .2, vest="vest_lime", hat="hat_yellow", jacket="work_grey", trousers="work_navy"); s.sig = man("signal", -6.2, 12.9, pi * .88, .5, vest="vest_lime", hat="hat_white", jacket="work_navy", trousers="work_grey"); s.tie = man("bolt", .9, 16.02, pi, 0, vest="vest_lime", hat="hat_yellow", jacket="work_khaki", trousers="work_grey"); man("bolt", 3.3, 17.60, 0, 1.1, vest="vest_orange", hat="hat_yellow", jacket="work_navy", trousers="work_grey"); man("reach", 6.5, 15.98, pi, .4, vest="vest_lime", hat="hat_yellow", jacket="work_grey", trousers="work_black")
    s.lads = [man("carry", -1.2, 7.0 - 5.3 * i, pi, .31 * i, (0, 1.17, 0), vest=("vest_orange", "vest_lime")[i], hat="hat_yellow", jacket=("work_grey", "work_navy")[i], trousers="work_navy") for i in range(2)]
    s.rope = gear.Line(60, .0075, "rope_white", e, 8, "rope"); add(gear.coil(.20, 6, .0075, "rope_white", .05, 3).obj("coil3"), (-8.30, 13.86, 0))
    s.puller = man("pull", -8.05, 14.6, pi * .93, .8, vest="vest_orange", hat="hat_blue", jacket="work_grey", trousers="work_grey"); man("tie", 3.3, 11.2, pi * .6, .3, vest="vest_lime", hat="hat_yellow", jacket="work_navy"); man("kneel", 7.2, 12.9, pi * 1.2, .9, vest="vest_orange", hat="hat_yellow", jacket="work_khaki"); man("watch", 9.4, 14.6, pi * 1.35, 0, vest="vest_lime", hat="hat_white", jacket="work_navy"); man("point", 10.4, 14.2, pi * 1.2, 1.0, vest="vest_lime", hat="hat_red", jacket="work_grey"); man("walk", 14.5, 18.7, -pi / 2, 0, (-1.15, 0, 0), vest="vest_orange", hat="hat_yellow", jacket="work_navy"); man("bolt", 11.0, 9.1, pi * 1.5, .6, vest="vest_lime", hat="hat_yellow"); man("tie", .6, 6.0, pi * 1.4, .6, vest="vest_orange", hat="hat_yellow", jacket="work_grey")
    s.vib = gear.Line(110, .0175, "rubber", e, 10, "vib"); g = Geo(); revolve(g, [(0, -.24), (.012, -.235), (.024, -.20), (.024, .20), (.018, .23)], None, "chrome", 20); s.head = add(g.obj("poker")); s.rad = add(gear.radio().obj("radio")); s.cut = add(gear.cutter().obj("cutter")); g = Geo(); q = np.random.default_rng(8); members(g, [[-4.6 - q.random() * .3, y, z] for y, z in ((-.02, 0), (.025, .002), (.0, .032), (.05, .03))], [[4.4 + q.random() * .3, y, z - .03] for y, z in ((-.02, 0), (.025, .002), (.0, .032), (.05, .03))], __import__("lwt.kit", fromlist=["ngon"]).ngon(.013, 9), "rebar_rib", smooth=True); s.bars = [add(g.obj("shoulder"), (-1.2, 4.3, 1.5), pi / 2)]
    # 발밑의 물건
    for f_, x, y, a in ((gear.toolbox, -12.9, 15.2, .4), (gear.bucket, -11.7, 15.65, 0), (gear.bucket, -7.4, 13.2, 1), (gear.jug, -13.3, 14.5, 0), (gear.extinguisher, -14.6, 15.75, .5), (gear.generator, 1.6, 19.05, .03), (gear.bucket, 1.9, 15.2, 0), (gear.toolbox, 5.0, 14.4, 1.3)): add(f_().obj(f_.__name__), (x, y, 0), a)
    add(gear.rebar_bundle(7.0, 26, .016, 1).obj("rb1"), (-13.0, 10.2, 0), .05); add(gear.rebar_bundle(4.6, 34, .013, 2).obj("rb2"), (4.45, 13.4, 0), pi / 2 - .03); add(gear.coil(.24, 7, seed=1).obj("coil1"), (-12.2, 14.7, 0)); add(gear.coil(.17, 5, .003, seed=2).obj("coil2"), (.2, 15.3, 0)); add(gear.cable([(-10.8, 18.6), (-13, 18.2), (-15.4, 17.0), (-16.2, 15.4), (-13.4, 13.4), (-8, 13.7), (-3, 14.6), (3, 14.9)], seed=2).obj("cb1")); add(gear.cable([(-14.5, 13.2), (-9, 11.6), (-2, 11.9), (6, 13.6)], .010, "#1d1e20,0.6", seed=5).obj("cb2")); add(gear.sign("안전제일", .26, "#ffffff,0.5", "#0a7a3c,0.6").obj("sg1"), (-1.5, 19.70, .66), 0); add(gear.sign("추락주의", .24, "#111111,0.5", "#e8c21c,0.5").obj("sg2"), (6.6, 19.70, .66), 0)
    g = Geo()                                                                     # 투광등과 자재 더미
    for x in (-15.4, -6.4, 2.6, 11.6): tubes(g, [[x, 19.72, 0]], [[x, 19.72, 3.1]], .024, "galv", 10); boxes(g, [[x, 19.60, 3.05]], (.42, .14, .30), "cw_dark"); boxes(g, [[x, 19.525, 3.05]], (.37, .01, .25), "#dfe3e4,0.1")
    boxes(g, [[13.6, 11.6, .09 + .021 * i] for i in range(16)], (2.44, 1.22, .019), "plywood", yaw=.03 * r.normal(0, 1, 16)); boxes(g, [[12.6, 14.9, .55]], (1.6, 1.1, 1.05), "tarp_blue", yaw=.1); boxes(g, [[1.7, 13.6, .05 + .10 * i] for i in range(4)] + [[1.9, 13.75, .05 + .1 * i] for i in range(3)], (3.6, .09, .09), "timber", yaw=.12); add(g.obj("stuff"))
    C = lambda a: np.r_[T.true(np.array(a[:2], float)), a[2] + e.location[2]]
    def cam(t, f): k = world.ease(t, 1.3); return dict(eye=C([-12.9 + 1.0 * k, 14.55 - .10 * k, 1.95 + .22 * k]), at=C([-3.0 + 1.2 * k, 17.75, 1.42 + .02 * k]), focus=5.6 - .8 * k)
    world.Cam(24, fstop=8).move(range(F[0], F[1] + 1), cam, shake=.12); return s


def hsec_(): from lwt.kit import hsec; return hsec(.25, .2, .01, .014)
