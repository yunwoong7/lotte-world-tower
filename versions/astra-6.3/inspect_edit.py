import bpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from programme import *
s=bpy.context.scene;st=s.sequence_editor.strips
seq=sorted([x for x in st if x.channel==1],key=lambda x:x.frame_start)
assert len(seq)==20 and len(bpy.data.scenes)==19
for i,(o,a,b) in enumerate(zip(seq,cuts,cuts[1:])):
    assert o.frame_start==a*24+1 and o.frame_final_end==b*24+1
    if o.type=='SCENE':
        assert o.scene.camera and o.scene.cycles.samples==(384 if scenes[i] in (3,9,14) else 256)
    else:assert Path(bpy.path.abspath(o.filepath)).exists()
assert next(x for x in st if x.type=='SOUND').sound.packed_file.data==(film/'Jamsil.wav').read_bytes()
for o in st:
    if o.type=='IMAGE':assert (Path(bpy.path.abspath(o.directory))/o.elements[0].filename).exists()
for sub in bpy.data.scenes:
    sub.render.resolution_percentage=20;sub.cycles.samples=4;sub.cycles.adaptive_min_samples=2
for f in [143,522,1127,1811,1921,2101,2153]:
    s.frame_set(f);s.render.filepath=str(root/f'work/vse{f}.png')
    bpy.ops.render.render(write_still=True)
print('Verified edit')
