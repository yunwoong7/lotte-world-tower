"""실제 두께의 커튼월 유닛. 8 mm 유리 두 장과 16 mm 공기층, 바깥 유리 안쪽 면의 반사 코팅, 간봉, 구조용 실리콘, 개스킷, 알루미늄 틀, 깊은 흰 핀.

유닛 좌표: 원점은 아래 가운데, +x는 밖에서 보아 왼쪽, +y는 바깥, +z는 위. 유리면은 y = −0.055 부근이다.
"""
import math
import numpy as np
from . import skin, spec as T
from .kit import Geo, Z, boxes, members, ngon, nrm, pipe, plate, rect, rng, scatter, sheet, tubes, xf, steady

PANE, GAP, FACE = .008, .016, -.046                                        # 유리 두께, 공기층, 바깥 유리의 겉면


def igu(g, x0, x1, z0, z1, part=None, opaque=False):
    """복층유리 한 장. opaque면 안쪽 유리 대신 음영상자."""
    p = rng.random() if part is None else part; cx, cz, w, h = (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0; y = FACE; boxes(g, [[cx, y - PANE / 2, cz]], (w, PANE, h), "igu_glass", part=p, uvo=0); yc = y - PANE - .0006; hw, hh = w / 2 - .001, h / 2 - .001
    g.add([[cx + hw, yc, cz - hh], [cx - hw, yc, cz - hh], [cx - hw, yc, cz + hh], [cx + hw, yc, cz + hh]], np.array([[0, 1, 2, 3]]), "igu_coat", [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)], p)
    yg = y - PANE - .0012 - GAP / 2; s = .012
    for a, b, c, d in ((x0 + s, x0 + s, z0 + s, z1 - s), (x1 - s, x1 - s, z0 + s, z1 - s)): boxes(g, [[a, yg, (c + d) / 2]], (.009, GAP - .002, d - c), "spacer", part=p); boxes(g, [[a + (.0075 if a > cx else -.0075), yg, (c + d) / 2]], (.007, GAP - .001, d - c + .02), "silicone", part=p)
    for z, q in ((z0 + s, -1), (z1 - s, 1)): boxes(g, [[cx, yg, z]], (w - 2 * s, GAP - .002, .009), "spacer", part=p); boxes(g, [[cx, yg, z + q * .0075]], (w - .004, GAP - .001, .007), "silicone", part=p)
    if opaque: boxes(g, [[cx, yg - .07, cz]], (w - .02, .004, h - .02), "shadowbox", part=p)
    else: boxes(g, [[cx, y - PANE * 1.5 - .0012 - GAP, cz]], (w, PANE, h), "igu_glass", part=p, uvo=0)
    return g


def unit(w, h, fin=(True, False), split=.64, seed=0, fresh=False):
    """유닛 한 칸: 반쪽 멀리언 둘, 상·하 가로대, 중간 가로대, 비전 유리와 스팬드럴. fresh면 보호 필름과 표지가 아직 붙어 있다."""
    q = np.random.default_rng(seed); g = Geo(); j = .008; hw = w / 2 - j / 2; m = .032; dp = .165; yb = FACE + .012; ym = yb - dp / 2; zs = h * split
    for s in (-1, 1):                                                              # 반쪽 멀리언: 바깥 코, 몸통, 안쪽 홈
        boxes(g, [[s * (hw - m / 2), ym, h / 2]], (m, dp, h - .012), "alu_white"); boxes(g, [[s * (hw - m - .006), FACE - PANE * 2 - GAP - .012, h / 2]], (.014, .020, h - .10), "gasket"); boxes(g, [[s * (hw + .002), ym + .02, h / 2]], (.005, .05, h - .02), "gasket"); boxes(g, [[s * (hw - m - .0035), FACE - .003, h / 2]], (.009, .010, h - .09), "silicone")
    for z, t in ((.024, .048), (h - .020, .040)): boxes(g, [[0, ym, z]], (2 * hw - 2 * m, dp, t), "alu_white")
    boxes(g, [[0, ym + .01, h + .012]], (2 * hw - .02, .012, .030), "alu_white"); boxes(g, [[0, ym - .05, h + .012]], (2 * hw - .02, .012, .030), "alu_white"); boxes(g, [[0, ym + .028, h + .003]], (2 * hw, .008, .014), "gasket")      # 윗가로대의 혀
    boxes(g, [[0, ym, zs]], (2 * hw - 2 * m, dp, .055), "alu_white"); boxes(g, [[0, yb + .004, zs]], (2 * hw - 2 * m, .012, .058), "alu_white")
    igu(g, -hw + m + .003, hw - m - .003, .052, zs - .031, q.random()); igu(g, -hw + m + .003, hw - m - .003, zs + .031, h - .044, q.random(), True)
    for z in (.050, zs - .029, zs + .029, h - .042): boxes(g, [[0, FACE - .003, z]], (2 * hw - 2 * m, .010, .008), "silicone")
    for s, f in zip((-1, 1), fin):
        if not f: continue
        P = [(-.055, 0), (.0, 0), (.0, .40), (-.043, .40)] if s > 0 else [(0, 0), (.055, 0), (.043, .40), (0, .40)]; x = s * (hw + j / 2 - .0005); V = np.array([(x + a, yb + b) for a, b in P]); plate_z(g, V, .006, h - .006, "alu_fin")
        for z in np.arange(.4, h, .9): boxes(g, [[x - s * .028, yb + .006, z]], (.05, .012, .06), "steel_grey")
    if fresh:
        for s in (-1, 1):                                                          # 멀리언의 파란 보호 필름: 군데군데 벗겨 낸 자리
            for z0, z1 in ((.06, h * .30), (h * .335, h * .93)): u, v = np.meshgrid(np.linspace(0, 1, 5), np.linspace(0, 1, 40)); x = s * (hw - m * (.06 + .88 * u)); y = yb + .0012 + .0014 * np.sin(v * 60 + u * 4) * np.sin(v * 23) + .012 * np.clip((v - .96) / .04, 0, 1) * (1 + np.sin(u * 5)); sheet(g, np.dstack([x, y, z0 + (z1 - z0) * v]), "film_blue", True, s < 0)
        for x, z, a, b in ((-hw + .16, .20, .105, .148), (hw - .22, zs - .22, .16, .07)): boxes(g, [[x, FACE + .0006, z]], (a, .0004, b), "label", uvo=0)
        for x in (-w * .27, w * .27):                                              # 달아매는 고리
            boxes(g, [[x, ym, h + .055]], (.012, .06, .11), "steel_grey"); tubes(g, [[x - .03, ym, h + .085]], [[x + .03, ym, h + .085]], .009, "galv", 10)
    return g


def plate_z(g, V, z0, z1, m):
    """평면 다각형을 세운다. 모서리는 살짝 눌러 둥글린다."""
    k = len(V); c = V.mean(0); W = np.vstack([V + (np.roll(V, 1, 0) - V) * (.004 / np.linalg.norm(np.roll(V, 1, 0) - V, axis=1))[:, None], V + (np.roll(V, -1, 0) - V) * (.004 / np.linalg.norm(np.roll(V, -1, 0) - V, axis=1))[:, None]]); o = np.argsort(np.arctan2(*(W - c).T[::-1])); W = W[o]; n = len(W); A, B = np.c_[W, np.full(n, z0)], np.c_[W, np.full(n, z1)]; i = np.arange(n); j = (i + 1) % n; L = np.r_[0, np.cumsum(np.linalg.norm(W[j] - W, axis=1))]; uv = np.stack([np.c_[L[:-1], 0 * i + z0], np.c_[L[1:], 0 * i + z0], np.c_[L[1:], 0 * i + z1], np.c_[L[:-1], 0 * i + z1]], 1); g.add(np.vstack([A, B]), np.stack([i, j, j + n, i + n], -1), m, uv.reshape(-1, 2), .5, True); g.add(A, i[None, ::-1], m); g.add(B, i[None], m); return g


def frame(n, side, i):
    """n층 i번째 칸이 앉는 자리: (행렬 4×4, 폭, 높이). 열은 유닛 좌표의 x, y, z 축."""
    P0, N0 = skin.lines(n, side); P1, N1 = skin.lines(n + 1, side); a, b = (P0[i] + P1[i]) / 2, (P0[i + 1] + P1[i + 1]) / 2; o = (P0[i] + P0[i + 1]) / 2; t = (P1[i] + P1[i + 1]) / 2; z = nrm(t - o); x = nrm(a - b); y = nrm(np.cross(z, x)); y = y * np.sign(y @ N0[i]); x = np.cross(y, z); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, o; return M, float(np.linalg.norm(a - b)), float(np.linalg.norm(t - o))


def wall(rows, side, cols, skip=(), seed=0):
    """실두께 유닛으로 채운 외피 한 구역. 반환 Geo."""
    g = Geo()
    for n in range(*rows):
        for i in range(*cols):
            if (n, i) in skip: continue
            M, w, h = frame(n, side, i); q = np.random.default_rng(seed + n * 101 + i); d = np.eye(4); d[:3, :3] = np.eye(3) + np.array([[0, q.normal(0, .0012), 0], [0, 0, 0], [0, 0, 0]]); g.merge(unit(w, h, (False, i % 2 == 0), seed=n * 977 + i) if True else None, M @ d)
    return g


steady(globals())
