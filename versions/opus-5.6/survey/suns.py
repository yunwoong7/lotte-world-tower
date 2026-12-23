"""HDRI마다 해(가장 밝은 점)의 방향을 찾는다."""
import sys, json, glob, math, numpy as np, OpenImageIO as oiio
from pathlib import Path
out = {}
for f in sorted(glob.glob(sys.argv[sys.argv.index('--') + 1] + '/*.hdr')):
    im = oiio.ImageBuf(f); s = im.spec(); im = oiio.ImageBufAlgo.resize(im, roi=oiio.ROI(0, 1024, 0, 512)); a = im.get_pixels(oiio.FLOAT)[..., :3]; L = a @ [.2126, .7152, .0722]
    i = L > L.max() * .5; y, x = np.where(i); w = L[i]; u = (np.average(x, weights=w) + .5) / 1024; v = 1 - (np.average(y, weights=w) + .5) / 512
    ang = -(u - .5) * 360; el = (v - .5) * 180; half = a[:250]; hz = a[236:254].mean((0, 1)); k = int(u * 1024); hs = np.take(a[236:254], range(k - 40, k + 40), 1, mode='wrap').mean((0, 1)); ha = np.take(a[236:254], range(k + 472, k + 552), 1, mode='wrap').mean((0, 1))
    out[Path(f).stem] = dict(angle=round(ang, 2), elev=round(el, 2), peak=round(float(L.max()), 1), mean=[round(float(c), 4) for c in half.mean((0, 1))], horizon_sun=[round(float(c), 4) for c in hs], horizon_anti=[round(float(c), 4) for c in ha], size=[s.width, s.height])
    print(Path(f).stem, out[Path(f).stem])
Path(sys.argv[sys.argv.index('--') + 2]).write_text(json.dumps(out, indent=1))
