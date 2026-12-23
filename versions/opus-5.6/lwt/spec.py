"""도면에서 잰 치수로 만든 타워의 형상 함수. Blender 밖에서도 돈다 (numpy만 사용).

평면 좌표는 도면 그대로(+y = 도면 위쪽), 높이 z는 지상 0 m. 실제 방위로 놓을 때 `true()` 로 돌린다.
외피는 180° 회전 대칭인 두 장(shell 0, 1)이고, 북서·남동 모서리의 틈이 이음선이다.
"""
import json
from pathlib import Path
import numpy as np

D = json.loads((Path(__file__).resolve().parents[1] / "survey/tower.json").read_text())
ROT = np.radians(D["rotation"])
AX = np.array([-1.0, 1.0]) / np.sqrt(2)      # 이음선 방향 (북서)
LAT = np.array([1.0, 1.0]) / np.sqrt(2)      # 이음선에 직각 (북동)
MODULES = 74                                  # 외피 한 장의 유닛 수. 사진의 핀 주기(2칸)에서 읽음
TOP, ROOF, CROWN = 555.0, 498.8, 514.25

_pz, _pw = np.array(D["profile"]).T
_lz = np.array([D["levels"][str(n)] for n in range(1, 124)])


def level(n):
    """n층 바닥 높이. 123층 위는 지붕·랜턴 단으로 이어진다."""
    if isinstance(n, str): return D["basement"][n]
    if n > 123: return float(min(ROOF + (n - 123) * 5.62, TOP))
    return float(np.interp(n, np.arange(1, 124), _lz))


def width(z):
    return np.interp(z, _pz, _pw)


def gap(z):
    """이음선 폭의 절반. 392 m 위는 완공 사진에서 잰 값이다: 두 날개가 위로 갈수록 벌어진다."""
    return np.interp(z, [0, 60, 118, 207.5, 392, 450, 500, 512, 519, 528, 540, 555], [1.05, 1.45, 1.976, 2.746, 3.991, 3.99, 4.12, 4.42, 4.72, 5.28, 5.66, 5.85])


# 392 m 위의 외피: 옆 반폭은 사진의 실루엣(survey/solve.py), 날개 끝 거리는 구조 모델 입면의 상자기둥 간격에서 읽었다
_hiz = np.array([392, 400, 430, 450, 470, 485, 500, 510, 520, 530, 540, 550, 555.0])
_LAT = np.polynomial.Polynomial.fit(_hiz, [27.6, 26.75, 23.75, 21.9, 20.0, 18.6, 17.1, 16.1, 15.25, 14.4, 13.65, 13.0, 12.7], 4)
_TIP = np.polynomial.Polynomial.fit([392, 415, 434.6, 460, 480, 495, 520, 537, 554, 555.0], [26.3, 23.8, 21.5, 18.75, 16.5, 14.3, 10.75, 8.35, 5.8, 5.65], 4)


def ret(z):
    """날개가 이음선 유리면보다 앞으로 나온 깊이."""
    return np.interp(z, [0, 118, 207.5, 392, 498.8, 555], [1.15, 1.631, 2.414, 2.734, 2.45, 2.2])


def _resample(P, m):
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    t = np.linspace(0, s[-1], m)
    return np.c_[np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])]


def _extended(key):
    """날개 끝을 접선 방향으로 이음선 축까지 늘린 단위 폭 곡선."""
    p = D["plans"][key]
    S = np.array(p["shell"]) / width(p["z"])
    out = []
    for P in (S, S[::-1]):
        d = P[0] - P[8]
        d /= np.hypot(*d)
        l0 = P[0] @ LAT
        k = l0 / -(d @ LAT) if abs(d @ LAT) > 1e-6 else 0
        out.append(P[0] + d * k)
    return _resample(np.vstack([out[0], S, out[1]]), 401)


_KEYS = [(118.0, _extended("office")), (207.5, _extended("officetel")), (392.0, _extended("hotel"))]


def outline(z):
    """높이 z의 외피 한 장 곡선(축까지 늘린 것), 401점, 미터."""
    zk = [k[0] for k in _KEYS]
    i = int(np.clip(np.searchsorted(zk, z) - 1, 0, 1))
    t = np.clip((z - zk[i]) / (zk[i + 1] - zk[i]), 0, 1)
    t = t * t * (3 - 2 * t)
    P = (_KEYS[i][1] * (1 - t) + _KEYS[i + 1][1] * t) * width(z)
    if z <= 380: return P
    f = np.clip((z - 380) / 40, 0, 1); f = f * f * (3 - 2 * f)             # 정상부: 옆으로는 덜, 이음선 방향으로는 더 줄인다
    u, v = P @ AX, P @ LAT; v = v * (1 + f * (float(_LAT(z)) / v.max() - 1)); h = len(P) // 2; g = gap(z)
    n0, n1 = np.interp(g, v[:h], u[:h]), -np.interp(g, v[h:][::-1], u[h:][::-1]); c = float(_TIP(z))
    u = u * np.where(u > 0, 1 + f * (c / n0 - 1), 1 + f * (c / n1 - 1)); return np.outer(u, AX) + np.outer(v, LAT)


def shell(z, m=MODULES + 1, side=0, inset=0.0):
    """외피 한 장: 북서 날개 끝 → 남동 날개 끝, m점. inset 만큼 안쪽으로 물린다."""
    P = outline(z)
    lat = P @ LAT
    g = gap(z)
    half = len(P) // 2
    a = np.interp(g, lat[:half], np.arange(half))
    b = np.interp(g, lat[half:][::-1], np.arange(half, len(P))[::-1])
    i = np.arange(len(P))
    t = np.linspace(a, b, 361)
    Q = _resample(np.c_[np.interp(t, i, P[:, 0]), np.interp(t, i, P[:, 1])], m)
    if inset:
        T = np.gradient(Q, axis=0)
        T /= np.hypot(*T.T)[:, None]
        Q = Q + np.c_[T[:, 1], -T[:, 0]] * inset      # 시계 방향 진행 → 오른쪽이 안쪽
    return -Q if side else Q


def tip(z):
    """날개 끝의 축 방향 거리."""
    return float(shell(z, 3)[0] @ AX)


def seam(z, side=0):
    """이음선 유리면의 두 끝점 (북동쪽 끝, 남서쪽 끝). side 0 = 북서, 1 = 남동."""
    c, g = tip(z) - ret(z), gap(z)
    q = np.array([AX * c + LAT * g, AX * c - LAT * g])
    return -q if side else q


def top(p):
    """랜턴 윗면. 완공 사진에서 555 m 수평선과 나란하다."""
    return np.full(np.shape(np.asarray(p) @ LAT), TOP)


def core_box(z):
    """코어 외곽 (x0, y0, x1, y1). 42~70층에서 층마다 서 207·동 209·북 150·남 250 mm 안으로 기운다."""
    a, b = np.array(D["plans"]["office"]["core_box"]), np.array(D["plans"]["hotel"]["core_box"])
    t = np.clip((z - level(42)) / (level(70) - level(42)), 0, 1); k = 1.0 if z < 446.2 else .9 if z < 462.1 else .78 if z < 477.9 else .62      # 정상부는 단을 지어 준다
    return (a * (1 - t) + b * t) * k


def core_walls(z):
    """코어벽 직사각형 [x0,y0,x1,y1]. 경사 구간은 저층 배치를 외곽에 맞춰 줄인다."""
    hi = z >= level(71)
    p = D["plans"]["hotel" if hi else "office"]
    W = np.array(p["core_walls"])
    s, d = np.array(p["core_box"]), core_box(z)
    f = lambda v, a0, a1, b0, b1: b0 + (v - a0) * (b1 - b0) / (a1 - a0)
    return np.c_[f(W[:, 0], s[0], s[2], d[0], d[2]), f(W[:, 1], s[1], s[3], d[1], d[3]),
                 f(W[:, 2], s[0], s[2], d[0], d[2]), f(W[:, 3], s[1], s[3], d[1], d[3])]


def columns(z):
    """메가기둥 8개 [x, y, 한 변]. 76층에서 끝난다."""
    o = np.array(D["plans"]["office"]["columns"])
    o = o[np.argsort(np.arctan2(o[:, 1], o[:, 0]))]
    r = width(z) / width(118.0)
    size = np.interp(z, [-32, 0, level(13), level(38), level(44), level(71), level(76)], [3.5, 3.4, 3.2, 2.8, 2.8, 2.0, 2.0])
    k = o[:, :2] * 1.0
    face = np.where(np.abs(k) > 20, k * r + np.sign(k) * (r - 1) * 1.2, k * (1 - (1 - r) * .55))
    return np.c_[face, np.full(8, size)]


HOTEL_PX = np.array([(269, 28), (366, 21), (463, 18), (560, 22), (698, 75), (752, 213), (755, 310), (753, 406), (745, 503),
                     (729, 624), (703, 598), (635, 717), (609, 691), (514, 734), (417, 741), (320, 743), (223, 740), (85, 687),
                     (32, 549), (28, 452), (31, 355), (38, 259), (55, 138), (81, 164), (149, 44), (174, 71)], float)


def hotel_columns(z):
    """호텔층 외곽 상자기둥 26개 (□-400). 외피를 따라 안으로 기운다."""
    k = D["plans"]["hotel"]["scale"] * width(z) / width(392.0)
    return np.c_[(HOTEL_PX[:, 0] - 391.5) * k, -(HOTEL_PX[:, 1] - 381) * k]


def true(P):
    """도면 좌표 → 실제 방위(x 동, y 북)."""
    P = np.asarray(P, float)
    c, s = np.cos(ROT), np.sin(ROT)
    Q = P.copy()
    Q[..., 0], Q[..., 1] = P[..., 0] * c - P[..., 1] * s, P[..., 0] * s + P[..., 1] * c
    return Q
