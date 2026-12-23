"""A moving full-figure shot of the fitter at the 107th-floor inspection bench."""
from pathlib import Path
from random import Random

import bpy
from mathutils import Vector

from photography import interpolate
from realism_construction import gate, solid, scanned_finish, task_light
from site_works import Parts


FIRST, LAST = 481, 570
DECK = 'Deck datum | above the 107th floor'
TITLE = '06 · 볼트를 조이는 철골공'
ASSETS = Path(__file__).resolve().parents[1] / 'assets' / 'worker_deck'


def retire_previous_performers(scene):
    legacy = set()
    for name in ('Erection crew | fitter', 'Erection crew | spotter'):
        person = bpy.data.objects[name]
        legacy.update([person, *person.children_recursive])
    legacy.update(ob for ob in scene.objects if ob.name.startswith(('Fitter |', 'Fitter 0 |', 'Fitter 1 |')))
    at = scene.frame_current
    paths = ('hide_render', 'hide_viewport')
    # Individual meshes have their own visibility keys, independent of their parents.
    # Sample both original neighbours before changing their action.
    limits = {}
    for frame in (FIRST - 1, LAST + 1):
        scene.frame_set(frame)
        limits[frame] = {ob: tuple(getattr(ob, p) for p in paths) for ob in legacy}
    for ob in legacy:
        for frame, values in ((FIRST-1, limits[FIRST-1][ob]), (FIRST,(True,True)),
                              (LAST,(True,True)), (LAST+1, limits[LAST+1][ob])):
            for prop, value in zip(paths, values):
                setattr(ob, prop, value)
                ob.keyframe_insert(prop, frame=frame)
    scene.frame_set(at)
    return legacy


def camera(scene, collection, deck):
    data = bpy.data.cameras.new('107F | wide-angle on the work deck')
    data.sensor_width = 36
    data.clip_start, data.clip_end = .045, 42000
    data.dof.use_dof = True
    data.dof.aperture_blades = 9
    data.dof.aperture_fstop = 5.6
    obj = bpy.data.objects.new(TITLE, data)
    collection.objects.link(obj)
    obj.parent = deck
    # Walk past the front end of the table. Both boots stay inside the gate as
    # the near hand describes its arc against the far arm and the deck rail.
    poses = (
        (481, (-4.01,1.02,1.44), (-2.04,1.55,.815), 23.0),
        (512, (-4.00,.93,1.47), (-2.04,1.55,.820), 23.3),
        (543, (-3.97,.81,1.51), (-2.055,1.55,.830), 23.6),
        (570, (-3.94,.70,1.55), (-2.065,1.54,.840), 23.8),
    )
    mark = next(m for m in scene.timeline_markers if m.frame == FIRST)
    for frame, eye, target, focal_length in poses:
        obj.location = eye
        obj.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z','Y').to_euler()
        data.lens = focal_length
        data.dof.focus_distance = (Vector((-2.11,1.52,1.14)) - Vector(eye)).length
        for prop in ('location', 'rotation_euler'):
            obj.keyframe_insert(prop,frame=frame)
        data.keyframe_insert('lens',frame=frame)
        data.dof.keyframe_insert('focus_distance',frame=frame)
    interpolate(obj)
    interpolate(data)
    mark.name, mark.camera = TITLE, obj
    return obj


def timber():
    mat = solid('split-grain scaffold board', (.16,.12,.087), .79)
    tree = mat.node_tree
    shader = tree.nodes.get('Principled BSDF')
    uv = tree.nodes.new('ShaderNodeUVMap')
    uv.uv_map = 'Sawn board faces'
    outputs = {}
    for channel in ('diff', 'disp', 'rough'):
        path = ASSETS / f'weathered_planks_{channel}_2k.jpg'
        image = bpy.data.images.load(str(path), check_existing=True)
        image.colorspace_settings.name = 'sRGB' if channel == 'diff' else 'Non-Color'
        image['Source'] = 'Dimitrios Savva and Dario Barresi · https://polyhaven.com/a/weathered_planks'
        image['Licence'] = 'CC0 1.0'
        image.pack()
        image.filepath = '//assets/worker_deck/' + path.name
        node = tree.nodes.new('ShaderNodeTexImage')
        node.image = image
        tree.links.new(uv.outputs['UV'], node.inputs['Vector'])
        outputs[channel] = node.outputs['Color']
    tree.links.new(outputs['diff'], shader.inputs['Base Color'])
    tree.links.new(outputs['rough'], shader.inputs['Roughness'])
    bump = tree.nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value = .0018
    bump.inputs['Strength'].default_value = .32
    tree.links.new(outputs['disp'], bump.inputs['Height'])
    tree.links.new(bump.outputs['Normal'], shader.inputs['Normal'])
    return mat


def landing(collection, deck):
    platform = bpy.data.objects['Temporary inspection landing | grate, toe board and braces']
    mesh = platform.data
    idx = next(i for i,m in enumerate(mesh.materials) if m.name == 'Tower | timber infill board')
    mesh.materials[idx] = timber()
    tabletop = solid('worn steel fitter bench',(.134,.12,.101),.60,.59)
    scanned_finish(tabletop,'rusty_metal_04',.92,(.060,.054,.046),(.180,.164,.132),
                   (.027,.43),(.38,.72),.00064,.95)
    table_slot = len(mesh.materials)
    mesh.materials.append(tabletop)
    table_faces = [p for p in mesh.polygons if abs(p.center.x+2.35)<.54
                   and abs(p.center.y-1.03)<.35 and .755<p.center.z<.833]
    # The upper plate and its four original legs share the landing mesh. Give
    # its six slab faces their own worn finish and a small lip above the legs.
    slab_faces = [p for p in table_faces if all(.755 < mesh.vertices[i].co.z < .834 for i in p.vertices)
                  and max(abs(mesh.vertices[i].co.x+2.35) for i in p.vertices)>.50]
    if len(slab_faces)!=6:
        raise ValueError(f'Expected six faces on the workbench top, got {len(slab_faces)}')
    for i in {i for p in slab_faces for i in p.vertices}:
        point=mesh.vertices[i].co
        point.x=-2.35+(point.x+2.35)*.946
        point.y=1.03+(point.y-1.03)*.855
    for p in slab_faces:
        p.material_index=table_slot
    mesh.update()
    uv = mesh.uv_layers.new(name='Sawn board faces')
    # Project a single uninterrupted grain strip along each individual plank.
    # Each U interval lies between neighbouring board joints in the source scan.
    grain = (.036,.214,.324,.444,.673)
    for poly in mesh.polygons:
        if poly.material_index != idx:
            continue
        board = min(4,max(0,round((poly.center.y - 1.35) / .31)))
        centre = 1.35 + board * .31
        for li in poly.loop_indices:
            x,y,z = mesh.vertices[mesh.loops[li].vertex_index].co
            if abs(poly.normal.x) > .8:
                u,v = grain[board]+(y-centre)*.20, .21 + (z-.01)*1.4
            else:
                u = grain[board] + ((y-centre) if abs(poly.normal.z)>.8 else (z-.012)) * .205
                v = (x+3.66) * .45 + board*.216
            uv.data[li].uv = (u,v)

    # The case has folded edges and catches. Spare deep sockets sit upright in
    # the shallow tray behind the working coupon, beneath the left end of the rail.
    tin = solid('scratched toolbox enamel', (.068,.116,.113), .55, .44)
    scanned_finish(tin,'rusty_metal_04',.32,(.043,.063,.058),(.16,.22,.183),(.04,.41),(.36,.75),.00018,.63)
    metal = bpy.data.materials['On site | ratchet satin chrome']
    dark = bpy.data.materials['On site | used black elastomer tool grip']
    q = Parts()
    # Tubular stretcher rails and a diagonal stiffen the open table frame.
    for y in (.78,1.28):
        q.box((-2.35,y,.725),(.875,.026,.049),tin)
    q.rod((-2.79,.79,.23),(-2.79,1.275,.663),.0105,metal,12)
    q.box((-3.27,1.61,.122),(.38,.192,.176),tin)
    q.box((-3.27,1.61,.209),(.391,.205,.016),tin)
    for x in (-3.392,-3.148):
        q.box((x,1.509,.186),(.027,.008,.043),metal)
        q.box((x,1.503,.187),(.015,.004,.021),dark)
    for x in (-3.32,-3.22):
        q.rod((x,1.61,.216),(x,1.61,.241),.005,metal)
    q.rod((-3.32,1.61,.241),(-3.22,1.61,.241),.009,dark,16)
    q.box((-2.70,.876,.840),(.204,.111,.007),tin)
    for x in (-2.80,-2.60):
        q.box((x,.876,.852),(.004,.111,.024),tin)
    for y in (.822,.93):
        q.box((-2.70,y,.852),(.202,.004,.024),tin)
    for j,x in enumerate((-2.757,-2.710,-2.659)):
        r = .013 + j*.0018
        top = .884 + j*.003
        q.rod((x,.876,.844),(x,.876,top),r,metal,24)
        q.rod((x,.876,top+.0001),(x,.876,top+.00025),r*.67,dark,6)
    rng = Random(107)
    for y in (1.35,1.66,1.97,2.28,2.59):
        for x in (-3.53,-1.50):
            head_y = y+rng.uniform(-.04,.035)
            q.rod((x,head_y,.03145),(x,head_y,.0322),.0053,metal,12)
    case = q.obj('107F | fastened boards, steel toolbox and deep sockets',collection,deck)
    edge = case.modifiers.new('Rolled edges and stamped corners','BEVEL')
    edge.width,edge.segments=.0015,2
    edge.harden_normals=True
    gate(case,FIRST,LAST)

    for name,eye,aim,size,power,color in (
        ('107F | open sky on collar and gloves',(-.56,.12,2.80),(-2.09,1.60,1.18),(2.4,1.7),58,(.82,.90,1.0)),
        ('107F | warm bounce from the return beam',(-3.81,2.63,2.40),(-2.12,1.63,1.08),(1.3,2.8),71,(1.0,.78,.56))):
        task_light(collection,deck,name,eye,aim,size,power,color)


def install_setting(scene):
    if bpy.data.collections.get('107F | Work on the upper deck'):
        raise RuntimeError('The full-figure pickup is already installed')
    previous_frame = scene.frame_current
    deck = bpy.data.objects[DECK]
    collection = bpy.data.collections.new('107F | Work on the upper deck')
    scene.collection.children.link(collection)
    retire_previous_performers(scene)
    camera(scene,collection,deck)
    landing(collection,deck)
    scene.frame_set(previous_frame)
    return collection, deck


def apply(scene):
    from worker_body import build as build_body
    from worker_wardrobe import build as fit_wardrobe

    previous = scene.frame_current
    install_setting(scene)
    worker = build_body(scene)
    for obj in worker['collection'].objects:
        if obj.type == 'MESH':
            gate(obj,FIRST,LAST)
    fit_wardrobe(scene,worker['body'],worker['armature'])
    scene.frame_set(previous)
    scene['107F camera pickup'] = 'Full figure, skinned hand-to-tool animation. Native frames 481–570, release frames 649–738.'
