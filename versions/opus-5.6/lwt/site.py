"""공사 단계의 타워를 층 번호로 조립한다. 코어가 앞서고 철골·바닥·스크린·외장이 뒤따르는 간격은 현장 사진에서 셌다."""
import bpy
import numpy as np
from . import spec as T, steel, plant, skin
from .kit import Geo, Z, boxes, scatter, xf, yaw, rng, members, rect, tubes, aim, nrm, steady

LAG = dict(steel=7, deck=8, slab=9, screen=8, net=12, glass=17)      # 코어 윗면보다 몇 층 아래까지 와 있는가


def root(name="tower"):
    e = bpy.data.objects.new(name, None); e.rotation_euler[2] = T.ROT; bpy.context.scene.collection.objects.link(e); return e


def screens(n_top, parts, seed=3):
    """n_top층 바닥 바로 아래를 머리로 하는 노란 스크린 한 바퀴의 행렬."""
    rg = np.random.default_rng(seed); z = T.level(n_top); S = plant.around(z - 10, .62); M = []
    for k, (x, y, _, a, s) in enumerate(S):
        g = (k // 4); r = np.random.default_rng(seed * 100 + g).random()
        if r < .12: continue
        dz = -20.6 + (0 if r < .6 else -4.4 if r < .8 else 2.2)
        M.append(xf([[x, y, z + dz]], yaw(a))[0])
    return np.array(M)


def static(N, e, lower=6, glass=True, interior=True, cranes=True, acs=True):
    """코어 윗면이 N층 바닥일 때의 타워."""
    zc = T.level(N); st, dk, sl, sc, gl = (N - LAG[k] for k in ("steel", "deck", "slab", "screen", "glass")); objs = []
    add = lambda o: objs.append(o) if o else None
    add(steel.core(max(gl - 2, 1), N, top=zc).obj("core")); add(steel.columns(max(gl - 2, 1), st - 2).obj("cols")); add(steel.wall_starters(zc).obj("starters"))
    g = Geo()
    for n in range(max(gl - 1, 1), st + 1): g.merge(steel.floor_steel(n, m="primer" if n > sl - 3 else "fireproof" if n % 3 else "primer"))
    add(g.obj("steel"))
    g = Geo()
    for n in range(max(gl - 2, 1), dk + 1): g.merge(steel.slab(n, m="slab" if n <= sl else "deck_under"))
    add(g.obj("slabs"))
    g = Geo(); c = ["net_green", "net_blue", "net_green", "net_yellow", "net_green"]
    for k, n in enumerate(range(st, st - 4, -1)): g.merge(plant.net_band(T.level(n) - .3, 1.5, c[k % 5]))
    for n in range(gl + 1, sc - 3): g.merge(plant.net_band(T.level(n) - .1, 1.15, "net_green" if n % 2 else "net_orange"))
    g.merge(plant.net_fan(T.level(sc + 1) + .4)); g.merge(plant.net_fan(T.level(max(gl + 2, 2)), m="net_green", depth=2.6)); add(g.obj("nets"))
    p = plant.screen().obj("screen", hide=True); add(scatter("screens", p, screens(sc, p)))
    if acs:
        a = plant.acs(zc).obj("acs"); a.location[2] = zc; add(a)
        for (x, y, az, fold) in ((-6, 5, 2.2, (74, -30, -70)), (7, -5, .5, (80, -52, -84))):
            q, _ = plant.boom_placer(az=az, fold=fold); o = q.obj("cpb"); o.location = (x, y, zc + 2.2); add(o)
    if cranes:
        for k, (x, y, sch, az, lf, boom, up, mast) in enumerate(((-19.9, -7.5, "red", 200, 66, 60, 24, 46), (20.1, 6.5, "red", 60, 58, 60, 22, 46), (7.5, 19.3, "orange", 335, 70, 52, 17, 40), (-7.5, -19.6, "yellow", 140, 64, 52, 19, 40))):
            g, m, hk = plant.crane(boom=boom, scheme=sch, luff=lf, hook=20 + 6 * k, mast=mast); o = g.obj(f"crane{k}"); o.location = (x, y, zc + up); o.rotation_euler[2] = np.radians(az); add(o); o = m.obj(f"mast{k}"); o.location = (x, y, zc + up); add(o)
    g, *_ = plant.hoist_tower(T.level(max(gl - lower, 1)), T.level(st - 1), 1); add(g.obj("hoist"))
    if glass:
        z0 = max(gl - lower, 1); tip = lambda n, s, i: n > gl - (1 if (i * 7 + s * 3) % 11 < 4 else 0) - (2 if (i // 9 + s) % 4 == 1 else 0)
        add(skin.facade((z0, gl + 1), skip=tip)); add(skin.seam((z0, gl), sides=(0,)))
        if interior: add(skin.interior((z0, gl + 1)))
    for o in objs: o.parent = e
    return objs


steady(globals())
