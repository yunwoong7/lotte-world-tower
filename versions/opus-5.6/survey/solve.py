"""현장 사진 한 장의 카메라를 역산하고, 도면이 없는 높이의 외피 폭과 이음선 틈을 사진에서 읽는다.

사용: python solve.py <사진> <처음 추정 cam.json> <나올 cam.json>
사진: 「롯데월드타워 시공」 발표 PDF 5쪽의 전경(남동쪽에서 찍은 2016년 사진). 화소 좌표는 그 원본 이미지 기준이다.
카메라는 평면을 아는 430 m 아래의 실루엣과 이음선·루버 높이로만 풀고, 그 위는 사진에서 높이별 폭과 틈을 거꾸로 읽는다.
결과는 lwt/spec.py의 _LAT, _TIP, gap()과 lwt/skin.py의 루버·이음선 베이 위치에 들어 있다.
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.optimize import least_squares
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.dont_write_bytecode = True
from lwt import spec as T
im = Image.open(sys.argv[1]).convert('RGB'); a = np.asarray(im).astype(float); H, W = a.shape[:2]; p0 = json.load(open(sys.argv[2]))
AXt, LATt = T.true(np.r_[-T.AX]), T.true(np.r_[T.LAT])          # 남동 이음선 방향, 그 직각(북동)
def proj(p, P):
    x, y, z, yaw, pit, rol, f, cx, cy0 = p; d = P - np.array([x, y, z]); c, s = np.cos(yaw), np.sin(yaw)
    r = d[..., 0] * c - d[..., 1] * s; w = d[..., 0] * s + d[..., 1] * c; u = d[..., 2]; cp, sp = np.cos(pit), np.sin(pit)
    F = w * cp + u * sp; U = -w * sp + u * cp; X, Y = f * r / F, -f * U / F; cr, sr = np.cos(rol), np.sin(rol)
    return np.stack([W / 2 + cx + X * cr - Y * sr, H / 2 + cy0 + X * sr + Y * cr], -1)


def edges(y):
    """하늘색에서 벗어나는 첫·마지막 화소 (부화소 보간)."""
    r = a[y - 1:y + 2].mean(0); bgL, bgR = r[760:800].mean(0), r[1090:1130].mean(0); out = []
    for bg, rng_ in ((bgL, range(780, 930)), (bgR, range(1110, 930, -1))):
        d = np.abs(r - bg).sum(1); q = [d[x] for x in rng_]; pk = max(q[:]) ; th = 45
        i = next(i for i in range(len(q)) if q[i] > th and q[min(i + 1, len(q) - 1)] > th); f = (th - q[i - 1]) / max(q[i] - q[i - 1], 1e-6); out.append(rng_[i - 1] + np.sign(rng_[1] - rng_[0]) * f)
    return out
rows = np.arange(140, 900, 10); E = np.array([edges(y) for y in rows])
zs = np.r_[np.arange(0, 430, 10)]; ALL = np.array([np.c_[T.true(np.vstack([T.shell(z, 90), T.shell(z, 90, 1)])), np.full(180, z)] for z in zs])
seam = {330: (921.5, 937.5), 360: (923.7, 939.5), 460: (927.5, 939.2), 560: (925, 940), 800: (930, 942), 1000: (935, 944), 1240: (938, 945)}
zt = np.array([5, 60, 120, 200, 280, 330, 370, 410.]); S = np.array([[[*T.true(T.shell(z, 3, 0)[2]), z], [*T.true(T.shell(z, 3, 1)[0]), z]] for z in zt])
p2 = p0
def mk(z2, z1, on_shell):
    q = (lambda z: np.array([*T.true(T.shell(z, 75, 1)[19]), z])) if on_shell else (lambda z: np.array([*(AXt * (T.tip(z) if z < 478 else np.interp(z, [480, 495, 520, 537, 554], [16.65, 14.3, 10.75, 8.35, 5.8]))), z]))
    q2 = (lambda z: np.array([*T.true(T.shell(z, 75, 1)[19]), z])) if on_shell else (lambda z: np.array([*(AXt * T.tip(z)), z]))
    return proj(p2, q2(z2))[1], q(z1)
MARK = [(*mk(489.0, 478.0, False), 1.0)] + [(*mk(T.level(a) + 3.2, T.level(b) + 3.0, True), w) for a, b, w in ((77, 72, 1.), (80, 75, 1.), (43, 39, .7), (45, 41, .7), (107, 104, .5), (110, 107, .5))]
def res(p):
    q = proj(p, ALL); k = np.arange(len(q)); il, ir = q[..., 0].argmin(1), q[..., 0].argmax(1); yl, yr = q[k, il, 1], q[k, ir, 1]; o1, o2 = np.argsort(yl), np.argsort(yr); m = rows > max(yl.min(), yr.min()) + 5
    e = [np.interp(rows, yl[o1], q[k, il, 0][o1]) - E[:, 0], np.interp(rows, yr[o2], q[k, ir, 0][o2]) - E[:, 1]]; e = [np.where(m, x, 0) for x in e]
    s = proj(p, S); ys = s[:, 0, 1]; o = np.argsort(ys)
    for y, (x0, x1) in seam.items():
        if y < ys.min(): e.append(np.zeros(2)); continue
        xs = sorted([np.interp(y, ys[o], s[o, 0, 0]), np.interp(y, ys[o], s[o, 1, 0])]); e.append(np.array([xs[0] - x0, xs[1] - x1]) * .8)
    t = proj(p, np.array([*(AXt * 6.0 + LATt * -6.0), 555.])); b = proj(p, np.array([*(AXt * T.tip(0)), 0.])); e.append(np.array([t[1] - 135.5, b[1] - 1290]) * 2)
    hz = proj(p, np.array([p[0] - np.sin(p[3]) * -3e4, p[1] + np.cos(p[3]) * 3e4, p[2]])); e.append(np.array([hz[1] - 1035, p[5] * 200, p[7] * .01])); e.append(np.array([(proj(p, P)[1] - y) * w for y, P, w in MARK])); return np.concatenate(e)
r = least_squares(res, p0, loss='soft_l1', f_scale=1.5, x_scale=[50, 50, 30, .05, .05, .02, 200, 50, 100]); p = r.x; e = res(p); m = e[:2 * len(rows)] != 0
print('cam', np.round(p, 3), 'az %.1f' % (np.degrees(np.arctan2(p[0], p[1])) % 360), 'fit median %.2f p90 %.2f px' % (np.median(abs(e[:2 * len(rows)][m])), np.percentile(abs(e[:2 * len(rows)][m]), 90)))
json.dump(p.tolist(), open(sys.argv[3], 'w'))
# 높이 z의 외피 폭: 좌우 실루엣이 사진과 맞도록 LAT 방향 배율 k와 치우침을 푼다
def sil(z, k, sh, j): 
    P = np.vstack([T.shell(z, 90), T.shell(z, 90, 1)]); u, v = P @ -T.AX * j, P @ T.LAT * k + sh; Q = np.outer(u, -T.AX) + np.outer(v, T.LAT); q = proj(p, np.c_[T.true(Q), np.full(180, z)]); return q[q[:, 0].argmin()], q[q[:, 0].argmax()], np.abs(v).max()
print('기준점 잔차 px', np.round(e[-len(MARK):], 2)); print('   z  배율  치우침  LAT반폭(모델→사진)')
J = lambda z: np.interp(z, [480, 495, 520, 537, 554], [1, .985, .935, .89, .74])
for z in (300, 350, 400, 430, 450, 470, 485, 500, 510, 520, 530, 540, 550):
    f = lambda q: [sil(z, *q, J(z))[0][0] - np.interp(sil(z, *q, J(z))[0][1], rows, E[:, 0]), sil(z, *q, J(z))[1][0] - np.interp(sil(z, *q, J(z))[1][1], rows, E[:, 1])]
    s = least_squares(f, [1, 0]); lat = np.abs(T.shell(z, 181) @ T.LAT).max(); print(z, np.round(s.x, 3), round(lat, 2), '→', round(lat * s.x[0], 2), 'res', np.round(s.fun, 2))
# 틈: 두 날개의 가까운 끝
g = {550: (918.5, 940.0), 537: (919.2, 940.4), 528: (920.0, 940.2), 519: (920.5, 938.3), 500: (921.8, 937.5), 450: (922.8, 938.8), 400: (924.3, 939.5)}
for z, (x0, x1) in g.items():
    c = T.tip(z) * J(z); h = lambda q: [proj(p, np.array([*(AXt * c + LATt * q[0]), z]))[0] - x0, proj(p, np.array([*(AXt * c + LATt * q[1]), z]))[0] - x1]; s = least_squares(h, [-4, 4]); print('gap', z, np.round(s.x, 2), 'width', round(s.x[1] - s.x[0], 2), 'model', round(2 * float(T.gap(z)), 2))
