"""Conform native Cycles scenes, two archive moves and programme-specific effects."""
import bpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from programme import *
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.name='00 • 잠실 2010–2017'
s.render.resolution_x=3840;s.render.resolution_y=2160;s.render.resolution_percentage=100;s.render.fps=24
s.frame_end=2184;s.view_settings.view_transform='Standard';s.render.engine='CYCLES'
ed=s.sequence_editor_create().strips
def alpha(o,keys):
    o.blend_type='ALPHA_OVER'
    for f,a in keys:
        o.blend_alpha=a;o.keyframe_insert(data_path='blend_alpha',frame=f)
for i,(a,b,name,k) in enumerate(zip(cuts,cuts[1:],chapters,scenes)):
    start=24*a+1;s.timeline_markers.new(name,frame=start)
    if k<18:
        path=next(work.glob(f'{k:02}-*.blend')).resolve()
        with bpy.data.libraries.load(str(path)) as (src,dst):dst.scenes=src.scenes[:]
        sub=dst.scenes[0];sub.frame_set(1)
        sub.name=f'{i+1:02} • {name}'
        strip=ed.new_scene(name,sub,1,start)
    else:
        strip=ed.new_movie(name,str((work/f'{k}.mp4').resolve()),1,start)
        strip.filepath=f'//work/{k}.mp4'
    assert strip.frame_final_end==b*24+1,(name,strip.frame_final_end)
    if k==0:alpha(strip,[(1,0),(18,1)])
    if k==17:alpha(strip,[(2155,1),(2184,0)])
for a,b,stamp in dates+[(85,91,'End')]:
    is_end=a==85;name='end.png' if is_end else f'date{a}.png'
    o=ed.new_image(stamp,str((stills/name).resolve()),3,a*24+1)
    o.directory='//archive/';o.frame_final_duration=(b-a)*24
    w,h,x,y=(1664,704,265,610) if is_end else (768,144,161,1856)
    o.transform.offset_x=x+w/2-1920;o.transform.offset_y=1080-y-h/2
    alpha(o,[(2041,0),(2065,1),(2155,1),(2184,0)] if is_end else [(24*a+1,0),(24*a+11,1),(24*b-11,1),(24*b,0)])
music=ed.new_sound('Construction • location and score',str((film/'Jamsil.wav').resolve()),2,1)
music.sound.pack();music.sound.filepath='//film/Jamsil.wav'
# Loaded plates are identical across sets. Keep one copy in the source file.
seen={}
for im in list(bpy.data.images):
    if im.packed_file:
        path=Path(im.filepath).name
        if path in seen:
            assert im.packed_file.data==seen[path].packed_file.data
            im.user_remap(seen[path]);bpy.data.images.remove(im)
        else:
            seen[path]=im
            im.filepath='//plates/'+path
bpy.context.preferences.filepaths.save_version=0
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Jamsil.blend'),relative_remap=False,compress=True)
print('ASSEMBLY',len(s.timeline_markers),len(bpy.data.scenes),sum(len(m.polygons) for m in bpy.data.meshes),len(seen))
