"""재질. 이름으로 부르면(get) 처음 한 번만 만든다. 스캔 텍스처는 Poly Haven CC0, 좌표는 kit의 미터 UV."""
import os
from pathlib import Path
import bpy

HOME = Path(os.environ.get("LWT_ASSETS", Path(__file__).resolve().parents[1] / "assets"))
_made, _haze, _want = {}, {"on": False}, {}


def srgb(h):
    """#rrggbb → 선형 RGBA."""
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c) + (1.0,)


class Net:
    """노드 그래프를 식처럼 쓴다."""
    def __init__(s, tree): s.t = tree

    def new(s, typ, *args, **kw):
        n = s.t.nodes.new(typ if "Node" in typ else "ShaderNode" + typ)
        for k, v in list(kw.items()):
            if k.startswith("_"): setattr(n, k[1:], v); kw.pop(k)
        for i, v in enumerate(args): s.put(n.inputs[i], v)
        for k, v in kw.items(): s.put(n.inputs[k.replace("__", " ")], v)
        return n

    def put(s, sock, v):
        if v is None: return
        if isinstance(v, bpy.types.Node): v = v.outputs[0]
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        else:
            if isinstance(v, str): v = srgb(v)
            try: sock.default_value = v
            except (TypeError, ValueError):
                n = len(sock.default_value); sock.default_value = (tuple(v) + (1.0,))[:n] if hasattr(v, "__len__") else (v,) * n

    def knob(s, name, v=0.0):
        """장면이 함께 쓰는 조절값(숫자 또는 색). turn(name, v)로 프레임마다 바꾼다."""
        v = _want.get(name, v); g = bpy.data.node_groups.get("knob." + name); c = hasattr(v, "__len__") or isinstance(v, str); d = name.endswith("dir")
        if g is None:
            g = bpy.data.node_groups.new("knob." + name, "ShaderNodeTree"); g.interface.new_socket("v", in_out="OUTPUT", socket_type="NodeSocketVector" if d else "NodeSocketColor" if c else "NodeSocketFloat")
            a = g.nodes.new("ShaderNodeCombineXYZ" if d else "ShaderNodeRGB" if c else "ShaderNodeValue"); a.name = "v"; o = g.nodes.new("NodeGroupOutput"); g.links.new(a.outputs[0], o.inputs[0]); turn(name, v)
        return s.new("ShaderNodeGroup", _node_tree=g).outputs[0]

    # 수식
    def m(s, op, a, b=None, c=None, clamp=False):
        n = s.new("Math", _operation=op, _use_clamp=clamp); s.put(n.inputs[0], a); s.put(n.inputs[1], b); s.put(n.inputs[2], c); return n.outputs[0]
    def add(s, a, b): return s.m("ADD", a, b)
    def sub(s, a, b): return s.m("SUBTRACT", a, b)
    def mul(s, *a):
        r = a[0]
        for b in a[1:]: r = s.m("MULTIPLY", r, b)
        return r
    def fit(s, v, a, b, c=0.0, d=1.0, smooth=False):
        n = s.new("MapRange", _interpolation_type="SMOOTHSTEP" if smooth else "LINEAR", _clamp=True)
        for i, x in enumerate((v, a, b, c, d)): s.put(n.inputs[i], x)
        return n.outputs[0]
    def mix(s, f, a, b, mode="MIX"):
        n = s.new("Mix", _data_type="RGBA", _blend_type=mode, _clamp_result=False); s.put(n.inputs[0], f); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return n.outputs[2]
    def mixf(s, f, a, b):
        n = s.new("Mix", _data_type="FLOAT"); s.put(n.inputs[0], f); s.put(n.inputs[2], a); s.put(n.inputs[3], b); return n.outputs[0]
    def vec(s, x=0.0, y=0.0, z=0.0): return s.new("CombineXYZ", x, y, z).outputs[0]
    def xyz(s, v):
        n = s.new("SeparateXYZ", v); return n.outputs
    def vm(s, op, a, b=None, scale=None):
        n = s.new("VectorMath", _operation=op); s.put(n.inputs[0], a); s.put(n.inputs[1], b)
        if scale is not None: s.put(n.inputs["Scale"], scale)
        return n.outputs["Value" if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else "Vector"]
    def ramp(s, f, stops, mode="LINEAR"):
        n = s.new("ValToRGB", f); r = n.color_ramp; r.interpolation = mode
        while len(r.elements) < len(stops): r.elements.new(.5)
        for e, (p, c) in zip(r.elements, stops): e.position = p; e.color = srgb(c) if isinstance(c, str) else (c, c, c, 1) if isinstance(c, (int, float)) else c
        return n.outputs[0]
    def attr(s, name, out="Factor", kind="GEOMETRY"): return s.new("Attribute", _attribute_name=name, _attribute_type=kind).outputs[out]
    def uv(s): return s.new("UVMap", _uv_map="UVMap").outputs[0]
    def pos(s): return s.new("NewGeometry").outputs["Position"]
    def obj(s): return s.new("TexCoord").outputs["Object"]
    def noise(s, v, scale=1.0, detail=4.0, rough=.55, out=0, dist=0.0, dims="3D", w=None):
        n = s.new("TexNoise", _noise_dimensions=dims, Vector=v, Scale=scale, Detail=detail, Roughness=rough, Distortion=dist)
        if w is not None: s.put(n.inputs["W"], w)
        return n.outputs[out]
    def scan(s, name, v, size, what="col", ext="REPEAT"):
        """스캔 한 장. size = 텍스처 한 장이 덮는 길이(m)."""
        im = bpy.data.images.load(str(HOME / "scan" / f"{name}_{what}.jpg"), check_existing=True)
        im.colorspace_settings.name = "sRGB" if what == "col" else "Non-Color"
        n = s.new("TexImage", _image=im, _extension=ext); s.put(n.inputs[0], s.vm("SCALE", v, scale=1 / size) if size else v); return n.outputs[0]
    def nmap(s, col, strength=1.0): return s.new("NormalMap", strength, col).outputs[0]
    def bump(s, h, dist=.01, strength=1.0, n=None): return s.new("Bump", Strength=strength, Distance=dist, Height=h, Normal=n).outputs[0]
    def bevel(s, r=.003, n=None, samples=4): return s.new("Bevel", _samples=samples, Radius=r, Normal=n).outputs[0]
    def edge(s, r=.01, samples=4):
        """모서리 마모 가면: 둥글린 법선과 원래 법선의 차이."""
        g = s.new("NewGeometry").outputs["Normal"]; b = s.bevel(r, samples=samples)
        return s.fit(s.vm("DOT_PRODUCT", b, g), .995, .86)
    def bsdf(s, col, rough=.5, metal=0.0, n=None, **kw):
        p = s.new("BsdfPrincipled"); s.put(p.inputs["Base Color"], col); s.put(p.inputs["Roughness"], rough); s.put(p.inputs["Metallic"], metal); s.put(p.inputs["Normal"], n)
        for k, v in kw.items(): s.put(p.inputs[k.replace("__", " ")], v)
        return p.outputs[0]
    def out(s, surf, disp=None, vol=None):
        o = s.new("OutputMaterial"); s.put(o.inputs[0], haze_mix(s, surf) if surf is not None and _haze["on"] else surf); s.put(o.inputs[1], vol); s.put(o.inputs[2], disp); return o


def turn(name, v):
    """조절값을 바꾼다. 재질이 아직 없으면 기억해 두었다가 만들 때 쓴다."""
    _want[name] = v; g = bpy.data.node_groups.get("knob." + name)
    if g is None: return
    a = g.nodes["v"]
    if name.endswith("dir"):
        for i in range(3): a.inputs[i].default_value = float(v[i])
    else: a.outputs[0].default_value = (tuple(srgb(v) if isinstance(v, str) else v) + (1.0,))[:4] if hasattr(v, "__len__") else float(v)


# ── 대기 원근: 카메라 광선이 지나온 거리만큼 하늘빛을 섞는다 ─────────────────
def set_haze(length=9000.0, scale=900.0, gain=1.0, tint=(1, 1, 1), sky=.8, ring=.055, near=None, sun=None, sun_dir=(0, 1, 0), power=6.0):
    """length: 지상 소광거리(m), scale: 밀도가 1/e로 주는 높이(m). 색은 HDRI의 지평선 띠에서 읽고(world.hdri가 채운다),
    near·sun을 주면 그 두 색으로 대신한다. sky: 하늘의 지평선 부근에 같은 색을 섞는 양."""
    c = lambda v: srgb(v) if isinstance(v, str) else None if v is None else tuple(v)[:3] + (1.0,)
    _haze.update(on=True, length=length, scale=scale, gain=gain, tint=tint, sky=sky, ring=ring, near=c(near), sun=c(sun), dir=tuple(sun_dir), p=power, group=None, strip=None, rot=0.0)


def haze_color(n, d):
    """방향 벡터 d(밖을 향함)의 연무 색."""
    if _haze["near"] is not None:
        c = n.m("POWER", n.fit(n.vm("DOT_PRODUCT", d, n.knob("haze_dir", _haze["dir"])), -.2, 1.0), _haze["p"]); return _lift(n, n.mix(c, n.knob("haze_near", _haze["near"]), n.knob("haze_sun", _haze["sun"] or _haze["near"])))
    q = n.xyz(d); u = n.sub(.5, n.m("DIVIDE", n.add(n.m("ARCTAN2", q[1], q[0]), _haze["rot"]), 6.283185)); t = n.new("TexImage", _image=_haze["strip"], _extension="REPEAT"); n.put(t.inputs[0], n.vec(u, .5, 0)); return _lift(n, t.outputs[0])


def _lift(n, c):
    """밤 장면: 하늘빛은 조절값만큼 줄고, 도시의 불빛이 연무를 아래에서 물들인다."""
    if not NIGHT["on"]: return c
    return n.mix(1.0, n.vm("SCALE", c, scale=n.knob("sky", 1.0)), n.vm("SCALE", srgb(NIGHT.get("glow", "#c98a5a"))[:3], scale=n.mul(n.knob("night"), NIGHT.get("haze", .035))), "ADD")


def _haze_group():
    if _haze.get("group"): return _haze["group"]
    g = bpy.data.node_groups.new("haze", "ShaderNodeTree"); _haze["group"] = g
    g.interface.new_socket("Shader", in_out="INPUT", socket_type="NodeSocketShader"); g.interface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
    n = Net(g); gi, go = n.new("NodeGroupInput"), n.new("NodeGroupOutput")
    geo = n.new("NewGeometry"); P, I = geo.outputs["Position"], geo.outputs["Incoming"]
    lp = n.new("LightPath"); d = lp.outputs["Ray Length"]
    z1 = n.xyz(P)[2]; dz = n.mul(n.xyz(I)[2], d); z0 = n.add(z1, dz); H = _haze["scale"]
    e = lambda z: n.m("EXPONENT", n.mul(z, -1 / H))
    ad = n.m("ABSOLUTE", dz)
    # 지수 대기의 광학 두께: (e^-z0/H − e^-z1/H)·H/Δz, 수평이면 e^-z/H
    tau = n.mixf(n.fit(ad, .5, 6), e(z1), n.m("DIVIDE", n.mul(n.sub(e(z1), e(z0)), H), n.m("ADD", dz, 1e-3)))
    f = n.sub(1.0, n.m("EXPONENT", n.mul(tau, d, -1 / _haze["length"])))
    ok = n.m("MAXIMUM", lp.outputs["Is Camera Ray"], n.mul(lp.outputs["Is Glossy Ray"], .85))
    em = n.new("Emission", haze_color(n, n.vm("SCALE", I, scale=-1.0)), 1.0); em.name = "haze"
    mx = n.new("MixShader", n.mul(f, ok), gi.outputs[0], em)
    g.links.new(mx.outputs[0], go.inputs[0])
    return g


def haze_mix(n, surf):
    h = n.new("ShaderNodeGroup", _node_tree=_haze_group()); n.put(h.inputs[0], surf); return h.outputs[0]


def get(name):
    """'이름' 또는 '이름:옵션' 재질을 돌려준다."""
    if name in _made and _made[name].name in bpy.data.materials: return _made[name]
    base, _, opt = name.partition(":")
    mt = bpy.data.materials.new(name); mt.use_nodes = True; mt.node_tree.nodes.clear()
    _made[name] = mt; mt.cycles.emission_sampling = "AUTO" if base in LAMPS and NIGHT["on"] else "NONE"
    BOOK.get(base, plain)(Net(mt.node_tree), opt or base)
    return mt


# 연무와 창의 불빛도 발광 노드라서, 그대로 두면 화면의 모든 삼각형이 광원 목록에 오른다. 주위를 실제로 비추는 등만 광원으로 삼는다.
LAMPS = ("in_light", "seam_light", "site_lamp", "flood_face", "flood_big", "headlamp", "lamp_amber", "lamp_street")


def lamps(on):
    """낮에는 꺼진 등도 광원 목록에서 뺀다."""
    k = "AUTO" if on else "NONE"
    for name, mt in _made.items():
        if name.partition(":")[0] in LAMPS and mt.name in bpy.data.materials and mt.cycles.emission_sampling != k: mt.cycles.emission_sampling = k; mt.update_tag()


def reset(): _made.clear(); _want.clear(); _haze.update(on=False, group=None); NIGHT.clear(); NIGHT["on"] = 0.0; WAVE.update(scale=1.0, amp=1.0); SEASON["on"] = False


BOOK = {}
def look(f): BOOK[f.__name__] = f; return f


def plain(n, opt):
    """'#rrggbb,거칠기,금속' 단색."""
    p = opt.split(","); c = p[0] if p[0].startswith("#") else "#808080"
    r = float(p[1]) if len(p) > 1 else .55; mt = float(p[2]) if len(p) > 2 else 0
    v = n.uv(); g = n.noise(v, 3.1, 5, .6)
    col = n.mix(n.fit(g, .3, .75, 0, .35), c, n.mix(.5, c, "#5c564c"))
    col = n.new("HueSaturation", _mute=False, Value=n.fit(n.attr("part"), 0, 1, .9, 1.1), Color=col).outputs[0]
    n.out(n.bsdf(col, n.fit(g, .3, .7, r - .08, r + .12), mt, n.bump(n.noise(v, 90, 3), .0006, .25)))


# ── 커튼월 ────────────────────────────────────────────────────────────────
NIGHT = {"on": 0.0}


def work(n, k=1.0):
    """현장의 조명: 도시의 밤(night)과 따로 세기를 조절한다."""
    return n.mul(n.knob("night", NIGHT["on"]), n.knob("work", 1.0), k) if NIGHT["on"] else 0.0


def night(n, k=1.0): return n.mul(n.knob("night", NIGHT["on"]), k) if NIGHT["on"] else 0.0


def _pane(n, tilt=.0032, pillow=.0055, roll=.0011):
    """유리판마다 다른 미세 기울기 + 중심이 부푼 배부름 + 강화유리 롤러 물결. 접선 공간 법선으로 돌려준다."""
    u = n.xyz(n.uv()); p = n.attr("part")
    r = n.new("TexWhiteNoise", _noise_dimensions="1D", W=n.mul(p, 917.3)).outputs["Color"]; r = n.new("SeparateColor", r).outputs
    k = n.fit(r[2], 0, 1, -.35, 1.0)
    dx = n.add(n.mul(n.sub(r[0], .5), tilt * 2), n.mul(u[0], k, pillow))
    dy = n.add(n.mul(n.sub(r[1], .5), tilt * 2), n.mul(u[1], k, pillow * .6))
    wv = n.mul(n.m("SINE", n.add(n.mul(u[1], 21.0), n.mul(p, 60))), roll)
    c = n.vec(n.add(n.mul(dx, .5), .5), n.add(n.mul(n.add(dy, wv), .5), .5), 1.0)
    nm = n.new("NormalMap", _uv_map="UVMap", Strength=1.0, Color=c); return nm.outputs[0], r


@look
def cw_glass(n, o):
    nr, r = _pane(n)
    dirt = n.noise(n.pos(), .9, 5, .6)
    fr = n.new("Fresnel", 1.5, nr).outputs[0]
    ref = n.fit(fr, .04, .75, .36, .98)
    tint = n.mix(r[0], "#c9d6de", "#bccdd8")
    gl = n.new("BsdfGlossy", tint, n.fit(dirt, .35, .7, .006, .035), nr)
    tr = n.new("BsdfTransparent", n.mix(r[1], "#6f8286", "#5f757b"))
    mx = n.new("MixShader", ref, tr, gl)
    dust = n.new("MixShader", n.fit(dirt, .45, .75, .0, .035), mx, n.new("BsdfDiffuse", "#a8a39a"))
    n.out(dust)


@look
def cw_seam(n, o):
    nr, r = _pane(n, .004, .006)
    fr = n.new("Fresnel", 1.5, nr).outputs[0]
    gl = n.new("BsdfGlossy", "#a9bfbf", .012, nr); tr = n.new("BsdfTransparent", "#4f6d69")
    n.out(n.new("MixShader", n.fit(fr, .04, .75, .27, .95), tr, gl))


@look
def cw_spandrel(n, o):
    nr, r = _pane(n)
    fr = n.new("Fresnel", 1.5, nr).outputs[0]
    gl = n.new("BsdfGlossy", n.mix(r[0], "#c9d6de", "#bccdd8"), .012, nr); bk = n.new("BsdfDiffuse", n.mix(r[1], "#5b6870", "#4d5a63"))
    n.out(n.new("MixShader", n.fit(fr, .04, .75, .36, .98), bk, gl))


@look
def cw_seam_sp(n, o):
    nr, r = _pane(n)
    n.out(n.new("MixShader", n.fit(n.new("Fresnel", 1.5, nr).outputs[0], .04, .75, .24, .93), n.new("BsdfDiffuse", "#34474a"), n.new("BsdfGlossy", "#a9bfbf", .015, nr)))


@look
def cw_lantern(n, o):
    nr, r = _pane(n)
    fr = n.new("Fresnel", 1.5, nr).outputs[0]
    n.out(n.new("MixShader", n.fit(fr, .04, .75, .08, .9), n.new("BsdfTransparent", "#d2dcde"), n.new("BsdfGlossy", "#d4dee2", .02, nr)))


@look
def cw_frit(n, o):
    nr, r = _pane(n)
    n.out(n.new("MixShader", n.fit(n.new("Fresnel", 1.5, nr).outputs[0], .04, .75, .16, .95), n.new("BsdfDiffuse", "#8e9da0"), n.new("BsdfGlossy", "#c9d6de", .03, nr)))


def _coated(n, c, rough=.36, dirt=.5, metal=0.0):
    """불소수지 도장 알루미늄: 빗물 자국과 먼지가 세로로 흐른다."""
    p = n.xyz(n.pos()); v = n.vec(n.mul(p[0], 2.2), n.mul(p[1], 2.2), n.mul(p[2], .12))
    st = n.noise(v, 1.7, 6, .62); fine = n.noise(n.pos(), 6, 4)
    col = n.mix(n.mul(n.fit(st, .42, .78), dirt), c, n.mix(.55, c, "#6d6a62"))
    col = n.new("HueSaturation", Value=n.fit(n.attr("part"), 0, 1, .95, 1.04), Color=col).outputs[0]
    return n.bsdf(col, n.fit(fine, .3, .7, rough - .06, rough + .1), metal)


@look
def cw_white(n, o): n.out(_coated(n, "#dfe2e3"))
@look
def cw_fin(n, o): n.out(_coated(n, "#e4e6e6", .3, .35))
@look
def cw_trim(n, o): n.out(_coated(n, "#8b9496", .34, .4, .5))
@look
def cw_louver(n, o): n.out(_coated(n, "#2f3236", .5, .25, .3))
@look
def cw_dark(n, o): n.out(n.bsdf("#0e1112", .7))
@look
def cw_gasket(n, o): n.out(n.bsdf("#131414", .62))


@look
def seam_light(n, o):
    """이음선의 선형 조명. 조절값 seam_z 아래가 켜지고, 켜지는 머리 부분이 더 밝다."""
    z = n.xyz(n.pos())[2]; h = n.knob("seam_z", -10.0); on = n.fit(n.sub(h, z), 0, 3.0); head = n.fit(n.m("ABSOLUTE", n.sub(h, z)), 0, 26, 1, 0)
    e = n.mul(on, n.add(n.knob("seam_e", 1.0), n.mul(head, n.knob("seam_head", 2.0)))); n.out(n.new("AddShader", n.bsdf("#c9cccd", .4), _glow(n, n.mix(head, "#ffe2b8", "#fff6e8"), e)))


# ── 유리 너머 ─────────────────────────────────────────────────────────────
def _lit(n, thr=.5):
    """층의 part 난수 → 점등 정도 0–1 (밤에만)."""
    p = n.attr("part"); q = n.new("TexWhiteNoise", _noise_dimensions="1D", W=n.mul(p, 311.7)).outputs["Value"]
    return n.mul(n.m("GREATER_THAN", q, thr), n.fit(p, 0, 1, .35, 1.0))


def _glow(n, col, e): return n.new("Emission", col, e)


@look
def in_floor(n, o): n.out(n.bsdf("#6d6a66", .6))
@look
def in_slab(n, o): n.out(n.bsdf("#9a9790", .8))
@look
def in_blind(n, o): n.out(n.bsdf(n.mix(n.attr("part"), "#96948d", "#767774"), .85))
@look
def in_ceiling(n, o):
    s = n.bsdf("#c6c5c0", .8); n.out(n.new("AddShader", s, _glow(n, "#ffdcb0", n.mul(_lit(n), night(n, .55)))) if NIGHT["on"] else s)
@look
def in_core(n, o):
    s = n.bsdf("#b4aea4", .7); n.out(n.new("AddShader", s, _glow(n, "#ffd3a0", n.mul(_lit(n), night(n, .4)))) if NIGHT["on"] else s)
@look
def in_light(n, o):
    e = n.mul(_lit(n), night(n, 9.0)) if NIGHT["on"] else .35
    n.out(n.new("AddShader", n.bsdf("#dcdcd8", .5), _glow(n, "#fff0d8", e)))


# ── 콘크리트 ──────────────────────────────────────────────────────────────
def _cast(n, dark=0.0, panel=True):
    """거푸집을 뗀 콘크리트. UV = (둘레, 실제 높이): 2.4 m 패널 줄눈, 1.2 m 타이 구멍, 층마다 다른 색, 흘러내린 물때."""
    v = n.uv(); u = n.xyz(v); p = n.attr("part")
    a = n.scan("concrete_layers_02", v, 3.1); b = n.scan("brushed_concrete", n.vm("ADD", v, (7.3, 3.1, 0)), 2.3)
    mk = n.noise(v, .35, 5, .6); col = n.mix(n.fit(mk, .35, .65), a, b)
    col = n.new("HueSaturation", Hue=.5, Saturation=.45, Value=n.fit(p, 0, 1, 1.25, 1.95), Color=col).outputs[0]
    st = n.noise(n.vec(n.mul(u[0], 2.6), n.mul(u[1], .10), p), 1.6, 7, .65); col = n.mix(n.mul(n.fit(st, .5, .74), .55), col, "#5d574d")          # 물때
    lt = n.noise(n.vec(n.mul(u[0], 1.1), n.mul(u[1], .5), n.mul(p, 9)), 1.0, 5); col = n.mix(n.mul(n.fit(lt, .52, .7), .45), col, "#d8d3c8")   # 백화
    h = n.scan("concrete_layers_02", v, 3.1, "dsp")
    if panel:
        fx = n.m("PINGPONG", u[0], 1.2); jx = n.fit(fx, .0, .012, 1, 0); hx = n.m("PINGPONG", n.add(u[0], .6), .6); hz = n.m("PINGPONG", n.add(u[1], .55), .6)
        r = n.m("SQRT", n.add(n.mul(hx, hx), n.mul(hz, hz))); hole = n.fit(r, .018, .026, 1, 0); ring = n.fit(r, .03, .055, 1, 0)
        col = n.mix(n.mul(ring, .3), col, "#6e6a62"); col = n.mix(hole, col, "#1d1b19"); col = n.mix(n.mul(jx, .55), col, "#55514a")
        h = n.sub(n.sub(h, n.mul(hole, 1.5)), n.mul(jx, .35))
    if dark: col = n.mix(dark, col, "#3a3834")
    nm = n.nmap(n.scan("concrete_layers_02", v, 3.1, "nor"), .7)
    return n.bsdf(col, n.fit(n.scan("concrete_layers_02", v, 3.1, "rgh"), 0, 1, .55, .95), 0, n.bump(h, .008, .55, nm))


@look
def cast(n, o): n.out(_cast(n))
@look
def cast_top(n, o): n.out(_cast(n, .25, False))
@look
def slab(n, o):
    v = n.uv(); c = n.scan("concrete_floor_02", v, 4.0); m = n.noise(v, .22, 5); c = n.new("HueSaturation", Saturation=.4, Value=1.75, Color=c).outputs[0]
    wet = n.fit(n.noise(v, .13, 4, .5), .56, .6); c = n.mix(n.mul(wet, .6), c, "#3d3b37"); c = n.mix(n.mul(n.fit(m, .5, .7), .35), c, "#c9c2b4")
    n.out(n.bsdf(c, n.mixf(wet, .82, .22), 0, n.nmap(n.scan("concrete_floor_02", v, 4.0, "nor"), n.mixf(wet, .8, .15))))
@look
def slab_edge(n, o): n.out(_cast(n, 0, False))
@look
def deck_under(n, o):
    v = n.uv(); w = n.m("PINGPONG", n.xyz(v)[0], .15); h = n.fit(w, .045, .075)
    c = n.mix(n.fit(n.noise(v, .8, 4), .3, .7), "#8d9296", "#a5a9aa"); n.out(n.bsdf(c, .42, .75, n.bump(h, .06, .9)))
@look
def embed(n, o): n.out(n.bsdf(n.scan("rust_coarse_01", n.uv(), .8), .75, .3, n.nmap(n.scan("rust_coarse_01", n.uv(), .8, "nor"))))


# ── 강재 ──────────────────────────────────────────────────────────────────
def _paint(n, base, base2=None, rust=.35, rough=.55, chips=.5, dust=.35, scale=1.6, spec=.4):
    """도장한 강재: 부재마다 조금씩 다른 톤, 모서리가 벗겨져 녹이 비치고 위쪽 면에 먼지가 앉는다."""
    v = n.uv(); p = n.attr("part"); big = n.noise(v, .55, 6, .62); mid = n.noise(v, 5.5, 5, .6); fine = n.noise(v, 46, 3)
    col = n.mix(n.fit(big, .3, .7), base, base2 or base); col = n.new("HueSaturation", Hue=n.fit(p, 0, 1, .494, .506), Saturation=n.fit(p, 0, 1, .92, 1.05), Value=n.fit(p, 0, 1, .82, 1.14), Color=col).outputs[0]
    e = n.edge(.012, 3) if chips else 0.0
    rs = n.scan("rust_coarse_01", v, scale); wear = n.m("MULTIPLY", n.fit(n.add(n.mul(mid, .7), n.mul(e, .55)) if chips else mid, .60 - .1 * rust, .72 - .1 * rust), rust * 2, clamp=True)
    col = n.mix(wear, col, rs)
    up = n.fit(n.xyz(n.new("NewGeometry").outputs["Normal"])[2], .5, .95); col = n.mix(n.mul(up, n.fit(big, .25, .65), dust), col, "#a89a86")
    r = n.mixf(wear, n.fit(mid, .2, .8, rough - .1, rough + .12), .85)
    return n.bsdf(col, r, 0, n.bump(n.add(n.mul(fine, .25), n.mul(wear, -.6)), .0012, .6), Specular__IOR__Level=spec)


@look
def primer(n, o): n.out(_paint(n, "#6d2f2a", "#793a31", .30))
@look
def primer_new(n, o): n.out(_paint(n, "#96382b", "#a34232", .14, .48))
@look
def primer_dark(n, o): n.out(_paint(n, "#5b2a26", "#66332c", .5))
@look
def primer_grey(n, o): n.out(_paint(n, "#8b8e90", "#7f8385", .2))
@look
def steel_white(n, o): n.out(_paint(n, "#d9d8d2", "#e2e1dc", .08, .45, dust=.3))
@look
def steel_grey(n, o): n.out(_paint(n, "#7f878c", "#737b80", .12, .42, dust=.25))
@look
def weld(n, o):
    v = n.uv(); u = n.xyz(v); w = n.m("SINE", n.add(n.mul(u[0], 420), n.mul(n.noise(v, 30, 2), 6))); n.out(n.bsdf(n.mix(n.fit(n.noise(v, 14, 4), .35, .7), "#5b554f", "#7d5a44"), .45, .7, n.bump(w, .003, .8)))
@look
def fireproof(n, o):
    v = n.uv(); n.out(n.bsdf(n.mix(n.noise(v, 3, 5), "#a7a196", "#bfb9ad"), .97, 0, n.bump(n.noise(v, 38, 5, .7), .02, 1.0)))
@look
def crane_red(n, o): n.out(_paint(n, "#b3202a", "#a52733", .12, .4))
@look
def crane_white(n, o): n.out(_paint(n, "#d8d8d4", "#cfcfca", .12, .4))
@look
def crane_orange(n, o): n.out(_paint(n, "#d9791c", "#cc7220", .14, .42))
@look
def crane_yellow(n, o): n.out(_paint(n, "#d9a21c", "#cf971a", .14, .42))
@look
def crane_grey(n, o): n.out(_paint(n, "#4d5154", "#5a5e61", .12, .45))
@look
def acs_yellow(n, o): n.out(_paint(n, "#c99a26", "#bd8f22", .25, .5))
@look
def acs_steel(n, o): n.out(_paint(n, "#5e6466", "#6c5a4c", .4, .55))
@look
def hoist_red(n, o): n.out(_paint(n, "#7e2a2c", "#8b3032", .22, .5))
@look
def car_red(n, o): n.out(_paint(n, "#a02a28", "#8f2524", .1, .4))
@look
def pump_red(n, o): n.out(_paint(n, "#b01c1c", "#a51a1a", .06, .3, dust=.4))
@look
def strap_blue(n, o): n.out(_paint(n, "#27324f", "#2b3a5e", .15, .5, chips=0))
@look
def gate_orange(n, o): n.out(_paint(n, "#c8742a", "#b8662a", .15, .5, chips=0))
@look
def rail_yellow(n, o): n.out(_paint(n, "#d2a11e", "#c2921c", .15, .5, chips=0))
@look
def rail_orange(n, o): n.out(_paint(n, "#cf5a1e", "#c24e1c", .1, .5, chips=0))
@look
def machine(n, o): n.out(_paint(n, "#8d9396", "#83898c", .1, .45))
@look
def counter(n, o): n.out(_cast(n, .1, False))
@look
def cab_white(n, o): n.out(_paint(n, "#dddedb", "#d2d3d0", .05, .3, dust=.2))
@look
def glass_cab(n, o): n.out(n.new("MixShader", n.fit(n.new("Fresnel", 1.5), .04, .7, .1, .9), n.new("BsdfTransparent", "#6c7f80"), n.new("BsdfGlossy", "#ffffff", .01)))
@look
def paint_black(n, o): n.out(n.bsdf("#1c1b1a", .8))
@look
def galv(n, o):
    v = n.uv(); g = n.xyz(n.new("TexVoronoi", Vector=v, Scale=28.0).outputs["Color"])[0]; n.out(n.bsdf(n.mix(g, "#7f868a", "#a3a9ac"), n.fit(n.noise(v, 9), .3, .7, .32, .55), .85))
@look
def rail(n, o): n.out(_paint(n, "#a9acab", "#9da1a1", .15, .45, chips=0))
@look
def wire(n, o):
    u = n.xyz(n.uv()); s = n.m("SINE", n.add(n.mul(u[0], 190), n.mul(u[1], 260))); n.out(n.bsdf("#3b3a38", .42, .7, n.bump(s, .002, .7)))
@look
def chrome(n, o): n.out(n.bsdf("#d6d8da", .12, 1.0))
@look
def rope_white(n, o):
    u = n.xyz(n.uv()); n.out(n.bsdf("#d9d6cc", .85, 0, n.bump(n.m("SINE", n.add(n.mul(u[0], 160), n.mul(u[1], 330))), .002, .6)))
@look
def rubber(n, o): n.out(n.bsdf("#1b1a19", .6))
@look
def pipe_grey(n, o): n.out(_paint(n, "#7c8790", "#6d7780", .25, .4))
@look
def clamp(n, o): n.out(_paint(n, "#35424f", "#3c4854", .3, .5, chips=0))
@look
def rebar(n, o):
    v = n.uv(); c = n.scan("rusty_metal_05", v, .45); c = n.mix(n.fit(n.noise(v, 7, 4), .35, .7), c, "#4d4038"); c = n.new("HueSaturation", Saturation=.75, Value=n.fit(n.attr("part"), 0, 1, .8, 1.3), Color=c).outputs[0]; n.out(n.bsdf(c, .7, .35))
@look
def site_lamp(n, o): n.out(n.new("AddShader", n.bsdf("#e8e8e2", .3), _glow(n, "#fff4e0", n.add(1.2, work(n, 55.0)))))
@look
def foam_white(n, o): n.out(n.bsdf(n.mix(n.attr("part"), "#cfd6d8", "#b9c7d0"), .8))
@look
def lamp_red(n, o): n.out(_glow(n, "#ff2a1a", 6.0))
@look
def flood_face(n, o): n.out(n.new("AddShader", n.bsdf("#e8e8e4", .2), _glow(n, "#fff3dc", work(n, 60.0))))


# ── 가설재, 천, 그물 ──────────────────────────────────────────────────────
@look
def plywood(n, o):
    v = n.uv(); c = n.scan("plywood", v, 2.4); d = n.noise(v, 1.1, 6, .65); c = n.mix(n.fit(d, .42, .68), c, "#6b6459"); n.out(n.bsdf(c, .8, 0, n.nmap(n.scan("plywood", v, 2.4, "nor"), .6)))
@look
def form_face(n, o):
    v = n.uv(); c = n.scan("plywood", v, 2.4); c = n.mix(.55, c, "#3f3226"); c = n.mix(n.fit(n.noise(v, 1.3, 6), .5, .72), c, "#a59f94"); n.out(n.bsdf(c, .5))
@look
def lagging(n, o):
    """토류판: 가로로 쌓은 나무판 사이로 흙과 물이 배어 나온 벽."""
    v = n.uv(); u = n.xyz(v); r = n.m("FRACT", n.m("DIVIDE", u[1], .22)); i = n.m("FLOOR", n.m("DIVIDE", u[1], .22)); w = n.new("TexWhiteNoise", _noise_dimensions="2D", Vector=n.vec(i, n.m("FLOOR", n.m("DIVIDE", u[0], 2.0)))).outputs["Value"]; c = n.mix(w, "#5c5145", "#7b7063"); c = n.mix(n.m("LESS_THAN", r, .10), c, "#1f1b17"); st = n.noise(n.vec(n.mul(u[0], .9), n.mul(u[1], .08), 0), 1.2, 6, .65); c = n.mix(n.mul(n.fit(st, .5, .68), .7), c, "#2c2620"); c = n.mix(n.mul(n.fit(n.noise(v, .25, 5), .55, .7), .6), c, "#8f8a80"); sc = n.fit(n.add(n.xyz(n.pos())[2], n.mul(n.sub(n.noise(v, .5, 5), .5), 2.6)), -15.6, -16.0); sh = n.mix(n.fit(n.noise(v, .35, 6, .65), .35, .68), "#77756f", "#5d5b56"); sh = n.mix(n.mul(n.fit(st, .5, .66), .75), sh, "#3b3833"); c = n.mix(sc, c, sh); n.out(n.bsdf(c, n.fit(st, .5, .7, .9, .45), 0, n.bump(n.mixf(sc, n.add(n.mul(r, .3), n.noise(v, 9, 5)), n.add(n.noise(v, 2.2, 6, .65), n.noise(v, 9, 5))), .05, .7)))
@look
def pile_rust(n, o): n.out(_paint(n, "#5a4034", "#4a3830", .7, .7))
@look
def pit_floor(n, o):
    v = n.uv(); m = n.noise(v, .12, 6, .6); wet = n.fit(n.noise(v, .09, 4), .52, .58); c = n.mix(m, "#54493c", "#6b604f"); tr = n.noise(n.vec(n.mul(n.xyz(v)[0], .8), n.mul(n.xyz(v)[1], .12), 0), 1.0, 5, .6, dist=1.0); c = n.mix(n.mul(n.fit(tr, .5, .62), .4), c, "#3a3128"); c = n.mix(n.mul(wet, .7), c, "#251f19"); n.out(n.bsdf(c, n.mixf(wet, .92, .10), 0, n.bump(n.add(n.noise(v, 1.6, 6, .65), n.mul(n.noise(v, 9, 4), .3)), .05, n.mixf(wet, .8, .06))))
@look
def yard_soil(n, o):
    """다진 흙: 마른 모래색 바탕, 이리저리 겹친 바퀴 자국, 젖은 웅덩이, 자갈을 깐 길."""
    v = n.uv(); u = n.xyz(v); m = n.noise(v, .035, 6, .6); c = n.mix(n.fit(m, .3, .7), "#8b7961", "#a39582"); c = n.mix(n.fit(n.noise(v, .45, 6, .68), .42, .72, 0, .35), c, "#6f604d"); w = n.vm("ADD", v, n.vm("SCALE", n.vm("SUBTRACT", n.noise(v, .022, 3, .5, 1), (.5, .5, .5)), scale=46.0)); q = n.xyz(w); tr = 0.0
    for a_, b_, s_ in ((1.0, .0, 5.2), (.38, .92, 6.4), (-.71, .70, 7.7)): k = n.m("PINGPONG", n.add(n.mul(q[0], a_), n.mul(q[1], b_)), s_); t = n.mul(n.fit(n.m("ABSOLUTE", n.sub(n.m("ABSOLUTE", n.sub(k, s_ * .5)), .95)), .34, .16), n.fit(n.noise(v, .017, 3, .5, w=s_, dims="4D"), .47, .56)); tr = t if tr == 0.0 else n.m("MAXIMUM", tr, t)
    c = n.mix(n.mul(tr, .38), c, "#5b4d3c"); gr = n.fit(n.noise(v, .014, 3), .53, .55); c = n.mix(n.mul(gr, .75), c, n.mix(n.noise(v, 3.0, 4), "#7f7b73", "#a09b91")); wet = n.fit(n.noise(v, .06, 5), .60, .63); c = n.mix(n.mul(wet, .6), c, "#4a4034"); c = _snow(n, c, .75); n.out(n.bsdf(c, n.mixf(wet, .93, .16), 0, n.bump(n.add(n.noise(v, .8, 6, .65), n.mul(tr, -.35)), .12, n.mixf(wet, .7, .1))))
@look
def fence_white(n, o):
    u = n.xyz(n.uv()); j = n.m("LESS_THAN", n.m("FRACT", n.m("DIVIDE", u[0], 2.0)), .03); c = n.mix(n.m("GREATER_THAN", u[1], 1.55), "#dfe1df", "#3f6f9f"); n.out(n.bsdf(n.mix(n.mul(j, .5), c, "#6b6e70"), .55))
@look
def wet_concrete(n, o):
    v = n.uv(); a = n.noise(v, .55, 7, .6, dist=.15); b = n.noise(v, 7, 5, .6); w = n.fit(n.noise(v, .16, 4), .42, .60); c = n.mix(n.fit(a, .3, .7), "#66645f", "#7a7771"); c = n.mix(n.mul(w, .5), c, "#4a4946"); n.out(n.bsdf(c, n.mixf(w, .55, .17), 0, n.bump(n.add(n.mul(a, .5), n.mul(b, .22)), .055, n.mixf(w, .8, .35)), Specular__IOR__Level=.6))
@look
def rebar_new(n, o):
    v = n.uv(); n.out(n.bsdf(n.mix(n.fit(n.noise(v, 2.2, 5), .35, .7), "#5a3b2b", "#6f6259"), .55, .55))
@look
def drum(n, o):
    """레미콘 드럼: 바탕색 위의 나선 띠와 콘크리트 자국."""
    a, b = (o.split(":") + ["#1f6f9e"])[:2]; v = n.uv(); u = n.xyz(v); h = n.m("FRACT", n.add(n.m("DIVIDE", u[0], 7.54), n.m("DIVIDE", u[1], 3.0))); c = n.mix(n.mul(n.m("GREATER_THAN", h, .62), n.m("LESS_THAN", h, .86)), a, b); d = n.noise(v, 2.2, 6, .65); n.out(n.bsdf(n.mix(n.mul(n.fit(d, .5, .72), .6), c, "#8d8a82"), .4))
@look
def lamp_amber(n, o): n.out(n.new("AddShader", n.bsdf("#c8791a", .2), _glow(n, "#ff9a1e", work(n, 26.0))))
@look
def flood_big(n, o): n.out(n.new("AddShader", n.bsdf("#e8e8e4", .2), _glow(n, "#f4f6ff", work(n, 420.0))))
@look
def grating(n, o):
    u = n.xyz(n.uv()); a = n.m("LESS_THAN", n.m("PINGPONG", u[0], .017), .003); b = n.m("LESS_THAN", n.m("PINGPONG", u[1], .05), .005); n.out(n.new("MixShader", n.m("MAXIMUM", a, b), n.new("BsdfTransparent"), n.bsdf("#868c8f", .45, .8)))
@look
def mesh_steel(n, o):
    u = n.xyz(n.uv()); a = n.m("LESS_THAN", n.m("PINGPONG", u[0], .025), .003); b = n.m("LESS_THAN", n.m("PINGPONG", u[1], .025), .003); n.out(n.new("MixShader", n.m("MAXIMUM", a, b), n.new("BsdfTransparent"), n.bsdf("#9a9d9d", .45, .7)))
@look
def plate_check(n, o):
    v = n.uv(); c = n.scan("metal_plate", v, 1.0); c = n.new("HueSaturation", Saturation=.5, Value=1.6, Color=c).outputs[0]; n.out(n.bsdf(c, n.fit(n.scan("metal_plate", v, 1.0, "rgh"), 0, 1, .25, .7), .8, n.nmap(n.scan("metal_plate", v, 1.0, "nor"))))


def _fabric(n, c, c2, through=.45, open_=.0, cell=.03, rough=.9, dirt=.4, weave=220.0, var=1.0):
    """직물·그물. 빛이 뒤로 비치고, 성긴 그물이면 구멍으로 보인다."""
    v = n.uv(); u = n.xyz(v); b = n.noise(v, .8, 6, .6); col = n.mix(n.fit(b, .3, .7), c, c2); col = n.new("HueSaturation", Saturation=n.fit(n.attr("part"), 0, 1, 1 - .15 * var, 1 + .08 * var), Value=n.fit(n.attr("part"), 0, 1, 1 - .2 * var, 1 + .15 * var), Color=col).outputs[0]
    col = n.mix(n.mul(n.fit(n.noise(n.vec(n.mul(u[0], 2.0), n.mul(u[1], .3), 0.0), 1.3, 6), .5, .75), dirt), col, "#5f574a")
    w = n.mul(n.m("SINE", n.mul(u[0], weave)), n.m("SINE", n.mul(u[1], weave))); nm = n.bump(n.add(n.mul(w, .12), n.noise(v, 7, 5)), .02, .5)
    s = n.new("MixShader", through, n.bsdf(col, rough, 0, nm, Specular__IOR__Level=.2), n.new("BsdfTranslucent", col, nm))
    if open_:
        a = n.m("LESS_THAN", n.m("PINGPONG", u[0], cell / 2), cell / 2 * (1 - open_)); e = n.m("LESS_THAN", n.m("PINGPONG", u[1], cell / 2), cell / 2 * (1 - open_)); cv = n.m("MAXIMUM", a, e)
        far = n.fit(n.new("CameraData").outputs["View Distance"], 12, 40); cv = n.mixf(far, cv, 1 - open_ ** 2)          # 멀면 평균 투과율로
        s = n.new("MixShader", cv, n.new("BsdfTransparent"), s)
    return s


@look
def acs_cloth(n, o): n.out(_fabric(n, "#b08c48", "#a07d40", .34, .18, .006, var=.4))
@look
def net_green(n, o): n.out(_fabric(n, "#1e7a4a", "#23684a", .4, .55, .02))
@look
def net_mint(n, o): n.out(_fabric(n, "#6fb58c", "#83bf9b", .4))
@look
def net_dark(n, o): n.out(_fabric(n, "#18402f", "#1d4a38", .35, .55, .02))
@look
def net_blue(n, o): n.out(_fabric(n, "#2f6fae", "#3b7dbb", .4, .6, .03))
@look
def net_yellow(n, o): n.out(_fabric(n, "#d6b32a", "#c9a526", .4, .5, .02))
@look
def net_orange(n, o): n.out(_fabric(n, "#d2682a", "#c45d28", .4, .5, .03))
@look
def net_white(n, o): n.out(_fabric(n, "#c9ccca", "#b7bab6", .4, .45, .02))
@look
def tarp_blue(n, o): n.out(_fabric(n, "#2b5f9e", "#2a568c", .15, 0))
@look
def tarp_yellow(n, o): n.out(_fabric(n, "#e0a81c", "#d39a18", .16, 0, rough=.55, dirt=.3))
@look
def screen_yellow(n, o):
    v = n.uv(); u = n.xyz(v); cx, cz = n.m("PINGPONG", u[0], .02), n.m("PINGPONG", u[1], .02); r = n.m("SQRT", n.add(n.mul(cx, cx), n.mul(cz, cz)))
    far = n.fit(n.new("CameraData").outputs["View Distance"], 8, 30); hole = n.mixf(far, n.m("LESS_THAN", r, .008), .13)
    b = n.noise(v, .5, 6); c = n.mix(n.fit(b, .3, .7), "#dcb51c", "#cda617"); c = n.new("HueSaturation", Value=n.fit(n.attr("part"), 0, 1, .86, 1.08), Color=c).outputs[0]; c = n.mix(n.mul(n.fit(n.noise(n.vec(n.mul(u[0], 3.0), n.mul(u[1], .25), 0.0), 1.4, 6), .52, .75), .45), c, "#6f5c26")
    n.out(n.new("MixShader", hole, n.bsdf(c, .45), n.new("BsdfTransparent")))


# ── 사람 ──────────────────────────────────────────────────────────────────
def _rest(n): return n.xyz(n.attr("rest", "Vector"))


def _close(n, a, b):
    """화소보다 촘촘한 결은 물결무늬로 어른거리므로 카메라에서 b m를 넘으면 지운다."""
    return n.fit(n.new("CameraData").outputs["View Distance"], a, b, 1, 0)


def _cloth(n, c, c2=None, rough=.88, dirt=.28, fold=.7):
    """작업복 천: 능직 결, 무릎·소매의 때, 잔주름."""
    v = n.attr("rest", "Vector"); r = n.xyz(v); w = n.mul(n.m("SINE", n.add(n.mul(n.add(r[0], r[1]), 4200), n.mul(r[2], 4200))), _close(n, 1.2, 2.2)); big = n.noise(v, 9, 5, .6); wr = n.noise(n.vm("MULTIPLY", v, (1, 1, 1.7)), 26, 3, .6, dist=1.2)
    col = n.mix(n.fit(big, .3, .7), c, c2 or n.mix(.13, c, "#8b8577")); col = n.mix(n.mul(n.fit(n.noise(v, 5.5, 6, .7), .48, .74), dirt), col, "#6f675a")
    return col, n.bump(n.add(n.mul(w, .05), n.mul(wr, fold)), .006, .55), rough


def _wear(n, c, **k): col, nm, r = _cloth(n, c, **k); n.out(n.bsdf(col, r, 0, nm, Sheen__Weight=.15, Specular__IOR__Level=.25))


@look
def work_navy(n, o): _wear(n, "#1f2b40")
@look
def work_grey(n, o): _wear(n, "#5c6066")
@look
def work_khaki(n, o): _wear(n, "#7a7158")
@look
def work_black(n, o): _wear(n, "#23252a")


def _vest(n, c):
    """형광 조끼: 기본 자세 좌표로 반사띠(가로 둘, 세로 둘), 지퍼, 가슴 주머니를 그리고, 재단선(cut)에서 잘라 바이어스를 두른다."""
    col, nm, r = _cloth(n, c, dirt=.22, fold=.35); x, y, z = _rest(n); ax = n.m("ABSOLUTE", x); b = lambda v, a, w: n.m("LESS_THAN", n.m("ABSOLUTE", n.sub(v, a)), w); cut = n.attr("cut"); front = n.m("LESS_THAN", y, -.02)
    tape = n.m("MAXIMUM", n.m("MAXIMUM", b(z, 1.030, .025), b(z, 1.140, .025)), n.mul(b(ax, .120, .024), n.m("GREATER_THAN", z, 1.140))); edge = n.m("LESS_THAN", cut, .0115); zipp = n.mul(front, b(x, 0.0, .0085)); teeth = n.m("SINE", n.mul(z, 1500))
    pk = n.mul(front, b(x, .062, .040), b(z, 1.222, .046)); pin = n.mul(front, b(x, .062, .0375), b(z, 1.222, .0435)); seam = n.sub(pk, pin); seam = n.m("MAXIMUM", seam, n.mul(front, b(x, .062, .040), b(z, 1.248, .0014)))
    mesh = n.m("MAXIMUM", n.m("LESS_THAN", n.m("PINGPONG", n.mul(n.add(x, y), 1.0), .0016), .00045), n.m("LESS_THAN", n.m("PINGPONG", z, .0016), .00045)); near = _close(n, 1.8, 3.2); mesh = n.mixf(near, .48, mesh); col = n.mix(n.mul(mesh, .25), col, n.mix(.6, c, "#2b2d2a")); col = n.mix(n.mul(seam, .55), col, "#3a3d33"); h = n.add(n.mul(tape, .5), n.add(n.mul(edge, .8), n.mul(seam, -.8))); nm = n.bump(h, .0022, .8, nm)
    base = n.bsdf(col, r, 0, nm, Emission__Color=c, Emission__Strength=.05); sil = n.bsdf(n.mix(n.mul(n.fit(n.noise(n.attr("rest", "Vector"), 26, 5, .65), .5, .75), .4), "#c6cacc", "#8f8d84"), .30, .5, n.bump(n.mul(n.m("SINE", n.mul(n.add(x, z), 2600)), near), .0002, .4, nm)); bias = n.bsdf("#23262a", .8, 0, nm); zz = n.bsdf(n.mix(n.fit(teeth, -.2, .2), "#1d1f21", "#6f7376"), .5, .2, nm)
    s = n.new("MixShader", tape, base, sil); s = n.new("MixShader", n.mul(zipp, n.m("GREATER_THAN", z, .95)), s, zz); s = n.new("MixShader", edge, s, bias); n.out(n.new("MixShader", n.m("LESS_THAN", cut, 0.0), s, n.new("BsdfTransparent")))


@look
def harness(n, o):
    """안전그네 끈: 짙은 나일론 직조와 두 줄 박음선. rest = (길이, 폭, 끈 번호)."""
    u, v, k = _rest(n); w = n.m("SINE", n.mul(u, 2400)); st = n.mul(n.m("LESS_THAN", n.m("ABSOLUTE", n.sub(n.m("ABSOLUTE", v), .0135)), .0011), n.m("LESS_THAN", n.m("FRACT", n.mul(u, 210)), .68)); d = n.noise(n.vec(n.mul(u, 14), n.mul(v, 30), k), 1.0, 5, .6); c = n.mix(n.fit(d, .4, .75, 0, .4), "#1c1e23", "#6a6459"); c = n.mix(st, c, "#d8782a"); n.out(n.bsdf(c, .72, 0, n.bump(n.add(n.mul(w, .25), n.mul(st, .6)), .0009, .7), Sheen__Weight=.1))


@look
def vest_lime(n, o): _vest(n, "#b6d92a")
@look
def vest_orange(n, o): _vest(n, "#e8602a")


def _hat(n, c): v = n.pos(); n.out(n.bsdf(n.mix(n.mul(n.fit(n.noise(v, 22, 5, .65), .5, .75), .4), c, "#7d776b"), n.fit(n.noise(v, 40, 3), .3, .7, .22, .42), 0, None, Coat__Weight=.3, Coat__Roughness=.12))


@look
def hat_white(n, o): _hat(n, "#e6e6e2")
@look
def hat_yellow(n, o): _hat(n, "#e3b01e")
@look
def hat_blue(n, o): _hat(n, "#2554a0")
@look
def hat_red(n, o): _hat(n, "#b0231d")
@look
def hat_black(n, o): _hat(n, "#1a1b1d")
@look
def gaiter(n, o):
    """각반: 두꺼운 나일론 천, 가운데 은색 반사띠, 위아래 고무줄 단과 박음선. rest = 기본 자세의 자리."""
    col, nm, r = _cloth(n, "#23262c", "#31343a", dirt=.55, fold=.5); x, y, z = _rest(n); b = lambda a, w: n.m("LESS_THAN", n.m("ABSOLUTE", n.sub(z, a)), w); hem = n.m("MAXIMUM", b(.1545, .0065), b(.3150, .0065)); tape = b(.2620, .0125); st = n.m("MAXIMUM", b(.2470, .0007), b(.2770, .0007)); col = n.mix(n.mul(hem, .7), col, "#121417"); col = n.mix(n.mul(st, .6), col, "#8d9094"); v = n.attr("rest", "Vector")
    rib = n.mul(n.mul(hem, n.m("SINE", n.mul(z, 3600))), _close(n, 1.2, 2.2)); base = n.bsdf(col, r, 0, n.bump(rib, .0006, .6, nm), Sheen__Weight=.12, Specular__IOR__Level=.25); sil = n.bsdf(n.mix(n.mul(n.fit(n.noise(v, 30, 5, .65), .45, .75), .6), "#c2c6c8", "#857f73"), .32, .5, nm); n.out(n.new("MixShader", tape, base, sil))
@look
def strap_black(n, o): n.out(n.bsdf("#1d1e20", .7))
@look
def lace(n, o): n.out(n.bsdf("#8a7f6c", .85))
@look
def leather(n, o): v = n.pos(); n.out(n.bsdf(n.mix(n.fit(n.noise(v, 30, 5), .3, .7), "#4a3220", "#6b4a30"), .6, 0, n.bump(n.noise(v, 160, 4), .001, .6)))
@look
def lens_dark(n, o): n.out(n.bsdf("#0b0e10", .05, 0, None, Coat__Weight=.7, Coat__Roughness=.02))
@look
def lens_clear(n, o): n.out(n.new("MixShader", n.fit(n.new("Fresnel", 1.55), .04, .7, .10, .9), n.new("BsdfTransparent", "#d9e2e0"), n.new("BsdfGlossy", "#ffffff", .01)))
@look
def skin(n, o):
    v = n.attr("rest", "Vector"); x, y, z = n.xyz(v); c = n.mix(n.fit(n.noise(v, 30, 5), .3, .7), "#a87a5d", "#94674d"); c = n.mix(n.mul(n.fit(n.noise(v, 12, 4), .5, .7), .4), c, "#8a5644")
    j = n.mul(n.sub(n.noise(v, 70, 3), .5), .020); hair = n.m("MAXIMUM", n.mul(n.fit(n.add(y, j), .012, .020), n.fit(n.add(z, j), 1.508, 1.518)), n.mul(n.fit(n.add(y, j), -.034, -.028), n.fit(n.add(z, j), 1.585, 1.592))); c = n.mix(n.mul(hair, n.fit(n.noise(n.vec(n.mul(x, 1), n.mul(y, 1), n.mul(z, .15)), 900, 2), .2, .7, .75, 1)), c, "#15120f"); n.out(n.bsdf(c, .5, 0, n.bump(n.noise(v, 420, 3), .0004, .5), Subsurface__Weight=.12, Subsurface__Radius=(.012, .005, .003), Subsurface__Scale=1.0))
@look
def scarf(n, o): _wear(n, "#2d3138", fold=1.6)
@look
def glove_red(n, o):
    v = n.attr("rest", "Vector"); z = n.xyz(v)[2]; n.out(n.bsdf(n.mix(n.m("GREATER_THAN", z, .86), n.mix(n.fit(n.noise(v, 60, 4), .35, .65), "#7d2a22", "#5a201c"), "#c9c4b6"), .75, 0, n.bump(n.noise(v, 260, 3), .001, .7)))
def _boot(n, a, b, dust=.6):
    """누벅 가죽: 얼룩, 앞코 쪽의 긁힌 자국, 밑창 가까이 앉은 시멘트 가루."""
    v = n.attr("rest", "Vector"); z = n.xyz(v)[2]; c = n.mix(n.fit(n.noise(v, 24, 5), .35, .7), a, b); sc = n.fit(n.noise(n.vm("MULTIPLY", v, (1, 1, 4)), 95, 4, .7), .60, .72); c = n.mix(n.mul(sc, .35), c, "#8a7a66"); d = n.mul(n.fit(z, .115, .030), n.fit(n.noise(v, 46, 5, .65), .34, .66)); c = n.mix(n.mul(d, dust), c, "#958c7d")
    n.out(n.bsdf(c, n.mixf(d, .52, .85), 0, n.bump(n.add(n.noise(v, 90, 4), n.mul(n.noise(v, 420, 3), .35)), .0009, .55), Specular__IOR__Level=.35))


@look
def boot(n, o): _boot(n, "#33241a", "#544131")
@look
def boot_cap(n, o): _boot(n, "#251b14", "#3d2f24", .7)
@look
def boot_mid(n, o): _boot(n, "#1e1b18", "#37312a", .8)


# ── 도시 ──────────────────────────────────────────────────────────────────
def _img(n, name, v, ext="EXTEND", data=False, interp="Linear"):
    im = bpy.data.images.load(str(HOME / "cache" / name), check_existing=True); im.colorspace_settings.name = "Non-Color" if data else "sRGB"; t = n.new("TexImage", _image=im, _extension=ext, _interpolation=interp); n.put(t.inputs[0], v); return t.outputs[0]


@look
def ground(n, o):
    """지면 지도 세 장을 거리에 따라 겹친다. 물 자리는 뚫는다."""
    p = n.new("NewGeometry").outputs["Position"]; q = n.xyz(p); ax, ay = n.m("ABSOLUTE", q[0]), n.m("ABSOLUTE", q[1]); mx = n.m("MAXIMUM", ax, ay)
    f = lambda R: n.vec(n.add(n.mul(q[0], .5 / R), .5), n.add(n.mul(q[1], .5 / R), .5), 0)
    col = m = None
    for t, R in (("c", 16384.0), ("b", 4096.0), ("a", 1024.0)):
        k = n.m("LESS_THAN", mx, R - 2); c, a = _img(n, f"ground_{t}.jpg", f(R)), _img(n, f"mask_{t}.png", f(R), data=True); col = c if col is None else n.mix(k, col, c); m = a if m is None else n.mixf(k, m, a)
    out = n.m("GREATER_THAN", mx, 16380.0); h = n.fit(q[2], 2, 30); wood = n.mix(n.noise(p, .012, 8, .7), "#2f3c22", "#4a5530"); col = n.mix(n.m("MAXIMUM", h, n.mul(out, n.fit(n.noise(p, .0011, 5), .45, .55))), col, wood)
    q3 = n.new("SeparateColor", col).outputs; road = n.mul(n.fit(q3[0], .15, .115), n.fit(n.sub(q3[1], q3[2]), .035, .015))                  # 잿빛 길만 고른다
    b1, b2 = n.noise(p, .35, 6, .65), n.noise(p, 2.4, 4); col = n.new("HueSaturation", Saturation=.92, Value=n.add(n.fit(b1, .25, .75, .50, .78), n.fit(b2, .3, .7, -.04, .04)), Color=col).outputs[0]
    if SEASON["on"]: lum = n.xyz(col)[0]; col = _snow(n, col, n.fit(lum, .055, .12, .30, 1.0))
    d = n.bsdf(col, .88, 0, n.bump(n.add(b1, n.mul(b2, .3)), .25, .3))
    if NIGHT["on"]: d = n.new("AddShader", d, n.new("Emission", n.mix(n.fit(n.noise(p, .0035, 3), .46, .54), "#ff9c48", "#ffdcb4"), n.mul(n.add(n.mul(road, n.fit(n.noise(p, .050, 2), .34, .62, .35, 1.0), .115), .0035), night(n))))
    land = n.m("GREATER_THAN", n.m("MAXIMUM", m, out), .5)
    c_, s_ = __import__("math").cos(0.39968), __import__("math").sin(0.39968); lx, ly = n.add(n.mul(q[0], c_), n.mul(q[1], s_)), n.sub(n.mul(q[1], c_), n.mul(q[0], s_)); land = n.mul(land, n.sub(1.0, n.mul(n.knob("pit", 0.0), n.m("LESS_THAN", n.m("MAXIMUM", n.m("ABSOLUTE", lx), n.m("ABSOLUTE", ly)), 58.1)))); n.out(n.new("MixShader", land, n.new("BsdfTransparent"), d))


WAVE = {"scale": 1.0, "amp": 1.0}


def _water(n, deep, k=1.0, a=1.0):
    p = n.new("NewGeometry").outputs["Position"]; k, a, t = WAVE["scale"] * k, WAVE["amp"] * a, n.knob("wave_t")
    v = n.vm("ADD", p, n.vec(n.mul(t, .9), n.mul(t, .55), 0.0)); w1 = n.noise(n.vm("MULTIPLY", v, (.55 * k, .28 * k, 1)), 1.0, 3, .5, w=n.mul(t, .35), dims="4D"); w2 = n.noise(n.vm("ADD", p, n.vec(n.mul(t, -.4), n.mul(t, .8), 0.0)), 1.7 * k, 4, .55, w=n.mul(t, .9), dims="4D"); w3 = n.noise(p, .02, 3)
    h = n.mul(n.add(w1, n.mul(w2, .42)), n.fit(w3, .3, .7, .35, 1.0)); nm = n.bump(h, .16 * a, .9)
    n.out(n.new("MixShader", n.new("Fresnel", 1.33, nm), n.bsdf(n.mix(n.noise(p, .013, 4), deep, n.mix(.4, deep, "#3c4a33")), .6), n.new("BsdfGlossy", "#e8f0f2", .03, nm)))


@look
def water(n, o): _water(n, "#1d2f2a")
@look
def water_lake(n, o): _water(n, "#24402f", 1.7, .55)
@look
def bank(n, o):
    p = n.pos(); z = n.xyz(p)[2]; c = n.mix(n.noise(p, .6, 6, .65), "#4d5933", "#6b6b48"); c = n.mix(n.fit(z, -3.4, -4.4), c, n.mix(n.noise(p, 2.5, 5), "#77736a", "#5b5850")); c = _snow(n, c); n.out(n.bsdf(c, .9, 0, n.bump(n.noise(p, 3, 6, .7), .2, .8)))


def _cells(n, bay, off=0.0):
    """창 격자: 칸 안 좌표와 칸마다의 난수 셋."""
    u = n.xyz(n.uv()); x = n.add(n.m("DIVIDE", u[0], bay), off); y = u[1]; fx, fy = n.m("FRACT", x), n.m("FRACT", y); ix, iy = n.m("FLOOR", x), n.m("FLOOR", y); p = n.attr("part")
    r = n.new("SeparateColor", n.new("TexWhiteNoise", _noise_dimensions="3D", Vector=n.vec(ix, iy, n.mul(p, 731.0))).outputs["Color"]).outputs; b = n.new("SeparateColor", n.new("TexWhiteNoise", _noise_dimensions="1D", W=n.mul(p, 53.1)).outputs["Color"]).outputs
    inside = n.mul(n.m("GREATER_THAN", y, 0.0), n.m("LESS_THAN", y, n.attr("lv"))); return fx, fy, ix, iy, r, b, inside, y


def _box(n, f, a, b): return n.mul(n.m("GREATER_THAN", f, a), n.m("LESS_THAN", f, b))


def _wall(n, wall, win, fx, fy, r, lit, a=(.15, .85), c=(.28, .86), glass="#26323a", refl=.10, warm=("#ffd9a0", "#fff1dc", "#dfe9ff"), power=1.0, rough=.8, extra=0.0):
    """벽 + 창. 창 위·옆에 처마 그늘을 넣어 깊이를 만들고, 커튼과 불빛을 칸마다 바꾼다."""
    sh = n.m("MAXIMUM", n.fit(fy, c[1] - .13, c[1], 0, 1), n.fit(fx, a[0] + .07, a[0], 0, 1)); cur = n.fit(r[1], .45, .55); g = n.mix(n.mul(cur, .5), glass, "#8c8f8c"); g = n.mix(n.mul(sh, .75), g, "#0b0d0e")
    fr = n.new("Fresnel", 1.5); gl = n.new("MixShader", n.fit(fr, .04, .6, refl, .85), n.new("BsdfDiffuse", g), n.new("BsdfGlossy", "#dfe8ee", .04))
    body = n.bsdf(wall, rough)
    if NIGHT["on"]:                                                            # 켜진 집마다 색온도와 밝기가 다르고, 천장 쪽이 밝다. 벽의 아랫부분은 길의 불빛을 받는다
        k = n.mix(n.m("GREATER_THAN", r[2], .52), warm[0], n.mix(n.m("GREATER_THAN", r[2], .80), warm[1], warm[2])); e = n.mul(n.m("GREATER_THAN", r[0], lit), n.add(.07, n.mul(r[1], r[1], .62)), n.fit(fy, c[0], c[1], .55, 1.2), n.mixf(n.mul(cur, .55), 1.0, .5), night(n, power * .62)); gl = n.new("AddShader", gl, n.new("Emission", k, e))
        y = n.xyz(n.uv())[1]; body = n.new("AddShader", body, n.new("Emission", n.mix(1.0, wall, "#ffb87a", "MULTIPLY"), n.mul(n.add(.010, n.mul(n.m("EXPONENT", n.mul(n.m("MAXIMUM", y, 0.0), -.42)), .085)), night(n))))
    return n.new("MixShader", win, body, gl)


@look
def city_apt(n, o):
    fx, fy, ix, iy, r, b, ins, y = _cells(n, 4.1); wl = n.attr("wl"); front = n.m("GREATER_THAN", wl, 16.0)
    base = n.mix(b[0], n.mix(b[1], "#dcd6c8", "#e6e4de"), n.mix(b[2], "#cfc6b4", "#d8d9d6")); acc = n.mix(b[1], "#a98c6e", n.mix(b[2], "#7e8a94", "#b5a58c")); st = n.m("LESS_THAN", n.m("FLOORED_MODULO", ix, 5.0), 1.0); wall = n.mix(n.mul(st, .75), base, acc); wall = n.mix(n.m("LESS_THAN", y, 3.0), wall, n.mix(b[0], "#a39a8c", "#8f8a82"))
    ln = n.m("LESS_THAN", fy, .10); wall = n.mix(n.mul(ln, .35), wall, "#6f6b64"); d = n.noise(n.pos(), .06, 5); wall = n.mix(n.fit(d, .4, .7, 0, .25), wall, "#8b857a")
    win = n.mul(_box(n, fx, .10, .90), _box(n, fy, .26, .88), ins, front, n.sub(1, _box(n, fx, .485, .515))); side = n.mul(_box(n, fx, .38, .62), _box(n, fy, .4, .8), ins, n.sub(1, front), n.m("LESS_THAN", b[0], .5)); n.out(_wall(n, wall, n.m("MAXIMUM", win, side), fx, fy, r, .62, (.10, .90), (.26, .88)))


@look
def city_villa(n, o):
    fx, fy, ix, iy, r, b, ins, y = _cells(n, 3.3); wall = n.mix(n.m("GREATER_THAN", b[0], .42), n.mix(b[1], "#8a4a36", "#7a5140"), n.mix(b[2], n.mix(b[1], "#c4b8a2", "#b3a893"), "#a9aaa6")); wall = n.mix(n.fit(n.noise(n.pos(), .5, 5), .4, .75, 0, .3), wall, "#5d564c"); u = n.xyz(n.uv())
    win = n.mul(_box(n, fx, .22, .78), _box(n, fy, .36, .82), ins, n.m("GREATER_THAN", r[2], .18)); bl = n.mul(n.m("LESS_THAN", fy, .06), .4); n.out(_wall(n, n.mix(bl, wall, "#d8d3c8"), win, fx, fy, r, .66, (.22, .78), (.36, .82), power=.9))


@look
def city_office(n, o):
    fx, fy, ix, iy, r, b, ins, y = _cells(n, 2.6); rib = n.m("GREATER_THAN", b[1], .5); wall = n.mix(b[0], n.mix(b[2], "#c9c4b9", "#a7a7a4"), n.mix(b[2], "#8f7f6c", "#d8d8d4")); wall = n.mix(n.fit(n.noise(n.pos(), .08, 5), .4, .7, 0, .25), wall, "#77726a")
    w1 = n.mul(_box(n, fx, .03, .97), _box(n, fy, .34, .86)); w2 = n.mul(_box(n, fx, .2, .8), _box(n, fy, .3, .84)); n.out(_wall(n, wall, n.mul(n.mixf(rib, w2, w1), ins), fx, fy, r, .55, (.05, .95), (.32, .86), refl=.16, warm=("#fff0d6", "#f2f6ff", "#e6efff"), power=1.3))


@look
def city_glass(n, o):
    fx, fy, ix, iy, r, b, ins, y = _cells(n, 1.6); g = n.mix(b[0], n.mix(b[1], "#1f3a4a", "#27505c"), n.mix(b[2], "#5a4a2a", "#2b3338")); mull = n.m("MAXIMUM", n.m("LESS_THAN", fx, .06), n.m("LESS_THAN", fy, .07)); nr, q = _pane(n, .003, .0); fr = n.new("Fresnel", 1.5)
    sp = n.m("LESS_THAN", fy, .3); body = n.new("MixShader", n.fit(fr, .04, .6, .28, .95), n.new("BsdfDiffuse", n.mix(n.mul(sp, .5), g, "#59626a")), n.new("BsdfGlossy", n.mix(b[2], "#c8dbe2", n.mix(b[0], "#cfe0dd", "#e2cf9e")), .02))
    if NIGHT["on"]: body = n.new("AddShader", body, n.new("Emission", n.mix(r[2], "#fff0d8", "#e9f1ff"), n.mul(n.m("GREATER_THAN", n.add(n.mul(n.new("TexWhiteNoise", _noise_dimensions="3D", Vector=n.vec(n.m("FLOOR", n.m("DIVIDE", ix, 4.0)), iy, n.mul(n.attr("part"), 77))).outputs["Value"], .45), n.mul(n.new("TexWhiteNoise", _noise_dimensions="2D", Vector=n.vec(iy, n.mul(n.attr("part"), 99))).outputs["Value"], .55)), .62), n.sub(1, sp), n.fit(r[1], 0, 1, .7, 1.1), n.fit(fy, .3, 1, .5, 1.25), night(n, .20))))
    n.out(n.new("MixShader", mull, body, n.bsdf("#8d9498", .4, .6)))


@look
def city_retail(n, o):
    fx, fy, ix, iy, r, b, ins, y = _cells(n, 6.0); wall = n.mix(b[0], "#b9b3a6", "#8b8b88"); win = n.mul(_box(n, fx, .06, .94), _box(n, fy, .2, .8), n.m("GREATER_THAN", r[0], .55), ins); n.out(_wall(n, wall, win, fx, fy, r, .4, power=1.5))


@look
def city_school(n, o):
    fx, fy, ix, iy, r, b, ins, y = _cells(n, 3.0); n.out(_wall(n, n.mix(b[0], "#c8b596", "#b98d6a"), n.mul(_box(n, fx, .1, .9), _box(n, fy, .32, .84), ins), fx, fy, r, .95))


@look
def city_plain(n, o):
    p = n.attr("part"); n.out(n.bsdf(n.mix(n.fit(n.noise(n.pos(), .5, 5), .35, .7, 0, .4), n.mix(p, "#c9c3b6", "#a8a8a4"), "#6f6a61"), .85))


def _roof(n, a, b, c, mix2=.5, joint=5.0):
    """옥상 바닥: 방수 도막의 바랜 얼룩, 덧칠한 자리, 신축 줄눈, 물이 고였다 마른 테."""
    p = n.attr("part"); q = n.pos(); u = n.xyz(q); base = n.mix(n.m("GREATER_THAN", p, mix2), a, n.mix(n.fit(p, mix2, 1), b, c)); d = n.noise(q, .35, 6, .65); vo = n.new("TexVoronoi", Vector=n.vec(n.mul(u[0], .13), n.mul(u[1], .13), n.mul(p, 40)), Scale=1.0, _distance="CHEBYCHEV").outputs["Color"]; pt = n.xyz(vo)[0]
    base = n.new("HueSaturation", Saturation=n.fit(pt, 0, 1, .70, 1.05), Value=n.fit(pt, 0, 1, .86, 1.12), Color=base).outputs[0]; j = n.m("MAXIMUM", n.m("LESS_THAN", n.m("FRACT", n.m("DIVIDE", u[0], joint)), .022), n.m("LESS_THAN", n.m("FRACT", n.m("DIVIDE", u[1], joint)), .022)); w = n.noise(q, .11, 5, .6); ring = n.fit(n.m("ABSOLUTE", n.sub(w, .56)), .0, .035, .55, 0)
    c_ = n.mix(n.fit(d, .38, .7, 0, .5), base, "#57524a"); c_ = n.mix(ring, c_, "#4d4a44"); c_ = n.mix(n.mul(n.fit(w, .57, .66), .35), c_, "#6b675f"); c_ = n.mix(n.mul(j, .45), c_, "#46443f"); n.out(n.bsdf(_snow(n, c_), .8))


@look
def roof_villa(n, o): _roof(n, "#4e7a55", "#7b7f7a", "#7a4c3a", .48)
@look
def roof_apt(n, o): _roof(n, "#8b8d88", "#5f8068", "#a39c8f", .5)
@look
def roof_office(n, o): _roof(n, "#8d8f8d", "#5b7d63", "#6d7072", .5)
@look
def roof_school(n, o): _roof(n, "#4f7d58", "#7f827e", "#8c8a82", .6)
@look
def roof_green(n, o): _roof(n, "#4d7d68", "#4d7d68", "#5b8772", .9, 7.5)
@look
def solar(n, o): u = n.xyz(n.uv()); j = n.m("MAXIMUM", n.m("LESS_THAN", n.m("FRACT", n.m("DIVIDE", u[0], .33)), .06), n.m("LESS_THAN", n.m("FRACT", n.m("DIVIDE", u[1], .33)), .06)); n.out(n.bsdf(n.mix(j, "#121a30", "#5c6470"), .12, 0, None, Coat__Weight=.6, Coat__Roughness=.03))
@look
def tank(n, o): n.out(n.bsdf(n.mix(n.m("GREATER_THAN", n.attr("part"), .6), "#c7a93c", "#4d7fae"), .5))
@look
def road_deck(n, o):
    d = n.bsdf(n.mix(n.noise(n.pos(), .3, 5), "#4c4d4f", "#5d5e5f"), .85); n.out(n.new("AddShader", d, n.new("Emission", "#ffb673", night(n, .085))) if NIGHT["on"] else d)
@look
def bridge_conc(n, o): n.out(n.bsdf(n.mix(n.noise(n.pos(), .15, 6), "#a39f96", "#86827a"), .85))
@look
def vault_glass(n, o): n.out(n.new("MixShader", n.fit(n.new("Fresnel", 1.5), .04, .6, .3, .95), n.new("BsdfDiffuse", "#49616b"), n.new("BsdfGlossy", "#cfe0e6", .03)))


@look
def mall_white(n, o): n.out(_coated(n, "#dcdcd8", .4, .5))
@look
def mall_panel(n, o):
    """흰 금속 패널: 3 × 1.5 m 줄눈, 판마다 살짝 다른 각도와 타공 띠."""
    u = n.xyz(n.uv()); x, y = n.m("DIVIDE", u[0], 3.0), n.m("DIVIDE", u[1], 1.5); r = n.new("TexWhiteNoise", _noise_dimensions="2D", Vector=n.vec(n.m("FLOOR", x), n.m("FLOOR", y))).outputs["Value"]; j = n.m("MAXIMUM", n.m("LESS_THAN", n.m("FRACT", x), .015), n.m("LESS_THAN", n.m("FRACT", y), .03)); c = n.mix(n.mul(n.m("GREATER_THAN", r, .72), .35), n.mix(r, "#d9d9d5", "#cfd0ce"), "#8d9092"); n.out(n.bsdf(n.mix(n.mul(j, .7), c, "#4b4d4f"), n.fit(r, 0, 1, .3, .5), .15))
@look
def mall_glass(n, o):
    u = n.xyz(n.uv()); x, y = n.m("DIVIDE", u[0], 1.8), n.m("DIVIDE", u[1], 4.6); j = n.m("MAXIMUM", n.m("LESS_THAN", n.m("FRACT", x), .04), n.m("LESS_THAN", n.m("FRACT", y), .05)); b = n.new("MixShader", n.fit(n.new("Fresnel", 1.5), .04, .6, .14, .9), n.new("BsdfDiffuse", "#12171a"), n.new("BsdfGlossy", "#d3dde2", .015)); r = n.new("TexWhiteNoise", _noise_dimensions="2D", Vector=n.vec(n.m("FLOOR", n.mul(x, .25)), n.m("FLOOR", y))).outputs["Value"]
    if NIGHT["on"]: b = n.new("AddShader", b, n.new("Emission", n.mix(r, "#ffdba8", "#fff4e2"), n.mul(n.fit(r, .25, 1, .06, .42), n.fit(n.m("FRACT", y), 0, 1, .6, 1.2), night(n))))
    n.out(n.new("MixShader", j, b, n.bsdf("#5d6265", .4, .7)))
@look
def hotel_wall(n, o):
    fx, fy, ix, iy, r, b, ins, y = _cells(n, 3.7); u = n.xyz(n.uv()); fz = n.m("FRACT", n.m("DIVIDE", u[1], 3.9)); n.out(_wall(n, "#dedbd2", n.mul(_box(n, fx, .2, .8), _box(n, fz, .28, .8)), fx, fz, r, .7, (.2, .8), (.28, .8)))
@look
def dept_wall(n, o):
    """롯데월드와 백화점의 바깥벽: 크림색 돌판, 분홍 화강석 기둥띠, 층마다 돌림띠, 기둥 사이의 세로 창, 1층 진열창."""
    u = n.xyz(n.uv()); X, z = u[0], u[1]; fx = n.m("FRACT", n.m("DIVIDE", X, 6.0)); fz = n.m("FRACT", n.m("DIVIDE", z, 7.6)); ix, iz = n.m("FLOOR", n.m("DIVIDE", X, 6.0)), n.m("FLOOR", n.m("DIVIDE", z, 7.6)); p = n.attr("part"); wn = lambda a, b: n.new("TexWhiteNoise", _noise_dimensions="3D", Vector=n.vec(a, b, n.mul(p, 91))).outputs["Value"]
    t = wn(n.m("FLOOR", n.m("DIVIDE", X, 1.5)), n.m("FLOOR", n.m("DIVIDE", z, .95))); c = n.mix(t, "#cbc3b4", "#dad3c5"); pil = _box(n, fx, .0, .27); c = n.mix(pil, c, n.mix(t, "#a58482", "#b59593")); j = n.m("MAXIMUM", n.m("LESS_THAN", n.m("FRACT", n.m("DIVIDE", X, 1.5)), .035), n.m("LESS_THAN", n.m("FRACT", n.m("DIVIDE", z, .95)), .05)); c = n.mix(n.mul(j, .28), c, "#6e675d"); st = n.m("LESS_THAN", fz, .085); c = n.mix(st, c, "#e4ded1"); c = n.mix(n.mul(_box(n, fz, .085, .125), .5), c, "#5d574e")
    g = n.noise(n.vec(n.mul(X, .55), n.mul(z, .05), n.mul(p, 9)), 1.0, 6, .65); c = n.mix(n.mul(n.fit(g, .48, .72), .38), c, "#857d70"); hi = n.m("GREATER_THAN", z, 7.6); r = wn(ix, iz); win = n.mul(_box(n, fx, .40, .86), _box(n, fz, .26, .84), hi, n.m("GREATER_THAN", wn(n.m("FLOOR", n.m("DIVIDE", ix, 7.0)), iz), .42)); shop = n.mul(n.sub(1, hi), _box(n, fx, .06, .96), _box(n, z, .5, 5.2)); mu = n.m("MAXIMUM", n.m("LESS_THAN", n.m("PINGPONG", X, .7), .045), n.m("LESS_THAN", n.m("PINGPONG", z, .95), .05))
    gl = n.new("MixShader", n.fit(n.new("Fresnel", 1.5), .04, .6, .10, .85), n.new("BsdfDiffuse", n.mix(mu, "#171c20", "#8a8c8a")), n.new("BsdfGlossy", "#dbe5ea", .03)); w = n.m("MAXIMUM", win, shop); b = n.bsdf(c, .72)
    if NIGHT["on"]: gl = n.new("AddShader", gl, n.new("Emission", n.mix(r, "#ffd6a0", "#fff0dc"), n.mul(n.mixf(shop, n.mul(n.m("GREATER_THAN", r, .45), .16), n.fit(r, 0, 1, .25, .7)), n.sub(1, mu), night(n)))); b = n.new("AddShader", b, n.new("Emission", n.mix(1.0, c, "#ffc890", "MULTIPLY"), n.mul(n.add(.012, n.mul(n.m("EXPONENT", n.mul(n.m("MAXIMUM", z, 0.0), -.16)), .16)), night(n))))
    n.out(n.new("MixShader", w, b, gl))


SEASON = {"on": False}


def _snow(n, col, k=1.0):
    """위를 보는 면에 쌓인 눈. 조절값 snow 0–1."""
    if not SEASON["on"]: return col
    g = n.new("NewGeometry"); up = n.fit(n.xyz(g.outputs["Normal"])[2], .35, .75); f = n.fit(n.sub(n.knob("snow", 0.0), n.mul(n.noise(g.outputs["Position"], .09, 6, .6), .55)), .0, .22); return n.mix(n.mul(up, f, k), col, "#dfe6ee")


def _leaf(n, a, b, tr=.45, far=False):
    if SEASON["on"]:
        v = n.attr("inst", kind="INSTANCER"); v = n.m("FRACT", n.add(v, n.attr("mate"))) if far else v; p = n.attr("part"); q = n.m("FRACT", n.mul(v, 7.31)); kind_ = n.m("GREATER_THAN", q, n.fit(n.knob("bloom_cut", 1.0), .42, 1, .93, 1) if far else n.knob("bloom_cut", 1.0)); c = n.mix(p, n.knob("leaf_a", srgb(a)[:3]), n.knob("leaf_b", srgb(b)[:3])); c = n.mix(kind_, c, n.mix(p, "#f7eeee", "#efd9dd")); c = n.new("HueSaturation", Hue=n.add(.5, n.mul(n.sub(n.m("FRACT", n.mul(v, 3.17)), .5), n.knob("leaf_h", .03))), Saturation=n.fit(n.m("FRACT", n.mul(v, 5.71)), 0, 1, .72, 1.0), Value=n.fit(v, 0, 1, .72, 1.18), Color=c).outputs[0]; c = _snow(n, c, .9)
        n.out(n.new("MixShader", n.m("GREATER_THAN", n.m("FRACT", n.mul(p, 13.7)), n.knob("leaf_n", 1.0)), n.new("MixShader", tr, n.bsdf(c, .6, Specular__IOR__Level=.3), n.new("BsdfTranslucent", c)), n.new("BsdfTransparent"))); return
    c = n.mix(n.attr("part"), a, b); v = n.attr("inst", kind="INSTANCER"); c = n.new("HueSaturation", Hue=n.fit(v, 0, 1, .485, .515), Value=n.fit(v, 0, 1, .7, 1.2), Color=c).outputs[0]; n.out(n.new("MixShader", tr, n.bsdf(c, .6, Specular__IOR__Level=.3), n.new("BsdfTranslucent", c)))


@look
def leaf(n, o): _leaf(n, "#5a6e30", "#7f8f45")
@look
def leaf_far(n, o): _leaf(n, "#5a6e30", "#7f8f45", far=True)
@look
def leaf_bud(n, o): _leaf(n, "#9aa35a", "#c8b48c")
@look
def leaf_gold(n, o): _leaf(n, "#a87a2c", "#8c4a26")
@look
def bark(n, o): n.out(n.bsdf(n.mix(n.noise(n.pos(), 9, 5), "#4a3d33", "#6b5b4d"), .9, 0, n.bump(n.noise(n.pos(), 20, 5), .01, .8)))
@look
def carpaint(n, o):
    v = n.attr("inst", kind="INSTANCER"); c = n.ramp(v, [(0, "#e6e7e7"), (.34, "#1a1b1d"), (.55, "#8f9498"), (.74, "#5a5f64"), (.84, "#c9ccd0"), (.90, "#23345a"), (.95, "#7a1f20"), (.975, "#d9862a")], "CONSTANT"); n.out(n.bsdf(c, .35, .2, Coat__Weight=.8, Coat__Roughness=.06))
@look
def carglass(n, o): n.out(n.bsdf("#0c0f11", .05))
@look
def headlamp(n, o): n.out(n.new("AddShader", n.bsdf("#e4e8ea", .1), _glow(n, "#fff2dc", night(n, 90.0))))
@look
def taillamp(n, o): n.out(n.new("AddShader", n.bsdf("#7a1414", .2), _glow(n, "#ff2413", night(n, 22.0))))
@look
def lamp_street(n, o): n.out(n.new("AddShader", n.bsdf("#e4e4e0", .3), _glow(n, NIGHT.get("street", "#ff9a3c"), night(n, 260.0))))


# ── 불꽃 ──────────────────────────────────────────────────────────────────
@look
def spark(n, o):
    """불티: 색은 이름에, 세기는 part에. 뜨거운 머리는 희게 뜬다."""
    p = n.attr("part"); lp = n.new("LightPath"); e = n.mul(p, n.knob("spark_e", 60.0)); c = n.mix(n.fit(p, .5, 1.6, 0, .55), o, "#fff6ea"); n.out(n.new("Emission", c, n.mul(e, n.m("MAXIMUM", lp.outputs["Is Camera Ray"], lp.outputs["Is Glossy Ray"]))))


@look
def smoke(n, o):
    """연기 한 자락. 조절값 smoke(짙기)와 smoke_c(물든 색)."""
    v = n.uv(); u = n.xyz(v); x, y = n.sub(u[0], .5), n.sub(u[1], .5); r = n.m("SQRT", n.add(n.mul(x, x), n.mul(y, y))); p = n.attr("part"); q = n.vm("ADD", n.vm("SCALE", v, scale=2.6), n.vec(n.mul(p, 31), n.add(n.mul(p, 17), n.mul(n.knob("wave_t"), .02)), n.mul(n.knob("wave_t"), .03))); f = n.fit(n.noise(q, 1.0, 7, .6, dist=.4), .42, .75); a = n.mul(f, n.fit(r, .5, .12, 0, 1, smooth=True), n.knob("smoke", 0.0)); n.out(n.new("MixShader", a, n.new("BsdfTransparent"), n.new("Emission", n.knob("smoke_c", (.05, .04, .03)), 1.0)))


@look
def fume(n, o):
    """용접 연기 한 자락: 짙기는 part × 조절값 fume, 색은 fume_c."""
    v = n.uv(); u = n.xyz(v); x, y = n.sub(u[0], .5), n.sub(u[1], .5); r = n.m("SQRT", n.add(n.mul(x, x), n.mul(y, y))); p = n.attr("part"); q = n.vm("ADD", n.pos(), n.vec(0, 0, n.mul(n.knob("wave_t"), -.45))); f = n.fit(n.noise(q, 2.1, 6, .6, dist=.6), .40, .74); a = n.mul(f, n.fit(r, .5, .06, 0, 1, smooth=True), p, n.knob("fume", .2)); n.out(n.new("MixShader", a, n.new("BsdfTransparent"), n.new("Emission", n.knob("fume_c", (.05, .06, .08)), 1.0)))


@look
def arc_core(n, o): n.out(n.new("Emission", "#dfeaff", n.mul(n.knob("arc_e", 0.0), 1.0)))


# ── 가까이서 보는 재질 ────────────────────────────────────────────────────
@look
def weld_spark(n, o):
    """식어 가는 쇳물방울: part 1 희노랑 → 0 붉은 주황."""
    p = n.attr("part"); c = n.ramp(p, [(0, "#a01c04"), (.35, "#ff5a12"), (.7, "#ffb24a"), (1, "#fff0c8")]); n.out(n.new("Emission", c, n.mul(n.m("POWER", p, 1.6), n.knob("weld_e", 900.0))))


@look
def rebar_rib(n, o):
    """이형철근: 마디와 세로 리브, 붉은 녹."""
    v = n.uv(); u = n.xyz(v); c = n.scan("rusty_metal_05", v, .45); c = n.mix(n.fit(n.noise(v, 9, 5), .35, .7), c, "#54402f"); c = n.new("HueSaturation", Saturation=.8, Value=n.fit(n.attr("part"), 0, 1, .75, 1.35), Color=c).outputs[0]
    w = n.m("SINE", n.add(n.mul(u[1], 6.2832 / .019), n.mul(u[0], 28.0))); rib = n.fit(w, .35, .9); c = n.mix(n.mul(rib, .35), c, "#a5937e"); n.out(n.bsdf(c, n.mixf(rib, .78, .5), .4, n.bump(rib, .0016, 1.0)))


@look
def timber(n, o):
    v = n.uv(); c = n.scan("plywood", n.vm("MULTIPLY", v, (1, .35, 1)), .9); c = n.mix(.35, c, "#8d6a43"); c = n.mix(n.fit(n.noise(v, 3, 6, .65), .5, .75), c, "#5b4a38"); n.out(n.bsdf(c, .85, 0, n.bump(n.noise(n.vec(n.mul(n.xyz(v)[0], 60), n.mul(n.xyz(v)[1], 4), 0), 1.0, 4), .002, .6)))


@look
def deck_ply(n, o):
    """사람이 밟고 다닌 작업대 합판: 콘크리트 튄 자국, 발자국 때, 닳은 모서리, 물기."""
    v = n.uv(); c = n.scan("plywood", v, 2.4); d = n.noise(v, 1.1, 7, .68); sp = n.noise(v, 9, 6, .7); c = n.mix(n.fit(d, .38, .62, 0, .8), c, "#6c6459"); s = n.mul(n.fit(sp, .56, .62), n.fit(n.noise(v, .7, 4), .42, .6)); c = n.mix(s, c, "#a39e94"); wet = n.fit(n.noise(v, .45, 5), .57, .63); c = n.mix(n.mul(wet, .55), c, "#2c2721"); n.out(n.bsdf(c, n.mixf(wet, .82, .22), 0, n.bump(s, .004, .8, n.nmap(n.scan("plywood", v, 2.4, "nor"), .6))))


@look
def deck_galv(n, o):
    """아연도금 데크 윗면: 결정 무늬와 먼지, 발자국."""
    v = n.uv(); g = n.xyz(n.new("TexVoronoi", Vector=v, Scale=46.0).outputs["Color"])[0]; c = n.mix(g, "#8b9195", "#a6acaf"); d = n.noise(v, 1.4, 6, .65); c = n.mix(n.fit(d, .42, .66, 0, .75), c, "#8a8377"); n.out(n.bsdf(c, n.fit(d, .3, .7, .32, .72), .7, n.bump(n.noise(v, 60, 3), .0006, .4)))


# ── 실두께 유리 ───────────────────────────────────────────────────────────
@look
def igu_glass(n, o):
    """판유리: 굴절률 1.52, 자른 면에서 드러나는 초록 흡수색. 그림자와 확산 광선은 곧게 지나가게 해 실내가 어두워지지 않게 한다."""
    lp = n.new("LightPath"); pos = n.pos(); d = n.noise(pos, 3.2, 6, .65); f = n.noise(pos, 34, 4, .6); rough = n.fit(n.mul(d, f), .22, .42, .0, .035)
    gl = n.new("BsdfGlass", "#fbfffd", rough, 1.52); tr = n.new("BsdfTransparent", "#eef4f1"); pas = n.m("MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"]); s = n.new("MixShader", n.mul(n.fit(d, .5, .8), .025), gl, n.new("BsdfDiffuse", "#b8b4aa")); n.out(n.new("MixShader", pas, s, tr), None, n.new("VolumeAbsorption", "#7fc7a6", 9.0).outputs[0])


@look
def igu_coat(n, o):
    """바깥 유리 안쪽 면의 은 코팅: 푸른 은빛 반사와 회청색 투과. 판마다 배부름이 달라 비친 서울이 살짝 일렁인다."""
    nr, r = _pane(n, .0022, .0042, .0009); fr = n.new("Fresnel", 1.5, nr).outputs[0]; lp = n.new("LightPath"); R = n.fit(fr, .04, .75, n.knob("coat", .115), .95); sh = n.m("MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"]); s = n.new("MixShader", R, n.new("BsdfTransparent", "#b9c3c9"), n.new("BsdfGlossy", n.mix(r[0], "#cfdbe2", "#c3d1da"), .004, nr)); n.out(n.new("MixShader", sh, s, n.new("BsdfTransparent", "#aab5ba")))


@look
def alu_white(n, o):
    """분체도장 알루미늄: 미세한 귤껍질 결, 손때."""
    p = n.pos(); d = n.noise(p, 2.4, 6, .62); c = n.mix(n.fit(d, .45, .8, 0, .30), "#dcdfe0", "#a9a69d"); n.out(n.bsdf(c, n.fit(n.noise(p, 30, 4), .3, .7, .28, .44), 0, n.bump(n.noise(p, 900, 2), .00012, .6), Coat__Weight=.25, Coat__Roughness=.15))
@look
def alu_fin(n, o):
    p = n.pos(); q = n.xyz(p); d = n.noise(n.vec(n.mul(q[0], 5), n.mul(q[1], 5), n.mul(q[2], .35)), 1.5, 6, .62); c = n.mix(n.fit(d, .48, .8, 0, .28), "#e3e5e5", "#aeaaa0"); n.out(n.bsdf(c, n.fit(n.noise(p, 30, 4), .3, .7, .26, .40), 0, n.bump(n.noise(p, 900, 2), .00012, .6), Coat__Weight=.3, Coat__Roughness=.14))
@look
def spacer(n, o): n.out(n.bsdf("#5a5d60", .35, .8))
@look
def silicone(n, o): n.out(n.bsdf("#0d0e0f", .38))
@look
def gasket(n, o): n.out(n.bsdf("#141515", .55))
@look
def shadowbox(n, o): n.out(n.bsdf("#6d7c84", .6))
@look
def film_blue(n, o):
    p = n.pos(); w = n.noise(n.vm("MULTIPLY", p, (30, 30, 6)), 1.0, 4, .6); n.out(n.new("MixShader", .28, n.bsdf("#2f7fc4", .22, 0, n.bump(w, .002, .7), Coat__Weight=.6, Coat__Roughness=.05), n.new("BsdfTransparent", "#8fc0e8")))
@look
def label(n, o):
    """제조사 표지: 흰 바탕에 검은 글줄과 막대 무늬."""
    u = n.xyz(n.uv()); x, y = u[0], u[1]; bar = n.mul(n.m("LESS_THAN", n.m("FRACT", n.mul(n.new("TexWhiteNoise", _noise_dimensions="1D", W=n.m("FLOOR", n.mul(x, 700))).outputs["Value"], 1.0)), .5), _box(n, y, -.060, -.030)); ln = n.mul(n.m("LESS_THAN", n.m("FRACT", n.mul(y, 90)), .42), _box(n, y, -.018, .055), n.m("LESS_THAN", n.noise(n.vec(n.mul(x, 260), n.m("FLOOR", n.mul(y, 90)), 0), 1.0, 1), .56)); n.out(n.bsdf(n.mix(n.m("MAXIMUM", bar, ln), "#eef0ee", "#1a1b1d"), .4))
