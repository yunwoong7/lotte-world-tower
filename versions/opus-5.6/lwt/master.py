"""고정 카메라. 탑에서 남남동쪽으로 620 m 떨어진 하늘 180 m에서 석촌호수 너머 현장을 지켜본다. 롯데월드, 잠실대교로 가는 큰길, 한강과 아차산이 한 화면에 든다. 모든 시간 흐름 컷이 이 자리를 쓴다."""
import bpy
import numpy as np
from . import city, looks, rise, site, spec as T, world, yard

EYE, UP, DOWN, ROOF = (304.0, -540.0, 180.0), .84, .46, (802071228,)       # 높이 정보가 틀린 호숫가 매점은 세우지 않는다
LEAF = dict(spring=("#a9b86a", "#8fa552", .55, .42, .03), summer=("#5a6e30", "#7f8f45", 1.0, 1.0, .03), autumn=("#ac8a40", "#91602f", .8, 1.0, .13), winter=("#6b5b45", "#5a4c3a", .06, 1.0, .03))
MALL = (357630220, 357630219)
smooth = lambda a, b, t: (lambda u: u * u * (3 - 2 * u))(float(np.clip((t - a) / (b - a), 0, 1)))


def season(a, b=None, t=0.0, snow=0.0):
    """계절 a에서 b로 t만큼. 잎 색 둘, 잎의 밀도, 벚꽃이 핀 나무의 문턱."""
    p, q = LEAF[a], LEAF[b or a]; m = lambda i: tuple(np.array(looks.srgb(p[i])[:3]) * (1 - t) + np.array(looks.srgb(q[i])[:3]) * t); looks.turn("leaf_a", m(0)); looks.turn("leaf_b", m(1)); looks.turn("leaf_n", p[2] * (1 - t) + q[2] * t); looks.turn("bloom_cut", p[3] * (1 - t) + q[3] * t); looks.turn("leaf_h", p[4] * (1 - t) + q[4] * t); looks.turn("snow", snow)


def year(t, K):
    """계절표 K = [(초, 이름)…]를 따라 잎을 바꾼다."""
    i = max(k for k, (a, _) in enumerate(K) if a <= max(t, K[0][0])); a, p = K[i]
    if i + 1 == len(K): return season(p)
    b, q = K[i + 1]; season(p, q, smooth(a, b, t))


def weather(t, K, n, x=.7):
    """하늘표 K = [(시작 초, 층 번호 또는 None, 해의 방위, 초당 도, 밤 0–1)…] → 층의 무게, 방위, 밤의 정도. x초 동안 겹쳐 넘어간다."""
    w, az, nt = np.zeros(n), np.full(n, 180.0), 0.0
    for i, (t0, l, a, v, k) in enumerate(K):
        u = 1.0 if i == 0 else smooth(t0 - x / 2, t0 + x / 2, t); d = 1.0 if i + 1 == len(K) else 1 - smooth(K[i + 1][0] - x / 2, K[i + 1][0] + x / 2, t); f = u * d
        if l is not None:
            w[l] += f
            if f > 0: az[l] = a + v * (t - t0)
        nt += k * f
    return list(w), list(az), nt


def camera(dz=0.0):
    x, y, z = EYE; f = 20.25 / (UP + DOWN); c = world.Cam(f, clip=(1, 6e4)); c.put([x, y, z + dz], [0, 0, z + dz]); c.c.shift_y = (UP - DOWN) / 2 * f / 36; return c


def meter(w, EV): return float(np.dot(w, EV)) / max(sum(w), 1e-6) if sum(w) > .01 else 0.0        # 하늘마다 다른 밝기를 카메라의 자동 노출처럼 맞춘다


class Site:
    """서울 한가운데의 현장 전체. at(N, t, …)로 그 순간을 세운다. n0–n1은 이 컷에서 N이 움직이는 범위."""
    def __init__(s, sky, n0, n1, near=False, season_=True, cloud=.40, eye=True, haze=.03, **kw):
        looks.NIGHT.update(on=1.0, street="#ffa04a", glow="#c98a5a", haze=haze); looks.SEASON["on"] = season_; s.S = world.Cycle(sky); s.sky, s.mc, s.folk = sky, [], None; s.shade = world.cloud_shadow(cover=cloud, dark=.7); e = s.e = site.root(); s.R = rise.Rise(e, n0, n1, near=near, **kw); early = n0 < 98.4; s.M, s.Y, s.park, s.clear, s.pod, s.late = None, [], [], [], {}, None
        P = lambda q: yard.inside(q, yard.BLOCK) if len(q) else np.zeros(0, bool); city.ground(); city.water(); city.buildings(skip=ROOF if eye else ()); city.lots(); city.lots("far", fine=False); city.bridges(); city.streetlights()
        away = lambda q: ~city._clear(q, *EYE[:2], 34) if eye else np.ones(len(q), bool); city.trees(season="summer", box=lambda q: away(q) & ~P(q))
        city.landmarks(skip=MALL if early else ())
        if early:
            src = getattr(s.R, "msrc", None); s.M = yard.Mall(src=src); s.mc = yard.yard(); s.Y += s.mc; s.clear += [(bpy.data.objects[f"yard{i}"], i) for i in range(yard.STAGES) if f"yard{i}" in bpy.data.objects]; malls = [B for B, b in zip(city.split(city.C["bv"], city.C["bn"]), city.C["bid"]) if int(b) in MALL]
            far = lambda q: (np.abs(np.c_[q[:, 0] * np.cos(T.ROT) + q[:, 1] * np.sin(T.ROT), -q[:, 0] * np.sin(T.ROT) + q[:, 1] * np.cos(T.ROT)]).max(1) > yard.PIT + 3) & ~np.any([yard.inside(q, B[:-1].astype(float)) for B in malls], 0)
            if src: s.folk = yard.Folk(src, yard.BLOCK * .97 + yard.BLOCK.mean(0) * .03, 150, seed=5, name="yardmen", keep=far)
        city.ROOFLESS = set(MALL); city.rooftops(); s.late = city.rooftops(only=MALL)                        # 쇼핑몰의 설비는 현장이 치워질 때 놓인다
        if n0 < 5: g = yard.pit(0).obj("pit"); g.parent = e; s.Y.append(g); looks.turn("pit", 1.0)
        if early and n1 > 4: s.pod = yard.podium(e)
        if n1 > 95:                                                       # 현장이 치워지고 공원이 들어선다: 나무를 네 무리로 나누어 심는다
            for i in range(4): s.park.append((city.trees(season="summer", far=False, box=lambda q, i=i: P(q) & ((np.floor(q[:, 0] * 7.3 + q[:, 1] * 3.1).astype(int) % 4) == i), name=f"park{i}"), 97 + 3.5 * i))
        s.cars = city.cars(rmax=5000)

    def at(s, N, t, f, w, az, night=0.0, drift=.055, speed=1.0, gain=1.0):
        s.w = w; looks.lamps(night > .004)
        s.S.set(w, az, [(drift * t, drift * .55 * t)] * len(s.sky), night, gain); s.R.at(N, t * speed, f, night); looks.turn("wave_t", t * 4); looks.turn("cloud_dir", (1100 * t, 500 * t, 0)); city.drive(s.cars, 95 * t)
        if s.M: s.M.at(N, t * speed, f)
        for o in s.mc: yard.shuffle(o, t * speed)
        if s.folk: s.folk.at(f, None, N < 98)
        for i, o in enumerate(s.Y): o.hide_render = N > (98 if o.name.startswith("pit") else 90.5 + 7.5 * (i * .618 % 1))      # 장비와 자재는 하나씩 빠져나간다
        gone = lambda i: N > 94 + 7 * i / (yard.STAGES - 1)                   # 바닥과 가림막은 구역마다 차례로 걷힌다
        for o, i in s.clear: o.hide_render = gone(i)
        for i, o in s.pod.items(): o.hide_render = N < 4.4 or gone(i)
        if s.late: s.late.hide_render = N < 98
        for o, b in s.park:
            if o: o.hide_render = N < b
