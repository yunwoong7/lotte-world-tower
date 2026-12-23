"""Daylight on the works, reflected evening light, and a moving lakeside epilogue."""
from math import cos, pi, sin, tau
from random import Random

import bpy
from mathutils import Vector

from photography import interpolate, lens, socket_keys
from tower import Mesh, mat


def graded_steel_and_concrete():
    # Mill scale and cast formwork have different sheens even when their
    # colours coincide. Physical dimensions of the noise are in local metres.
    for name, scale, low, high in (
        ('rolled steel',2.7,.27,.57), ('flange',17,.21,.49), ('primer',6,.48,.77),
        ('fresh concrete',.85,.64,.91), ('exposed slab edge',4,.61,.89),
    ):
        tree=bpy.data.materials['Tower | '+name].node_tree
        tex=tree.nodes.new('ShaderNodeTexCoord')
        noise=tree.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=scale
        noise.inputs['Detail'].default_value=3.0
        tree.links.new(tex.outputs['Object'],noise.inputs['Vector'])
        mapping=tree.nodes.new('ShaderNodeMapRange')
        mapping.inputs['To Min'].default_value=low;mapping.inputs['To Max'].default_value=high
        tree.links.new(noise.outputs['Fac'],mapping.inputs['Value'])
        tree.links.new(mapping.outputs['Result'],tree.nodes['Principled BSDF'].inputs['Roughness'])


def construction_daylight(scene):
    sun=scene.objects['West light over the lake']
    for f,ray,energy,tint in (
        (201,(-.78,-.40,.50),3.45,(1.,.84,.70)),
        (305,(-.78,-.44,.42),3.25,(1.,.83,.66)),
        (378,(-.74,-.57,.34),3.5,(1.,.81,.62)),
        (480,(-.77,-.50,.44),3.25,(1.,.84,.72)),
        (571,(-.77,-.49,.42),3.35,(1.,.82,.68)),
        (690,(-.72,-.44,.50),3.35,(1.,.87,.76)),
    ):
        sun.rotation_euler=Vector(ray).to_track_quat('Z','Y').to_euler()
        sun.keyframe_insert('rotation_euler',frame=f)
        sun.data.energy=energy;sun.data.keyframe_insert('energy',frame=f)
        sun.data.color=tint;sun.data.keyframe_insert('color',frame=f)
    interpolate(sun);interpolate(sun.data)


def area(coll,name,loc,aim,size,tint,keys,spread=None):
    lamp=bpy.data.lights.new(name,'AREA');lamp.shape='DISK';lamp.size=size;lamp.color=tint
    if spread is not None:lamp.spread=spread
    ob=bpy.data.objects.new(name,lamp);coll.objects.link(ob);ob.location=loc
    ob.rotation_euler=(Vector(aim)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    for f,power in keys:
        lamp.energy=power;lamp.keyframe_insert('energy',frame=f)
    interpolate(lamp)
    return lamp


def evening_lighting(scene,coll):
    # Large, dim sources make light travel across the glass and steel as the
    # visible lines change. Their different elevations protect the tower's seam.
    for j,(loc,aim,size,tint,cues) in enumerate((
        ((-82,-88,234),(0,0,219),49,(1.,.54,.28),
         [(907,0),(918,63000),(932,21000),(943,4600),(957,38000),(968,73000),(981,16000),
          (991,78000),(1007,31000),(1022,2500),(1034,41000),(1051,10000),(1066,84000),(1092,33000),(1132,1200)]),
        ((42,-74,472),(0,0,460),55,(1.,.72,.43),
         [(923,0),(938,50000),(950,99000),(964,18000),(976,67000),(988,13000),(1003,81000),
          (1016,20000),(1039,47000),(1055,26000),(1077,97000),(1098,44000),(1141,1400)]),
        ((-60,27,608),(0,0,526),68,(1.,.77,.55),
         [(1004,0),(1017,9800),(1035,32000),(1048,70000),(1065,140000),(1078,230000),
          (1093,170000),(1107,78000),(1127,23000),(1152,1500)]),
    )):
        area(coll,'Opening eve | light on glazing %02d'%j,loc,aim,size,tint,
             [(1,0),*cues,(1153,0),(1488,0),(1489,1100 if j==2 else 180),(1525,45),(1584,0)])
    # Continue the travel of both ripple frequencies after the original shot.
    water=bpy.data.materials['Seokchon | wind ripples, reflected skyline and light trails'].node_tree
    offset=next(n for n in water.nodes if n.type=='VECT_MATH' and n.operation=='ADD').inputs[1]
    socket_keys(offset,[(1489,(.54,3.20,0)),(1584,(.96,4.32,0))])
    surf=water.nodes['Principled BSDF']
    socket_keys(surf.inputs['Roughness'],[(1,.095),(810,.095),(901,.064),(1152,.064),(1153,.095),
                                           (1488,.095),(1489,.070),(1584,.070)])
    haze=bpy.data.materials['Evening air · warm suspended haze'].node_tree
    vol=haze.nodes.get('Principled Volume')
    if vol:
        gain=vol.inputs['Emission Strength'].links[0].from_node.inputs[1]
        socket_keys(gain,[(1,.00022),(930,.00022),(982,.00035),(1032,.00031),(1068,.00068),
                          (1085,.00087),(1107,.00053),(1138,.00028),(1152,.00017),(1153,0),
                          (1488,0),(1489,.00017),(1530,.00010),(1584,.00004)])
    for marker in list(scene.timeline_markers):
        if marker.frame==1009:scene.timeline_markers.remove(marker)
    lens(scene,coll,'12 · Gold above the west lake',[
        (1009,(-375,-552,23),(0,0,244),16.7,9),
        (1072,(-378.1,-553.6,24.8),(0,0,263),17.5,9),
        (1121,(-380.4,-554.4,25.6),(0,0,275),18.0,9.5),
        (1152,(-381.7,-555.1,25.8),(0,0,269),17.9,9.5),
    ])


def shoreline_tree(collection):
    bark=mat('lakeside cherry bark',(.111,.082,.057),.83,.08,(.034,.031,.027),4,.009)
    twig_mat=mat('lakeside twig tips',(.17,.089,.05),.75,.04,(.065,.044,.025),19,.001)
    bud_mat=mat('early spring leaf buds',(.36,.25,.18),.54,.07)
    rng=Random(407)
    wood=Mesh();buds=Mesh()
    def shoot(points,radii):
        for i,(a,b) in enumerate(zip(points,points[1:])):
            wood.bar(a,b,radii[i],bark if radii[i]>.028 else twig_mat,12,radii[i+1])
    left=Vector((-419.8,-545.5,-.16))
    crotch=Vector((-418.5,-544.7,5.35))
    shoot([left,(-419.95,-545.1,1.7),(-419.4,-545.4,3.29),crotch],[.175,.154,.121,.095])
    for k,(elbow,tip) in enumerate((
        ((-416.4,-542.8,6.43),(-411.2,-538.72,7.10)),
        ((-417.7,-542.4,6.72),(-414.18,-538.22,8.12)),
        ((-416.2,-544.0,7.03),(-412.5,-542.7,8.36)),
    )):
        elbow,tip=Vector(elbow),Vector(tip)
        inner=elbow.lerp(tip,.54)+Vector((-.44+.27*k,.56-.33*k,.42))
        shoot([crotch,elbow,inner,tip],[.079-.012*k,.056-.008*k,.030,.0067])
        for j in range(10):
            a=inner.lerp(tip,(j-4)/6) if j>4 else elbow.lerp(inner,j/5)
            b=a+Vector((rng.uniform(.22,.69),rng.uniform(-.81,1.02),rng.uniform(-.53,.67)))
            c=b+Vector((rng.uniform(.16,.52),rng.uniform(-.41,.45),rng.uniform(-.27,.39)))
            shoot([a,b,c],[.016,.009,.0028])
            for n in range(5):
                p=b.lerp(c,.09+.190*n)
                q=p+Vector((rng.uniform(-.085,.12),rng.uniform(-.105,.16),rng.uniform(.015,.16)))
                shoot([p,q],[.0036,.0014])
                d=Vector((.003,.002,.010))
                buds.bar(q-d,q,.0065,bud_mat,7,.0012)
    trunk=wood.object(collection,'Lake foreground | spring branches on the western bank',1489,1585)
    leaves=buds.object(collection,'Lake foreground | unopened buds',1489,1585)
    for obj in (trunk,leaves):
        for f,v in ((1489,0),(1514,.010),(1541,-.004),(1567,-.014),(1584,-.003)):
            obj.location.y=v;obj.keyframe_insert('location',frame=f)
    return left


def epilogue(scene,coll):
    shoreline_tree(coll)
    area(coll,'Park lamp | reflected amber on the bank',(-418,-547,4.2),(-412,-540,5),
         1.65,(1,.62,.36),[(1,0),(1488,0),(1489,35),(1584,35)])
    lens(scene,coll,'15 · The last reflections, Seokchon Lake',[
        (1489,(-412.4,-547.5,2.90),(1,0,247),17.5,2.2),
        (1522,(-412.55,-546.6,2.73),(1,0,227),17.8,2.4),
        (1556,(-412.65,-545.75,2.51),(1,0,207),18.0,2.5),
        (1584,(-412.7,-545.18,2.40),(1,0,198),18.15,2.6),
    ],clip=.075)
    scene.frame_end=1584


def optics(scene):
    comp=bpy.data.node_groups.new('Taking lens | restrained highlight diffusion','CompositorNodeTree')
    comp.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    layers=comp.nodes.new('CompositorNodeRLayers')
    glow=comp.nodes.new('CompositorNodeGlare')
    glow.inputs['Type'].default_value='Fog Glow'
    glow.inputs['Quality'].default_value='High'
    glow.inputs['Threshold'].default_value=1.80
    glow.inputs['Size'].default_value=.27
    socket_keys(glow.inputs['Strength'],[(1,.035),(795,.035),(901,.22),(1063,.35),
                                           (1118,.26),(1152,.14),(1153,.035),(1488,.035),(1489,.14)])
    group_out=comp.nodes.new('NodeGroupOutput')
    comp.links.new(layers.outputs['Image'],glow.inputs['Image'])
    comp.links.new(glow.outputs['Image'],group_out.inputs['Image'])
    scene.compositing_node_group=comp;scene.render.use_compositing=True


def restore_residue(scene):
    # The pickup cameras interrupt the source timeline between 1152 and 1489.
    # Resume the surviving cinders' actual shape animation on the next cut.
    scene.frame_set(1489)
    for ob in bpy.data.collections['Opening eve · light over Seokchon'].objects:
        keys=getattr(ob.data,'shape_keys',None)
        if keys is None:continue
        if ob.hide_render:continue
        value=keys.eval_time
        keys.eval_time=value;keys.keyframe_insert('eval_time',frame=1489)
        keys.eval_time=90.;keys.keyframe_insert('eval_time',frame=1504)
        for prop in ('hide_render','hide_viewport'):
            setattr(ob,prop,False);ob.keyframe_insert(prop,frame=1489)
            setattr(ob,prop,True);ob.keyframe_insert(prop,frame=1505)


def build_cinematic_light(scene):
    coll=bpy.data.collections.new('Cinematography | site, opening night and the lakeshore')
    scene.collection.children.link(coll)
    graded_steel_and_concrete()
    construction_daylight(scene)
    evening_lighting(scene,coll)
    epilogue(scene,coll)
    optics(scene)
