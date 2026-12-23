"""14. 불을 켠다. 해가 지고, 마지막 장비가 내려가고, 이음선이 아래에서 위로 켜진 뒤 불꽃이 오른다. 15초. 제목은 편집에서 얹는다."""
import numpy as np
from lwt import fire, looks, master, skin, spec as T, world

F = (1, 360)
SKY = [dict(name="evening_road_01_puresky", strength=.62, tint=(1.12, .98, .86)), dict(name="qwantani_dusk_2_puresky", strength=.62)]
WHEN = [(0, 0, 268, 5, 0), (1.7, 1, 283, 3.5, .3), (4.6, None, 0, 0, 1)]
FIRE, SEAM = 8.5, (5.6, 8.3)
prog = lambda t: 139.0 + 13.4 * min(max(t / 4.4, 0.0), 1.0)


class Shot:
    frames = F; grade = dict(exposure=.5, bloom_=.08, vignette=.22); render = dict(bounces=(6, 3, 6, 6, 0, 24), clamp=(0, 14))
    def update(s, f):
        t = s.t = (f - 1) / 24; w, az, s.nt = master.weather(t, WHEN, 2, 2.2); w[1] = w[1] + .05 * master.smooth(4.0, 6.0, t); az[1] = 283 + 3.5 * min(t - 1.7, 4); s.w.at(prog(t), t, f, w, az, s.nt, drift=(.03 * min(t, 6) + .01 * max(t - 6, 0)) / max(t, 1e-3), speed=1.0); master.season("spring", "summer", .3)
        k = master.smooth(SEAM[0], SEAM[1], t); looks.turn("seam_z", -8 + 530 * k ** 1.25); looks.turn("seam_e", 26.0 * (1 + .5 * master.smooth(8.2, 8.5, t) * (1 - master.smooth(8.5, 9.4, t)))); looks.turn("seam_head", 3.0 * (1 - master.smooth(8.2, 8.8, t))); g = master.smooth(8.0, 8.7, t)
        for o in s.lan: o.data.energy = 5200 * g
        s.fire.at(t); e = sum(q.light(t)[0] for q in s.fire.sh); m = np.zeros(3)
        for q in s.fire.sh: m += np.array(looks.srgb(q.c)[:3]) * q.light(t)[0]
        s.sm = max(getattr(s, "sm", 0.0) * .93, e / 900); looks.turn("smoke", .5 * master.smooth(FIRE + .8, FIRE + 4.5, t)); looks.turn("smoke_c", tuple((m / max(e, 1e-3) * .6 + .25) * (.010 + .055 * min(e / 900, 1.4))))
    def grade_at(s, f): return dict(exposure=.5 + 1.15 * master.smooth(2.4, 5.4, s.t))


def build(A):
    fr = A.get("frames") or A.get("range", F)[:2]; s = Shot(); s.w = master.Site(SKY, prog((min(fr) - 1) / 24) - .2, prog((max(fr) - 1) / 24) + .4, cloud=.6, haze=.026); o = skin.seam_lights(); o.parent = s.w.e; s.lan = []
    for z in np.arange(505, 552, 6.5):                                      # 랜턴 안쪽의 불빛
        for sd in (-1, 1): p = np.r_[T.LAT * sd * 3.2, z]; l = world.lamp("POINT", p, 0, "#ffe6c2", 1.2); l.parent = s.w.e; s.lan.append(l)
    s.fire = fire.Show(fire.opening(FIRE), master.EYE); s.smoke = fire.Smoke(master.EYE); master.camera(); return s
