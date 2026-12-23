"""5. 크라운과 함께 오른다. 코어 윗면이 12층에서 76층까지 솟는 동안 해가 지고, 불을 켜고, 다시 해가 뜬다. 10초."""
import numpy as np
from lwt import looks, master, rise, world

F = (1, 240)
SKY = [dict(name="kloofendal_48d_partly_cloudy_puresky", strength=.85), dict(name="evening_road_01_puresky", strength=.62, tint=(1.12, .98, .86)), dict(name="qwantani_dusk_2_puresky", strength=.55), dict(name="qwantani_dawn_puresky", strength=.50), dict(name="kloofendal_38d_partly_cloudy_puresky", strength=1.15)]
WHEN = [(0, 0, 84, 46, 0), (2.95, 1, 236, 9, 0), (4.0, 2, 262, 8, .25), (5.0, None, 0, 0, 1), (6.6, 3, 88, 8, .35), (7.7, 4, 112, 30, 0)]
prog = lambda f: 12.4 + 64.2 * max((f - 1) / 240, 0.0) ** .96


class Shot:
    frames = F; grade = dict(exposure=.35, bloom_=.05, vignette=.22); render = dict(bounces=(6, 3, 5, 6, 0, 24))
    def update(s, f): t = (f - F[0]) / 24; w, az, s.nt = master.weather(t, WHEN, 5); s.w.at(prog(f), t, f, w, az, s.nt); master.season("summer")
    def grade_at(s, f): return dict(exposure=.48 + 1.12 * s.nt, contrast=1.06)


def build(A):
    fr = A.get("frames") or A.get("range", F)[:2]; s = Shot(); s.w = master.Site(SKY, prog(min(fr)) - .1, prog(max(fr)) + .3, near=True, cloud=.32, eye=False)
    def cam(t, f):
        z = rise.lev(prog(f)); az = 146 + 74 * t; d = 118 - 20 * t; v = world.direction(az); w = world.direction(az + 90); return dict(eye=v * d + np.array([0, 0, z + 34 - 10 * t]), at=w * 4 + np.array([0, 0, z - 17 + 2 * t]), lens=26)
    world.Cam(26).move(range(F[0], F[1] + 1), cam); return s
