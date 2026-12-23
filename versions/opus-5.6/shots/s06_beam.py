"""6. 철골. 노을을 등지고 70층 높이로 보 한 줄이 내려온다. 두 사람이 손을 뻗어 받고, 한 사람이 줄을 당겨 돌린다. 7초."""
import math
import bpy
import numpy as np
from lwt import city, crew, crown, gear, looks, near, plant, site, skin, spec as T, steel, world
from lwt.kit import Geo, Z, boxes, hsec, members, nrm, pipe, rect, revolve, tubes, xf, yaw

F = (1, 168); N = 70
BX, BY = -26.6, 7.6                                                        # 보가 앉을 자리: x, 길이의 절반


class Shot:
    frames = F; grade = dict(exposure=.25, bloom_=.08, vignette=.26); render = dict(bounces=(8, 3, 5, 6, 0, 24))
    def update(s, f):
        t = (f - 1) / 24; u = world.ease(t / 7.4, 1.6)
        for w, o in s.men: w.play(t + o)
        z = 3.55 - 1.62 * u + .018 * math.sin(t * 2.1) * (1 - u * .6); a = math.radians(17 * (1 - u) ** 1.3 + 1.1 * math.sin(t * .9) * (1 - .7 * u)); x = BX + 2.35 - .35 * u + .05 * math.sin(t * 1.2); s.beam.location = (x, .25 * (1 - u), z); s.beam.rotation_euler = (math.radians(.7 * math.sin(t * 1.5)), math.radians(.35 * math.sin(t * 1.1)), math.pi / 2 + a); c, q = math.cos(math.pi / 2 + a), math.sin(math.pi / 2 + a); end = lambda v: np.array([x + c * v, .25 * (1 - u) + q * v, z - .1])
        w = s.tag; A, B = w.grip("L", .8), w.grip("R", .8); s.rope.set(np.vstack([gear.sag(end(-4.0), A, .22, 7), [B], [B + [.10, .0, -.5]], [[w.o.location[0] + .25, w.o.location[1] + .1, .12]], [[w.o.location[0] + .5, w.o.location[1] - .2, .015]]]))
        for w, l, an in s.lines: l.set(gear.lifeline(w, an, .35))
        s.jib.rotation_euler[2] = s.jib0 + .004 * t; gear.grasp(s.rad, s.boss, "L", (0, 0, 0), -gear.facing(s.boss)[0]); looks.turn("wave_t", t)


def build(A):
    az = A.get("sun", 262); looks.set_haze(8600, 520, near=(.34, .33, .42), sun=(2.1, 1.05, .46), sun_dir=world.direction(az), sky=.85, ring=.085, power=4.0); world.hdri(A.get("hdri", "citrus_orchard_road_puresky"), sun_az=az, strength=A.get("sky", .60), tint=(1.12, .98, .88), disc=A.get("disc", ("#ff9a48", 7.0, 1.7))); world.sun(az, 7.0, 6.5, "#ff9f52", .6); city.all(rmax=A.get("rmax", 1e9)); s = Shot(); e = site.root(); e.location[2] = T.level(N); r = np.random.default_rng(4); z0 = T.level(N)
    def add(o, loc=None, a=None):
        o.parent = e
        if loc is not None: o.location = loc
        if a is not None: o.rotation_euler[2] = a
        return o
    # 바닥 골조: 서쪽 칸은 아직 데크를 깔지 않았다
    g = steel.floor_steel(N, detail=1, m="primer_new"); o = add(g.obj("steel")); o.location[2] = -z0; g = steel.floor_steel(N - 1, m="primer"); g.merge(steel.floor_steel(N - 2, m="primer")); o = add(g.obj("steel_dn")); o.location[2] = -z0; o = add(steel.slab(N - 2).obj("slab_dn")); o.location[2] = -z0; o = add(steel.columns(N - 2, N + 1).obj("cols")); o.location[2] = -z0; o = add(steel.core(N - 1, N + 3).obj("core")); o.location[2] = -z0
    ex = -21.4; g = near.deck_edge(ex, -26, -11.6, 26, .010); add(g.obj("deck")); g = Geo(); boxes(g, [[ex - .03, 0, -.03]], (.06, 52, .10), "steel_grey"); q = np.array([(x, y, 0.0) for y in np.arange(-24, 24.1, 2.86) for x in np.arange(ex + .25, -12.2, .30)]); q = np.vstack([q + [0, -.05, 0], q + [0, .05, 0]]); g.merge(near_studs(q + r.normal(0, .006, q.shape) * [1, 1, 0])); add(g.obj("studs"))
    g = Geo(); crown.stanchions(g, [[ex + .25, -25, .02], [ex + .25, -8.6, .02]], 2.4, 1.15, "rail_orange"); crown.stanchions(g, [[ex + .25, 8.6, .02], [ex + .25, 25, .02]], 2.4, 1.15, "rail_orange"); tubes(g, [[ex + 1.2, y, 0] for y in (-8.4, 8.4)], [[ex + 1.2, y, 2.25] for y in (-8.4, 8.4)], .03, "rail_orange", 12); pipe(g, gear.sag([ex + 1.2, -8.4, 2.15], [ex + 1.2, 8.4, 2.15], .16, 30), .006, "wire", 7); add(g.obj("lifeline"))
    # 외곽보 바깥의 방지망과 아래층 그물
    g = plant.net_band(T.level(N - 1) - .3, 1.5, "net_green"); g.merge(plant.net_band(T.level(N - 2) - .3, 1.5, "net_blue")); o = add(g.obj("nets")); o.location[2] = -z0
    # 내려오는 보와 줄걸이, 후크
    L = 2 * BY - .5; g = near.ibeam(L, .48, .30, .015, .030, "primer_new"); g.merge(crown.sling([0, 0, 5.4], [[-L * .24, 0, .36], [L * .24, 0, .36]], .013)); g.merge(hook().merge(Geo()), xf([[0, 0, 5.4]])[0]); t = gear.sign("B2-70-17", .16, "#f2efe6,0.7").merge(Geo()); g.merge(t, xf([[1.9, -.0085, .02]])[0]); s.beam = add(g.obj("beam")); g = Geo(); tubes(g, [[x, 0, 6.3] for x in (-.14, .14)], [[x * .8, 0, 60] for x in (-.14, .14)], .013, "wire", 7, False); q = g.obj("falls"); q.parent = s.beam
    g, m, hk = plant.crane(boom=58, scheme="red", luff=63, hook=30, mast=46); s.jib = add(g.obj("crane"), (-6.5, 21.5, 27)); s.jib0 = s.jib.rotation_euler[2] = math.radians(140); add(m.obj("mast"), (-6.5, 21.5, 27)); g, m, hk = plant.crane(boom=56, scheme="yellow", luff=60, hook=24, mast=46); add(g.obj("crane2"), (-7.5, -19.6, 24), math.radians(200)); add(m.obj("mast2"), (-7.5, -19.6, 24))
    # 사람
    s.men, s.lines = [], []; pi = math.pi
    def man(act, x, y, a, t0=0.0, anchor=None, **k_):
        w = crew.Worker(act, (x, y, .012), a, parent=e, detail=1, **k_); s.men.append((w, t0))
        if anchor: s.lines.append((w, gear.Line(26, .0065, "rope_white", e, 7, "lanyard"), np.array(anchor, float)))
        return w
    a_ = -pi / 2; man("reach", ex + .62, -3.75, a_ + .10, .3, (ex + 1.2, -4.9, 2.06), vest="vest_orange", hat="hat_yellow", jacket="work_navy", trousers="work_grey"); man("reach", ex + .66, 3.15, a_ - .12, 1.5, (ex + 1.2, 4.3, 2.06), vest="vest_lime", hat="hat_yellow", jacket="work_grey", trousers="work_black"); s.tag = man("pull", ex + 2.4, -7.5, a_ + .35, .6, (ex + 1.2, -7.9, 2.10), vest="vest_lime", hat="hat_blue", jacket="work_khaki", trousers="work_navy"); s.boss = man("signal", ex + 3.9, 6.9, a_ - .5, .2, None, vest="vest_lime", hat="hat_white", jacket="work_navy", trousers="work_grey"); man("kneel", ex + 5.2, -11.5, 2.2, .3, None, vest="vest_orange", hat="hat_yellow", jacket="work_navy"); man("watch", ex + 6.4, 10.8, a_ - .3, .4, None, vest="vest_lime", hat="hat_white", jacket="work_grey")
    s.rope = gear.Line(80, .0078, "rope_white", e, 8, "tag"); s.rad = add(gear.radio().obj("radio"))
    for f_, x, y, a in ((gear.toolbox, ex + 1.75, 2.32, .5), (gear.bucket, ex + 5.0, 6.2, 1), (gear.generator, ex + 7.0, 13.6, 1.2), (gear.jug, ex + 6.2, 8.4, 0)): add(f_().obj(f_.__name__), (x, y, .012), a)
    add(gear.coil(.23, 7, .0078, "rope_white", .06, 2).obj("coil"), (ex + 3.1, -8.2, .012)); add(gear.cable([(ex + 6.5, 13), (ex + 5, 8), (ex + 4.2, 3), (ex + 3.6, -3), (ex + 4.5, -9)], seed=3).obj("cable"), (0, 0, .010)); g = Geo(); boxes(g, [[ex + 5.6, -1.0 + .0 * i, .06 + .021 * i] for i in range(9)], (1.22, 2.44, .019), "plywood", yaw=.1 + .03 * r.normal(0, 1, 9)); q = r.uniform(-.5, .5, (26, 2)) * [1.0, .7] + [ex + 3.7, -.9]; g.merge(gear.loose(q, 9, .010)); add(g.obj("bits"))
    C = lambda a: np.r_[T.true(np.array(a[:2], float)), a[2] + z0]
    def cam(t, f): k = world.ease(t, 1.3); return dict(eye=C([ex + 6.6 - .7 * k, -1.9 + 1.5 * k, 1.42 + .10 * k]), at=C([ex - 2.2, -.55 + .55 * k, 2.02 - .10 * k]), focus=5.9 - .6 * k)
    world.Cam(23, fstop=9).move(range(F[0], F[1] + 1), cam, shake=.13); return s


def near_studs(P): from lwt.gear import studs; return studs(P)


def hook():
    """후크 블록: 도르래 덮개, 스위블, 갈고리. 원점은 슬링이 걸리는 자리."""
    g = Geo(); boxes(g, [[0, 0, .95]], (.30, .56, .72), "crane_yellow"); [boxes(g, [[s * .17, 0, .95]], (.03, .66, .86), "crane_grey") for s in (-1, 1)]; [tubes(g, [[-.20, y, .98]], [[.20, y, .98]], .05, "galv", 16) for y in (-.16, .16)]; tubes(g, [[0, 0, .60]], [[0, 0, .34]], .055, "crane_grey", 18); a = np.linspace(-.35, 1.28, 26) * np.pi; pipe(g, np.c_[np.zeros(26), .135 * np.cos(a), .135 + .135 * np.sin(a)], np.linspace(.022, .046, 26), "crane_grey", 14); return g
