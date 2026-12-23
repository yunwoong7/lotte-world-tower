"""11. 555 m. 랜턴의 마지막 강관을 잇는 사람들 너머로 탑의 옆면이 석촌호수까지 곧장 떨어진다. 카메라가 천천히 돌며 내려다본다. 6초."""
import math
import numpy as np
from lwt import crown, gear, hands, looks, master, spec as T, world
from lwt.kit import Geo, Z, boxes, members, nrm, pipe, rect, tubes

F = (1, 144); N = 138.4
SKY = [dict(name="kloofendal_48d_partly_cloudy_puresky", strength=.95, tint=(1.02, 1.0, .98))]


LEVELS = [(131, 0), (130, 1), (129, 0), (128, 1), (127, 0), (126, 1), (125, 1)]                # 발판을 까는 단과 면
V, O_ = "vest_lime", "vest_orange"
CREW = [(130, 1, .30, 1.05, "bolt", "안", O_, "hat_yellow"), (130, 1, .52, 1.25, "watch", "왼", V, "hat_white"), (130, 1, .68, 1.0, "kneel", "안", V, "hat_yellow"), (128, 1, .27, 1.0, "tie", "안", V, "hat_blue"), (128, 1, .45, 1.1, "bolt", "안", O_, "hat_yellow"), (128, 1, .60, 1.2, "signal", "오", V, "hat_red"), (128, 1, .73, 1.0, "kneel", "안", O_, "hat_yellow"), (126, 1, .30, 1.0, "kneel", "안", V, "hat_yellow"), (126, 1, .47, 1.2, "point", "안", V, "hat_white"), (126, 1, .54, 1.2, "watch", "왼", O_, "hat_yellow"), (126, 1, .70, 1.0, "bolt", "안", O_, "hat_blue"), (125, 1, .36, 1.0, "bolt", "안", V, "hat_yellow"), (125, 1, .62, 1.1, "tie", "안", O_, "hat_yellow"),
        (131, 0, .35, 1.0, "bolt", "안", V, "hat_yellow"), (131, 0, .62, 1.1, "watch", "안", O_, "hat_white"), (129, 0, .30, 1.0, "kneel", "안", O_, "hat_yellow"), (129, 0, .55, 1.1, "bolt", "안", V, "hat_blue"), (127, 0, .40, 1.0, "tie", "안", V, "hat_yellow"), (127, 0, .64, 1.1, "signal", "왼", O_, "hat_red")]      # 단, 면, 자리(비율), 안쪽으로(m), 동작, 보는 쪽, 조끼, 안전모
FLOOR = [(6.5, -2.75, .5, "point", None, V, "hat_white"), (7.5, -2.6, 2.4, "watch", None, O_, "hat_yellow"), (4.4, -3.0, -2.2, "signal", None, O_, "hat_red"), (8.6, -4.70, 0.0, "tie", None, O_, "hat_yellow"), (3.3, -5.0, .8, "kneel", None, V, "hat_blue"), (9.4, -3.85, -math.pi / 2, "walk", (-1.06, 0, 0), V, "hat_yellow")]      # 123층 바닥: 카메라에 보이고 구조물에서 1.5 m 넘게 떨어진 자리


def gantry(S, n, k, W=1.7, r=(.20, .80)):
    """랜턴 안쪽 면을 따라 놓은 작업 발판. 반환: 자리 함수 (u, v, 높이), 면의 길이, 안쪽 방향, 길이 방향."""
    a, b = crown.chord(n, k, [0, 1]); ax = nrm(b - a); L = float(np.linalg.norm(b - a)); o = np.r_[T.LAT * (-1 if k else 1), 0]; q = lambda u, v, h=.27: a + ax * u + o * v + Z * h; g = Geo(); u0, u1 = L * r[0], L * r[1]; v0 = .22; w = .40
    members(g, [q(u0 - .2, v0 + e, .170) for e in (.12, W - .12)], [q(u1 + .2, v0 + e, .170) for e in (.12, W - .12)], rect(.08, .09), "acs_yellow"); m = int((u1 - u0) / 1.8); e = np.linspace(u0, u1, m + 1); c = np.array([q((e[i] + e[i + 1]) / 2, v0 + (j + .5) * W / 4, .24) for i in range(m) for j in range(4)]); boxes(g, c, ((u1 - u0) / m - .015, W / 4 - .015, .045), "deck_galv", np.stack([ax, o, Z], -1)[None])
    for v in (v0 + .04, v0 + W - .04): crown.stanchions(g, np.array([q(u0, v), q(u1, v)]), 2.0, 1.15, "rail_yellow")
    S.add(g.obj(f"gantry{n}_{k}")); return q, L, o, ax


class Shot:
    frames = F; grade = dict(exposure=.62, bloom_=.05, vignette=.26); render = dict(bounces=(8, 4, 6, 7, 0, 28))
    def update(s, f):
        t = (f - 1) / 24; s.w.at(N, 3.0 + t * .10, 1, [1.0], [s.az]); s.S.play(t); gear.both(s.gun, s.bolt, gear.WR, gear.WL); gear.grasp(s.rad, s.boss, "L", (0, 0, 0), -gear.facing(s.boss)[0]); looks.turn("wave_t", t)


def build(A):
    s = Shot(); s.az = A.get("sun", 236); s.w = master.Site(SKY, N - .05, N + .05, near=True, cloud=.28, eye=False, haze=.0, people=False); looks.turn("night", 0.0); master.season("spring", "summer", .6); S = s.S = hands.Stage(0.0); pi = math.pi; r = np.random.default_rng(11)
    # 남쪽 날개의 꼭대기: 안쪽 평평한 면과 바깥 곡면 사이의 발판
    top = 132; sd = A.get("side", 1); z = T.level(top); a, b = crown.chord(top, sd, [0, 1]); ax = nrm(b - a); o = np.r_[T.LAT * (-1 if sd else 1), 0]; mid = (a + b) / 2; g = Geo(); W = 2.2
    for i in range(int(np.linalg.norm(b - a) / .42)): boxes(g, [a + ax * (.3 + .42 * i) + o * (W / 2 + .1) + Z * .24], (.40, W, .045), "deck_galv", np.stack([ax, o, Z], -1)[None])
    e = [a + ax * .2 + o * .12, b - ax * .2 + o * .12]; crown.stanchions(g, np.array([e[0] + Z * .27, e[1] + Z * .27]), 2.0, 1.15, "rail_yellow"); S.add(g.obj("deck")); print("top deck", a.round(2), b.round(2), "out", o)
    P = lambda u, v, h=.27: a + ax * u + o * v + Z * h; L = float(np.linalg.norm(b - a)); face = lambda d: math.atan2(d[0], -d[1])
    s.bolt = S.man("bolt", *P(L * .36, 1.0)[:2], face(o), .2, z=P(0, 0)[2], anchor=P(L * .36, .15, 1.35), vest="vest_orange", hat="hat_yellow", jacket="work_navy", trousers="work_grey"); s.gun = S.add(gear.wrench().obj("gun")); s.boss = S.man("signal", *P(L * .74, .9)[:2], face(-ax * .6 + o * .3), .5, z=P(0, 0)[2], anchor=P(L * .74, .15, 1.35), vest="vest_lime", hat="hat_white", jacket="work_grey", trousers="work_navy"); S.man("kneel", *P(L * .55, 1.1)[:2], face(o + ax * .3), .8, z=P(0, 0)[2], anchor=P(L * .55, .15, 1.35), vest="vest_lime", hat="hat_yellow", jacket="work_khaki", trousers="work_black"); s.rad = S.add(gear.radio().obj("radio"))
    # 아래 단의 작업 발판과 사람들: 테두리보를 잇는 가로보 위에 장선을 놓고 발판을 깐다
    D = {(n, k): gantry(S, n, k) for n, k in LEVELS}
    for i, (n, k, u, v_, act, turn, vest, hat) in enumerate(CREW):
        q, L_, fy, fx = D[n, k]; p = q(u * L_, v_); d = {"안": -fy, "밖": fy, "왼": -fx, "오": fx}[turn]; S.man(act, *p[:2], face(d), .37 * i, z=p[2], anchor=q(u * L_, 1.86 if turn == "안" else .26, 1.30), detail=0, vest=vest, hat=hat, jacket=("work_navy", "work_grey", "work_khaki")[i % 3], trousers=("work_grey", "work_navy", "work_black")[i % 3])
    for i, (x, y, a_, act, vel, vest, hat) in enumerate(FLOOR): S.man(act, x, y, a_, .53 * i, z=T.level(123) + .02, vel=vel, detail=0, vest=vest, hat=hat, jacket=("work_grey", "work_navy")[i % 2], trousers=("work_navy", "work_grey")[i % 2])
    g = Geo(); z3 = T.level(123) + .02; boxes(g, [[x, -5.55, z3 + .06] for x in (6.9, 8.3, 9.7)], (.12, 1.5, .12), "timber"); tubes(g, [[6.4, -6.12 + .36 * i, z3 + .30] for i in range(4)] + [[6.5, -5.94 + .36 * i, z3 + .61] for i in range(3)], [[10.1, -6.12 + .36 * i, z3 + .30] for i in range(4)] + [[10.2, -5.94 + .36 * i, z3 + .61] for i in range(3)], .1625, "steel_white", 28); S.add(g.obj("pipes")); S.add(gear.generator().obj("genset"), (2.3, -5.6, z3), .4); S.add(gear.cable([(2.8, -5.5), (3.6, -5.6), (4.8, -4.8), (6.2, -4.4), (7.4, -1.6)], .012, seed=4).obj("lead"), dz=z3); S.add(gear.toolbox().obj("chest"), (3.0, -4.4, z3), .9)
    c = np.array([mid[0], mid[1], 0]); v = lambda t: A.get("az0", 60) + 16 * t
    def cam(t, f):
        k = world.ease(t, 1.2); d = world.direction(v(k)); return dict(eye=np.r_[(d * (12.6 - 2.6 * k))[:2], 0] + Z * (T.TOP + 17.5 - 5.5 * k), at=np.array([0, 0, T.TOP - 24.0]) - np.r_[(d * 7.0)[:2], 0], lens=A.get("lens", 21))
    world.Cam(21, clip=(.1, 6e4)).move(range(F[0], F[1] + 1), cam, shake=.12); return s
