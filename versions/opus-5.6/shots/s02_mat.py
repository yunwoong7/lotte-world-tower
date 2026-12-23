"""2. 매트 타설. 2011년 6월, 서른두 시간 쉬지 않고 이어 치는 콘크리트. 구덩이 가장자리에서 내려앉으며 들어간다. 8초."""
import math
import bpy
import numpy as np
from lwt import city, crew, looks, master, site, spec as T, world, yard
from lwt.kit import Geo, aim, nrm, xf, yaw, scatter, tubes, pipe

F = (1, 192); Z0 = yard.FLOOR
SPOT = [(-20, 14, 17), (-24, -12, 15), (-.6, 26, 14), (24, 20, 13), (-6, -26, 13), (18, -20, 11), (-4, 4, 12)]


class Shot:
    frames = F; grade = dict(exposure=1.4, bloom_=.09, vignette=.25); render = dict(bounces=(6, 3, 4, 4, 0, 16))
    def update(s, f):
        t = (f - 1) / 24
        for w, o in s.men: w.play(t + o)
        for o, k in s.drums: o.rotation_euler[2] = k + t * 1.25
        s.pour.at(.18 * t); looks.turn("wave_t", t)


def build(A):
    looks.NIGHT.update(on=1.0, street="#ffa04a", glow="#c98a5a", haze=.045); s = Shot(); looks.set_haze(5200, 260, near=(.0042, .0048, .0066), sun=(.012, .0085, .0060), sun_dir=(-1, .3, 0), sky=.9, ring=.10, power=2.0); w = bpy.data.worlds.new("night"); bpy.context.scene.world = w; w.use_nodes = True; n = looks.Net(w.node_tree); w.node_tree.nodes.clear(); v = n.new("TexCoord").outputs["Generated"]; z = n.xyz(v)[2]; c = n.mix(n.fit(z, 0, .5), "#2b2a35", "#0b101c"); c = n.vm("SCALE", c, scale=.10); c = n.mix(n.m("EXPONENT", n.mul(n.m("MAXIMUM", z, 0.0), -9.0)), c, looks.haze_color(n, v)); n.new("OutputWorld", n.new("Background", c, 1.0)); looks.turn("night", A.get("night", .36)); looks.turn("work", A.get("work", 2.8)); looks.turn("pit", 1.0)
    e = site.root(); add = lambda o: setattr(o, "parent", e) or o; add(yard.pit().obj("pit")); add(yard.rebar_mat().obj("mat")); s.pour = yard.Pour([q[:2] for q in SPOT], [q[2] for q in SPOT], parent=e); s.drums = []; r = np.random.default_rng(12)
    # 매트를 둘러싼 펌프카와 레미콘
    D = (("#e4e3dc", "#1f6f9e"), ("#d9a41e", "#22262b"), ("#e6e6e2", "#b0322a"), ("#dfe3e4", "#2e7a4c")); mix = []; B = [((a + c) / 2, (b + d) / 2, (c - a) / 2, (d - b) / 2, 0.0) for a, b, c, d in T.core_walls(0)] + [(x, y, w_ / 2, w_ / 2, 0.0) for x, y, w_ in T.columns(0)]      # 사람이 설 수 없는 자리: 벽과 기둥의 이음근, 아래에서 트럭과 조명탑을 더한다
    for k, (a, b) in enumerate(D): g, d = yard.mixer(a, b); mix.append((g.mesh(f"mx{k}"), d.mesh(f"dr{k}")))
    def put_mixer(x, y, a, k):
        B.append((x, y, 5.6, 1.5, a)); o = bpy.data.objects.new("mixer", mix[k][0]); bpy.context.scene.collection.objects.link(o); add(o); o.location = (x, y, Z0); o.rotation_euler[2] = a; h = bpy.data.objects.new("axis", None); bpy.context.scene.collection.objects.link(h); h.parent = o; h.location = yard.DRUM[0]; h.rotation_mode = "QUATERNION"; from mathutils import Vector; h.rotation_quaternion = Vector(yard.DRUM[1]).to_track_quat("Z", "Y"); d = bpy.data.objects.new("drum", mix[k][1]); bpy.context.scene.collection.objects.link(d); d.parent = h; s.drums.append((d, r.random() * 6))
    R = yard.MAT + 9.5
    for i, ((sx, sy, _), side) in enumerate(zip(SPOT, (3, 3, 2, 1, 0, 1, 2))):
        a = (-90, 0, 90, 180)[side]; o = {0: (sx, -R), 1: (R, sy), 2: (sx, R), 3: (-R, sy)}[side]; ins = {0: 90, 1: 180, 2: -90, 3: 0}[side]; tr = {0: 0, 1: 90, 2: 180, 3: 270}[side]; base = np.array(o, float); hd = math.radians(tr); f = np.array([math.cos(hd), math.sin(hd)]); tur = base + f * 2.1; d = np.array([sx, sy]) - tur; L = np.hypot(*d); az = math.atan2(d[1], d[0]) - hd; k = L / 41.5
        fold = (74 - 4 * (i % 3), 20 - 6 * k, -14 - 8 * (i % 2), -42 + 6 * (i % 3), -80); g, tipp = yard.pumpcar(tuple(np.array((12.5, 10.5, 10.5, 9.5, 7.5)) * 1.0), fold, az, color=D[i % 4][0], boom=("pump_red", "#e6e4dc,0.3", "pump_red", "#d9a41e,0.3")[i % 4]); q = g.obj(f"pump{i}"); add(q); B.append((*base, 8.6, 4.4, hd)); q.location = (*base, Z0); q.rotation_euler[2] = hd; tw = base + np.array([f[0] * tipp[0] - f[1] * tipp[1], f[1] * tipp[0] + f[0] * tipp[1]]); s.pour.p[i] = tw
        b = base - f * 6.6; nn = np.array([-f[1], f[0]]) * (1 if side in (0, 1, 2, 3) else -1); out = -d / L
        for m, off in enumerate((-1.7, 1.7)): p = b - f * 6.2 + nn * off * 1.05; put_mixer(*p, hd + math.pi + (.06 if m else -.05) + math.pi, int(r.integers(0, 4)))
        if i % 2 == 0: p = b - f * 17 + out * 2.0; put_mixer(*p, hd + .1, int(r.integers(0, 4)))
    for i in range(7): t = i / 7; put_mixer(-yard.PIT + 14 + t * 84, yard.PIT - 5.6, math.pi, int(r.integers(0, 4)))
    # 투광등
    m = yard.floodmast().mesh("mast"); H = yard.PIT - 2.0
    for x, y, a in ((-H, -H, 45), (H, -H, 135), (H, H, 225), (-H, H, 315), (0, -H, 90), (0, H, 270), (-H, 0, 0), (H, 0, 180)):
        o = bpy.data.objects.new("mast", m); bpy.context.scene.collection.objects.link(o); add(o); o.location = (x, y, Z0); B.append((x, y, 1.0, 1.0, 0.0)); o.rotation_euler[2] = math.radians(a - 90); d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]); l = world.lamp("SPOT", (x + d[0] * .8, y + d[1] * .8, Z0 + 14.8), A.get("spot", 36000) * (.55 if x + y > 0 else 1.0), "#eef1ff", 1.3, (x + d[0] * 44, y + d[1] * 44, Z0), 118, .7); add(l)
    # 지상: 도시의 밤
    city.all(lights=True, rmax=A.get("rmax", 1e9), hero=master.MALL, clear=(*T.true(np.array([-43.0, -50.0])), 27)); yard.yard()
    # 사람들
    kinds = [("hose", "vest_orange", "hat_yellow"), ("tie", "vest_lime", "hat_white"), ("poke", "vest_orange", "hat_yellow"), ("walk", "vest_lime", "hat_white"), ("point", "vest_lime", "hat_red"), ("watch", "vest_orange", "hat_blue"), ("carry", "vest_orange", "hat_yellow"), ("signal", "vest_lime", "hat_white"), ("poke", "vest_lime", "hat_yellow"), ("hose", "vest_lime", "hat_yellow")]; s.men = []; src = []
    for i, (a, v, h) in enumerate(kinds): w = crew.Worker(a, vest=v, hat=h, jacket=("work_navy", "work_grey", "work_khaki")[i % 3], detail=0); w.o.location = (0, 0, -300); s.men.append((w, .7 * i)); src.append(w)
    zt = Z0 - .06; Q = np.array(B); taken = []
    def free(p, m=.45):
        d = p - Q[:, :2]; c, s_ = np.cos(Q[:, 4]), np.sin(Q[:, 4]); return not np.any((np.abs(d[:, 0] * c + d[:, 1] * s_) < Q[:, 2] + m) & (np.abs(d[:, 1] * c - d[:, 0] * s_) < Q[:, 3] + m)) and all(np.hypot(*(p - q)) > .8 for q in taken)
    def settle(x, y):
        """막힌 자리면 가장 가까운 빈자리로 비켜선다."""
        p = np.array([x, y], float)
        for k in np.arange(0, 9, .3):
            for th in np.arange(0, 6.28, .6) + 2.4 * k:
                q = p + k * np.array([math.cos(th), math.sin(th)])
                if free(q): taken.append(q); return q
        return p
    def man(k, x, y, a, z=zt, fixed=False): x, y = (x, y) if fixed else settle(x, y); o = src[k].o.copy(); bpy.context.scene.collection.objects.link(o); add(o); o.location = (x, y, z); o.rotation_euler[2] = a
    for i, p in enumerate(s.pour.p):
        # 호스를 잡은 사람은 토출구에서 45 cm 떨어져 마주 선다. 막히지 않은 쪽을 고른다
        a = r.random() * 6.28; a = next((v for v in a + np.arange(0, 6.28, .3) if free(p + .45 * np.array([math.cos(v), math.sin(v)]))), a); c_ = np.array([math.cos(a), math.sin(a)]); q = p + c_ * .45; taken += [q, p, p - c_ * .3]; man(0 if i % 2 else 9, *q, a - math.pi / 2, fixed=True)
        for j in range(3): b = a + (j + 1) * 1.45 + r.normal(0, .2); d = r.uniform(1.8, 3.4); man((2, 8, 4)[j], p[0] + d * math.cos(b), p[1] + d * math.sin(b), b - math.pi / 2)
        for j in range(4): b = r.random() * 6.28; d = r.uniform(4, 9); man(int(r.choice([1, 1, 3, 5, 7])), p[0] + d * math.cos(b), p[1] + d * math.sin(b), r.random() * 6.28)
    for i in range(26): side = r.integers(0, 4); u = r.uniform(-40, 40); v = yard.MAT + r.uniform(1.5, 7); x, y = ((u, -v), (v, u), (u, v), (-v, u))[side]; man(int(r.choice([3, 4, 5, 6, 7])), x, y, r.random() * 6.28, Z0 + .02)
    for i in range(14): x, y = r.uniform(-32, 32, 2); man(int(r.choice([1, 3, 6])), x, y, r.random() * 6.28)
    C = lambda a: T.true(np.array(a, float))
    def cam(t, f): u = world.ease(t, 1.5); eye = np.r_[C([-46 + 14 * u, -52 + 10 * u]), 1.5 - 15.5 * u]; at = np.r_[C([4 + 2 * u, 8 + 4 * u]), -30 + 3.5 * u]; return dict(eye=eye, at=at, lens=22)
    world.Cam(22).move(range(F[0], F[1] + 1), cam, shake=.05); return s
