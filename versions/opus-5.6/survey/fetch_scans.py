"""Poly Haven(CC0) 하늘·표면 스캔을 assets/ 로 받는다. 원본 주소와 저자를 scans.json 에 남긴다."""
import json, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
OUT = Path(__file__).resolve().parents[1] / "assets"
UA = {"User-Agent": "architecture-study/1.0"}
TEX = "concrete_layers_02 brushed_concrete concrete_floor_02 rust_coarse_01 rusty_metal_05 metal_plate plywood".split(); DSP = ("concrete_layers_02",)                 # 변위 채널까지 쓰는 것
SKY = {"kloofendal_48d_partly_cloudy_puresky": "8k", "table_mountain_2_puresky": "4k", "evening_road_01_puresky": "8k",
       "qwantani_sunrise_puresky": "4k", "qwantani_dusk_2_puresky": "4k",
       "citrus_orchard_road_puresky": "8k", "kloofendal_38d_partly_cloudy_puresky": "4k", "qwantani_dawn_puresky": "4k"}
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=300).read()
api = lambda p: json.loads(get("https://api.polyhaven.com/" + p))
jobs, info = [], {}
def plan(i):
    f = api("files/" + i); a = api("info/" + i)
    info[i] = dict(page=f"https://polyhaven.com/a/{i}", authors=list(a["authors"]), license="CC0 1.0")
    if i in SKY:
        return [(f["hdri"][SKY[i]]["hdr"]["url"], OUT / "sky" / f"{i}.hdr")]
    r = []
    for key, tag in (("Diffuse", "col"), ("nor_gl", "nor"), ("Rough", "rgh"), ("Displacement", "dsp")):
        if key in f and (tag != "dsp" or i in DSP): r.append((f[key]["2k"]["jpg"]["url"], OUT / "scan" / f"{i}_{tag}.jpg"))
    return r
def save(j):
    u, p = j; p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists(): p.write_bytes(get(u))
    return p.name, p.stat().st_size
with ThreadPoolExecutor(8) as ex:
    for r in ex.map(plan, TEX + list(SKY)): jobs += r
    for n, s in ex.map(save, jobs): print(n, s // 1000, "KB", flush=True)
(OUT / "scans.json").write_text(json.dumps(info, indent=1, ensure_ascii=False))
print("DONE")
