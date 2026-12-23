"""장면의 바깥: 초기화, 하늘, 해, 카메라, 렌더 설정."""
import json, math, os
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector
from . import looks
from .kit import nrm

SUNS = json.loads((Path(__file__).parent / "suns.json").read_text()) if (Path(__file__).parent / "suns.json").exists() else {}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    looks.reset()
    return bpy.context.scene


def direction(az, el=0.0):
    """방위각(북 0°, 동 90°)과 고도각 → 단위 벡터."""
    a, e = math.radians(az), math.radians(el)
    return np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])


def render(w=1920, h=1080, spp=128, thr=.02, bounces=(8, 3, 6, 8, 0, 24), blur=True, clamp=(0, 12), gpu=True, view="AgX", look="AgX - Medium High Contrast", exposure=0.0):
    s = bpy.context.scene; r, c = s.render, s.cycles
    r.engine = "CYCLES"; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    r.fps = 24; r.use_motion_blur = blur; r.motion_blur_shutter = .5; r.use_persistent_data = True; r.film_transparent = False
    c.samples = spp; c.use_adaptive_sampling = thr > 0; c.adaptive_threshold = thr; c.adaptive_min_samples = min(24, spp)
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.volume_bounces, c.transparent_max_bounces = bounces
    c.sample_clamp_direct, c.sample_clamp_indirect = clamp; c.caustics_reflective = c.caustics_refractive = False; c.blur_glossy = .6
    c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"; c.denoising_prefilter = "ACCURATE"; c.denoising_use_gpu = gpu
    c.pixel_filter_type = "BLACKMAN_HARRIS"; c.filter_width = 1.5; c.use_light_tree = True
    s.view_settings.view_transform = view; s.view_settings.look = look; s.view_settings.exposure = exposure
    if gpu:
        p = bpy.context.preferences.addons["cycles"].preferences
        for t in ("OPTIX", "CUDA", "METAL"):
            try: p.compute_device_type = t
            except TypeError: continue
            p.get_devices()
            if any(d.type == t for d in p.devices):
                for d in p.devices: d.use = d.type == t
                c.device = "GPU"; print("device", t, [d.name for d in p.devices if d.use]); break
    return s


def hdri(name, sun_az=None, strength=1.0, sat=1.0, tint=None, camera_gain=1.0, floor=None, band=(3, 14), disc=None):
    """실사 하늘. sun_az를 주면 사진 속 해가 그 방위에 오도록 돌린다. 연무가 켜져 있으면 지평선 띠의 색을 읽어 땅과 하늘을 잇는다.
    disc=(색, 세기, 번짐): 사진 속 해는 몇 화소뿐이라 4K에서 깨지므로 지우고 지름 0.53°의 해와 그 둘레의 빛무리를 새로 그린다."""
    w = bpy.data.worlds.new(name); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes.clear(); n = looks.Net(w.node_tree)
    im = bpy.data.images.load(str(looks.HOME / "sky" / f"{name}.hdr"), check_existing=True)
    v = n.new("TexCoord").outputs["Generated"]; rot = 0.0
    if sun_az is not None and name in SUNS: rot = math.radians(SUNS[name]["angle"]) - (math.pi / 2 - math.radians(sun_az))
    mp = n.new("Mapping", _vector_type="POINT"); n.put(mp.inputs[0], v); mp.inputs["Rotation"].default_value = (0, 0, rot)
    t = n.new("TexEnvironment", _image=im); n.put(t.inputs[0], mp.outputs[0]); col = t.outputs[0]
    if sat != 1: col = n.new("HueSaturation", Saturation=sat, Color=col).outputs[0]
    if tint: col = n.mix(1.0, col, tuple(tint)[:3] + (1.0,), "MULTIPLY")
    col = n.vm("SCALE", col, scale=strength if not looks.NIGHT["on"] else n.mul(n.knob("sky", 1.0), strength))
    if disc:
        S = SUNS[name]; th = n.mul(n.vm("DISTANCE", v, tuple(direction(sun_az, S["elev"]))), 180 / math.pi); c0 = _beside(name, S) * strength * np.array(tint or (1, 1, 1))[:3]; c, e, g = disc                                          # th: 해까지의 각(°)
        col = n.mix(n.fit(th, 1.5, .5), col, (*c0, 1.0)); col = n.mix(1.0, col, n.vm("SCALE", looks.srgb(c)[:3], scale=n.add(n.mul(n.fit(th, .285, .245), e), n.add(n.mul(n.m("EXPONENT", n.mul(th, -1 / .8)), g), n.mul(n.m("EXPONENT", n.mul(th, -1 / 4.5)), g * .22)))), "ADD")
    H = looks._haze; z = n.xyz(v)[2]
    if H["on"]:
        if H["near"] is None: H["strip"], H["rot"] = _strip(name, band, strength * H["gain"], np.array(H["tint"]) * np.array(tint or (1, 1, 1))[:3]), rot
        f = n.mul(n.m("EXPONENT", n.mul(n.m("MAXIMUM", z, 0.0), -1 / H["ring"])), H["sky"]); col = n.mix(f, col, looks.haze_color(n, v))
    if floor: col = n.mix(n.fit(z, -.02, .0), floor, col)            # 지평선 아래를 땅빛으로
    k = 1.0 if camera_gain == 1 else n.mixf(n.new("LightPath").outputs["Is Camera Ray"], 1.0, camera_gain)
    bg = n.new("Background", col, k); o = n.new("OutputWorld"); n.put(o.inputs[0], bg)
    w.cycles.sampling_method = "MANUAL"; w.cycles.sample_map_resolution = 4096
    return w


def _beside(name, S, off=3.0):
    """해의 양옆 off°에서 읽은 하늘색."""
    import OpenImageIO as oiio
    b = oiio.ImageBuf(str(looks.HOME / "sky" / f"{name}.hdr")); w, h = b.spec().width, b.spec().height; y = int((.5 - S["elev"] / 180) * h); out = []
    for k in (-1, 1): x = int(((.5 - (S["angle"] + k * off) / 360) % 1) * w); r = max(w // 720, 2); out.append(b.get_pixels(oiio.FLOAT, oiio.ROI(x - r, x + r, y - r, y + r))[..., :3].mean((0, 1)))
    return np.mean(out, 0)


def _strip(name, band, gain, tint):
    """HDRI의 고도각 band 구간을 방위별로 평균해 부드럽게 두른 64칸 띠."""
    import OpenImageIO as oiio
    b = oiio.ImageBuf(str(looks.HOME / "sky" / f"{name}.hdr")); a = oiio.ImageBufAlgo.resize(b, roi=oiio.ROI(0, 512, 0, 256)).get_pixels(oiio.FLOAT)[..., :3]
    i0, i1 = int((.5 - band[1] / 180) * 256), int((.5 - band[0] / 180) * 256) + 1; r = np.minimum(a[i0:i1], np.percentile(a[i0:i1], 97)).mean(0); k = np.exp(-.5 * (np.arange(-100, 101) / 34.0) ** 2); k /= k.sum()
    r = np.stack([np.convolve(np.r_[r[-100:, c], r[:, c], r[:100, c]], k, "valid") for c in range(3)], 1)[4::8] * gain * np.asarray(tint)
    im = bpy.data.images.new("haze_strip", 64, 1, float_buffer=True); im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(np.c_[r, np.ones(64)].astype(np.float32).ravel()); im.pack(); return im


class Cycle:
    """시간이 흐르는 하늘. HDRI 여러 장을 겹쳐 두고 프레임마다 무게·해의 방위·구름의 흐름을 바꾼다. 연무 색도 함께 따라간다.
    layers: [dict(name, strength, tint, sat)]. set(w, az, drift, night)으로 움직인다."""
    def __init__(s, layers, length=16000.0, scale=900.0, ring=.055, sky=.8, deep="#0b1426", deep_e=.05):
        looks.set_haze(length, scale, near=(.3, .35, .4), sun=(.5, .5, .5), sky=sky, ring=ring, power=5.0); s.L = layers; w = bpy.data.worlds.new("cycle"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes.clear(); n = looks.Net(w.node_tree)
        v = n.new("TexCoord").outputs["Generated"]; q = n.xyz(v); H = looks._haze; col = None
        for i, l in enumerate(layers):
            l["a0"], l["near"], l["sun"] = _ends(l["name"]); im = bpy.data.images.load(str(looks.HOME / "sky" / f"{l['name']}.hdr"), check_existing=True); k = n.m("DIVIDE", 1.0, n.m("MAXIMUM", q[2], .03))
            c, z = n.knob(f"rot{i}", 0.0), n.fit(q[2], 0, .08)                                            # 구름층 평면에서 흘려보낸 뒤 다시 방향으로
            d = n.knob(f"drift{i}dir", (0, 0, 0)); p = n.vm("ADD", n.vm("SCALE", v, scale=k), n.vm("SCALE", d, scale=z)); p = n.new("Mix", _data_type="VECTOR"); n.put(p.inputs[0], n.m("GREATER_THAN", q[2], .03)); n.put(p.inputs[4], v); n.put(p.inputs[5], n.vm("ADD", n.vm("SCALE", v, scale=k), d))
            mp = n.new("Mapping", _vector_type="POINT"); n.put(mp.inputs[0], p.outputs[1]); n.put(mp.inputs["Rotation"], n.vec(0, 0, c)); t = n.new("TexEnvironment", _image=im); n.put(t.inputs[0], mp.outputs[0]); e = t.outputs[0]
            if l.get("sat", 1) != 1: e = n.new("HueSaturation", Saturation=l["sat"], Color=e).outputs[0]
            e = n.vm("SCALE", n.mix(1.0, e, tuple(l.get("tint", (1, 1, 1)))[:3] + (1.0,), "MULTIPLY"), scale=n.mul(n.knob(f"w{i}", 1.0 if i == 0 else 0.0), l.get("strength", 1.0))); col = e if col is None else n.mix(1.0, col, e, "ADD")
        up = n.fit(q[2], 0, .7); dk = n.vm("SCALE", n.mix(up, looks.srgb("#27324a"), looks.srgb(deep)), scale=n.mul(n.knob("w_night", 0.0), deep_e)); col = n.mix(1.0, col, dk, "ADD")
        f = n.mul(n.m("EXPONENT", n.mul(n.m("MAXIMUM", q[2], 0.0), -1 / ring)), sky); col = n.mix(f, col, looks.haze_color(n, v)); bg = n.new("Background", col, 1.0); o = n.new("OutputWorld"); n.put(o.inputs[0], bg); w.cycles.sampling_method = "MANUAL"; w.cycles.sample_map_resolution = 2048

    def set(s, w, az, drift=None, night=0.0, gain=1.0):
        """w: 층마다의 무게, az: 해의 방위각, drift: 구름이 흐른 거리(구름 높이 단위 (x, y))."""
        near, sun, d = np.zeros(3), np.zeros(3), np.zeros(3); looks.turn("night", night); looks.turn("w_night", max(0.0, 1 - sum(w))); looks.turn("sky", 1.0)
        for i, l in enumerate(s.L):
            looks.turn(f"w{i}", w[i]); r = math.radians(l["a0"]) - (math.pi / 2 - math.radians(az[i])); looks.turn(f"rot{i}", r); g = drift[i] if drift else (0, 0); looks.turn(f"drift{i}dir", (g[0], g[1], 0)); k = w[i] * l.get("strength", 1.0) * np.array(l.get("tint", (1, 1, 1)))[:3]; near += l["near"] * k; sun += l["sun"] * k; d += direction(az[i]) * k.mean()
        dk = np.array(looks.srgb("#27324a")[:3]) * .05 * max(0.0, 1 - sum(w)); looks.turn("haze_near", tuple((near + dk) * gain)); looks.turn("haze_sun", tuple((sun + dk) * gain)); looks.turn("haze_dir", tuple(nrm(d + 1e-6)))


def _ends(name):
    """HDRI 지평선 띠의 해 쪽 색과 반대쪽 색, 해의 각도."""
    import OpenImageIO as oiio
    a = oiio.ImageBufAlgo.resize(oiio.ImageBuf(str(looks.HOME / "sky" / f"{name}.hdr")), roi=oiio.ROI(0, 512, 0, 256)).get_pixels(oiio.FLOAT)[..., :3]; r = np.minimum(a[108:125], np.percentile(a[108:125], 95)).mean(0); ang = SUNS[name]["angle"]; x = (np.arange(512) + .5) / 512; th = 180 - x * 360; df = np.abs((th - ang + 180) % 360 - 180); return ang, r[df > 100].mean(0), r[df < 28].mean(0)


def cloud_shadow(z=1500.0, size=26000.0, cell=1500.0, cover=.5, dark=.75, soft=.09):
    """땅 위를 흘러가는 구름 그림자. cover는 그늘진 땅의 몫(0–1). 카메라에는 보이지 않고 해만 가린다. 조절값 cloud_dir로 옮긴다."""
    me = bpy.data.meshes.new("clouds"); h = size / 2; me.from_pydata([(-h, -h, z), (h, -h, z), (h, h, z), (-h, h, z)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new("clouds", me); bpy.context.scene.collection.objects.link(o)
    m = bpy.data.materials.new("cloud_shadow"); m.use_nodes = True; m.node_tree.nodes.clear(); n = looks.Net(m.node_tree); p = n.vm("ADD", n.pos(), n.knob("cloud_dir", (0, 0, 0))); f = n.fit(n.noise(p, 1 / cell, 5, .52), 1 - cover - soft, 1 - cover + soft, 1.0, 1 - dark, smooth=True); s = n.new("BsdfTransparent", n.vec(f, f, f)); n.new("OutputMaterial").inputs[0]; n.t.links.new(s.outputs[0], [x for x in n.t.nodes if x.bl_idname == "ShaderNodeOutputMaterial"][0].inputs[0]); me.materials.append(m)
    for k in ("camera", "diffuse", "glossy", "transmission", "volume_scatter"): setattr(o, "visible_" + k, False)
    return o


def sky(sun_az, el, strength=.12, air=1.0, dust=1.0, ozone=1.0, alt=50, disc=True, size=.545):
    """물리 하늘(다중 산란). 시간 경과 컷처럼 해가 움직일 때 쓴다."""
    w = bpy.data.worlds.new("sky"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes.clear(); n = looks.Net(w.node_tree)
    t = n.new("TexSky", _sky_type="MULTIPLE_SCATTERING", _sun_elevation=math.radians(el), _sun_rotation=math.radians(sun_az), _air_density=air, _aerosol_density=dust, _ozone_density=ozone, _altitude=alt, _sun_disc=disc, _sun_size=math.radians(size))
    n.put(n.new("OutputWorld").inputs[0], n.new("Background", t, strength)); return w, t


def sun(az, el, energy=3.0, color="#fff1dc", angle=.53, name="sun"):
    l = bpy.data.lights.new(name, "SUN"); l.energy = energy; l.color = looks.srgb(color)[:3]; l.angle = math.radians(angle)
    o = bpy.data.objects.new(name, l); o.rotation_euler = Vector(direction(az, el)).to_track_quat("Z", "Y").to_euler(); bpy.context.scene.collection.objects.link(o); return o


def lamp(kind, loc, energy, color="#ffffff", size=.1, target=None, spot=70, blend=.5, temp=None, name=None, size_y=None, link=True):
    l = bpy.data.lights.new(name or kind.lower(), kind); l.energy = energy; l.color = looks.srgb(color)[:3]
    if temp: l.use_temperature = True; l.temperature = temp
    if kind == "AREA":
        l.size = size
        if size_y: l.shape = "RECTANGLE"; l.size_y = size_y
    else: l.shadow_soft_size = size
    if kind == "SPOT": l.spot_size = math.radians(spot); l.spot_blend = blend
    o = bpy.data.objects.new(l.name, l); o.location = loc
    if target is not None: o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if link: bpy.context.scene.collection.objects.link(o)
    return o


class Cam:
    """카메라. put()으로 놓고, move()로 프레임마다 키를 박는다."""
    def __init__(s, lens=35, fstop=None, clip=(.05, 6e4), sensor=36.0, blades=9):
        c = bpy.data.cameras.new("cam"); s.o = bpy.data.objects.new("cam", c); bpy.context.scene.collection.objects.link(s.o); bpy.context.scene.camera = s.o
        c.lens, c.sensor_width, c.clip_start, c.clip_end = lens, sensor, *clip; s.c = c
        if fstop: c.dof.use_dof = True; c.dof.aperture_fstop = fstop; c.dof.aperture_blades = blades
        s.o.rotation_mode = "QUATERNION"; s.q = None

    def put(s, eye, at, roll=0.0, up=(0, 0, 1), focus=None, lens=None):
        e, a = np.asarray(eye, float), np.asarray(at, float); f = nrm(a - e); r = np.cross(f, up); r = nrm(r); u = np.cross(r, f)
        c, k = math.cos(math.radians(roll)), math.sin(math.radians(roll)); r, u = r * c + u * k, u * c - r * k
        q = Matrix(np.stack([r, u, -f], 1).tolist()).to_quaternion()
        if s.q is not None and s.q.dot(q) < 0: q.negate()
        s.q = q.copy(); s.o.location = e; s.o.rotation_quaternion = q
        if focus is not None: s.c.dof.focus_distance = float(focus if np.isscalar(focus) else abs((np.asarray(focus, float) - e) @ f))
        if lens: s.c.lens = lens
        return s

    def move(s, frames, fn, shake=0.0, seed=3):
        """fn(t: 0–1, frame) → put 인자 dict. shake는 손떨림 각도(도)."""
        rg = np.random.default_rng(seed); ph = rg.random((3, 6)) * 6.28; fq = np.array([.31, .53, .97, 1.7, 2.9, 4.3]); am = fq ** -.9
        f0, f1 = frames[0], frames[-1]
        for f in range(f0 - 1, f1 + 2):
            t = (f - f0) / max(f1 - f0, 1); a = dict(fn(t, f)); e = np.asarray(a["eye"], float); at = np.asarray(a["at"], float)
            if shake:
                n = (np.sin(f / 24 * fq * 6.28 + ph) * am).sum(1) / am.sum() * math.radians(shake); d = np.linalg.norm(at - e)
                rt = nrm(np.cross(at - e, (0, 0, 1.0))); at = at + rt * n[0] * d + np.cross(rt, nrm(at - e)) * n[1] * d; a["roll"] = a.get("roll", 0) + math.degrees(n[2]) * .4
            a.update(eye=e, at=at); s.put(**a)
            s.o.keyframe_insert("location", frame=f); s.o.keyframe_insert("rotation_quaternion", frame=f)
            if a.get("focus") is not None: s.c.dof.keyframe_insert("focus_distance", frame=f)
            if a.get("lens"): s.c.keyframe_insert("lens", frame=f)


def ease(t, p=2.0):
    """0–1 부드러운 가감속."""
    t = np.clip(t, 0, 1); return t ** p / (t ** p + (1 - t) ** p)


def lerp(a, b, t): return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def spline(points, t):
    """Catmull–Rom으로 지나가는 경로."""
    P = np.asarray(points, float); n = len(P) - 1; x = np.clip(t, 0, 1) * n; i = min(int(x), n - 1); u = x - i
    p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, n)]
    return .5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * u ** 3)
