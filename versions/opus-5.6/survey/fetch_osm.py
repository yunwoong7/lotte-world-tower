"""Overpass에서 잠실·한강 일대의 건물·도로·물·공원을 타일로 받는다 (© OpenStreetMap contributors, ODbL). 사용: fetch_osm.py <받을 폴더>"""
import json, sys, time, urllib.request, urllib.parse
from pathlib import Path
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
UA = {'User-Agent': 'architecture-study/1.0'}
EP = ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter', 'https://overpass.private.coffee/api/interpreter']
def ask(q, name):
    f = out / name
    if f.exists() and f.stat().st_size > 2000: return print(name, 'cached', flush=True)
    for k in range(6):
        try:
            d = urllib.request.urlopen(urllib.request.Request(EP[k % len(EP)], data=urllib.parse.urlencode({'data': q}).encode(), headers=UA), timeout=170).read()
            json.loads(d); f.write_bytes(d); print(name, len(d), flush=True); time.sleep(3); return
        except Exception as e:
            print(name, 'retry', k, str(e)[:80], flush=True); time.sleep(12 + 10 * k)
near = (37.500, 127.085, 37.526, 127.120)
B = lambda b: ','.join(f'{v:.4f}' for v in b)
ask(f'[out:json][timeout:160];(way["building"]({B(near)});relation["building"]({B(near)}););out geom qt;', 'near-buildings.json')
ask(f'[out:json][timeout:160];(way["highway"]({B(near)});way["leisure"]({B(near)});relation["leisure"]({B(near)});way["landuse"]({B(near)});way["natural"]({B(near)});relation["natural"]({B(near)});node["natural"="tree"]({B(near)}););out geom qt;', 'near-ground.json')
wide = (37.455, 126.985, 37.590, 127.185)
ask(f'[out:json][timeout:160];(relation["natural"="water"]({B(wide)});way["natural"="water"]({B(wide)});relation["waterway"="riverbank"]({B(wide)}););out geom qt;', 'wide-water.json')
ask(f'[out:json][timeout:160];(way["highway"~"motorway|trunk|primary|secondary|motorway_link|trunk_link"]({B(wide)});way["bridge"]["highway"]({B(wide)}););out geom qt;', 'wide-roads.json')
ask(f'[out:json][timeout:160];(way["leisure"~"park|pitch|stadium|golf_course"]({B(wide)});relation["leisure"~"park"]({B(wide)});way["landuse"~"forest|grass|residential"]({B(wide)});way["natural"="wood"]({B(wide)});relation["natural"="wood"]({B(wide)}););out geom qt;', 'wide-green.json')
la = [37.470 + .0125 * i for i in range(9)]; lo = [126.995 + .0225 * i for i in range(9)]
for i in range(8):
    for j in range(8):
        b = (la[i], lo[j], la[i+1], lo[j+1])
        ask(f'[out:json][timeout:160];way["building"]({B(b)});out geom qt;', f'wide-b-{i}{j}.json')
print('DONE', flush=True)
