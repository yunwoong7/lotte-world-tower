"""9. 정상부로. 107층 북서쪽 모서리. 크레인이 A형 프레임을 제자리로 내리고, 난간 앞의 사람들이 다리를 손으로 받아 맞춘다. 뒤로 한강과 아차산. 7초."""
import math
import numpy as np
from lwt import city, crown, gear, hands, looks, plant, skin, spec as T, steel, world
from lwt.kit import Geo, Z, boxes, hollow, members, ngon, nrm, pipe, rect, tubes
from shots.s06_beam import hook

F = (1, 168); N = 107; FOOT = 1.35


class Shot:
    frames = F; grade = dict(exposure=.45, bloom_=.05, vignette=.24); render = dict(bounces=(8, 4, 5, 6, 0, 24))
    def drop(s, t):
        """매달린 프레임의 자리와 돌아간 각도."""
        u = world.ease(t / 7.6, 1.5); return s.p + np.array([.22 * math.sin(t * .8) * (1 - u) ** 1.5 - .05 * (1 - u), .16 * math.sin(t * .63 + 1) * (1 - u) ** 1.5 + .10 * (1 - u), 1.28 * (1 - u) + .055]), math.radians(3.6 * (1 - u) ** 1.4 * math.cos(t * .55) + .4 * math.sin(t * 1.3) * (1 - u))
    def update(s, f):
        t = (f - 1) / 24; S = s.S; S.play(t); q, a = s.drop(t); s.frame.location = q; s.frame.rotation_euler = (math.radians(.35 * math.sin(t * .9)) * (1 - t / 9), math.radians(.45 * math.sin(t * .7 + .5)) * (1 - t / 9), a); c, k = math.cos(a), math.sin(a); W = lambda p: np.array([p[0] * c - p[1] * k, p[0] * k + p[1] * c, p[2]]) + q
        w = s.tag; A, B = w.grip("L", .8), w.grip("R", .8); e = W(s.A[1] * .52); s.rope.set(np.vstack([gear.sag(e, A, .30, 9), [B], [B + [.05, -.10, -.5]], [[w.o.location[0] + .3, w.o.location[1] - .25, .13]], [[w.o.location[0] + .65, w.o.location[1] - .30, .017]]])); gear.grasp(s.rad, s.boss, "L", (0, 0, 0), -gear.facing(s.boss)[0]); s.jib.rotation_euler[2] = s.jib0 + .003 * t; looks.turn("wave_t", t)


def build(A):
    az = A.get("sun", 272); looks.set_haze(15000, 640, near=(.42, .53, .70), sun=(.86, .80, .72), sun_dir=world.direction(az), sky=.8, ring=.06, power=3.0); world.hdri(A.get("hdri", "kloofendal_38d_partly_cloudy_puresky"), sun_az=az, strength=A.get("sky", 1.0), tint=(1.02, 1.0, .98)); city.all(rmax=A.get("rmax", 1e9)); s = Shot(); z0 = T.level(N); S = s.S = hands.Stage(z0); r = np.random.default_rng(9); pi = math.pi; O = np.array([0, 0, z0])
    # 이미 서 있는 것
    S.lift(steel.slab(N), "slab"); g = steel.floor_steel(N, m="primer"); g.merge(crown.rings(N, N, (0, 1))); S.lift(g, "steel"); S.lift(steel.slab(N - 1), "slab_dn"); top = N + 8; S.lift(steel.core(N - 1, top), "core"); S.add(plant.acs(T.level(top)).obj("acs"), (0, 0, T.level(top) - z0)); g = crown.boxcols(Geo(), N, 110, 0, ends=(1,)); crown.boxcols(g, N, 110, 1); g.merge(crown.diagrid(N, 113, (1,))); g.merge(crown.rings(108, 112, (1,))); S.lift(g, "others")
    for i in (1, 2, 3): g, p, _ = crown.aframe(0, i, cage=i == 1); S.add(g.obj(f"af{i}"), p - O)
    # 내려오는 프레임과 받는 자리
    g, p, Ft = crown.aframe(0, 0, foot=FOOT); s.p = p - O; s.A = Ft - p; hk = np.array([0, 0, 5.2]); d = nrm(s.A); g.merge(crown.sling(hk, [x * 1.9 + Z * .30 for x in d], .016)); from lwt.kit import xf; g.merge(hook(), xf([hk])[0]); tubes(g, [[x, 0, 6.1] for x in (-.14, .14)], [[x * .8, 0, 75] for x in (-.14, .14)], .013, "wire", 7, False); s.frame = S.add(g.obj("frame")); g = Geo(); f0 = Ft - O; e = -d
    for a, b, i in ((f0[0], e[0], 0), (f0[1], e[1], 1)):
        tubes(g, [a], [a + b * (FOOT - .10)], crown.rad(N), "primer_new", 40, False); hollow(g, [a + b * (FOOT - .16)], [a + b * (FOOT - .07)], ngon(crown.rad(N), 40), ngon(crown.rad(N) - .06, 40), "embed", smooth=True); crown.lugs(g, [a + b * (FOOT - .52)], [b], crown.rad(N), "primer_new", 4); boxes(g, [[a[0], a[1], -.02]], (1.5, 1.2, .05), "embed", yaw=-.05)
    S.add(g.obj("stubs"))
    # 크레인: 붐이 머리 위를 지난다
    b = np.array([3.5, -11.0]); v = s.p[:2] - b; D = float(np.hypot(*v)); lf = math.degrees(math.acos((D - 1.5) / 58.5)); g, m, hh = plant.crane(boom=58, scheme="red", luff=lf, hook=6, mast=30); zc = T.level(top) - z0 + 17; s.jib0 = math.atan2(-v[0], v[1]); s.jib = S.add(g.obj("crane"), (*b, zc), s.jib0); S.add(m.obj("mast"), (*b, zc)); g, m, hh = plant.crane(boom=52, scheme="orange", luff=66, hook=22, mast=30); S.add(g.obj("crane2"), (7.5, 9.0, zc - 5), -1.5); S.add(m.obj("mast2"), (7.5, 9.0, zc - 5))
    # 가장자리: 난간, 그물, 코어 벽의 걸이줄
    P = skin.floorplate(N, .62); a = np.arctan2(P[:, 1], P[:, 0]); g = Geo()
    for lo, hi in ((math.radians(47), math.radians(85)), (math.radians(97.5), math.radians(119)), (math.radians(127), math.radians(178)), (-pi, math.radians(-100))): j = np.where((a > lo) & (a < hi))[0]; j = j[np.argsort(a[j])]; crown.stanchions(g, np.c_[P[j], np.full(len(j), .012)], 2.0, 1.15, "rail_orange")
    pipe(g, gear.sag([-11.6, 12.95, 2.12], [11.6, 12.95, 2.12], .05, 40), .006, "wire", 7); boxes(g, [[x, 12.72, 2.12] for x in (-11.6, -4, 4, 11.6)], (.08, .5, .08), "crane_yellow"); S.add(g.obj("edge")); g = plant.net_band(z0 - 1.5, 1.5, "net_green"); g.merge(plant.net_fan(T.level(N - 1) - .4, m="net_blue", depth=2.8)); S.lift(g, "nets")
    # 사람
    k = f0[0] + e[0] * ((1.84 - f0[0][2]) / e[0][2]); hang = lambda x: (x, 12.95, 2.08); S.man("reach", k[0] + .02, k[1] - crown.rad(N) - .335, pi - .06, .3, anchor=hang(-9.6), slack=.25, vest="vest_orange", hat="hat_yellow", jacket="work_navy", trousers="work_grey"); k2 = f0[0] + e[0] * ((1.40 - f0[0][2]) / e[0][2]); S.man("push", k2[0] - .62, k2[1] - crown.rad(N) - .42, pi - .42, 1.1, anchor=hang(-11.2), slack=.25, vest="vest_lime", hat="hat_yellow", jacket="work_grey", trousers="work_black")
    k = f0[1] + e[1] * ((1.84 - f0[1][2]) / e[1][2]); S.man("reach", k[0], k[1] - .66, pi + .05, 1.4, anchor=hang(1.6), slack=.3, vest="vest_orange", hat="hat_yellow", jacket="work_navy", trousers="work_navy"); S.man("watch", k[0] + 2.6, k[1] - 1.8, pi + .5, .2, vest="vest_lime", hat="hat_white", jacket="work_grey"); s.boss = S.man("signal", -9.1, 14.15, pi * .80, .5, vest="vest_lime", hat="hat_white", jacket="work_navy", trousers="work_grey"); s.tag = S.man("pull", -4.6, 14.35, pi * .87, .6, vest="vest_lime", hat="hat_blue", jacket="work_khaki", trousers="work_navy")
    c1 = crown.spot(110, 0, .375)[0] - O; n1 = crown.normal(110, 0, [.375])[0]; q = c1 - n1 * 1.02 - Z * 1.02; tt = nrm(np.cross(Z, n1)); S.man("watch", *(q + tt * .7)[:2], pi * .5, .6, z=q[2], vest="vest_orange", hat="hat_yellow", jacket="work_navy"); S.man("lean", *(q - tt * .75 - n1 * .02)[:2], pi * .42, .2, z=q[2], vest="vest_lime", hat="hat_yellow", jacket="work_grey")
    s.rope = gear.Line(80, .0078, "rope_white", S.e, 8, "tag"); s.rad = S.add(gear.radio().obj("radio"))
    # 바닥의 물건
    S.scatter([(gear.toolbox, -12.2, 15.6, .7), (gear.bucket, -8.1, 15.3, 0), (gear.generator, -1.2, 13.6, .1), (gear.jug, -2.6, 13.5, 0), (gear.extinguisher, .2, 13.4, .5)]); S.add(gear.coil(.23, 7, .0078, "rope_white", .06, 2).obj("coil"), (-6.6, 13.7, .012)); S.add(gear.cable([(-1.6, 13.8), (-4, 15.2), (-7, 15.9), (-9.6, 15.7), (-11.4, 15.2), (-13.0, 13.4), (-13.4, 10)], .009, seed=3).obj("cable"), dz=.010); g = Geo(); boxes(g, [[3.4, 14.3, .06 + .021 * i] for i in range(12)], (2.44, 1.22, .019), "plywood", yaw=.05 + .02 * r.normal(0, 1, 12)); boxes(g, [[-3.2, 15.9, .30], [-2.3, 15.8, .24]], [(.62, .42, .5), (.5, .5, .42)], "#7f6a48,0.8", yaw=.2); boxes(g, [[-13.6, 9.6, .5]], (1.5, 1.1, 1.0), "tarp_blue", yaw=.1); q = r.uniform(-.5, .5, (30, 2)) * [.8, .6] + [-10.4, 15.6]; g.merge(gear.loose(q, 7, .010)); S.add(g.obj("bits"))
    e0, a0 = np.array(A.get("eye", [-17.3, 13.3, 1.80])), np.array(A.get("at", [-5.2, 18.3, 4.9]))
    world.Cam(A.get("lens", 19.5), fstop=9).move(range(F[0], F[1] + 1), lambda t, f: (lambda k: dict(eye=S.C(e0 + np.array([.55, .10, .10]) * k), at=S.C(a0 + np.array([-.6, -.2, -.85]) * k), focus=6.4))(world.ease(t, 1.3)), shake=.14); return s
