"""현상. 렌더의 선형 빛에 렌즈의 번짐·비네팅을 더하고 AgX로 화면에 옮긴다."""
import os
import numpy as np

_proc = {}


def _view(look, view="AgX"):
    import bpy, PyOpenColorIO as O
    k = (look, view)
    if k not in _proc:
        c = O.Config.CreateFromFile(os.path.join(bpy.utils.resource_path("LOCAL"), "datafiles", "colormanagement", "config.ocio"))
        t = O.DisplayViewTransform(src="Linear Rec.709", display="sRGB", view=view)
        vp = O.LegacyViewingPipeline(); vp.setDisplayViewTransform(t)
        if look and look != "None": vp.setLooksOverrideEnabled(True); vp.setLooksOverride(look)
        _proc[k] = vp.getProcessor(c, c.getCurrentContext()).getDefaultCPUProcessor()
    return _proc[k]


def _down(a):
    h, w = a.shape[0] // 2 * 2, a.shape[1] // 2 * 2
    return .25 * (a[0:h:2, 0:w:2] + a[1:h:2, 0:w:2] + a[0:h:2, 1:w:2] + a[1:h:2, 1:w:2])


def _soft(a):
    p = np.pad(a, ((2, 2), (2, 2), (0, 0)), "edge")
    v = (p[:-4] + 4 * p[1:-3] + 6 * p[2:-2] + 4 * p[3:-1] + p[4:]) / 16
    return (v[:, :-4] + 4 * v[:, 1:-3] + 6 * v[:, 2:-2] + 4 * v[:, 3:-1] + v[:, 4:]) / 16


def _up(a, h, w):
    y = np.clip((np.arange(h) + .5) * a.shape[0] / h - .5, 0, a.shape[0] - 1); x = np.clip((np.arange(w) + .5) * a.shape[1] / w - .5, 0, a.shape[1] - 1)
    i, j = np.floor(y).astype(int), np.floor(x).astype(int); i1, j1 = np.minimum(i + 1, a.shape[0] - 1), np.minimum(j + 1, a.shape[1] - 1)
    u, v = (y - i)[:, None, None].astype(np.float32), (x - j)[None, :, None].astype(np.float32)
    r = a[i] * (1 - u) + a[i1] * u
    return r[:, j] * (1 - v) + r[:, j1] * v


def bloom(a, amount=.06, warm=.15, levels=8):
    """렌즈·필름 번짐: 작은 반경부터 큰 반경까지 에너지 보존 합."""
    h, w = a.shape[:2]; pyr = []; b = np.minimum(a, 400.0)
    for _ in range(levels):
        if min(b.shape[:2]) < 8: break
        b = _soft(_down(b)); pyr.append(b)
    s = None; W = 0.0
    for k in range(len(pyr) - 1, -1, -1):
        g = .62 ** k if k else 1.0; W += g; t = pyr[k] * g
        s = t if s is None else _up(s, *t.shape[:2]) + t
    s = _up(s, h, w) / W * np.array([1 + warm, 1, 1 - warm], np.float32)
    return a * (1 - amount) + s * amount


def develop(a, exposure=0.0, wb=(1, 1, 1), bloom_=.05, warm=.12, vignette=.22, look="AgX - Medium High Contrast", sat=1.0, lift=(0, 0, 0), gain=(1, 1, 1), gamma=(1, 1, 1), view="AgX", contrast=1.0):
    """선형 (H,W,3) → 화면 0–1. 그레인은 마지막 인코딩에서 넣는다."""
    a = np.ascontiguousarray(np.nan_to_num(a[..., :3], nan=0, posinf=1e3, neginf=0).astype(np.float32)) * np.float32(2.0 ** exposure) * np.asarray(wb, np.float32)
    a = np.maximum(a, 0)
    if bloom_: a = bloom(a, bloom_, warm)
    h, w = a.shape[:2]; y, x = np.ogrid[-1:1:h * 1j, -1:1:w * 1j]
    if vignette: r2 = ((x * w) ** 2 + (y * h) ** 2) / (w * w + h * h); a = a * (1 / (1 + vignette * r2 * 1.6) ** 2)[..., None].astype(np.float32)
    a = np.ascontiguousarray(a.astype(np.float32)); _view(look, view).applyRGB(a)
    if sat != 1: l = (a @ np.array([.2126, .7152, .0722], np.float32))[..., None]; a = l + (a - l) * sat
    a = np.clip(a, 0, 1)
    if contrast != 1: a = np.clip(.42 + (a - .42) * contrast, 0, 1)
    a = np.asarray(lift, np.float32) * (1 - a) + a * np.asarray(gain, np.float32)
    return np.clip(a, 0, 1) ** (1 / np.asarray(gamma, np.float32))
