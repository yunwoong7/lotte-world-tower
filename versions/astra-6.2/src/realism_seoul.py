"""Surveyed ground colour, photographed elevations and distance optics for Seoul."""
from math import cos, sin, tau
from pathlib import Path
from random import Random

import bpy
from mathutils import Vector

from cinematic_night_city import Nodes
from jamsil import Batch, cap, read_asset, shader
from photography import socket_keys
from realism_tree import apply as plant_trees

ASSETS = Path(__file__).resolve().parents[1]/'assets'/'photographic'


def plate(name):
    image=bpy.data.images.load(str(ASSETS/name),check_existing=True)
    if not image.packed_file:
        image.pack()
    return image


def world_uv(g):
    geometry=g.n('ShaderNodeNewGeometry')
    scale=g.n('ShaderNodeVectorMath',operation='MULTIPLY_ADD')
    g.set(scale.inputs[0],geometry.outputs['Position'])
    scale.inputs[1].default_value=(1/40960,1/40960,0)
    scale.inputs[2].default_value=(.5,.5,0)
    return scale.outputs['Vector'], geometry.outputs['Position']


def mapped_ground():
    aerial=plate('seoul-sentinel2-20170403.jpg')
    weights={
        'Jamsil | shaded urban ground and verge':.91,
        'Seoul | distant built and wooded floodplain':.93,
        'Seoul | hazed remote hills':.80,
    }
    for material in bpy.data.materials:
        amount=weights.get(material.name,.39 if material.name.startswith('Seokchon | grass ') else 0)
        if not amount:continue
        g=Nodes(material.node_tree);bs=material.node_tree.nodes['Principled BSDF']
        target=bs.inputs['Base Color']
        ground=target.links[0].from_socket if target.links else tuple(target.default_value)
        uv,pos=world_uv(g)
        photo=g.n('ShaderNodeTexImage',label='Copernicus Sentinel-2, Seoul, 3 April 2017')
        photo.image=aerial;photo.extension='EXTEND';g.set(photo.inputs[0],uv)
        # Reduce the baked shadows and blue atmospheric path radiance of a top-down photograph.
        corrected=g.n('ShaderNodeGamma');g.set(corrected.inputs['Color'],photo.outputs['Color'])
        corrected.inputs['Gamma'].default_value=1.10
        daylight=g.n('ShaderNodeValue',label='Historical survey colour during daylight')
        socket_keys(daylight.outputs[0],[(1,1),(790,1),(872,.38),(900,.15),(1152,.15),
                                          (1153,1),(1488,1),(1489,.15),(1584,.15)])
        xy=g.n('ShaderNodeVectorMath',operation='MULTIPLY');g.set(xy.inputs[0],pos)
        xy.inputs[1].default_value=(1,1,0)
        distance=g.n('ShaderNodeVectorMath',operation='LENGTH');g.set(distance.inputs[0],xy.outputs[0])
        mask=g.n('ShaderNodeMapRange');mask.clamp=True
        mask.inputs['From Min'].default_value=190;mask.inputs['From Max'].default_value=520
        g.set(mask.inputs[0],distance.outputs['Value'])
        fac=g.calc('MULTIPLY',g.calc('MULTIPLY',daylight.outputs[0],amount),mask.outputs[0])
        g.set(target,g.rgb('MIX',ground,corrected.outputs[0],fac))


def scaled_texture(g, image, coord, scale, label):
    transform=g.n('ShaderNodeVectorMath',operation='MULTIPLY',label='Physical projection in metres')
    g.set(transform.inputs[0],coord);transform.inputs[1].default_value=scale
    photo=g.n('ShaderNodeTexImage',label=label);photo.image=image
    photo.interpolation='Linear';g.set(photo.inputs[0],transform.outputs['Vector'])
    return photo.outputs['Color']


def facade_projection():
    ivory=plate('korean-residential.jpg');blue=plate('daechi-balconies.jpg')
    for name,office in (('Jamsil | subdivided office glazing and occupied rooms',True),
                        ('Jamsil | punched apartment windows and recessed rooms',False)):
        mat=bpy.data.materials[name];g=Nodes(mat.node_tree)
        bs=mat.node_tree.nodes['Principled BSDF']
        coords=g.n('ShaderNodeUVMap',uv_map='Facade metres').outputs['UV']
        a=scaled_texture(g,ivory,coords,(1/19.2,1/24.5,1),'Residential rails, sashes and curtains')
        b=scaled_texture(g,blue,coords,(1/12.2,1/33.6,1),'Daechi-dong glazed balconies')
        vcol=g.n('ShaderNodeVertexColor',layer_name='Block tint').outputs['Color']
        image=b if office else g.rgb('MIX',a,b,g.calc('GREATER_THAN',vcol,.235))
        toned=g.rgb('MULTIPLY',image,(.78,.79,.79,1) if office else (.91,.88,.82,1))
        base=bs.inputs['Base Color'].links[0].from_socket
        # The existing metre UVs run along each surveyed facade and deliberately reset on corners.
        g.set(bs.inputs['Base Color'],g.rgb('MIX',base,toned,.90))
        luminance=g.n('ShaderNodeRGBToBW');g.set(luminance.inputs[0],image)
        rough=g.n('ShaderNodeMapRange');rough.clamp=True;g.set(rough.inputs[0],luminance.outputs[0])
        for k,v in (('From Min',.045),('From Max',.48),('To Min',.15),('To Max',.76)):
            rough.inputs[k].default_value=v
        g.set(bs.inputs['Roughness'],rough.outputs[0])
        bs.inputs['Metallic'].default_value=.075
    # Distant blocks have no near-survey UVs. Project metrically along their faces.
    for mat in bpy.data.materials:
        if not mat.name.startswith('Seoul | receding city '):continue
        number=int(mat.name.rsplit(' ',1)[1]);g=Nodes(mat.node_tree);bs=mat.node_tree.nodes['Principled BSDF']
        geo=g.n('ShaderNodeNewGeometry');p=g.n('ShaderNodeSeparateXYZ');g.set(p.inputs[0],geo.outputs['Position'])
        norm=g.n('ShaderNodeSeparateXYZ');g.set(norm.inputs[0],geo.outputs['Normal'])
        horizontal=g.calc('ADD',g.calc('MULTIPLY',p.outputs['X'],norm.outputs['Y']),
                                  g.calc('MULTIPLY',p.outputs['Y'],g.calc('MULTIPLY',norm.outputs['X'],-1)))
        uv=g.combine(horizontal,p.outputs['Z'],0)
        image=scaled_texture(g,blue if number%3==0 else ivory,uv,(1/18,1/26,1),'Residential elevation on distant blocks')
        mask=g.calc('SUBTRACT',1,g.calc('ABSOLUTE',norm.outputs['Z']))
        old=bs.inputs['Base Color'].links[0].from_socket
        g.set(bs.inputs['Base Color'],g.rgb('MIX',old,image,g.calc('MULTIPLY',mask,.66)))


def distance_scattering():
    # A camera ray looking through several kilometres receives more scattered skylight.
    # Apply the analytic single-scatter term only to the corresponding scene radiance.
    group=bpy.data.node_groups.new('Seoul basin | daylight air transmission','ShaderNodeTree')
    group.interface.new_socket(name='Surface',in_out='INPUT',socket_type='NodeSocketShader')
    group.interface.new_socket(name='Film radiance',in_out='OUTPUT',socket_type='NodeSocketShader')
    g=Nodes(group);src=g.n('NodeGroupInput');dst=g.n('NodeGroupOutput')
    path=g.n('ShaderNodeLightPath');cam=g.n('ShaderNodeCameraData')
    depth=g.calc('MAXIMUM',0,g.calc('SUBTRACT',cam.outputs['View Distance'],120))
    transmission=g.calc('EXPONENT',g.calc('MULTIPLY',depth,-1/4900))
    gain=g.n('ShaderNodeValue',label='Visibility from the Han River basin')
    socket_keys(gain.outputs[0],[(1,.98),(790,.98),(841,.70),(900,0),(1152,0),(1153,.98),
                                  (1488,.98),(1489,0),(1584,0)])
    factor=g.calc('MULTIPLY',path.outputs['Is Camera Ray'],
                  g.calc('MULTIPLY',gain.outputs[0],g.calc('SUBTRACT',1,transmission)))
    inscatter=g.n('ShaderNodeEmission');inscatter.inputs['Color'].default_value=(.44,.53,.62,1)
    inscatter.inputs['Strength'].default_value=.88
    mix=g.n('ShaderNodeMixShader');g.set(mix.inputs[0],factor);g.set(mix.inputs[1],src.outputs[0])
    g.set(mix.inputs[2],inscatter.outputs[0]);g.set(dst.inputs[0],mix.outputs[0])
    for mat in bpy.data.materials:
        if not mat.use_nodes or not mat.name.startswith(('Jamsil |','Seokchon |','Seoul |','Podium |','Park |','Bark |','Petal |','Leaf |')):
            continue
        tree=mat.node_tree
        out=next((n for n in tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output),None)
        if out is None or not out.inputs['Surface'].links:continue
        source=out.inputs['Surface'].links[0].from_socket
        air=tree.nodes.new('ShaderNodeGroup');air.node_tree=group
        tree.links.new(source,air.inputs[0]);tree.links.new(air.outputs[0],out.inputs['Surface'])


def panel_coating():
    mat=bpy.data.materials['Tower | Reflective coated exterior lite'];tree=mat.node_tree;bs=tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value=(.070,.13,.144,1)
    bs.inputs['IOR'].default_value=1.52;bs.inputs['Metallic'].default_value=.13
    bs.inputs['Coat Weight'].default_value=.89;bs.inputs['Coat Roughness'].default_value=.035
    bs.inputs['Transmission Weight'].default_value=.38;bs.inputs['Roughness'].default_value=.077
    g=Nodes(tree);pos=g.n('ShaderNodeTexCoord').outputs['Object']
    broad=g.n('ShaderNodeTexNoise',label='Broad glazing deflection');g.set(broad.inputs['Vector'],pos)
    broad.inputs['Scale'].default_value=.68;broad.inputs['Detail'].default_value=1.3
    bump=g.n('ShaderNodeBump');g.set(bump.inputs['Height'],broad.outputs['Fac'])
    bump.inputs['Distance'].default_value=.014;bump.inputs['Strength'].default_value=.53
    g.set(bs.inputs['Normal'],bump.outputs['Normal']);g.set(bs.inputs['Coat Normal'],bump.outputs['Normal'])


def make_depot(collection):
    rng=Random(20703);data=read_asset('jamsil-osm.json.gz')
    dirt=shader('Site | disturbed dusty substrate',(.127,.102,.075),.90)[0]
    tan=shader('Site | ply and transport timber',(.22,.135,.069),.79)[0]
    alloy=shader('Site | grey corrugated field office',(.44,.442,.419),.56,.29)[0]
    blue=shader('Site | blue site roof',(.077,.156,.189),.63,.28)[0]
    tar=shader('Site | weathered tarp',(.043,.091,.090),.78)[0]
    steel=shader('Site | steel bundles',(.103,.077,.057),.65,.48)[0]
    pane=shader('Site | dark trailer window',(.035,.068,.079),.30,.25)[0]
    for oid,kind,h,stage,points in data['buildings']:
        if not stage:continue
        dirtmesh=Batch();cap(dirtmesh,points,.030,dirt)
        slab=dirtmesh.finish(collection,'Temporary work lot | '+str(oid));slab.hide_render=False
        dressing=Batch()
        # Real footprint, interpreted placement of the temporary prefab offices and stacking racks.
        if oid==357630219:
            pads=[(50,98,.05),(52,112,.05),(161,129,.22),(181,138,.22),(130,100,-.2),(80,125,.1)]
        else:
            pads=[(-82,-4,.62),(-89,7,.62),(-79,46,.59),(-74,64,.59),(-58,84,.50)]
        for j,(x,y,a) in enumerate(pads):
            ux,uy=cos(a),sin(a);nx,ny=-uy,ux
            if j < 3:
                for block in range(2):
                    xx=x+ux*6.65*block;yy=y+uy*6.65*block
                    dressing.box(xx,yy,.065,6.2,2.6,2.65,alloy,a)
                    dressing.box(xx,yy,2.72,6.46,2.85,.13,blue if j%2 else alloy,a)
                    for n in range(3):
                        z=-1.95+n*1.72
                        dressing.box(xx+ux*z-nx*1.32,yy+uy*z-ny*1.32,1.06,1.09,.045,.91,pane,a)
                    for n in range(18):
                        z=-2.84+n*.33
                        dressing.box(xx+ux*z+nx*1.32,yy+uy*z+ny*1.32,.11,.048,.031,2.51,alloy,a)
            else:
                for n in range(9):
                    xx,yy=x+nx*n*.52,y+ny*n*.52
                    dressing.box(xx,yy,.086,rng.uniform(5.6,8.5),.37,rng.uniform(.24,.65),steel if j%2 else tan,a)
                dressing.box(x+nx*4.4,y+ny*4.4,.072,5.5,2.4,.80,tar,a)
        equip=dressing.finish(collection,'Temporary site cabins and laydown stock | '+str(oid))
        for ob in (slab,equip):
            for attr in ('hide_render','hide_viewport'):
                for f,hidden in ((1,False),(311,False),(312,True)):
                    setattr(ob,attr,hidden);ob.keyframe_insert(attr,frame=f)


def apply(scene):
    coll=bpy.data.collections.new('Location photography | Seoul, spring survey and field details')
    scene.collection.children.link(coll)
    mapped_ground()
    facade_projection()
    plant_trees(scene,coll)
    make_depot(coll)
    distance_scattering()
    panel_coating()
    coll['Satellite scene']='Copernicus Sentinel-2A L1C, 52SCG, 2017-04-03; modified, 10 m ground colour.'
    coll['Facade plates']='Public-domain photographs by Gapo and Marcopolis, rectified and de-lit.'
