"""3. 땅 위로. 지하 여섯 층에서 24층까지. 눈 덮인 겨울이 녹고 호숫가에 벚꽃이 핀다. 6초."""
from lwt import looks, master

F = (1, 144)
SKY = [dict(name="citrus_orchard_road_puresky", strength=.62, sat=.35, tint=(.93, .98, 1.08)), dict(name="kloofendal_48d_partly_cloudy_puresky", strength=.80, tint=(.97, 1.0, 1.04)), dict(name="table_mountain_2_puresky", strength=.95, tint=(1.02, 1.0, 1.0))]
WHEN = [(0, 0, 150, 9, 0), (1.5, 1, 128, 24, 0), (3.6, 2, 226, 10, 0), (5.0, 1, 140, 20, 0)]
prog = lambda t: -5.6 + 29.8 * max(t / 6, 0.0) ** .98


class Shot:
    frames = F; grade = dict(exposure=.5, bloom_=.05, vignette=.22); render = dict(bounces=(6, 3, 4, 5, 0, 20))
    def update(s, f): t = (f - 1) / 24; w, az, n = master.weather(t, WHEN, 3); s.w.at(prog(t), t, f, w, az, n); master.season("winter", "spring", master.smooth(2.5, 4.0, t), 1.0 - master.smooth(1.5, 3.1, t)); s.t = t
    def grade_at(s, f): return dict(exposure=.75 - .25 * master.smooth(1.1, 1.9, s.t) + master.meter(s.w.w, (0, 0, .8)), contrast=1.04)


def build(A): a, b = _span(A); s = Shot(); s.w = master.Site(SKY, prog((a - 1) / 24) - .2, prog((b - 1) / 24) + .4); master.camera(); return s


def _span(A): fr = A.get("frames") or A.get("range", F)[:2]; return min(fr), max(fr)
