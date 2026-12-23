"""7. 잇는다. 72층, 해가 막 진 뒤. 코어에서 내려온 아웃리거를 기둥 앞에서 볼트로 조이고, 그 옆 벨트트러스 기둥을 용접한다. 6초."""
import math
import numpy as np
from lwt import city, crown, gear, hands, looks, plant, rise, skin, spec as T, steel, world
from lwt.kit import Geo, Z, boxes, hsec, members, nrm, pipe, rect, tubes

F = (1, 144); N = 72
SP = 1.50                                                                   # 이음매: 기둥에서 사재를 따라 올라온 거리(m)
HOLD = (2.45, .65)                                                          # 볼트 하나를 조이는 시간, 다음으로 옮기는 시간


class Shot:
    frames = F; grade = dict(exposure=1.05, bloom_=.10, vignette=.28); render = dict(bounces=(8, 4, 5, 6, 0, 24))
    def update(s, f):
        t = (f - 1) / 24; S = s.S; S.play(t); w = s.bolter; k = 0.0 if t < HOLD[0] else world.ease((t - HOLD[0]) / HOLD[1], 2)
        m, R = gear.both(s.gun, w, gear.WR, gear.WL); q = m + R @ gear.SOCKET; d = s.B[0] * (1 - k) + s.B[1] * k - q; w.o.location = np.array(w.o.location) + np.r_[d[:2], 0]; on = 1.0 if k in (0.0, 1.0) else 0.0; m, R = gear.both(s.gun, w, gear.WR, gear.WL); s.gun.location = np.array(s.gun.location) + R[:, 0] * (.0009 * on * math.sin(t * 190)) + R[:, 2] * .0007 * on * math.sin(t * 233) + Z * d[2]
        gear.grasp(s.torch, s.welder, "R", (0, 0, -.01), -Z); p = hands.tip(s.torch, gear.TIP); a = gear.arc(t + .35); s.arc.location = p + [-.02, -.05, .02]; s.arc.data.energy = 330 * a; s.core.location = p; looks.turn("arc_e", 3600.0 * a); s.sp.at(t + 4, p, True, s.eye); s.sp.o.parent = S.e; s.fume.at(t + 3, p + [0, -.02, .05], .012 + .30 * a, k=.34); looks.turn("wave_t", t)
        for o in s.work: pass


def build(A):
    looks.NIGHT.update(on=1.0, street="#ffa04a", glow="#c98a5a", haze=.02); looks.set_haze(A.get("len", 15000), 520, sky=.75, ring=.055); az = A.get("sun", 287); world.hdri(A.get("hdri", "qwantani_dusk_2_puresky"), sun_az=az, strength=A.get("sky", .115), sat=A.get("sat", 1.0), tint=A.get("tint", (.98, .98, 1.10))); looks.turn("night", A.get("night", 1.1)); looks.turn("work", A.get("work", .16)); city.all(rmax=A.get("rmax", 1e9), lights=True)
    s = Shot(); S = s.S = hands.Stage(T.level(N)); r = np.random.default_rng(7); C = T.columns(T.level(N) - .15); pi = math.pi
    # 골조
    S.lift(steel.slab(N), "slab"); g = steel.floor_steel(N + 1, detail=1, m="primer"); S.lift(g, "steel73"); g = steel.floor_steel(N + 2, m="primer"); g.merge(steel.floor_steel(N, m="primer")); S.lift(g, "steel"); S.lift(steel.slab(N - 1), "slab_dn"); S.lift(crown.belt(N, N + 4, C, 1), "belt"); S.lift(crown.outriggers(N, N + 4, C, 1), "outriggers"); S.lift(crown.plated(N, N + 4, C), "plated"); S.lift(steel.core(N - 1, N + 5), "core"); S.lift(steel.columns(N - 2, N), "cols")
    S.lift(rise.lamps(N), "lamps")
    # 북서쪽 사재의 이음매: 옆면과 윗면의 덧판, 고장력 볼트
    c = C[7]; x0, y0, x1, y1 = T.core_box(T.level(N + 4)); a = np.array([x0 - .1, np.clip(c[1], y0 + .5, y1 - .5), T.level(N + 4) - 1.1 - S.z]); b = np.array([c[0] + c[2] / 2 + .05, c[1], .75]); d = nrm(a - b); n = nrm(np.array([d[1], -d[0], 0])); n = n * (-1 if n[1] > 0 else 1); u = nrm(np.cross(n, d)); u = u * np.sign(u[2]); o = b + d * SP; g = Geo()
    for sd in (1, -1): crown.plate3(g, o + n * sd * .25, d, u, n * sd, 1.10, 1.02, .030, "embed", (10, 8, .095), .0195)
    crown.plate3(g, o + u * .65, d, n, u, 1.10, .42, .030, "embed", (10, 3, .095), .0195); [boxes(g, [o + n * sd * .262 + d * e], (.10, 1.24, .014), "primer_new", np.stack([d, u, n * sd], -1)[None]) for sd in (1, -1) for e in (-.62, .62)]; boxes(g, [o + n * .2515], (.006, 1.30, .006), "cw_dark", np.stack([d, u, n], -1)[None])
    for q in (o + u * .65 + d * .9, o + u * .65 - d * .75): boxes(g, [q + u * .10], (.03, .24, .22), "primer_new", np.stack([d, n, u], -1)[None])     # 인양 고리
    S.add(g.obj("splice")); grid = np.array([o + n * .302 + d * (i - 4.5) * .095 + u * (j - 3.5) * .095 for i in range(10) for j in range(8)]); near = grid[np.argsort(np.abs(grid[:, 2] - 1.335) + .25 * np.abs(grid[:, 0] - (o[0] - .02)))[0]]; s.B = [near, near + (d + u) * .095]; print("bolts", np.round(s.B, 3), "splice", o.round(2))
    # 체인블록과 받침, 비계
    top = np.array([o[0] + .9, o[1] - .75, 3.6 - .75]); S.add(hands.chainblock(o + u * .65 + d * 1.9 + Z * 1.55, o + u * .75 + d * .95, 1).obj("chain")); S.add(hands.scaffold(1.8, .9, 1.9).obj("scaffold"), (-19.3, 11.0, .012), .08); S.add(hands.bottles().obj("bottles"), (-26.7, 8.1, .012), -2.3); S.add(hands.tripod(2.2).obj("tripod"), (-22.2, 12.4, .012), 1.25); S.add(hands.tripod(1.9).obj("tripod2"), (-29.0, 7.6, .012), 2.6)
    q = np.array([-22.2, 12.4, 2.2]); s.work = [S.lamp("AREA", q + [-.10, -.05, 0], 52, size=.55, size_y=.2, temp=5200, target=q + [-3.2, -1.1, -1.4]), S.lamp("AREA", (-28.9, 7.7, 1.9), 26, size=.55, size_y=.2, temp=4000, target=(-25.8, 10.8, 1.0))]
    # 용접하는 이음매: 벨트트러스 수직재 밑동
    p = np.array([-28.013, 11.482]); face = p[1] - .25 - .004; g = Geo(); boxes(g, [[p[0], face + .001, .335 + .62 * k] for k in (0,)], (.46, .012, .012), "weld"); boxes(g, [[p[0] + sx * .13, face - .008, .335] for sx in (-1, 1)], (.09, .016, .30), "primer_new"); boxes(g, [[p[0], face - .002, .335]], (.44, .003, .085), "embed"); S.add(g.obj("weldseam"))
    # 둘레의 난간과 그물, 바닥의 물건
    P = skin.floorplate(N, .42); i = (P[:, 0] < -14) & (P[:, 1] > -20); P = np.roll(P, -np.where(i & ~np.roll(i, 1))[0][0], 0)[:i.sum()]; print("edge", P.round(1).tolist()); g = Geo(); crown.stanchions(g, np.c_[P, np.full(len(P), .012)], 2.2, 1.15, "rail_orange"); S.add(g.obj("edge")); g = plant.net_band(T.level(N) - 1.45, 1.5, "net_green"); g.merge(plant.net_band(T.level(N - 1) - .6, 1.5, "net_blue")); S.lift(g, "nets")
    S.scatter([(gear.toolbox, -24.0, 10.9, .5), (gear.bucket, -25.9, 9.6, 0), (gear.generator, -25.6, 7.0, .5), (gear.extinguisher, -27.0, 8.9, .4), (gear.jug, -21.6, 10.5, 0), (gear.bucket, -23.5, 11.6, 1.1)])
    S.add(gear.cable([(-25.9, 7.2), (-26.0, 8.0), (-26.4, 8.9), (-27.2, 9.5), (-27.6, 9.9)], .0095, "rubber", .05, 1).obj("weldcable"), dz=.010); S.add(gear.cable([(-22.3, 12.2), (-21.5, 10.4), (-22.4, 8.4), (-24.8, 6.9), (-20.0, 4.0), (-14.0, 1.0)], .008, seed=2).obj("cb1"), dz=.010); S.add(gear.cable([(-24.9, 11.9), (-24.2, 11.2), (-23.2, 9.6), (-22.6, 7.4)], .0062, "#1d1e20,0.6", .08, 4).obj("guncord"), dz=.010)
    g = Geo(); boxes(g, [[-27.75, 10.55, .018]], (1.5, 1.3, .006), "#8d8f8a,0.8"); boxes(g, [[-20.4, 6.9, .05 + .13 * k] for k in range(3)], (2.6, .12, .10), "timber", yaw=.2); q = r.uniform(-.5, .5, (34, 2)) * [.9, .7] + [-24.2, 11.3]; g.merge(gear.loose(q, 3, .010)); q = r.uniform(-.5, .5, (60, 2)) * [1.3, 1.0] + [-27.6, 10.4]; tubes(g, np.c_[q, np.full(60, .024)], np.c_[q + r.normal(0, .035, (60, 2)), np.full(60, .024)], .0016, "#8f8b80,0.6", 5); S.add(g.obj("bits"))
    # 사람
    w = s.bolter = S.man("bolt", s.B[0][0] - .158, s.B[0][1] - .665, pi, warp=lambda t: .05 + 2.30 * (0 if t < HOLD[0] else world.ease((t - HOLD[0]) / HOLD[1], 2)) + .10 * math.sin(t * 1.3), vest="vest_orange", hat="hat_yellow", jacket="work_navy", trousers="work_grey", glasses="lens_clear")
    s.welder = S.man("weld", p[0] - .07, face - .72, pi, .2, weld=True, vest=None, hat="hat_white", jacket="leather", trousers="work_navy", glove="glove_red"); s.gun = S.add(gear.wrench().obj("gun")); s.torch = S.add(gear.torch().obj("torch"))
    S.man("point", -25.34, 19.13, pi * .62 + pi, .9, vest="vest_lime", hat="hat_white", jacket="work_grey", trousers="work_navy", glasses="lens_clear"); S.man("watch", -24.55, 19.92, pi * .70 + pi, .4, vest="vest_lime", hat="hat_blue", jacket="work_navy", trousers="work_grey", glasses="lens_clear")
    g = Geo(); from lwt.kit import revolve; revolve(g, [(0, -.004), (.004, 0), (0, .004)], None, "arc_core", 12); s.core = S.add(g.obj("core_pt")); s.arc = S.lamp("POINT", (0, 0, 0), 0, size=.012, temp=8200, name="arc"); s.eye = np.array(A.get("eye", [-20.7, 5.7, 1.28])); s.sp = gear.Sparks(1500, 330.0, (1.0, 4.4), (.35, 1.15), .014, 3, .0013, 1.0, .35); s.fume = hands.Fume(S, s.eye, 12, .5, .42)
    # 용접 손의 자리를 이음매에 맞춘다
    s.welder.play(.2); gear.grasp(s.torch, s.welder, "R", (0, 0, -.01), -Z); q = hands.tip(s.torch, gear.TIP); l = np.array(s.welder.o.location); s.welder.o.location = l + [0, face - .010 - q[1], 0]; print("weld tip z", q.round(3), "face", round(face, 3))
    at = np.array(A.get("at", [-26.1, 11.2, 1.72])); e1 = s.eye + np.array([-.75, .45, .06])
    world.Cam(A.get("lens", 30), fstop=4.0).move(range(F[0], F[1] + 1), lambda t, f: (lambda k: dict(eye=S.C(s.eye * (1 - k) + e1 * k), at=S.C(at + np.array([.25, .1, .02]) * k), focus=7.4 - .8 * k))(world.ease(t, 1.3)), shake=.10); return s
