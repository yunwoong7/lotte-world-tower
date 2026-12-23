"""8. 숨 고르기. 76층, 서울이 구름에 잠긴 새벽. 밤일을 마친 사람들이 보에 걸터앉아 커피를 마시며 해돋이를 본다. 7초."""
import math
import bpy
import numpy as np
from lwt import crown, gear, hands, looks, near, plant, skin, spec as T, steel, world
from lwt.kit import Geo, Z, boxes, hsec, members, nrm, rect, tubes
from shots import s08_plate as bg

F = (1, 168); N = 76


class Shot:
    frames = F; grade = dict(exposure=.42, bloom_=.09, vignette=.28); render = dict(bounces=(8, 3, 4, 5, 0, 24), clamp=(0, 14))
    def update(s, f):
        t = (f - 1) / 24; S = s.S; S.play(t)
        for w, o, st in s.cups: gear.grasp(o, w, "R", (0, 0, 0)); st.at(t + 2 + 3 * w.t0, hands.tip(o, (0, 0, .05)), .55, (1.0, .74, .56), .10)
        looks.turn("wave_t", t * .5)


def plate(path):
    """미리 구운 구름바다를 카메라에만 보이는 먼 판에 비춘다."""
    c = bg.camera(); e, q = np.array(c.o.location), c.o.rotation_quaternion.to_matrix(); R = np.array(q); d = 5200.0; w, h = 18 / bg.LENS * d, 10.125 / bg.LENS * d; V = [e - R[:, 2] * d + R[:, 0] * x * w + R[:, 1] * y * h for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; g = Geo(); g.add(V, np.array([[0, 1, 2, 3]]), "cw_dark", [(0, 0), (1, 0), (1, 1), (0, 1)]); o = g.obj("plate"); m = bpy.data.materials.new("plate"); m.use_nodes = True; m.node_tree.nodes.clear(); n = looks.Net(m.node_tree); im = bpy.data.images.load(str(path)); im.colorspace_settings.name = "Linear Rec.709"; t = n.new("TexImage", _image=im, _extension="EXTEND", _interpolation="Cubic"); n.put(t.inputs[0], n.uv()); n.put(n.new("OutputMaterial").inputs[0], n.new("Emission", t.outputs[0], 1.0)); o.data.materials.clear(); o.data.materials.append(m)
    for k in ("diffuse", "transmission", "volume_scatter", "shadow"): setattr(o, "visible_" + k, False)
    bpy.data.objects.remove(c.o); return o


def build(A):
    bg.scene(A); s = Shot(); z0 = T.level(N); S = s.S = hands.Stage(z0); r = np.random.default_rng(8); pi = math.pi; plate(looks.HOME / "cache" / A.get("plate", "s08_plate.exr"))
    # 골조: 바닥, 다음 층의 기둥과 보, 아래층의 그물
    S.lift(steel.slab(N), "slab"); g = steel.floor_steel(N + 1, detail=1, m="primer"); Q, Q2 = T.hotel_columns(T.level(N + 1)), T.hotel_columns(T.level(N + 1)); members(g, np.c_[Q, np.full(len(Q), z0)], np.c_[Q2, np.full(len(Q2), T.level(N + 1) + 1.1)], hsec(.40, .40, .018, .028), "primer"); boxes(g, np.c_[Q, np.full(len(Q), z0 + .02)], (.62, .62, .04), "embed"); S.lift(g, "steel"); S.lift(steel.columns(N - 1, N, top=None), "cols"); g = plant.net_band(z0 - 1.30, 1.5, "net_green"); S.lift(g, "nets")
    P = skin.floorplate(N, .75); a = np.arctan2(P[:, 1], P[:, 0]); j = np.where((a > -1.3) & (a < 1.0))[0]; j = j[np.argsort(a[j])]; g = Geo(); crown.stanchions(g, np.c_[P[j], np.full(len(j), .012)], 2.4, 1.12, "rail_orange"); S.add(g.obj("edge"))
    # 걸터앉은 보와 받침목
    c, an = np.array([25.75, 1.55]), math.radians(78 - 90); f, l = np.array([math.cos(an), math.sin(an)]), np.array([-math.sin(an), math.cos(an)]); g = near.ibeam(5.2, .40, .20, .008, .013, "primer_new"); o = S.add(g.obj("seat"), (*c, .272), an + pi / 2); g = Geo(); [boxes(g, [[*(c + l * k), .036]], (.62, .09, .072), "timber", yaw=an) for k in (-1.7, .1, 1.9)]; S.add(g.obj("blocks"))
    seat = lambda k, b=.0: (*(c + l * k - f * (.02 + b)), an + pi / 2)
    x, y, a0 = seat(.55); m1 = S.man("sip", x, y, a0 + .10, .2, z=.012, vest="vest_orange", hat="hat_yellow", jacket="work_navy", trousers="work_grey", glasses=False); x, y, a0 = seat(-.42); m2 = S.man("sip", x, y, a0 - .06, 2.6, z=.012, vest="vest_lime", hat="hat_white", jacket="work_grey", trousers="work_navy", glasses=False); m1.t0, m2.t0 = 0.0, .7
    S.man("watch", 27.15, -2.55, an + pi / 2 + .12, .5, vest="vest_lime", hat="hat_blue", jacket="work_khaki", trousers="work_grey", glasses=False); S.man("walk", 25.3, -7.9, pi - .10, .2, vel=(-.10, 1.06, 0), vest="vest_orange", hat="hat_yellow", jacket="work_navy", trousers="work_black", glasses=False)
    s.cups = [(w, S.add(gear.cup().obj("cup")), hands.Fume(S, S.C([21.0, 4.0, 1.45]) * 0 + np.array([21.0, 4.0, 1.45]), 7, .055, .030, i + 3, (.004, .003))) for i, w in enumerate((m1, m2))]
    # 곁에 놓인 것: 보온병, 장갑, 공구함, 다음 일을 기다리는 자재
    g = Geo(); from lwt.kit import revolve, xf; revolve(g, [(0, 0), (.046, 0), (.048, .01), (.048, .235), (.036, .262), (.036, .31), (0, .31)], xf([[*(c + l * .08), .474]])[0], "chrome", 28); revolve(g, [(.0365, .262), (.040, .264), (.040, .318), (0, .322)], xf([[*(c + l * .08), .474]])[0], "#26282b,0.5", 28); S.add(g.obj("thermos"))
    S.scatter([(gear.toolbox, 25.0, 4.25, 1.1), (gear.bucket, 24.2, -1.8, 0), (gear.jug, 23.7, 3.35, 0)]); S.add(gear.coil(.23, 7, .0078, "rope_white", .06, 2).obj("coil"), (24.0, .7, .012)); S.add(gear.cable([(22.5, -3.4), (24.2, -2.8), (25.4, -3.6), (26.6, -4.6), (27.0, -7.0)], .009, seed=3).obj("cable"), dz=.010); g = Geo(); boxes(g, [[24.6, -4.9, .08 + .021 * i] for i in range(14)], (1.22, 2.44, .019), "plywood", yaw=.2 + .03 * r.normal(0, 1, 14)); q = r.uniform(-.5, .5, (24, 2)) * [.7, .5] + [24.9, 1.2]; g.merge(gear.loose(q, 5, .010)); S.add(g.obj("bits")); S.add(hands.tripod(1.9).obj("tripod"), (26.4, 5.6, .012), 2.2)
    e0, d = np.array([21.0, 4.0, 1.45]), world.direction(0) * 0; v = np.array([math.cos(math.radians(67 - bg.LOOK)), math.sin(math.radians(67 - bg.LOOK)), 0])
    world.Cam(A.get("lens", 27), fstop=7.1, clip=(.05, 2e4)).move(range(F[0], F[1] + 1), lambda t, f: (lambda k: dict(eye=S.C(e0 + v * .55 * k + Z * .06 * k), at=S.C(e0 + v * 6 + np.array([0, .10 - .25 * k, -.20 + .10 * k])), focus=4.9 - .5 * k))(world.ease(t, 1.3)), shake=.08); return s
