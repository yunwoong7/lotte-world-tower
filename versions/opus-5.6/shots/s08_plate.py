"""8번 컷의 배경판. 76층에서 동쪽으로 내다본 서울의 구름바다와 해돋이. 구름은 실제 체적이다. 카메라가 거의 움직이지 않는 컷이므로 넉넉한 화각으로 한 장을 찍어 먼 배경에 비춘다."""
import math
import bpy
import numpy as np
from lwt import city, looks, spec as T, world
from lwt.kit import Geo, boxes

EYE, LOOK, LENS, SUN = np.array([21.0, 4.0]), 91.0, 19.0, 87.0                 # 탑 좌표의 눈 자리, 바라보는 방위, 배경판 렌즈, 해의 방위


class Shot:
    frames = (1, 1); grade = dict(exposure=.2, bloom_=.05, vignette=0.0); render = dict(bounces=(24, 3, 3, 3, 20, 12), clamp=(0, 8))
    def update(s, f): looks.turn("wave_t", 2.0)


def cloud(lo=-900.0, hi=17000.0, half=11000.0, z0=8.0, z1=215.0, base=96.0, dens=.030, col=(.99, .99, .992), g=.42):
    """골짜기에 고인 아침 안개. 큰 물결 위에 꽃양배추 같은 덩어리가 얹히고 가장자리는 풀어진다."""
    me = Geo(); boxes(me, [[(lo + hi) / 2, 0, (z0 + z1) / 2]], (hi - lo, 2 * half, z1 - z0), "cw_dark"); o = me.obj("cloudsea"); m = bpy.data.materials.new("cloudsea"); m.use_nodes = True; m.node_tree.nodes.clear(); n = looks.Net(m.node_tree); p = n.pos(); q = n.xyz(p); flat = n.vec(q[0], q[1], n.mul(q[2], 1.35)); a = n.noise(n.vec(q[0], q[1], 0), 1 / 2300, 3, .5); warp = n.vm("ADD", flat, n.vm("SCALE", n.vm("SUBTRACT", n.noise(flat, 1 / 420, 3, .5, 1), (.5, .5, .5)), scale=190.0)); b = n.new("TexVoronoi", Vector=warp, Scale=1 / 330, _feature="SMOOTH_F1", Smoothness=.55).outputs["Distance"]; c = n.new("TexVoronoi", Vector=warp, Scale=1 / 120, _feature="SMOOTH_F1", Smoothness=.5).outputs["Distance"]; d = n.noise(flat, 1 / 46, 6, .62)
    far = n.fit(n.m("SQRT", n.add(n.mul(q[0], q[0]), n.mul(q[1], q[1]))), 1500, 9000); h = n.add(n.add(base, n.mul(n.sub(a, .5), 175.0)), n.add(n.mul(n.sub(.55, b), 92.0), n.mul(n.sub(.5, c), 34.0))); h = n.add(h, n.mul(far, 18.0)); f = n.add(n.m("DIVIDE", n.sub(h, q[2]), 15.0), n.mul(n.sub(d, .5), 2.6)); f = n.fit(f, 0.0, 1.6, smooth=True); v = n.new("VolumeScatter", tuple(col) + (1.0,), n.mul(f, dens), g); out = n.new("OutputMaterial"); n.put(out.inputs[1], v); o.data.materials.clear(); o.data.materials.append(m); return o


def scene(A):
    looks.set_haze(16000, 420, near=(.15, .18, .30), sun=(1.55, .66, .26), sun_dir=world.direction(SUN), sky=.55, ring=.05, power=5.0); world.hdri("qwantani_sunrise_puresky", sun_az=SUN, strength=A.get("sky", .34), sat=A.get("sat", 1.45), tint=(1.05, .96, .98)); return world.sun(SUN, 2.6, A.get("sunp", 11.0), "#ff8f45", .55)


def camera(lens=LENS):
    c = world.Cam(lens, clip=(5, 6e4)); e = np.r_[T.true(EYE), T.level(76) + 1.45]; c.put(e, e + world.direction(LOOK, -2.2) * 100); return c


def build(A):
    scene(A); city.ground(); city.water(); city.buildings(); city.lots(); city.lots("far", fine=False); city.bridges(); o = cloud(base=A.get("base", 84.0), dens=A.get("dens", .030)); o.rotation_euler[2] = math.radians(90 - LOOK); camera(A.get("lens", LENS)); c = bpy.context.scene.cycles; print("volume props", [k for k in dir(c) if "volume" in k])
    if hasattr(c, "volume_step_rate"): c.volume_step_rate = A.get("step", 1.0)
    c.volume_max_steps = 1024; return Shot()
