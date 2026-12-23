"""부재를 만드는 손. 단면을 밀고, 돌리고, 심는다. UV 단위는 모두 미터다."""
import functools, types, zlib
import bpy
import numpy as np

rng = np.random.default_rng(555)


def reseed(*key):
    """난수를 이름으로 다시 심는다. 같은 이름이면 어느 기계에서 어느 구간을 찍든 같은 모양이 나온다."""
    rng.bit_generator.state = np.random.default_rng(zlib.crc32(repr(key).encode())).bit_generator.state


def _key(x):
    if isinstance(x, (float, np.floating)): return "%.4f" % x
    if isinstance(x, (bool, int, str, type(None), np.integer)): return repr(x)
    if isinstance(x, (tuple, list)): return "[" + ",".join(map(_key, x)) + "]"
    if isinstance(x, dict): return "{" + ",".join(f"{k}:{_key(v)}" for k, v in sorted(x.items(), key=lambda q: str(q[0]))) + "}"
    if isinstance(x, np.ndarray) and x.dtype != object: return f"{x.shape}{zlib.crc32((np.round(x.astype(float), 3) + 0.0).tobytes())}"
    return type(x).__name__


def steady(ns):
    """모듈의 함수를 모두 감싼다: 부를 때 이름과 인자로 난수를 심고, 끝나면 부르기 전으로 되돌린다."""
    def wrap(f):
        @functools.wraps(f)
        def w(*a, **k):
            st = rng.bit_generator.state; reseed(f.__module__, f.__qualname__, _key(a), _key(k))
            try: return f(*a, **k)
            finally: rng.bit_generator.state = st
        return w
    for k, f in list(ns.items()):
        if isinstance(f, types.FunctionType) and f.__module__ == ns["__name__"] and not k.startswith("__"): ns[k] = wrap(f)


Z = np.array([0.0, 0.0, 1.0])


def nrm(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


# ── 단면 (x 오른쪽, y 위, 반시계) ─────────────────────────────────────────
def rect(w, h, x=0.0, y=0.0, c=0.0):
    a, b = w / 2, h / 2
    if not c: P = [(-a, -b), (a, -b), (a, b), (-a, b)]
    else: P = [(-a + c, -b), (a - c, -b), (a, -b + c), (a, b - c), (a - c, b), (-a + c, b), (-a, b - c), (-a, -b + c)]
    return np.array(P) + (x, y)


def hsec(h, b, tw, tf, r=0.0):
    """H형강. r > 0 이면 웨브 필릿(용접 비드)을 넣는다."""
    w, y = tw / 2, h / 2
    q = [(b / 2, -y), (b / 2, -y + tf)] + ([(w + r, -y + tf), (w, -y + tf + r)] if r else [(w, -y + tf)])
    R = np.array(q)
    right = np.vstack([R, (R * (1, -1))[::-1]])
    return np.vstack([right, right * (-1, -1)])[:]


def csec(h, b, t):
    y = h / 2
    return np.array([(0, -y), (b, -y), (b, -y + t), (t, -y + t), (t, y - t), (b, y - t), (b, y), (0, y)])


def lsec(a, t, b=None):
    b = b or a
    return np.array([(0, 0), (b, 0), (b, t), (t, t), (t, a), (0, a)])


def ngon(r, n=12, ph=0.0):
    t = np.arange(n) / n * 2 * np.pi + ph
    return np.c_[np.cos(t), np.sin(t)] * r


# ── 메시 누적기 ───────────────────────────────────────────────────────────
class Geo:
    def __init__(s):
        s.V, s.L, s.T, s.M, s.S, s.P, s.U, s.n, s.names, s.nf, s.X = [], [], [], [], [], [], [], 0, [], 0, {}

    def slot(s, m):
        if m not in s.names: s.names.append(m)
        return s.names.index(m)

    def add(s, V, F, m="grey", uv=None, part=None, smooth=False, at=None, extra=None):
        """F: (n, k) 정수 배열 또는 길이가 다른 목록. uv: 모서리마다 하나 (미터). at: 이미 넣은 점을 다시 쓸 때 그 시작 번호."""
        V = np.asarray(V, float).reshape(-1, 3)
        if isinstance(F, np.ndarray) and F.ndim == 2:
            L, T = F.ravel(), np.full(len(F), F.shape[1])
        else:
            T = np.array([len(f) for f in F]); L = np.concatenate([np.asarray(f) for f in F]) if len(F) else np.zeros(0, int)
        if part is None: part = rng.random()
        s.V.append(V); s.L.append(L + (s.n if at is None else at)); s.T.append(T)
        s.M.append(np.full(len(T), s.slot(m))); s.P.append(np.broadcast_to(np.asarray(part, float), len(T)).copy())
        s.S.append(np.broadcast_to(np.asarray(smooth, bool), len(T)).copy())
        s.U.append(np.zeros((len(L), 2)) if uv is None else np.asarray(uv, float).reshape(-1, 2))
        for k, v in (extra or {}).items(): s.X.setdefault(k, []).append((s.nf, np.broadcast_to(np.asarray(v, float), len(T)).copy()))
        s.n += len(V); s.nf += len(T)
        return s

    def merge(s, o, M=None):
        """다른 Geo를 변환 행렬 하나(4,4)로 옮겨 붙인다."""
        for V, L, T, Mi, S, P, U in zip(o.V, o.L, o.T, o.M, o.S, o.P, o.U):
            W = V if M is None else V @ np.asarray(M)[:3, :3].T + np.asarray(M)[:3, 3]
            s.V.append(W); s.L.append(L + s.n); s.T.append(T); s.S.append(S); s.P.append(P); s.U.append(U)
            s.M.append(np.array([s.slot(o.names[k]) for k in range(len(o.names))])[Mi])
        for k, L in o.X.items(): s.X.setdefault(k, []).extend((a + s.nf, v) for a, v in L)
        s.n += o.n; s.nf += o.nf
        return s

    def mesh(s, name):
        from . import looks
        V, L, T = np.concatenate(s.V), np.concatenate(s.L), np.concatenate(s.T)
        me = bpy.data.meshes.new(name)
        me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel())
        me.loops.add(len(L)); me.loops.foreach_set("vertex_index", L.astype(np.int32))
        me.polygons.add(len(T)); me.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(T)[:-1]].astype(np.int32))
        for n in s.names: me.materials.append(looks.get(n))
        me.polygons.foreach_set("material_index", np.concatenate(s.M).astype(np.int32))
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.concatenate(s.U).astype(np.float32).ravel())
        me.attributes.new("part", "FLOAT", "FACE").data.foreach_set("value", np.concatenate(s.P).astype(np.float32))
        for k, L in s.X.items():
            a = np.zeros(len(T), np.float32)
            for i, v in L: a[i:i + len(v)] = v
            me.attributes.new(k, "FLOAT", "FACE").data.foreach_set("value", a)
        me.attributes.new("sharp_face", "BOOLEAN", "FACE").data.foreach_set("value", ~np.concatenate(s.S))
        me.update(calc_edges=True)
        return me

    def split(s, key, k, whole=25.0):
        """자리에 따라 k개로 나눈다. key(점 배열) → 번호. 한 번에 넣은 것이 whole m보다 작으면 쪼개지 않는다."""
        assert not s.X; out = [Geo() for _ in range(k)]; A = np.concatenate(s.V)
        for L, T, M, S, P, U in zip(s.L, s.T, s.M, s.S, s.P, s.U):
            c = np.add.reduceat(A[L], np.r_[0, np.cumsum(T)[:-1]]) / T[:, None]; q = np.full(len(T), key(c.mean(0)[None])[0]) if np.ptp(A[L][:, :2], 0).max() < whole else key(c); r = np.repeat(q, T)
            for j in np.unique(q): f, l = q == j, r == j; u, v = np.unique(L[l], return_inverse=True); g = out[j]; g.V.append(A[u]); g.L.append(v.ravel() + g.n); g.T.append(T[f]); g.M.append(np.array([g.slot(n) for n in s.names])[M[f]]); g.S.append(S[f]); g.P.append(P[f]); g.U.append(U[l]); g.n += len(u); g.nf += int(f.sum())
        return out

    def obj(s, name, coll=None, hide=False):
        if not s.V: return None
        ob = bpy.data.objects.new(name, s.mesh(name))
        if not hide: (coll or bpy.context.scene.collection).objects.link(ob)
        return ob


# ── 만들기 ────────────────────────────────────────────────────────────────
def frames(d, up=Z):
    """진행 방향 d의 오른쪽·위 벡터."""
    d = nrm(d); up = np.broadcast_to(np.asarray(up, float), d.shape)
    r = np.cross(d, up)
    bad = np.linalg.norm(r, axis=-1) < 1e-5
    if bad.any(): r[bad] = np.cross(d[bad], np.array([0, 1.0, 0]) + 1e-3)
    r = nrm(r)
    return r, np.cross(r, d)


def members(g, A, B, prof, m="grey", up=Z, smooth=False, caps=True, part=None, uvo=None):
    """같은 단면의 부재 N개를 A에서 B로 민다. prof는 (K,2) 또는 (N,K,2)."""
    A, B = np.atleast_2d(np.asarray(A, float)), np.atleast_2d(np.asarray(B, float))
    N, prof = len(A), np.asarray(prof, float)
    if not N: return g
    P = np.broadcast_to(prof, (N,) + prof.shape[-2:]); K = P.shape[1]
    d = B - A; ln = np.linalg.norm(d, axis=1); r, u = frames(d, up)
    off = r[:, None] * P[..., :1] + u[:, None] * P[..., 1:]
    V = np.concatenate([A[:, None] + off, B[:, None] + off], 1).reshape(-1, 3)
    i = np.arange(K); j = (i + 1) % K; base = (np.arange(N) * 2 * K)[:, None, None]
    F = (np.stack([j, i, i + K, j + K], -1)[None] + base).reshape(-1, 4)
    e = np.linalg.norm(P[:, j] - P[:, i], axis=2); s1 = np.cumsum(e, 1); s0 = s1 - e
    o = rng.random((N, 2)) * 37 if uvo is None else np.broadcast_to(uvo, (N, 2))
    a, b, Lz = s0 + o[:, :1], s1 + o[:, :1], np.broadcast_to(ln[:, None] + o[:, 1:], e.shape); z0 = np.broadcast_to(o[:, 1:], e.shape)
    uv = np.stack([np.stack([b, z0], -1), np.stack([a, z0], -1), np.stack([a, Lz], -1), np.stack([b, Lz], -1)], 2)
    pt = rng.random(N) if part is None else np.broadcast_to(part, N)
    g.add(V, F, m, uv.reshape(-1, 2), np.repeat(pt, K), smooth)
    if caps:
        c0 = i[None] + base[:, :, 0]; c1 = i[::-1][None] + K + base[:, :, 0]
        g.add(np.zeros((0, 3)), np.vstack([c0, c1]), m, np.concatenate([P, P[:, ::-1]]).reshape(-1, 2), np.r_[pt, pt], at=g.n - len(V))
    return g


def tubes(g, A, B, r, m="grey", n=10, caps=True, part=None):
    return members(g, A, B, ngon(r, n), m, smooth=True, caps=caps, part=part)


def hollow(g, A, B, outer, inner, m="grey", up=Z, smooth=False, part=None):
    """양 끝이 열린 각관·강관: 바깥·안쪽 면과 끝 테두리."""
    A, B = np.atleast_2d(np.asarray(A, float)), np.atleast_2d(np.asarray(B, float))
    part = rng.random(len(A)) if part is None else part
    members(g, A, B, outer, m, up, smooth, False, part); members(g, B, A, np.asarray(inner) * (-1, 1), m, up, smooth, False, part)
    d = B - A; r, u = frames(d, up); K = len(outer)
    for E, fl in ((A, 1), (B, -1)):
        V = np.concatenate([E[:, None] + r[:, None] * np.asarray(q)[:, :1] + u[:, None] * np.asarray(q)[:, 1:] for q in (outer, inner)], 1)
        i = np.arange(K); j = (i + 1) % K
        q = np.stack([i, j, j + K, i + K], -1)[:, ::fl]
        F = (q[None] + (np.arange(len(A)) * 2 * K)[:, None, None]).reshape(-1, 4)
        g.add(V, F, m, np.zeros((F.size, 2)) + rng.random(2), np.repeat(np.broadcast_to(part, len(A)), K))
    return g


def boxes(g, C, S, m="grey", R=None, yaw=None, part=None, uvo=None):
    """중심 C, 크기 S의 상자 N개. R: (N,3,3) 축(열), yaw: z 회전(rad)."""
    C = np.atleast_2d(np.asarray(C, float)); N = len(C); S = np.broadcast_to(np.asarray(S, float), (N, 3)) / 2
    if not N: return g
    if yaw is not None:
        y = np.broadcast_to(np.asarray(yaw, float), N); c, s = np.cos(y), np.sin(y); o = np.zeros(N)
        R = np.stack([np.stack([c, -s, o], -1), np.stack([s, c, o], -1), np.stack([o, o, o + 1], -1)], 1)
    K = np.array([(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)], float)
    V = K[None] * S[:, None]
    F = np.array([(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    ax = [(0, 1), (0, 1), (0, 2), (1, 2), (0, 2), (1, 2)]
    uv = np.stack([V[:, F[k]][..., list(ax[k])] for k in range(6)], 1)
    uv = uv + (rng.random((N, 1, 1, 2)) * 37 if uvo is None else np.asarray(uvo))
    if R is not None: V = np.einsum("nij,nkj->nki", np.broadcast_to(R, (N, 3, 3)), V)
    V = V + C[:, None]
    pt = rng.random(N) if part is None else np.broadcast_to(part, N)
    return g.add(V.reshape(-1, 3), (F[None] + (np.arange(N) * 8)[:, None, None]).reshape(-1, 4), m, uv.reshape(-1, 2), np.repeat(pt, 6))


def sheet(g, P, m="grey", smooth=True, flip=False, uv=None, part=None, wrap=False):
    """점 격자 (a, b, 3) → 면. UV는 호 길이."""
    P = np.asarray(P, float); a, b = P.shape[:2]
    I = np.arange(a * b).reshape(a, b)
    if wrap: I = np.c_[I, I[:, :1]]
    F = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)
    if uv is None:
        du = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, b // 2], axis=0), axis=1))]; dv = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[a // 2], axis=0), axis=1))]
        if wrap: dv = np.r_[dv, dv[-1] + np.linalg.norm(P[a // 2, -1] - P[a // 2, 0])]
        U = np.stack(np.meshgrid(dv, du), -1)
    else: U = np.asarray(uv, float)
    c = np.stack([U[:-1, :-1], U[1:, :-1], U[1:, 1:], U[:-1, 1:]], 2).reshape(-1, 4, 2)
    if flip: F, c = F[:, ::-1], c[:, ::-1]
    return g.add(P.reshape(-1, 3), F, m, c.reshape(-1, 2), part, smooth)


def pipe(g, path, r, m="grey", n=10, caps=True, part=None, closed=False):
    """꺾인 경로를 따라가는 관. r은 하나 또는 점마다."""
    P = np.asarray(path, float); k = len(P); r = np.broadcast_to(np.asarray(r, float), k)
    T = nrm(np.gradient(P, axis=0)); u = np.zeros_like(P)
    a = Z if abs(T[0, 2]) < .9 else np.array([1.0, 0, 0]); u[0] = nrm(a - T[0] * (a @ T[0]))
    for i in range(1, k): v = u[i - 1] - T[i] * (u[i - 1] @ T[i]); u[i] = nrm(v)
    w = np.cross(T, u); t = np.arange(n) / n * 2 * np.pi
    Q = P[:, None] + (u[:, None] * np.cos(t)[:, None] + w[:, None] * np.sin(t)[:, None]) * r[:, None, None]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))] + rng.random() * 31
    uv = np.stack(np.meshgrid(np.arange(n + 1) / n * 2 * np.pi * r.mean(), s), -1)
    sheet(g, Q, m, True, True, uv, part, wrap=True)
    if caps:
        for e, f in ((Q[0], 1), (Q[-1], -1)): g.add(e, np.arange(n)[None, ::f], m, None, part)
    return g


def revolve(g, prof, M=None, m="grey", n=32, smooth=True, part=None):
    """(r, z) 윤곽을 z축으로 돌린다. 끝점의 r이 0이 아니면 열린 채 둔다."""
    prof = np.asarray(prof, float); t = np.arange(n) / n * 2 * np.pi
    Q = np.stack([prof[:, :1] * np.cos(t), prof[:, :1] * np.sin(t), np.repeat(prof[:, 1:], n, 1)], -1)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(prof, axis=0).T))]
    uv = np.stack(np.meshgrid(np.arange(n + 1) / n * 2 * np.pi * prof[:, 0].max(), s), -1)
    if M is not None: Q = Q @ np.asarray(M)[:3, :3].T + np.asarray(M)[:3, 3]
    return sheet(g, Q, m, smooth, True, uv, part, wrap=True)


def plate(g, poly, t, M=None, m="grey", part=None):
    """다각형 (K,2)를 두께 t로 (z = 0 … t)."""
    P = np.asarray(poly, float); K = len(P)
    V = np.vstack([np.c_[P, np.zeros(K)], np.c_[P, np.full(K, t)]])
    if M is not None: V = V @ np.asarray(M)[:3, :3].T + np.asarray(M)[:3, 3]
    i = np.arange(K); j = (i + 1) % K; part = rng.random() if part is None else part; o = rng.random(2) * 37
    e = np.hypot(*(P[j] - P[i]).T); s1 = np.cumsum(e); s0 = s1 - e; z = np.zeros(K)
    g.add(V, np.stack([i, j, j + K, i + K], -1), m, np.stack([np.c_[s0, z], np.c_[s1, z], np.c_[s1, z + t], np.c_[s0, z + t]], 1).reshape(-1, 2) + o, part)
    g.add(V, np.array([i[::-1], i + K]), m, np.vstack([P[::-1], P]) + o, part)
    return g


# ── 심기 ──────────────────────────────────────────────────────────────────
def xf(loc, R=None, scale=1.0):
    """위치 (N,3), 축 (N,3,3)(열이 축), 배율 → (N,4,4)."""
    loc = np.atleast_2d(np.asarray(loc, float)); N = len(loc)
    M = np.zeros((N, 4, 4)); M[:, 3, 3] = 1; M[:, :3, 3] = loc
    A = np.broadcast_to(np.eye(3) if R is None else np.asarray(R, float), (N, 3, 3))
    sc = np.asarray(scale, float)
    sc = np.broadcast_to(sc[:, None] if sc.ndim == 1 and len(sc) == N and N != 3 else sc, (N, 3)) if sc.ndim < 2 else sc
    M[:, :3, :3] = A * sc[:, None, :]
    return M


def yaw(a):
    a = np.atleast_1d(np.asarray(a, float)); c, s, o = np.cos(a), np.sin(a), np.zeros(len(a))
    return np.stack([np.stack([c, -s, o], -1), np.stack([s, c, o], -1), np.stack([o, o, o + 1], -1)], 1)


def aim(d, up=Z, axis="z"):
    """지정한 축이 d를 향하는 축 행렬 (N,3,3)."""
    d = nrm(np.atleast_2d(np.asarray(d, float))); r, u = frames(d, up)
    if axis == "z": return np.stack([u, r, d], -1)
    if axis == "y": return np.stack([r, d, u], -1)
    return np.stack([d, np.cross(u, d), u], -1)


def scatter(name, src, M, pick=None, coll=None, attrs=None):
    """src(오브젝트 하나 또는 목록)를 행렬 (N,4,4)마다 인스턴스로 심는다."""
    M = np.asarray(M, np.float32)
    if not len(M): return None
    src = src if isinstance(src, (list, tuple)) else [src]
    me = bpy.data.meshes.new(name); me.vertices.add(len(M)); me.vertices.foreach_set("co", M[:, :3, 3].ravel())
    me.attributes.new("xf", "FLOAT4X4", "POINT").data.foreach_set("value", M.transpose(0, 2, 1).ravel())
    me.attributes.new("pick", "INT", "POINT").data.foreach_set("value", np.broadcast_to(0 if pick is None else np.asarray(pick), len(M)).astype(np.int32).copy())
    a = dict(attrs or {}); a.setdefault("inst", np.random.default_rng(zlib.crc32(name.encode())).random(len(M)))
    for k, v in a.items():
        v = np.asarray(v, np.float32); t = "FLOAT" if v.ndim == 1 else "FLOAT_VECTOR"
        me.attributes.new(k, t, "POINT").data.foreach_set("value" if v.ndim == 1 else "vector", v.ravel())
    ob = bpy.data.objects.new(name, me); (coll or bpy.context.scene.collection).objects.link(ob)
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    mp, ip, st = N.new("GeometryNodeMeshToPoints"), N.new("GeometryNodeInstanceOnPoints"), N.new("GeometryNodeSetInstanceTransform")
    at = N.new("GeometryNodeInputNamedAttribute"); at.data_type = "FLOAT4X4"; at.inputs["Name"].default_value = "xf"
    if len(src) == 1:
        oi = N.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = src[0]; oi.inputs["As Instance"].default_value = True
        L.new(oi.outputs["Geometry"], ip.inputs["Instance"])
    else:
        c = bpy.data.collections.new(name + ".parts")
        for k, o in enumerate(src): o.name = f"{k:03d}.{name}"; c.objects.link(o)
        ci = N.new("GeometryNodeCollectionInfo"); ci.inputs["Collection"].default_value = c
        ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
        L.new(ci.outputs[0], ip.inputs["Instance"]); ip.inputs["Pick Instance"].default_value = True
        ai = N.new("GeometryNodeInputNamedAttribute"); ai.data_type = "INT"; ai.inputs["Name"].default_value = "pick"
        L.new(ai.outputs["Attribute"], ip.inputs["Instance Index"])
    L.new(gi.outputs[0], mp.inputs["Mesh"]); L.new(mp.outputs[0], ip.inputs["Points"]); L.new(ip.outputs[0], st.inputs["Instances"])
    L.new(at.outputs["Attribute"], st.inputs["Transform"]); L.new(st.outputs[0], go.inputs[0])
    ob.modifiers.new("scatter", "NODES").node_group = ng
    return ob
