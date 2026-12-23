"""1. 빈 하늘. 2011년 봄 새벽, 석촌호수 너머 터파기가 끝난 구덩이. 구름과 해가 빠르게 지나간다. 5초."""
from lwt import looks, master

F = (1, 120)
SKY = [dict(name="qwantani_dawn_puresky", strength=.42, tint=(1.0, .97, .98)), dict(name="kloofendal_38d_partly_cloudy_puresky", strength=.95, tint=(1.05, 1.0, .95))]
WHEN = [(0, 0, 78, 7, 0), (2.1, 1, 98, 13, 0)]


class Shot:
    frames = F; grade = dict(exposure=.55, bloom_=.05, vignette=.22); render = dict(bounces=(6, 3, 4, 5, 0, 20))
    def update(s, f):
        t = (f - 1) / 24; w, az, _ = master.weather(t, WHEN, 2, 2.6); s.w.at(-8.5, t, f, w, az, .9 * max(0, 1 - t / 1.4)); master.season("spring", "summer", .05 * t)
    def grade_at(s, f): t = (f - 1) / 24; return dict(exposure=1.15 - .65 * min(t / 2.4, 1), contrast=1.04)


def build(A): s = Shot(); s.w = master.Site(SKY, -9, -8, people=False); master.camera(); return s
