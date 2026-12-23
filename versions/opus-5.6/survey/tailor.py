"""시뮬레이션한 작업복 손질. 조끼와 안전그네를 작업복 겉면에서 재단해 언제나 그 바깥에 얹고, 바지는 몸의 굴곡이 비치지 않게 넉넉히 편다.

python tailor.py <crew.py가 만든 crew_*.npz 폴더> <출력 폴더> [동작 이름…]

천끼리는 서로 부딪히지 않게 계산했으므로 따로 시뮬레이션한 조끼는 작업복 주름에 뚫린다. 여기서는 작업복의 점을 매끈하게 고른 면을 조끼로 삼고,
그 밑으로 들어간 작업복은 안쪽으로 눌러 둘이 만나지 않게 한다. 조끼의 윤곽(진동 둘레, 목둘레, 밑단)은 점마다 잰 거리 .cut의 0선이다.
"""
import sys
from pathlib import Path
import numpy as np

nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
clip = lambda v, a, b: np.clip((v - a) / (b - a), 0, 1)
ease = lambda u: u * u * (3 - 2 * u)


class Mesh:
    """사각형 그물의 이웃 표. 가장자리 점은 가장자리를 따라서만 고른다."""
    def __init__(s, n, F):
        s.F, s.n = F, n; H = np.sort(np.stack([F, np.roll(F, -1, 1)], -1), 2).reshape(-1, 2); E, c = np.unique(H, axis=0, return_counts=True); s.rim = np.zeros(n, bool); s.rim[E[c == 1].ravel()] = True;
        a, b = np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]]; e1 = np.r_[c, c] == 1; k = ~s.rim[a] | e1; s.nb, s.nc = s._pad(a[k], b[k], n); s.fa, _ = s._pad(F.ravel(), np.repeat(np.arange(len(F)), 4), n, len(F))

    def _pad(s, a, b, n, fill=None):
        o = np.argsort(a, kind="stable"); a, b = a[o], b[o]; c = np.bincount(a, minlength=n); k = np.arange(len(a)) - np.repeat(np.r_[0, np.cumsum(c)[:-1]], c); T = np.tile(np.arange(n)[:, None], (1, max(c.max(), 1))) if fill is None else np.full((n, c.max()), fill); T[a, k] = b; return T, c

    def smooth(s, P, it, lam=.5):
        m = s.nb.shape[1]; c = np.maximum(s.nc, 1)[None, :, None]
        for _ in range(it): q = (P[:, s.nb].sum(2) - P * (m - s.nc)[None, :, None]) / c; P = P + lam * np.where(s.nc[None, :, None] > 0, q - P, 0)
        return P

    def normals(s, P):
        F = s.F; f = np.cross(P[:, F[:, 2]] - P[:, F[:, 0]], P[:, F[:, 3]] - P[:, F[:, 1]]); f = np.concatenate([f, np.zeros_like(f[:, :1])], 1); return nrm(f[:, s.fa].sum(2))


def take(F, keep):
    f = F[keep[F].all(1)]; u = np.unique(f); m = np.full(len(keep), -1); m[u] = np.arange(len(u)); return u, m[f]


# ── 겉면에 붙는 띠: 기본 자세의 면 위에 자리를 잡고, 그 자리의 무게중심 좌표로 따라간다 ──────────
def nearest(p, V, T):
    """점마다 가장 가까운 삼각형과 무게중심 좌표."""
    A, B, C = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; out_t, out_b = np.zeros(len(p), int), np.zeros((len(p), 3)); e0, e1 = B - A, C - A; a, b, c = (e0 * e0).sum(1), (e0 * e1).sum(1), (e1 * e1).sum(1); det = np.maximum(a * c - b * b, 1e-18); ctr = (A + B + C) / 3
    for i, q in enumerate(p):
        k = np.argpartition(((ctr - q) ** 2).sum(1), min(40, len(T) - 1))[:40]; v = q - A[k]; d, e = (e0[k] * v).sum(1), (e1[k] * v).sum(1); s, t = (c[k] * d - b[k] * e) / det[k], (a[k] * e - b[k] * d) / det[k]; s, t = np.clip(s, 0, 1), np.clip(t, 0, 1); w = np.maximum(s + t, 1); s, t = s / w, t / w
        r = A[k] + e0[k] * s[:, None] + e1[k] * t[:, None]; j = np.argmin(((r - q) ** 2).sum(1)); out_t[i], out_b[i] = k[j], (1 - s[j] - t[j], s[j], t[j])
    return out_t, out_b


def strip(P, w, R, F, step=.016, cols=5, loop=False):
    """기본 자세의 겉면 R 위로 점열 P를 지나는 폭 w의 띠. 반환: 삼각형, 무게중심 좌표, 사각형, (길이, 폭) 좌표."""
    T = np.vstack([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); P = np.asarray(P, float); P = np.vstack([P, P[:1]]) if loop else P; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; k = max(int(round(L[-1] / step)), 3); u = np.linspace(0, L[-1], k + 1)[:-1 if loop else None]; Q = np.stack([np.interp(u, L, P[:, i]) for i in range(3)], 1)
    for _ in range(2):                                                         # 면에 붙이고 고르기를 되풀이한다
        t, b = nearest(Q, R, T); Q = (R[T[t]] * b[..., None]).sum(1); M = (np.roll(Q, 1, 0) + np.roll(Q, -1, 0)) / 2
        if not loop: M[0], M[-1] = Q[0], Q[-1]
        Q = Q * .4 + M * .6
    t, b = nearest(Q, R, T); Q = (R[T[t]] * b[..., None]).sum(1); N = nrm(np.cross(R[T[t, 1]] - R[T[t, 0]], R[T[t, 2]] - R[T[t, 0]])); d = nrm(np.roll(Q, -1, 0) - np.roll(Q, 1, 0)) if loop else nrm(np.gradient(Q, axis=0)); s = nrm(np.cross(N, d)); v = np.linspace(-.5, .5, cols) * w; G = (Q[:, None] + s[:, None] * v[None, :, None]).reshape(-1, 3); t, b = nearest(G, R, T)
    n = len(Q); i = np.arange(n if loop else n - 1)[:, None] * cols + np.arange(cols - 1); j = (i + cols) % (n * cols); return T[t], b, np.stack([i, i + 1, j + 1, j], -1).reshape(-1, 4), np.stack([np.repeat(np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))], cols), np.tile(v, n)], 1)


def ride(tri, b, V, N, lift): return (V[:, tri] * b[None, ..., None]).sum(2) + nrm((N[:, tri] * b[None, ..., None]).sum(2)) * lift[None, :, None]


def tailor(d):
    J = {str(n): i for i, n in enumerate(d["bones"])}; dec = lambda k: d[k + ".Q"].astype(np.float32) / 65535 * (d[k + ".hi"] - d[k + ".lo"]) + d[k + ".lo"]; out = {k: v for k, v in d.items() if not k.startswith("vest.")}
    def put(nm, F, R, P, **kw): lo, hi = P.min((0, 1)), P.max((0, 1)); out.update({nm + ".F": F.astype(np.int32), nm + ".R": R.astype(np.float32), nm + ".Q": np.round((P - lo) / np.maximum(hi - lo, 1e-6) * 65535).astype(np.uint16), nm + ".lo": lo.astype(np.float32), nm + ".hi": hi.astype(np.float32), **{f"{nm}.{k}": v.astype(np.float32) for k, v in kw.items()}})
    of = lambda k, *b: sum(np.where(d[k + ".B"] == J[x], d[k + ".W"], 0).sum(1) for x in b)
    # 바지: 몸의 굴곡을 지우고 품을 넓힌다. 접힌 주름은 남긴다
    F, R, P = d["trousers.F"], d["trousers.R"], dec("trousers"); m = Mesh(len(R), F); x, y, z = R.T; S = m.smooth(P, 14); Sb = m.smooth(P, 34); k = (clip(z, .62, .70) * clip(z, 1.0, .95))[None, :, None]; S = S * (1 - k) + Sb * k; N = m.normals(S); f = .010 * clip(z, .99, .93) + .013 * clip(z, .74, .40) - .006 * clip(z, .22, .16); wr = P - m.smooth(P, 4); T = S + N * f[None, :, None] + wr * .9; put("trousers", F, R, T); tm, TN = m, N
    # 작업복과 조끼
    F, R, P = d["jacket.F"], d["jacket.R"], dec("jacket"); x, y, z = R.T; ax = np.abs(x); arm = of("jacket", *[b + s for b in ("uparm", "loarm", "hand", "fing") for s in (".L", ".R")]); jm = Mesh(len(R), F); JS = jm.smooth(P, 3)
    P = JS + (P - JS) * .8 + jm.normals(JS) * (.004 * (arm < .5))[None, :, None]
    fr = 1 - ease(clip(y, -.035, .030)); v = 1.262 + 1.32 * ax; neck = np.minimum((v - z) / 1.65, .1) * fr + (1.392 - z) * (1 - fr); hole = np.minimum(.205 - .043 * clip(z, 1.17, 1.25) - ax, (.36 - arm) * .07); cut = np.minimum(np.minimum(neck, hole), z - .950)
    idx, f = take(F, (cut > -.034) & (arm < .62)); vm = Mesh(len(idx), f); V0 = P[:, idx]; c = cut[idx]; zz = z[idx]; Vs = vm.smooth(V0, 34); N = vm.normals(vm.smooth(V0, 60)); q = np.random.default_rng(3); a = q.random(4) * 6.3; X = R[idx]; fold = np.sin(X[:, 0] * 34 + a[0] + 2 * np.sin(X[:, 2] * 11 + a[1])) * np.sin(X[:, 2] * 15 + X[:, 1] * 22 + a[2])
    off = .009 + .013 * clip(zz, 1.14, .96) + .0035 * fold * clip(zz, 1.36, 1.2); w = ease(clip(c, .0, .032))[None, :, None]; V = (V0 + N * .0042) * (1 - w) + (Vs + N * off[None, :, None]) * w; deep = ((V0 - V) * N).sum(-1) + .006; deep = np.maximum(deep, 0) * (c > -.004)[None]; P[:, idx] = V0 - N * np.minimum(deep, .06)[..., None]; put("jacket", F, R, P); put("vest", f, X, V, cut=c)
    # 안전그네: 어깨끈 둘(등에서 엇갈림), 가슴끈, 허리띠, 허벅지끈
    H = []; n0 = 0; VN = vm.normals(V); edge = lambda uv, w_, a_, b_: a_ + (b_ - a_) * ease(clip(np.abs(uv[:, 1]), w_ * .5, w_ * .36))
    def belt(P_, w_, src, loop=False, lift=(.0015, .0052)):
        nonlocal n0
        R_, F_, V_, N_ = src; tri, b, q_, uv = strip(P_, w_, R_, F_, loop=loop); H.append((ride(tri, b, V_, N_, edge(uv, w_, *lift)), q_ + n0, np.c_[uv, np.full(len(uv), len(H))])); n0 += len(uv); return tri, b
    ves, jac, tro = (X, f, V, VN), (R, F, jm.smooth(P, 6), jm.normals(jm.smooth(P, 6))), (d["trousers.R"], d["trousers.F"], T, TN)
    for s in (-1, 1): belt([(s * .070, -.085, .958), (s * .073, -.115, 1.08), (s * .076, -.125, 1.20), (s * .088, -.095, 1.32), (s * .098, -.040, 1.385), (s * .092, .030, 1.392), (s * .070, .080, 1.345), (s * .012, .105, 1.262), (-s * .040, .100, 1.19), (-s * .085, .085, 1.08), (-s * .098, .078, .96)], .043, ves)
    belt([(-.076, -.125, 1.215), (0, -.135, 1.215), (.076, -.125, 1.215)], .040, ves, lift=(.004, .0085)); an = np.linspace(0, 2 * np.pi, 40)[:-1]; belt(np.c_[.150 * np.cos(an), .02 + .115 * np.sin(an), np.full(39, .962)], .048, ves, loop=True, lift=(.003, .0095))
    for s in (-1, 1): belt(np.c_[s * .112 + .085 * np.cos(an), .012 + .095 * np.sin(an), .800 + .030 * np.sin(an) + .022 * s * np.cos(an)], .042, tro, loop=True)
    hp = np.concatenate([h[0] for h in H], 1); put("harness", np.vstack([h[1] for h in H]), np.vstack([h[2] for h in H]), hp)
    # 쇠붙이가 앉을 자리: 등 D링, 가슴 버클, 허리 버클의 위치와 축 (매 표본)
    T3 = np.vstack([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]); sites = np.array([(0, .105, 1.270), (0, -.135, 1.215), (0, -.10, .962), (.150, .02, .962), (-.150, .02, .962)]); t, b = nearest(sites, X, T3); t2, b2 = nearest(sites + [0, 0, .03], X, T3); g = lambda t_, b_, A: (A[:, T3[t_]] * b_[None, ..., None]).sum(2); o = g(t, b, V); n = nrm(g(t, b, VN)); up = g(t2, b2, V) - o; up = nrm(up - n * (up * n).sum(-1, keepdims=True)); out["site"] = np.stack([o, np.cross(n, up), n, up], 2).astype(np.float32)      # (K, 자리, 4, 3): 원점, x, 바깥 법선, 위
    return out


if __name__ == "__main__":
    src, dst = Path(sys.argv[1]), Path(sys.argv[2]); dst.mkdir(parents=True, exist_ok=True)
    for p in sorted(src.glob("crew_*.npz")):
        if len(sys.argv) > 3 and p.stem[5:] not in sys.argv[3:]: continue
        d = dict(np.load(p)); o = tailor(d); np.savez_compressed(dst / p.name, **o); print(p.stem, "vest", len(o["vest.R"]), "harness", len(o["harness.R"]), (dst / p.name).stat().st_size // 1024, "KB", flush=True)
