"""OSM(ODbL) → 장면용 도시 자료. 사용: seoul.py <osm폴더> <출력폴더>

좌표는 타워 중심이 원점인 미터(x 동, y 북). 산출: city.npz (건물·필지·도로·나무·차), ground_{a,b,c}.jpg (지면 색), mask_{a,b,c}.png (물 0 / 땅 255).
지도에 없는 저층 주택은 골목을 따라 필지를 채워 만든다(추정). 층수가 없는 건물의 높이도 용도와 넓이로 추정한다.
"""
import glob, json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from shapely.geometry import LineString, MultiLineString, Polygon, Point
from shapely.ops import linemerge, polygonize, unary_union
from shapely.prepared import prep

src, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True); rg = np.random.default_rng(1235)
LON, LAT, MX, MY = 127.10266, 37.51255, 88425.0, 110990.0
xy = lambda g: np.array([((p["lon"] - LON) * MX, (p["lat"] - LAT) * MY) for p in g if p])
load = lambda f: json.loads((src / f).read_text())["elements"] if (src / f).exists() else []


def rings(e):
    """way 또는 relation의 바깥 고리들 (구멍은 따로)."""
    if e["type"] == "way":
        g = xy(e.get("geometry") or []); return ([g] if len(g) > 3 and np.hypot(*(g[0] - g[-1])) < 1 else []), []
    r = {"outer": [], "inner": []}
    for m in e.get("members", []):
        if m.get("geometry") and m.get("role") in r and len(m["geometry"]) > 1: r[m["role"]].append(LineString(xy(m["geometry"])))
    f = lambda L: [np.array(p.exterior.coords) for p in polygonize(unary_union(L))] if L else []
    return f(r["outer"]), f(r["inner"])


# ── 물·녹지 ───────────────────────────────────────────────────────────────
water, holes = [], []
for e in load("wide-water.json"):
    if e.get("tags", {}).get("water") in ("wastewater", "pool"): continue
    o, i = rings(e); water += [w for w in o if abs(Polygon(w).area) > 300]; holes += i
green = []
for e in load("wide-green.json") + load("near-ground.json"):
    t = e.get("tags", {}); k = t.get("leisure") or t.get("natural") or t.get("landuse")
    kind = {"park": 1, "grass": 1, "golf_course": 1, "wood": 2, "forest": 2, "pitch": 3, "stadium": 4, "playground": 5}.get(k)
    if kind: green += [(kind, g) for g in rings(e)[0]]
# ── 도로 ──────────────────────────────────────────────────────────────────
W = dict(motorway=(3, 1), trunk=(4, 1), primary=(4, 1), secondary=(3, 1), tertiary=(2, 1), motorway_link=(1, 1), trunk_link=(1, 1), primary_link=(1, 1), secondary_link=(1, 1), residential=(1.8, 0), service=(1.3, 0), busway=(1, 1), pedestrian=(2, 0), footway=(.8, 0), cycleway=(.8, 0), living_street=(1.6, 0), unclassified=(1.8, 0))
roads, seen = [], set()
for e in load("wide-roads.json") + load("near-ground.json"):
    t = e.get("tags", {}); h = t.get("highway")
    if h not in W or e["id"] in seen or not e.get("geometry"): continue
    seen.add(e["id"]); g = xy(e["geometry"]); one = t.get("oneway") == "yes" or h == "motorway"
    try: ln = float(t["lanes"])
    except (KeyError, ValueError): ln = W[h][0] * (1 if one or not W[h][1] else 2)
    rank = {"motorway": 5, "trunk": 5, "primary": 4, "secondary": 3, "tertiary": 2}.get(h.replace("_link", ""), 1 if h in ("residential", "service", "busway", "living_street", "unclassified") else 0)
    tun = t.get("tunnel") == "yes" or str(t.get("layer", "0")).startswith("-")
    if not tun: roads.append(dict(g=g, lanes=ln, w=ln * 3.25 + (1.2 if rank > 1 else .6), rank=rank, one=one, bridge="bridge" in t and t["bridge"] != "no", kind=h, name=t.get("name", "")))
# ── 건물 ──────────────────────────────────────────────────────────────────
KIND = dict(apt=0, villa=1, office=2, glass=3, retail=4, school=5, special=7); B, ids = [], set()
for f in ["near-buildings.json"] + sorted(p.name for p in src.glob("wide-b-*.json")):
    for e in load(f):
        if e["id"] in ids: continue
        ids.add(e["id"]); t = e.get("tags", {}); o, _ = rings(e)
        if not o: continue
        g = max(o, key=lambda r: abs(Polygon(r).area)); P = Polygon(g)
        if not P.is_valid: P = P.buffer(0)
        if P.is_empty or P.area < 25: continue
        if P.geom_type != "Polygon": P = max(P.geoms, key=lambda q: q.area)
        P = P.simplify(.35); P = P if P.exterior.is_ccw else Polygon(list(P.exterior.coords)[::-1]); q = np.array(P.exterior.coords)[:-1]; c = np.array(P.centroid.coords[0]); a = P.area; D = np.hypot(*c)
        b = t.get("building", "yes").split(";")[0]; name = t.get("name", "")
        try: lv = float(t["building:levels"])
        except (KeyError, ValueError): lv = None
        try: h = float(str(t["height"]).split()[0])
        except (KeyError, ValueError): h = None
        if b == "roof": continue
        ap = b == "apartments" or "아파트" in name or name.endswith("동")
        if lv is None and h: lv = h / 3.3
        if lv is None:
            lv = rg.choice([12, 14, 15, 15, 18, 22]) if ap and a > 350 else rg.integers(3, 6) if a < 420 else rg.integers(4, 9) if a < 1500 else rg.integers(3, 7)
            if b == "school": lv = 4 if a > 500 else 5
        h = h or lv * (2.85 if ap else 3.5) + 1.5
        k = "apt" if ap and lv >= 6 else "school" if b == "school" else "retail" if b in ("retail",) or a > 6000 else "glass" if lv >= 14 and not ap else "villa" if lv <= 5 and a < 420 else "office"
        if e["id"] in (914963586, 357630220, 357630219, 606461831, 606461832, 26281660): k = "special"
        B.append((q, float(h), KIND[k], float(np.clip(lv, 1, 130)), D, name, e["id"]))
B.sort(key=lambda b: b[4]); print("buildings", len(B), "roads", len(roads), "water", len(water), "green", len(green))

# ── 지면 지도 세 장: a ±1024 m @ .25, b ±4096 @ 1, c ±16384 @ 4 ──────────
def ground(tag, R, s, marks):
    n = int(2 * R / s); im = Image.new("RGB", (n, n), (141, 137, 130)); mk = Image.new("L", (n, n), 255); d, m = ImageDraw.Draw(im), ImageDraw.Draw(mk)
    px = lambda g: [((x + R) / s, (R - y) / s) for x, y in g]
    vis = lambda g, pad=60: (np.abs(g).min(0) < R + pad).all()
    col = {1: (98, 109, 62), 2: (66, 80, 45), 3: (118, 128, 84), 4: (126, 122, 112), 5: (170, 140, 104)}
    for k, g in sorted(green, key=lambda a: {1: 0, 2: 1, 4: 2, 5: 3, 3: 4}[a[0]]):
        if vis(g): d.polygon(px(g), fill=col[k] if k != 3 or rg.random() < .6 else (187, 160, 122))
    a = np.asarray(im).astype(np.int16); nz = np.asarray(Image.fromarray(rg.integers(0, 255, (n // 64, n // 64), np.uint8)).resize((n, n), 3)).astype(np.int16) - 128; n2 = np.asarray(Image.fromarray(rg.integers(0, 255, (n // 8, n // 8), np.uint8)).resize((n, n), 2)).astype(np.int16) - 128
    im = Image.fromarray(np.clip(a + (nz // 9)[..., None] + (n2 // 11)[..., None], 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    ord_ = sorted(roads, key=lambda r: (r["bridge"], r["rank"]))
    for r in ord_:                                     # 보도 → 차도
        if not vis(r["g"]) or r["rank"] == 0 and s > .6: continue
        if r["rank"] >= 2 and not r["bridge"]: d.line(px(r["g"]), fill=(158, 150, 140), width=max(int((r["w"] + 7) / s), 1), joint="curve")
        elif r["rank"] == 0: d.line(px(r["g"]), fill=(168, 152, 138) if r["kind"] != "cycleway" else (142, 88, 74), width=max(int(r["w"] / s), 1), joint="curve")
    for r in ord_:
        if vis(r["g"]) and r["rank"] >= 1:
            v = int(rg.integers(-6, 7)); d.line(px(r["g"]), fill=(82 + v, 82 + v, 85 + v), width=max(int(r["w"] / s), 1), joint="curve")
    if marks:                                          # 차선: 흰 점선, 노란 중앙선, 횡단보도
        ends = {}
        for r in roads:
            if r["rank"] >= 2:
                for q in (r["g"][0], r["g"][-1]): ends[tuple(np.round(q, 0))] = ends.get(tuple(np.round(q, 0)), 0) + 1
        for r in ord_:
            if not vis(r["g"]) or r["rank"] < 2: continue
            L = LineString(r["g"]); nl = max(int(round(r["lanes"])), 1); w = nl * 3.25
            for k in range(nl + 1):
                try: o = L.parallel_offset(abs(k * 3.25 - w / 2), "left" if k * 3.25 < w / 2 else "right") if abs(k * 3.25 - w / 2) > .05 else L
                except Exception: continue
                for p in (o.geoms if o.geom_type == "MultiLineString" else [o]):
                    if p.is_empty: continue
                    mid = not r["one"] and k == nl // 2; edge = k in (0, nl)
                    if mid or edge: d.line(px(np.array(p.coords)), fill=(196, 158, 58) if mid else (176, 176, 172), width=1)
                    else:
                        for t0 in np.arange(0, p.length, 8.0): d.line(px([p.interpolate(t0).coords[0], p.interpolate(min(t0 + 3.6, p.length)).coords[0]]), fill=(188, 188, 184), width=1)
            if r["rank"] >= 3 and L.length > 45:
                for e, g in ((0, r["g"]), (1, r["g"][::-1])):
                    if ends.get(tuple(np.round(g[0], 0)), 0) < 3: continue
                    l2 = LineString(g); a_, b_ = np.array(l2.interpolate(9).coords[0]), np.array(l2.interpolate(13).coords[0]); u = (b_ - a_) / max(np.hypot(*(b_ - a_)), .1); v = np.array([-u[1], u[0]])
                    for q in np.arange(-w / 2 + .4, w / 2, .95): d.polygon(px([a_ + v * q, a_ + v * (q + .5), b_ + v * (q + .5), b_ + v * q]), fill=(205, 205, 200))
    for g in water:
        if vis(g): m.polygon(px(g), fill=0)
    for g in holes:
        if vis(g): m.polygon(px(g), fill=255)
    for r in roads:                                     # 다리는 물 위에 따로 만든다
        pass
    im.save(out / f"ground_{tag}.jpg", quality=90, subsampling=0); mk.save(out / f"mask_{tag}.png"); return np.asarray(mk)


mask = {t: ground(t, R, s, m) for t, R, s, m in (("a", 1024.0, .25, True), ("b", 4096.0, 1.0, True), ("c", 16384.0, 4.0, False))}

# ── 점유 격자 → 필지·나무 ─────────────────────────────────────────────────
def raster(R, s, pad=0.0, use=("b", "r", "w", "g")):
    n = int(2 * R / s); im = Image.new("L", (n, n), 0); d = ImageDraw.Draw(im); px = lambda g: [((x + R) / s, (R - y) / s) for x, y in g]
    if "g" in use: [d.polygon(px(g), fill=60) for k, g in green]
    if "w" in use: [d.polygon(px(g), fill=200) for g in water]; [d.polygon(px(g), fill=0) for g in holes]
    if "r" in use: [d.line(px(r["g"]), fill=120, width=max(int((r["w"] + (5 if r["rank"] > 1 else 1) + pad) / s), 1)) for r in roads if r["rank"] >= 1]
    if "b" in use: [d.polygon(px(b[0]), fill=255, outline=255) for b in B]
    return np.array(im), R, s
def at(O, p):
    a, R, s = O; i = np.clip(((R - p[..., 1]) / s).astype(int), 0, a.shape[0] - 1); j = np.clip(((p[..., 0] + R) / s).astype(int), 0, a.shape[1] - 1); return a[i, j]
def stamp(O, C, U, V, w, d_):
    a, R, s = O; im = Image.fromarray(a); dr = ImageDraw.Draw(im)
    for c, u, v, x, y in zip(C, U, V, w, d_): q = [c + u * sx * x / 2 + v * sy * y / 2 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; dr.polygon([((p[0] + R) / s, (R - p[1]) / s) for p in q], fill=255)
    return np.array(im), R, s
lots = []; O = raster(2800.0, .5); S = np.array([(a, b) for a in (-1, -.5, 0, .5, 1) for b in (-1, -.5, 0, .5, 1)]) / 2
for row in (0, 1):
    C, U, wd = [], [], []
    for r in roads:
        if r["rank"] not in (1, 2) or r["kind"] in ("busway",): continue
        L = LineString(r["g"])
        if np.abs(r["g"]).min(0).max() > 2700 or L.length < 14: continue
        s = 5.0
        while s < L.length - 5:
            w = rg.uniform(9.5, 14.5); p, q = np.array(L.interpolate(s + w / 2).coords[0]), np.array(L.interpolate(min(s + w / 2 + 1, L.length)).coords[0]); u = (q - p) / max(np.hypot(*(q - p)), 1e-3)
            for sd in (1, -1): dp = rg.uniform(9, 13); C.append(p + np.array([-u[1], u[0]]) * sd * (r["w"] / 2 + 1.6 + dp / 2 + row * 13.5)); U.append(u); wd.append((w - 1.1, dp))
            s += w
    C, U, wd = np.array(C), np.array(U), np.array(wd); o = rg.permutation(len(C)); C, U, wd = C[o], U[o], wd[o]; V = np.c_[-U[:, 1], U[:, 0]]
    for i in range(0, len(C), 400):
        c, u, v, w = C[i:i + 400], U[i:i + 400], V[i:i + 400], wd[i:i + 400]; P_ = c[:, None] + u[:, None] * (S[:, 0] * w[:, :1])[..., None] + v[:, None] * (S[:, 1] * w[:, 1:])[..., None]; ok = (at(O, P_) == 0).all(1) & (np.hypot(*c.T) > 500)          # 타워 단지와 호수 둘레는 실제 자료만
        idx = np.where(ok)[0]; keep = []
        for k in idx:                                   # 묶음 안 겹침
            if all(np.hypot(*(c[k] - c[j])) > (w[k].max() + w[j].max()) * .52 for j in keep): keep.append(k)
        O = stamp(O, c[keep], u[keep], v[keep], w[keep, 0], w[keep, 1]); lots += [(*c[k], *w[k], math.atan2(u[k][1], u[k][0]), rg.choice([3, 4, 4, 5, 5]) * 2.9 + 1.2) for k in keep]
print("near lots", len(lots))
# 먼 곳: 큰길 방향에 맞춘 흐트러진 격자
F = raster(12000.0, 3.0, pad=2.0); main = [r for r in roads if r["rank"] >= 3 and not r["bridge"]]; mp = np.vstack([r["g"][:-1] for r in main]); md = np.vstack([np.diff(r["g"], axis=0) for r in main]); ma = np.arctan2(md[:, 1], md[:, 0]) % (np.pi / 2)
from scipy.spatial import cKDTree
kt = cKDTree(mp); far = []
cell = 420.0
tz = np.load(out / "terrain.npz"); E, Es, Er = tz["elev"], float(tz["step"]), float(tz["radius"]); gy, gx = np.gradient(E, Es); slope = np.hypot(gx, gy)
def level_ground(p):
    i = np.clip(((p[:, 1] + Er) / Es).round().astype(int), 0, E.shape[0] - 1); j = np.clip(((p[:, 0] + Er) / Es).round().astype(int), 0, E.shape[1] - 1); return (E[i, j] < 52) & (slope[i, j] < .10)
for cx in np.arange(-11800, 11800, cell):
    for cy in np.arange(-9000, 11000, cell):
        if np.hypot(cx + cell / 2, cy + cell / 2) < 2300 and abs(cx + cell / 2) < 2500 and abs(cy + cell / 2) < 2500: continue
        d0, k = kt.query((cx + cell / 2, cy + cell / 2)); a = ma[k]; coarse = np.hypot(cx, cy) > 5000; st = 24.0 if coarse else 16.0; g = np.arange(-cell, cell, st); X, Y = np.meshgrid(g, g); X = X + rg.normal(0, 1.0, X.shape); q = np.c_[X.ravel(), Y.ravel() + np.where((np.round(X.ravel() / st) % 2) > 0, 1.5, 0)]
        c, s = math.cos(a), math.sin(a); q = np.c_[q[:, 0] * c - q[:, 1] * s, q[:, 0] * s + q[:, 1] * c] + (cx + cell / 2, cy + cell / 2); q = q[(q[:, 0] >= cx) & (q[:, 0] < cx + cell) & (q[:, 1] >= cy) & (q[:, 1] < cy + cell)]
        if not len(q): continue
        q = q[level_ground(q)]
        if not len(q): continue
        w = np.c_[rg.uniform(9, 13.5, len(q)), rg.uniform(9, 13, len(q))] * (1.55 if coarse else 1.0); u = np.array([c, s]); v = np.array([-s, c]); S4 = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1), (0, 0)]) / 2
        P_ = q[:, None] + u * (S4[:, 0] * w[:, :1])[..., None] + v * (S4[:, 1] * w[:, 1:])[..., None]; ok = (at(F, P_) == 0).all(1) & (rg.random(len(q)) < .9); far += [(*q[i], *w[i], a, rg.choice([2, 3, 3, 4, 4, 5, 6]) * 3.0 + 1) for i in np.where(ok)[0]]
print("far lots", len(far))
# ── 나무 ──────────────────────────────────────────────────────────────────
O2 = raster(2800.0, .5, use=("b", "r", "w")); trees = []
for r in roads:
    if r["rank"] < 2 or r["bridge"] or np.abs(r["g"]).min(0).max() > 2700: continue
    L = LineString(r["g"]); n = int(L.length / 7.5)
    for k in range(n):
        p, q = np.array(L.interpolate(k * 7.5 + 3).coords[0]), np.array(L.interpolate(k * 7.5 + 4).coords[0]); u = (q - p) / max(np.hypot(*(q - p)), 1e-3)
        for sd in (1, -1): trees.append((*(p + np.array([-u[1], u[0]]) * sd * (r["w"] / 2 + 2.6)), 0))
for k, g in green:
    if k not in (1, 2) or np.abs(g).min(0).max() > 2700: continue
    P_ = Polygon(g).buffer(0); a = P_.area
    if a < 60: continue
    x0, y0, x1, y1 = P_.bounds; n = int((x1 - x0) * (y1 - y0) / (34 if k == 2 else 62)); q = rg.uniform((x0, y0), (x1, y1), (min(n, 60000), 2)); im = Image.new("L", (int(x1 - x0) + 2, int(y1 - y0) + 2)); ImageDraw.Draw(im).polygon([(x - x0, y - y0) for x, y in (P_.exterior.coords if P_.geom_type == "Polygon" else max(P_.geoms, key=lambda z: z.area).exterior.coords)], fill=1)
    q = q[np.asarray(im)[(q[:, 1] - y0).astype(int), (q[:, 0] - x0).astype(int)] > 0]; trees += [(*p, 1) for p in q]
trees = np.array(trees); trees = trees[(np.abs(trees[:, :2]) < 2700).all(1)]; trees = trees[at(O2, trees[:, :2]) == 0]; trees = trees[at(O, trees[:, :2]) != 255]
far_trees = []
for k, g in green:                                       # 먼 숲: 성기게
    if k == 2 or k == 1:
        P_ = Polygon(g).buffer(0)
        if P_.area < 400: continue
        x0, y0, x1, y1 = P_.bounds; n = int(min((x1 - x0) * (y1 - y0) / 190, 9000)); q = rg.uniform((x0, y0), (x1, y1), (n, 2)); im = Image.new("L", (int((x1 - x0) / 4) + 2, int((y1 - y0) / 4) + 2)); ImageDraw.Draw(im).polygon([((x - x0) / 4, (y - y0) / 4) for x, y in (P_.exterior.coords if P_.geom_type == "Polygon" else max(P_.geoms, key=lambda z: z.area).exterior.coords)], fill=1)
        q = q[np.asarray(im)[((q[:, 1] - y0) / 4).astype(int), ((q[:, 0] - x0) / 4).astype(int)] > 0]; q = q[(np.abs(q) >= 2700).any(1)]; far_trees.append(q)
far_trees = np.vstack(far_trees); far_trees = far_trees[(at(F, far_trees) != 255) & (at(F, far_trees) != 120) & (at(F, far_trees) != 200)]
# ── 차 ────────────────────────────────────────────────────────────────────
cars = []
for r in roads:
    if r["rank"] < 1 or r["kind"] in ("busway", "pedestrian") : continue
    L = LineString(r["g"]); D = np.abs(r["g"]).min(0).max()
    if D > 9000 or r["rank"] < 2 and D > 1500: continue
    nl = max(int(round(r["lanes"])), 1); gap = {5: 34, 4: 26, 3: 34, 2: 48, 1: 80}[r["rank"]]
    for k in range(nl):
        off = (k + .5 - nl / 2) * 3.25; fw = r["one"] or off > 0; s = rg.exponential(gap)
        while s < L.length - 3:
            p, q = np.array(L.interpolate(s).coords[0]), np.array(L.interpolate(s + 1.5).coords[0]); u = (q - p) / max(np.hypot(*(q - p)), 1e-3); cars.append((*(p + np.array([u[1], -u[0]]) * off), math.atan2(u[1], u[0]) + (0 if fw else math.pi), r["bridge"])); s += 6.5 + rg.exponential(gap)
cars = np.array(cars); print("trees", len(trees), "far trees", len(far_trees), "cars", len(cars))
br = [r for r in roads if r["bridge"] and r["rank"] >= 1]
flat = lambda L: (np.vstack(L).astype(np.float32), np.array([len(a) for a in L], np.int32))
bv, bn = flat([b[0] for b in B]); wv, wn = flat(water); hv, hn = flat(holes) if holes else (np.zeros((0, 2)), np.zeros(0)); rv, rn = flat([r["g"] for r in br]); mv, mn = flat([r["g"] for r in roads if r["rank"] >= 2])
np.savez_compressed(out / "city.npz", bv=bv, bn=bn, bh=np.array([b[1] for b in B], np.float32), bk=np.array([b[2] for b in B], np.int8), bl=np.array([b[3] for b in B], np.float32), bid=np.array([b[6] for b in B], np.int64), lots=np.array(lots, np.float32), far=np.array(far, np.float32), trees=trees.astype(np.float32), far_trees=far_trees.astype(np.float32), cars=cars.astype(np.float32), wv=wv, wn=wn, hv=hv, hn=hn, rv=rv, rn=rn, rw=np.array([r["w"] for r in br], np.float32), mv=mv, mn=mn, mw=np.array([r["w"] for r in roads if r["rank"] >= 2], np.float32), mb=np.array([r["bridge"] for r in roads if r["rank"] >= 2]))
print("DONE", {f.name: f.stat().st_size // 1024 for f in out.iterdir()})
