"""Cycles review and production rendering. Use with a packed .blend, locally or in a Blender MCP array."""
from pathlib import Path
import bpy,hashlib,json,os,time

started=time.perf_counter()
remote='INPUT_DIR' in globals()
p=PARAMS if remote else json.loads(os.environ.get('SEOUL_RENDER','{}'))
i=int(INDEX) if remote else int(p.get('index',0))
if p.get('indices') is not None:
    i=p['indices'][i]
base=Path(INPUT_DIR) if remote else Path(__file__).resolve().parent
out=Path(OUTPUT_DIR) if remote else Path(p.get('output', str(base/'build'/'review'))).resolve()
out.mkdir(parents=True,exist_ok=True)
source=next(base.glob('*.blend')) if remote else Path(p.get('blend',str(base/'Seoul 555.blend')))
if p.get('source_sha256'):
    with source.open('rb') as stream:
        actual_hash=hashlib.file_digest(stream,'sha256').hexdigest()
    if actual_hash!=p['source_sha256']:
        raise ValueError(f'The packed source does not match this render request: {actual_hash}')
bpy.ops.wm.open_mainfile(filepath=str(source))
s=next((sc for sc in bpy.data.scenes if sc.get('Film role')=='Native photography'),bpy.context.scene)
if bpy.context.window:bpy.context.window.scene=s
gpu='CPU'
if not p.get('cpu'):
    prefs=bpy.context.preferences.addons['cycles'].preferences
    for api in ('OPTIX','METAL','CUDA','HIP'):
        try:
            prefs.compute_device_type=api
            prefs.refresh_devices()
        except (RuntimeError,ValueError,TypeError):
            continue
        ds=[d for d in prefs.devices if d.type==api]
        if ds:
            for d in prefs.devices:d.use=d.type==api
            gpu=ds[0].name+' / '+api
            break
s.render.engine='CYCLES';s.cycles.device='GPU' if gpu!='CPU' else 'CPU'
if remote and gpu=='CPU':raise RuntimeError('The requested production render requires a Cycles GPU.')
s.cycles.samples=int(p.get('samples',s.cycles.samples));s.cycles.use_denoising=True
s.cycles.denoising_use_gpu=gpu!='CPU';s.cycles.denoising_prefilter=p.get('prefilter',s.cycles.denoising_prefilter)
s.cycles.adaptive_min_samples=int(p.get('min_samples',s.cycles.adaptive_min_samples))
s.cycles.adaptive_threshold=float(p.get('threshold',s.cycles.adaptive_threshold))
s.render.use_persistent_data=True;s.render.resolution_percentage=100
s.render.resolution_x,s.render.resolution_y=p.get('size',(3840,2160))
s.render.use_sequencer=False;s.render.fps=24
data=[]
if 'stills' in p:
    for f in p['stills']:
        s.frame_set(f)
        s.render.image_settings.media_type='IMAGE'
        s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
        s.render.image_settings.compression=15
        s.render.filepath=str(out/f'plate-{f:04d}.png')
        t=time.perf_counter();bpy.ops.render.render(write_still=True)
        data.append({'frame':f,'seconds':round(time.perf_counter()-t,3),'camera':s.camera.name})
else:
    a,b=p.get('ranges',[(s.frame_start,s.frame_end)])[i]
    s.frame_start=a;s.frame_end=b;s.frame_set(a)
    s.render.image_settings.media_type='VIDEO';s.render.image_settings.file_format='FFMPEG'
    s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264'
    s.render.ffmpeg.constant_rate_factor='PERC_LOSSLESS';s.render.ffmpeg.ffmpeg_preset='GOOD'
    s.render.ffmpeg.audio_codec='NONE';s.render.use_file_extension=False
    s.render.filepath=str(out/f'clip-{a:04d}-{b:04d}.mp4')
    t=time.perf_counter();bpy.ops.render.render(animation=True)
    data.append({'first':a,'last':b,'frames':b-a+1,'seconds':round(time.perf_counter()-t,3)})
record={'index':i,'device':gpu,'blender':bpy.app.version_string,'max_samples':s.cycles.samples,
        'min_samples':s.cycles.adaptive_min_samples,'noise_threshold':s.cycles.adaptive_threshold,
        'max_bounces':s.cycles.max_bounces,'denoise_prefilter':s.cycles.denoising_prefilter,
        'resolution':[s.render.resolution_x,s.render.resolution_y],'wall_seconds':round(time.perf_counter()-started,3),'frames':data}
if p.get('source_sha256'):record['source_sha256']=actual_hash
(out/f'timing-{i:03d}.json').write_text(json.dumps(record,indent=2)+'\n')
print('SEOUL_RENDER',json.dumps(record),flush=True)
