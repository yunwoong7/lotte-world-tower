"""Build an editable packed scene. Blender 5.2: blender -b --python-exit-code 1 -P build.py."""
from pathlib import Path
import bpy,os,sys,time,json
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'src'))
from photography import configure,cameras,atmosphere
from tower import build_tower
from site_works import build_site
from panel import build_panel
from jamsil import build_city
from finale import build_finale
from cinematic_city import build_cinematic_city
from cinematic_pour import build_cinematic_pour
from cinematic_deck import add_construction_steel, add_deck
from cinematic_light import build_cinematic_light, restore_residue
from cinematic_night_city import build_night_city
from cinematic_details import build_cinematic_details
from rise_sequence import source_scene as build_growth
from edition_sequence import geometry as finish_edition
from ascent_sequence import geometry as photograph_ascent, edit_scene as edit_ascent
from perimeter_support import apply as attach_perimeter_protection
from realism_construction import apply as photograph_construction
from realism_evening import apply as photograph_evening
from realism_seoul import apply as photograph_location
from realism_shell import apply as build_work_enclosure, street_cameras
from worker_shot import apply as photograph_fitter
from craft import apply as finish_location_and_site
t=time.perf_counter()
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.name='서울, 555미터 | Lotte World Tower'
configure(s)
atmosphere(s,root/'assets'/'kloppenheim_06_puresky_2k.hdr')
build_tower(s);build_panel(s);build_city(s);build_site(s);build_finale(s)
cameras(s)
build_cinematic_city(s)
add_construction_steel(s)
add_deck(s)
build_cinematic_light(s)
build_night_city(s)
build_cinematic_details(s)
build_cinematic_pour(s)
restore_residue(s)
photograph_construction(s)
photograph_evening(s)
photograph_location(s)
build_work_enclosure(s)
street_cameras(s)
photograph_fitter(s)
finish_location_and_site(s)
s.frame_start=1;s.frame_end=1584
s.cycles.samples=320;s.cycles.adaptive_min_samples=24;s.cycles.adaptive_threshold=.016
s.cycles.max_bounces=9;s.cycles.diffuse_bounces=3;s.cycles.glossy_bounces=5
s.cycles.transmission_bounces=6;s.cycles.volume_bounces=2;s.cycles.transparent_max_bounces=8
s.cycles.denoising_prefilter='ACCURATE'
s['Film role']='Native photography'
s['Coordinate system']='Origin at the tower base. +X east, +Y north. Metres. Crown tips 555m.'
s['Reconstruction']='Recorded milestones, contemporary skyline data, interpreted staging and simulated light spectacle; see research.'
build_growth(s)
finish_edition(s)
photograph_ascent(s)
attach_perimeter_protection(s)
edit=edit_ascent(s,os.environ.get('SEOUL_EDIT_WAV',str(root/'Seoul 555 - Documentary.wav')),
                 artwork=root/'assets/ascent_titles/film.json')
if bpy.context.screen:
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            a=area.spaces.active;a.region_3d.view_perspective='CAMERA';a.clip_end=38000
bpy.ops.file.pack_all()
bpy.context.preferences.filepaths.save_version=0
out_path=Path(os.environ.get('SEOUL_BLEND',str(root/'Seoul 555.blend'))).resolve()
out_path.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out_path),compress=True)
print('SEOUL_BUILD',json.dumps({'objects':len(s.objects),'faces':sum(len(m.polygons) for m in bpy.data.meshes),'seconds':round(time.perf_counter()-t,2),'blend':out_path.name}),flush=True)
