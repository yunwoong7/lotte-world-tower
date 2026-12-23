"""서울 분지의 고도 타일(AWS Terrain Tiles, terrarium)을 받아 하나의 격자로 묶는다. 사용: fetch_terrain.py <타일폴더> <출력.npz>"""
import concurrent.futures as cf, math, sys, urllib.request
from pathlib import Path
import numpy as np
from PIL import Image
LAT, LON, Zm, R = 37.51255, 127.10266, 12, 34000.0
d, out = Path(sys.argv[1]), sys.argv[2]; d.mkdir(parents=True, exist_ok=True); n = 2 ** Zm; mx, my = 88425.0, 110990.0
tx = lambda lon: (lon + 180) / 360 * n; ty = lambda lat: (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
x0, x1, y0, y1 = int(tx(LON - R / mx)), int(tx(LON + R / mx)), int(ty(LAT + R / my)), int(ty(LAT - R / my))
def get(a):
    x, y = a; f = d / f"{x}_{y}.png"
    if not f.exists(): f.write_bytes(urllib.request.urlopen(urllib.request.Request(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Zm}/{x}/{y}.png", headers={"User-Agent": "architecture-study/1.0"}), timeout=60).read())
    p = np.asarray(Image.open(f).convert("RGB")).astype(np.float32); return a, p[..., 0] * 256 + p[..., 1] + p[..., 2] / 256 - 32768
G = np.zeros(((y1 - y0 + 1) * 256, (x1 - x0 + 1) * 256), np.float32)
with cf.ThreadPoolExecutor(8) as ex:
    for (x, y), e in ex.map(get, [(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]): G[(y - y0) * 256:(y - y0 + 1) * 256, (x - x0) * 256:(x - x0 + 1) * 256] = e
# 지역 좌표(m)의 균일 격자로 옮긴다: 40 m
s = np.arange(-R, R + 1, 40.0); X, Y = np.meshgrid(s, s); lon, lat = LON + X / mx, LAT + Y / my
u = (lon + 180) / 360 * n - x0; v = (1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2 * n - y0; u, v = u * 256 - .5, v * 256 - .5
i, j = np.floor(v).astype(int), np.floor(u).astype(int); a, b = v - i, u - j; i, j = np.clip(i, 0, G.shape[0] - 2), np.clip(j, 0, G.shape[1] - 2)
E = G[i, j] * (1 - a) * (1 - b) + G[i + 1, j] * a * (1 - b) + G[i, j + 1] * (1 - a) * b + G[i + 1, j + 1] * a * b
np.savez_compressed(out, elev=E.astype(np.float32), step=40.0, radius=R); print("tiles", (x1 - x0 + 1) * (y1 - y0 + 1), "grid", E.shape, "min/max", E.min(), E.max(), "at tower", E[len(s) // 2, len(s) // 2])
