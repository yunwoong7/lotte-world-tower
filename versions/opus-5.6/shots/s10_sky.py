"""10. 하늘로. 76층에서 랜턴까지, 가을과 겨울과 봄이 지나간다. 현장이 치워지고 공원이 들어선다. 7초."""
from lwt import looks, master

F = (1, 168)
SKY = [dict(name="kloofendal_48d_partly_cloudy_puresky", strength=.85, tint=(1.03, 1.0, .97)), dict(name="citrus_orchard_road_puresky", strength=.62, sat=.4, tint=(.93, .98, 1.08)), dict(name="table_mountain_2_puresky", strength=.95), dict(name="kloofendal_38d_partly_cloudy_puresky", strength=1.05, tint=(1.03, 1.0, .97))]
WHEN = [(0, 0, 136, 24, 0), (1.9, 1, 160, 9, 0), (3.2, 3, 118, 24, 0), (5.0, 2, 232, 9, 0), (6.4, 0, 150, 20, 0)]
prog = lambda t: 76.0 + 62.6 * max(t / 7, 0.0)


class Shot:
    frames = F; grade = dict(exposure=.4, bloom_=.05, vignette=.22); render = dict(bounces=(6, 3, 5, 6, 0, 24))
    def update(s, f):
        t = (f - 1) / 24; w, az, n = master.weather(t, WHEN, 4); s.w.at(prog(t), t, f, w, az, n); s.t = t; snow = master.smooth(1.6, 2.2, t) * (1 - master.smooth(3.1, 3.9, t))
        if t < 2.2: master.season("autumn", "winter", master.smooth(1.0, 1.9, t), snow)
        elif t < 4.6: master.season("winter", "spring", master.smooth(3.4, 4.4, t), snow)
        else: master.season("spring", "summer", master.smooth(4.8, 6.0, t))
    def grade_at(s, f): return dict(exposure=.4 + .3 * master.smooth(1.5, 2.2, s.t) * (1 - master.smooth(3.0, 3.6, s.t)) + master.meter(s.w.w, (0, 0, .8, 0)), contrast=1.04)


def build(A): fr = A.get("frames") or A.get("range", F)[:2]; s = Shot(); s.w = master.Site(SKY, prog((min(fr) - 1) / 24) - .2, prog((max(fr) - 1) / 24) + .4); master.camera(); return s
