"""Camera- and reflection-visible Seoul observatory projection for elevated takes.

The foreground site, tower, moving deck and nearby streets remain three-dimensional.
Eight observatory views are blended by azimuth in world coordinates.
A separate feathered coverage map reveals the matching 3D terrain beyond the photographs.
"""
from math import cos, radians, sin
from pathlib import Path
import json

import bpy

from photography import interpolate

ROOT = Path(__file__).resolve().parents[1]
OPTICS = ROOT / 'assets' / 'optics'
FIRST_LAST = ((306,378),(481,790),(1321,1488))


def load_image(name):
    filename = OPTICS/name
    image = bpy.data.images.load(str(filename), check_existing=True)
    if name.endswith('.png'):
        image.colorspace_settings.name = 'Non-Color'
    image['Photo sources'] = 'See packed text: Observatory photographs | credits and projection'
    image.pack()
    image.filepath = '//assets/optics/' + name
    return image


def city_material():
    m = bpy.data.materials.new('Location photograph | basin radiance')
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    nodes.clear()
    out = nodes.new('ShaderNodeOutputMaterial')
    tex = nodes.new('ShaderNodeUVMap')
    tex.uv_map='Seoul camera bearings'
    rgb = nodes.new('ShaderNodeTexImage')
    rgb.image = load_image('observatory-city.jpg')
    mask = nodes.new('ShaderNodeTexImage')
    mask.image = load_image('observatory-coverage.png')
    for image in (rgb,mask):
        image.extension='EXTEND'
        links.new(tex.outputs[0],image.inputs['Vector'])
    weight = nodes.new('ShaderNodeAttribute')
    weight.attribute_name = 'Depth transition'
    mul = nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    links.new(mask.outputs[0],mul.inputs[0])
    links.new(weight.outputs['Fac'],mul.inputs[1])
    # Retain a little aerial perspective between the exposed steel and
    # the occupied roofs, while keeping bridges and terrain readable.
    air = nodes.new('ShaderNodeMixRGB')
    air.inputs[0].default_value=.075
    air.inputs[2].default_value=(.32,.39,.45,1)
    links.new(rgb.outputs['Color'],air.inputs[1])
    illum = nodes.new('ShaderNodeEmission')
    illum.inputs['Strength'].default_value=1.14
    links.new(air.outputs['Color'],illum.inputs['Color'])
    mix = nodes.new('ShaderNodeMixShader')
    links.new(mul.outputs[0],mix.inputs[0])
    links.new(nodes.new('ShaderNodeBsdfTransparent').outputs[0],mix.inputs[1])
    links.new(illum.outputs[0],mix.inputs[2])
    links.new(mix.outputs[0],out.inputs['Surface'])
    return m


def skyline(collection, mat):
    # A camera-layer cyclorama beyond the steelwork, inside the distant OSM
    # proxy geometry. Its angular image tracks the camera, preserving one
    # riverbank and one ridge across a moving shot. Physical foreground
    # occlusion and parallax belong to the editable three-dimensional set.
    radius = 390
    vertices,uv,faces,alpha=[],[],[],[]
    bearing_steps = 240
    depth_levels = list(range(-39,14,2))
    for elevation in depth_levels:
        vertical = radians(elevation)
        for j in range(bearing_steps+1):
            bearing=radians(-180+360*j/bearing_steps)
            vertices.append((radius*cos(vertical)*sin(bearing),radius*cos(vertical)*cos(bearing),radius*sin(vertical)))
            uv.append((j/bearing_steps,(elevation+39)/52))
            alpha.append(1.)
    for row in range(len(depth_levels)-1):
        for j in range(bearing_steps):
            n=row*(bearing_steps+1)+j
            faces.append((n,n+1,n+bearing_steps+2,n+bearing_steps+1))
    name='Observatory | Han River basin and mountain skyline'
    data=bpy.data.meshes.new(name)
    data.from_pydata(vertices,[],faces)
    data.materials.append(mat)
    data.update()
    layer=data.uv_layers.new(name='Seoul camera bearings')
    layer.data.foreach_set('uv',[v for i in data.loops for v in uv[i.vertex_index]])
    attr=data.attributes.new('Depth transition','FLOAT','POINT')
    attr.data.foreach_set('value',alpha)
    obj=bpy.data.objects.new(name,data);collection.objects.link(obj)
    obj.visible_diffuse=False;obj.visible_transmission=True
    obj.visible_shadow=False;obj.visible_volume_scatter=False
    obj.visible_glossy=True
    # No transmission of light from the picture to the deck. Physical world
    # and sun still make the illumination, shadows and specular highlights.
    for f,state in ((1,True),(305,True),(306,False),(378,False),(379,True),(480,True),
                    (481,False),(790,False),(791,True),(1320,True),(1321,False),(1488,False),(1489,True),(1584,True)):
        for prop in ('hide_render','hide_viewport'):
            setattr(obj,prop,state);obj.keyframe_insert(prop,frame=f)
    return obj


def apply(scene):
    name='Photography | Seoul observatory perspectives'
    if bpy.data.collections.get(name):
        raise ValueError('Observatory camera coverage is already present')
    previous=scene.frame_current
    collection=bpy.data.collections.new(name)
    scene.collection.children.link(collection)
    material=city_material()
    cyc=skyline(collection,material)
    for first,last in FIRST_LAST:
        frames=set(range(first,last+1,12))|{first,last}
        for marker in scene.timeline_markers:
            if marker.camera and first<=marker.frame<=last:
                frames.update((marker.frame,max(first,marker.frame-1)))
        for frame in sorted(frames):
            scene.frame_set(frame)
            cyc.location=scene.camera.matrix_world.translation
            cyc.keyframe_insert('location',frame=frame)
    interpolate(cyc)
    scene.frame_set(previous)
    entry=bpy.data.texts.new('Observatory photographs | credits and projection')
    records=json.loads((ROOT/'assets/location_views/sources.json').read_text())
    extra=ROOT/'assets/location_views/southwest-source.json'
    if extra.exists():
        records['southwest']=json.loads(extra.read_text())
    entry.write('Licensed photographic elements. Projection, tonal adjustment and feathered coverage. Source images retain their indicated licences.\n')
    entry.write(json.dumps(records,ensure_ascii=False,indent=2))
    return collection
