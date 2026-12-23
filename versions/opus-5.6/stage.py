"""한 컷을 세우고 찍는다. 로컬과 AWS에서 같은 파일이 돈다.

로컬:  blender -b --factory-startup -P stage.py -- '{"shot":"s10_seam","frames":[60],"res":[960,540],"spp":32}'
AWS :  run_script(script=stage.py, inputs=[code.zip, 자산...], script_args={...}, count=N, gpu=True)
"""
import importlib, json, math, os, re, shutil, sys, time, zipfile
from pathlib import Path

G = globals(); AWS = "INPUT_DIR" in G
if AWS:
    HOME = Path("/tmp/lwt_home"); shutil.rmtree(HOME, ignore_errors=True); HOME.mkdir(parents=True)
    for z in Path(INPUT_DIR).glob("*.zip"):
        with zipfile.ZipFile(z) as f: f.extractall(HOME)
    for sub in ("scan", "sky", "cache"): (HOME / "assets" / sub).mkdir(parents=True, exist_ok=True)
    for f in Path(INPUT_DIR).iterdir():
        name = re.sub(r"^[0-9a-f]{8}-", "", f.name)          # 버킷이 붙인 앞머리
        if f.suffix == ".hdr": shutil.copy(f, HOME / "assets/sky" / name)
        elif f.suffix in (".npz", ".vdb", ".blend", ".exr"): shutil.copy(f, HOME / "assets/cache" / name)
    A, OUT, I, N = dict(PARAMS), Path(OUTPUT_DIR), INDEX, COUNT
    if "jobs" in A: A = {**A, **A["jobs"][I]}; I, N = 0, 1       # 배열 작업 한 칸이 서로 다른 시험 하나
else:
    HOME = Path(__file__).resolve().parent; A = json.loads(sys.argv[sys.argv.index("--") + 1]); OUT = Path(A.get("out", "/tmp/lwt-look")); OUT.mkdir(parents=True, exist_ok=True); I, N = 0, 1
os.environ["LWT_ASSETS"] = str(HOME / "assets"); sys.path.insert(0, str(HOME)); sys.dont_write_bytecode = True

import bpy
import numpy as np
import OpenImageIO as oiio
from lwt import world, develop


def pixels(path):
    b = oiio.ImageBuf(str(path)); return b.get_pixels(oiio.FLOAT)[..., :3]


def write(path, a, bits="uint8"):
    h, w = a.shape[:2]; sp = oiio.ImageSpec(w, h, 3, oiio.UINT8 if bits == "uint8" else oiio.UINT16)
    if str(path).endswith(".jpg"): sp.attribute("Compression", "jpeg:93"); sp.attribute("jpeg:subsampling", "4:4:4")
    if str(path).endswith(".png"): sp.attribute("png:compressionLevel", 1)
    o = oiio.ImageOutput.create(str(path)); o.open(str(path), sp); o.write_image(np.ascontiguousarray(a.astype(np.float32))); o.close()


def encode(files, out, crf="PERC_LOSSLESS", fps=24):
    """16비트 PNG 묶음 → H.265 10bit 조각 (Blender 내장 ffmpeg). 4K에서는 편집기가 푼 프레임을 4 GB까지 쌓아 두므로, 장면을 먼저 비우고 쌓는 양을 묶어 둔다."""
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.system.memory_cache_limit = 512
    s = bpy.data.scenes.new("encode"); a = pixels(files[0]); s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = a.shape[1], a.shape[0], 100
    s.render.fps = fps; s.display_settings.display_device = "sRGB"; s.view_settings.view_transform = "Standard"; s.view_settings.look = "None"; s.sequencer_colorspace_settings.name = "sRGB"
    ed = s.sequence_editor_create(); q = ed.strips if hasattr(ed, "strips") else ed.sequences
    st = q.new_image("f", str(files[0]), 1, 1)
    for f in files[1:]: st.elements.append(Path(f).name)
    st.frame_final_duration = len(files); s.frame_start, s.frame_end = 1, len(files); st.colorspace_settings.name = "sRGB"
    r = s.render; r.use_sequencer = True; r.image_settings.media_type = "VIDEO"; r.image_settings.file_format = "FFMPEG"; r.image_settings.color_mode = "RGB"
    f = r.ffmpeg; f.format = "MPEG4"; f.codec = "H265"; r.image_settings.color_depth = "10"; f.constant_rate_factor = crf; f.ffmpeg_preset = "GOOD"; f.gopsize = 12
    r.filepath = str(out); r.use_file_extension = False
    bpy.ops.render.render(animation=True, scene=s.name)


def peak():
    """지금까지 쓴 메모리의 봉우리 (GB)."""
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1e9 if sys.platform == "darwin" else 1e6)


def trace(step=1.0):
    """메모리가 step GB 늘 때마다 적는다. 작업이 메모리 부족으로 죽어도 어디까지 갔는지 기록에 남는다."""
    import threading
    pg = os.sysconf("SC_PAGE_SIZE"); cg = Path("/sys/fs/cgroup/memory.current"); mx = Path("/sys/fs/cgroup/memory.max")
    def go():
        top = 0.0
        while True:
            m = int(Path("/proc/self/statm").read_text().split()[1]) * pg / 1e9
            if abs(m - top) > step: top = m; print(f"MEM {m:.1f}G  box {int(cg.read_text()) / 1e9 if cg.exists() else 0:.1f}G of {mx.read_text().strip() if mx.exists() else '?'}  at {time.time() - t0:.0f}s", flush=True)
            time.sleep(.5)
    threading.Thread(target=go, daemon=True).start()


t0 = time.time(); np.random.seed(5)
if A.get("trace") and Path("/proc/self/statm").exists(): trace(A["trace"])
world.reset(); mod = importlib.import_module("shots." + A["shot"]); W, H = A.get("res", [1920, 1080])
shot = mod.build(A); print(f"BUILD {time.time() - t0:.1f}s  objects {len(bpy.data.objects)}  tris~{sum(len(m.polygons) for m in bpy.data.meshes)}  mem {peak():.1f}G", flush=True)
sc = world.render(W, H, A.get("spp", 128), A.get("thr", .02), **{**getattr(shot, "render", {}), **A.get("render", {})})
if A.get("crop"): r_ = sc.render; r_.use_border = r_.use_crop_to_border = True; r_.border_min_x, r_.border_max_x, r_.border_min_y, r_.border_max_y = A["crop"]          # 부분 확대 시험: 왼쪽, 오른쪽, 아래, 위 (0–1)
if A.get("save"): bpy.ops.wm.save_as_mainfile(filepath=str(OUT / f"{A['shot']}.blend"), compress=True)
for w in A.get("drop", ()):                                          # 시험용: 이름이 이것으로 시작하는 물체를 뺀다
    for o in [o for o in bpy.data.objects if o.name.startswith(w)]: bpy.data.objects.remove(o)
frames = A.get("frames") or list(range(shot.frames[0], shot.frames[1] + 1))
if A.get("range"): a, b, st = (list(A["range"]) + [1])[:3]; frames = list(range(a, b + 1, st))
k = math.ceil(len(frames) / N); mine = frames[I * k:(I + 1) * k]; print("FRAMES", mine, flush=True)
grade = {**getattr(shot, "grade", {}), **A.get("grade", {})}; tmp = Path("/tmp/lwt_frames"); shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(); done = []
sc.render.image_settings.media_type = "IMAGE"; sc.render.image_settings.file_format = "OPEN_EXR"; sc.render.image_settings.color_depth = "16"; sc.render.image_settings.exr_codec = "DWAA"; sc.render.image_settings.color_mode = "RGB"
for f in mine:
    t1 = time.time(); sc.frame_set(f)
    if hasattr(shot, "update"): shot.update(f)
    ex = (OUT if A.get("exr") else tmp) / f"{A['shot']}_{f:04d}.exr"; sc.render.filepath = str(ex); bpy.ops.render.render(write_still=True)
    a = pixels(ex)
    if hasattr(shot, "post"): a = shot.post(a, f)
    d = develop.develop(a, **{**grade, **(shot.grade_at(f) if hasattr(shot, "grade_at") else {})})
    if A.get("mode") == "anim": p = tmp / f"{f:04d}.png"; write(p, d, "uint16"); done.append(p)
    if A.get("mode") != "anim" or f == mine[0]: write(OUT / f"{A['shot']}{A.get('tag', '')}_{f:04d}.jpg", d)
    print(f"FRAME {f} {time.time() - t1:.1f}s mean {a.mean():.3f} max {a.max():.1f} mem {peak():.1f}G", flush=True)
if done: encode(done, OUT / f"{A['shot']}_{mine[0]:04d}.mp4"); print("ENCODED", (OUT / f"{A['shot']}_{mine[0]:04d}.mp4").stat().st_size)
print(f"DONE {time.time() - t0:.1f}s", flush=True)
