"""Glass, night exposure and original animated light/air/water studies for the native cameras."""
from math import atan2, cos, exp, pi, sin, tan, tau
from random import Random

import bpy
import numpy as np
from mathutils import Vector

from photography import interpolate, lens

NIGHT_KEYS=((1,0.),(791,0.),(836,.075),(864,.43),(884,.83),(900,1.),
            (1152,1.),(1153,0.),(1488,0.),(1489,1.),(1584,1.))


class Graph:
    def __init__(self,tree):self.tree=tree
    def node(self,kind,**settings):
        n=self.tree.nodes.new(kind)
        for k,v in settings.items():setattr(n,k,v)
        return n
    def put(self,dst,src):
        if isinstance(src,bpy.types.NodeSocket):self.tree.links.new(src,dst)
        else:dst.default_value=src
    def math(self,op,a,b=0):
        n=self.node('ShaderNodeMath',operation=op)
        self.put(n.inputs[0],a);self.put(n.inputs[1],b)
        return n.outputs[0]
    def color(self,op,a,b,fac=1.):
        n=self.node('ShaderNodeMixRGB',blend_type=op)
        self.put(n.inputs[0],fac);self.put(n.inputs[1],a);self.put(n.inputs[2],b)
        return n.outputs[0]
    def ramp(self,source,stops):
        n=self.node('ShaderNodeValToRGB');n.color_ramp.interpolation='EASE'
        for i,(at,col) in enumerate(stops):
            e=n.color_ramp.elements[i] if i<2 else n.color_ramp.elements.new(at)
            e.position=at;e.color=(*col,1.)
        self.put(n.inputs[0],source)
        return n.outputs[0]
    def noise(self,coords,scale,detail=2.6):
        n=self.node('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail
        self.put(n.inputs['Vector'],coords);return n.outputs['Fac']
    def attr(self,name):
        n=self.node('ShaderNodeAttribute',attribute_name=name)
        return n.outputs['Fac']
    def switch(self):
        n=self.node('ShaderNodeValue',label='Day to opening night')
        _key(n.outputs[0],NIGHT_KEYS);return n.outputs[0]


def _key(socket,values):
    for frame,value in values:
        socket.default_value=value;socket.keyframe_insert('default_value',frame=frame)


def _hide(ob,values):
    for f,hidden in values:
        for path in ('hide_render','hide_viewport'):
            setattr(ob,path,hidden);ob.keyframe_insert(path,frame=f)


def _motion(ob):
    interpolate(ob)
    for layer in ob.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    if fc.data_path in ('hide_viewport','hide_render'):
                        for k in fc.keyframe_points:k.interpolation='CONSTANT'


def _pane_data(scene):
    # Use a real floor and a real pane for each sample, keeping window light
    # aligned with the crown, spandrels and applied fins in reflection as well.
    for ob in scene.objects:
        if not ob.name.startswith('Curtain wall | L') or 'vision units' not in ob.name:continue
        level=int(ob.name.split(' | L')[1][:3]);me=ob.data
        occupancy=[];warm=[];screen=[];uv=[0.]*(len(me.loops)*2)
        for poly in me.polygons:
            c=poly.center
            # A pair of adjacent hotel rooms, or one larger office suite.
            az=(atan2(c.y,c.x)/tau+1.)%1.
            j=int(az*112);group_size=2 if 70<=level<103 else 3
            row_seed=907+level*617
            suite=Random(row_seed+(j//group_size)*261)
            whole=Random(6041+(level//3)*73+(j//10)*212)
            p=(.14 if level>70 else .20)+.17*whole.random()
            lit=suite.random()<p
            occupancy.append((.35+.58*suite.random()) if lit else .012*suite.random())
            warm.append(.20+.72*suite.random());screen.append(.10+.70*Random(row_seed+j*29).random())
            for t,li in enumerate(poly.loop_indices):
                u,v=((0.,0.),(1.,0.),(1.,1.),(0.,1.))[t%4]
                uv[li*2:li*2+2]=(u,v)
        for name,vals in (('Real room occupancy',occupancy),('Real room temperature',warm),('Real blind height',screen)):
            a=me.attributes.get(name) or me.attributes.new(name,'FLOAT','FACE')
            a.data.foreach_set('value',vals)
        layer=me.uv_layers.get('Room coordinates') or me.uv_layers.new(name='Room coordinates')
        layer.data.foreach_set('uv',uv);me.update()


def _glazing(scene):
    _pane_data(scene)
    for m in bpy.data.materials:
        if m.name.startswith('Tower | insulating glass'):
            i=int(m.name.rsplit(' ',1)[-1]);g=Graph(m.node_tree)
            p=m.node_tree.nodes.get('Principled BSDF')
            p.inputs['Base Color'].default_value=(.029+.002*i,.065+.003*i,.076+.003*i,1)
            p.inputs['Metallic'].default_value=.25;p.inputs['Roughness'].default_value=.092+.006*(i%3)
            p.inputs['Coat Weight'].default_value=.76;p.inputs['Coat Roughness'].default_value=.042
            p.inputs['IOR'].default_value=1.52;p.inputs['Specular IOR Level'].default_value=.74
            geo=g.node('ShaderNodeNewGeometry').outputs['Position']
            tex=g.node('ShaderNodeVectorMath',operation='MULTIPLY')
            g.put(tex.inputs[0],geo);tex.inputs[1].default_value=(.88,.88,.40)
            bump=g.node('ShaderNodeBump');bump.inputs['Distance'].default_value=.009;bump.inputs['Strength'].default_value=.32
            g.put(bump.inputs['Height'],g.noise(tex.outputs[0],.55,2));g.put(p.inputs['Normal'],bump.outputs[0])
            uv=g.node('ShaderNodeUVMap',uv_map='Room coordinates')
            xy=g.node('ShaderNodeSeparateXYZ');g.put(xy.inputs[0],uv.outputs[0]);u,v=xy.outputs['X'],xy.outputs['Y']
            occupancy=g.attr('Real room occupancy');temp=g.attr('Real room temperature');blind=g.attr('Real blind height')
            op=g.math
            lamp=g.ramp(temp,[(.05,(1.,.48,.24)),(.32,(.86,.64,.44)),(.63,(.65,.72,.68)),(.88,(.44,.62,.75))])
            lower=op('ADD',.04,op('MULTIPLY',.26,v))
            ceiling=op('MULTIPLY',op('GREATER_THAN',v,.78),op('LESS_THAN',v,.865))
            partition=op('ADD',.27,op('MULTIPLY',.73,op('GREATER_THAN',op('ABSOLUTE',op('SUBTRACT',u,blind)),.035)))
            curtain=op('ADD',.46,op('MULTIPLY',.54,op('LESS_THAN',u,op('ADD',blind,.18))))
            level=op('MULTIPLY',op('ADD',lower,op('MULTIPLY',ceiling,.60)),op('MULTIPLY',partition,curtain))
            intensity=op('MULTIPLY',op('MULTIPLY',occupancy,level),.65)
            normal=g.node('ShaderNodeNewGeometry').outputs['Normal']
            facing=g.node('ShaderNodeVectorMath',operation='DOT_PRODUCT')
            g.put(facing.inputs[0],normal);facing.inputs[1].default_value=(-.62,-.72,.0)
            sky=g.ramp(facing.outputs['Value'],[(0.,(.0032,.0055,.0090)),(.21,(.006,.012,.020)),
                         (.53,(.013,.022,.031)),(.82,(.020,.032,.043)),(1.,(.012,.021,.028))])
            dark_glass=g.color('ADD',sky,g.color('MULTIPLY',lamp,intensity))
            g.put(p.inputs['Emission Color'],dark_glass);g.put(p.inputs['Emission Strength'],g.switch())
        elif m.name.startswith('Tower | office vision'):
            g=Graph(m.node_tree);p=m.node_tree.nodes.get('Principled BSDF')
            out=next(n for n in m.node_tree.nodes if n.type=='OUTPUT_MATERIAL')
            mixing=g.node('ShaderNodeMixShader');g.put(mixing.inputs[0],g.switch())
            g.put(mixing.inputs[1],p.outputs[0]);g.put(mixing.inputs[2],g.node('ShaderNodeBsdfTransparent').outputs[0])
            g.put(out.inputs['Surface'],mixing.outputs[0])
    for suffix,factor in (('fritted silver edge',.022),('powder-coated aluminium',.028),('seam edge light',.22),
                          ('lantern anodised screen',.20)):
        m=bpy.data.materials.get('Tower | '+suffix)
        if not m:continue
        g=Graph(m.node_tree);p=m.node_tree.nodes.get('Principled BSDF')
        # Retime the original animated intensity by passing its exact key values into a new socket.
        src=g.node('ShaderNodeValue');raw=src.outputs[0];old=p.inputs['Emission Strength']
        curves=m.node_tree.animation_data.action if m.node_tree.animation_data else None
        fc=None
        if curves:
            for ly in curves.layers:
                for st in ly.strips:
                    for bag in st.channelbags:
                        fc=next((v for v in bag.fcurves if v.data_path==old.path_from_id('default_value')),fc)
        if fc:
            _key(raw,[(int(k.co.x),k.co.y) for k in fc.keyframe_points])
        else:raw.default_value=old.default_value
        g.put(old,g.math('MULTIPLY',raw,factor))
        p.inputs['Roughness'].default_value=.39 if 'lantern' not in suffix else .32
        p.inputs['Metallic'].default_value=.76
    for name,power in (('Seokchon evening | plaster',.12),('Seokchon evening | shadow plaster',.27),
                       ('Seokchon evening | stone',.24),('Seokchon evening | blue zinc',.17),
                       ('Seokchon evening | slate',.18),('Seokchon evening | cool fascia',.46),
                       ('Seokchon evening | warm fascia',.55),('Seokchon evening | ivory fascia',.36),
                       ('Seokchon evening | wet granite',.25),('Seokchon evening | grey granite',.24),
                       ('Seokchon evening | smoky granite',.25)):
        m=bpy.data.materials.get(name)
        if m:
            bs=m.node_tree.nodes.get('Principled BSDF')
            bs.inputs['Emission Strength'].default_value*=power
    for kind,gain in (('gold inside',.63),('linen inside',.55),('cool inside',.53),('shop ceiling',.61)):
        m=bpy.data.materials.get('Seokchon evening | '+kind)
        if not m:continue
        g=Graph(m.node_tree);p=m.node_tree.nodes.get('Principled BSDF')
        pos=g.node('ShaderNodeNewGeometry').outputs['Position']
        scale=g.node('ShaderNodeVectorMath',operation='MULTIPLY');scale.inputs[1].default_value=(.072,.070,.23);g.put(scale.inputs[0],pos)
        floor=g.node('ShaderNodeVectorMath',operation='FLOOR');g.put(floor.inputs[0],scale.outputs[0])
        n=g.node('ShaderNodeTexWhiteNoise');g.put(n.inputs['Vector'],floor.outputs[0])
        occup=g.ramp(n.outputs['Value'],[(.12,(.065,)*3),(.35,(.19,)*3),(.55,(.55,)*3),(.82,(.93,)*3)])
        p.inputs['Roughness'].default_value=.31
        g.put(p.inputs['Emission Strength'],g.math('MULTIPLY',occup,p.inputs['Emission Strength'].default_value*gain))
    # Distant windows recede into cooler air and lose contrast rather than
    # becoming chalky strips of the same brightness in every apartment block.
    for name,factor in (('Jamsil | subdivided office glazing and occupied rooms',.38),
                        ('Jamsil | punched apartment windows and recessed rooms',.39)):
        m=bpy.data.materials.get(name)
        if not m:continue
        g=Graph(m.node_tree);p=next(n for n in m.node_tree.nodes if n.label=='Night street elevation')
        lit=p.inputs['Emission Color'].links[0].from_socket
        ray=g.node('ShaderNodeLightPath').outputs['Ray Length']
        dist=g.node('ShaderNodeMapRange');dist.clamp=True
        dist.inputs['From Min'].default_value=180;dist.inputs['From Max'].default_value=2600
        dist.inputs['To Min'].default_value=.012;dist.inputs['To Max'].default_value=.26
        g.put(dist.inputs[0],ray)
        haze=g.color('MIX',g.color('MULTIPLY',lit,(factor,factor,factor,1)),(.018,.022,.026,1),dist.outputs[0])
        g.put(p.inputs['Emission Color'],haze)


def _water(scene):
    tree=bpy.data.materials['Seokchon | wind ripples, reflected skyline and light trails'].node_tree
    g=Graph(tree);p=tree.nodes['Principled BSDF'];night=g.switch()
    p.inputs['Metallic'].default_value=.015;p.inputs['IOR'].default_value=1.333
    p.inputs['Coat Weight'].default_value=.08;p.inputs['Coat Roughness'].default_value=.05
    pos=g.node('ShaderNodeNewGeometry').outputs['Position']
    drift=g.node('ShaderNodeVectorMath',operation='ADD');g.put(drift.inputs[0],pos)
    _key(drift.inputs[1],[(1,(0,0,0)),(844,(2.31,1.34,0)),(1152,(3.79,2.64,0)),
                         (1153,(0,0,0)),(1488,(0,0,0)),(1489,(3.79,2.64,0)),(1584,(4.28,2.93,0))])
    mapped=g.node('ShaderNodeVectorMath',operation='MULTIPLY');g.put(mapped.inputs[0],drift.outputs[0]);mapped.inputs[1].default_value=(.38,1.31,.50)
    waves=g.node('ShaderNodeTexWave');waves.wave_type='BANDS';waves.bands_direction='DIAGONAL'
    waves.inputs['Scale'].default_value=.97;waves.inputs['Distortion'].default_value=3.9
    waves.inputs['Detail Scale'].default_value=.53;waves.inputs['Detail'].default_value=2.4
    g.put(waves.inputs['Vector'],mapped.outputs[0])
    crest=g.node('ShaderNodeBump');crest.inputs['Distance'].default_value=.022;crest.inputs['Strength'].default_value=.55
    g.put(crest.inputs['Height'],waves.outputs['Fac'])
    capmap=g.node('ShaderNodeVectorMath',operation='MULTIPLY');g.put(capmap.inputs[0],drift.outputs[0]);capmap.inputs[1].default_value=(2.2,.76,.6)
    small=g.node('ShaderNodeBump');small.inputs['Distance'].default_value=.011;small.inputs['Strength'].default_value=.46
    g.put(small.inputs['Height'],g.noise(capmap.outputs[0],2.08,2.2));g.put(small.inputs['Normal'],crest.outputs[0])
    prev=p.inputs['Normal'].links[0].from_socket
    normals=g.node('ShaderNodeMixRGB');g.put(normals.inputs[0],night);g.put(normals.inputs[1],prev);g.put(normals.inputs[2],small.outputs[0]);g.put(p.inputs['Normal'],normals.outputs[0])
    winds=g.noise(mapped.outputs[0],.10,2.3)
    rough=g.node('ShaderNodeMapRange');rough.inputs['To Min'].default_value=.030;rough.inputs['To Max'].default_value=.080;g.put(rough.inputs[0],winds)
    mix=g.color('MIX',(.093,.093,.093,1),rough.outputs[0],night);g.put(p.inputs['Roughness'],mix)
    old=p.inputs['Base Color'].links[0].from_socket
    g.put(p.inputs['Base Color'],g.color('MIX',old,(.0027,.0087,.0105,1),night))


def _air_and_lens(scene):
    world=scene.world.node_tree
    ramp=next(n for n in world.nodes if n.type=='VALTORGB')
    colors=[(.041,.039,.042),(.022,.024,.031),(.006,.009,.015),(.0018,.0031,.007)]
    for e,c in zip(sorted(ramp.color_ramp.elements,key=lambda e:e.position),colors):e.color=(*c,1)
    # The unlit sides of the glass still return part of the city light dome.
    # Two broad, geographically oriented lobes are seen only in glossy rays;
    # they do not turn the photographed sky or the room interiors into emitters.
    night_world=next(n for n in world.nodes if n.type=='BACKGROUND' and n.inputs[0].links and n.inputs[0].links[0].from_node==ramp)
    g=Graph(world);coord=next(n for n in world.nodes if n.type=='TEX_COORD').outputs['Generated']
    sky=ramp.outputs['Color']
    for aim,c in (((-.87,-.47,.10),(.17,.118,.077,1)),((.63,.72,.23),(.067,.119,.174,1))):
        dot=g.node('ShaderNodeVectorMath',operation='DOT_PRODUCT');g.put(dot.inputs[0],coord);dot.inputs[1].default_value=aim
        soft=g.math('POWER',g.math('MAXIMUM',dot.outputs['Value'],0.),5.2)
        sky=g.color('ADD',sky,g.color('MULTIPLY',c,soft))
    g.put(night_world.inputs[0],g.color('MIX',ramp.outputs[0],sky,g.node('ShaderNodeLightPath').outputs['Is Glossy Ray']))
    comp=scene.compositing_node_group
    if comp:
        glare=next((n for n in comp.nodes if n.type=='GLARE'),None)
        if glare:
            _key(glare.inputs['Strength'],[(1,.030),(790,.030),(900,.11),(968,.19),(1015,.15),
                                         (1075,.26),(1099,.23),(1152,.14),(1153,.03),(1488,.03),(1489,.14),(1584,.09)])
            glare.inputs['Threshold'].default_value=1.45
    coll=bpy.data.collections.new('Photography | east lake portrait, west bank and city-glass reflections')
    scene.collection.children.link(coll)
    for marker in list(scene.timeline_markers):
        if marker.frame in (901,1009,1489):scene.timeline_markers.remove(marker)
    east=lens(scene,coll,'11 · Rising light on the east elevation',[
        (901,(251,-203,24),(1,0,283),23.2,8),
        (955,(253,-205,24),(0,0,303),24.1,8),
        (1008,(256,-208,25),(0,0,329),24.9,8)])
    west=lens(scene,coll,'12 · Downwind of the gold crown',[
        (1009,(-375.,-553.,23.),(1.,0,260),19.5,8),
        (1068,(-379,-556.,24.7),(-1.,0,292),19.7,8.5),
        (1122,(-383,-558.,25.0),(-2.,0,301),20.0,8.5),
        (1152,(-384,-559.,25.2),(-2.,0,284),20.0,8.5)])
    # Just out over the water at the southern edge of the west lake.
    # The line of sight crosses open water to the tower, avoiding the dense
    # amusement roofs in the line of the previous west-corner camera.
    coda=lens(scene,coll,'15 · The lights from the south bank',[
        (1489,(-62.6,-477.62,1.84),(-29,0,208),15.9,4.8),
        (1537,(-62.23,-477.85,1.69),(-30,0,184),15.28,4.8),
        (1584,(-61.77,-478.03,1.52),(-31,0,165),14.8,5.)],clip=.08)
    _rise(scene,east,(901,1008),.55)
    _rise(scene,west,(1009,1152),.70)
    _rise(scene,coda,(1489,1584),.94)
    return coll


def _rise(scene,camera,interval,amount):
    # Perspective-control lens. Match the original sensor positions of the
    # tower base and crown with a less tilted image plane and optical rise.
    # Tall buildings at the edges now remain close to vertical.
    a,b=interval;initial=scene.frame_current;poses=[]
    native=set()
    for anim in (camera.animation_data,camera.data.animation_data):
        for layer in anim.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:native.update(int(k.co.x) for k in curve.keyframe_points)
    for f in sorted(set(range(a,b+1,4))|{b}|{x for x in native if a<=x<=b}):
        scene.frame_set(f)
        direction=camera.matrix_world.to_quaternion()@Vector((0,0,-1))
        horizontal=Vector((direction.x,direction.y,0)).normalized()
        theta=atan2(direction.z,(direction.x**2+direction.y**2)**.5)
        d=-Vector((camera.location.x,camera.location.y,0)).dot(horizontal)
        t0=atan2(-camera.location.z,d);t1=atan2(555-camera.location.z,d)
        level=(1-amount)*theta;mm=camera.data.lens
        f2=mm*(tan(t1-theta)-tan(t0-theta))/(tan(t1-level)-tan(t0-level))
        rise=(f2*tan(t0-level)-mm*tan(t0-theta))/36.
        aim=horizontal*cos(level)+Vector((0,0,sin(level)))
        poses.append((f,aim.to_track_quat('-Z','Y').to_euler(),f2,rise))
    for f,rot,mm,rise in poses:
        camera.rotation_euler=rot;camera.keyframe_insert('rotation_euler',frame=f)
        camera.data.lens=mm;camera.data.keyframe_insert('lens',frame=f)
        camera.data.shift_y=rise;camera.data.keyframe_insert('shift_y',frame=f)
    interpolate(camera);interpolate(camera.data);scene.frame_set(initial)

def _tint_existing(scene):
    group=bpy.data.collections['Opening eve · light over Seokchon']
    used=set()
    for ob in group.objects:
        name=ob.name
        if not (name.startswith('Façade lights') or name.startswith('Ascending strokes') or name.startswith('Aerial lights')):continue
        begin=ob.get('Light cue (first frame)')
        if begin is None:continue
        action=ob.data.shape_keys.animation_data.action
        ends=[k.co.x for layer in action.layers for strip in layer.strips for bag in strip.channelbags
              for fc in bag.fcurves if fc.data_path=='eval_time' for k in fc.keyframe_points
              if abs(k.co.y-90.)<.01 and begin+20<k.co.x<begin+120]
        duration=round(min(ends)-begin) if ends else 75
        rng=Random(int(begin)*1889+29)
        peak=rng.uniform(.68,1.9)
        for f,color in ((begin,(.61,.22,.035,0.08)),(begin+duration*.13,(1.,.92,.71,peak*.80)),
                        (begin+duration*.30,(1.,.91,.74,peak)),(begin+duration*.51,(1.,.71,.41,peak*.68)),
                        (begin+duration*.77,(1.,.51,.24,peak*.42)),(begin+duration*.99,(.85,.31,.085,peak*.11))):
            ob.color=color;ob.keyframe_insert('color',frame=f)
        if name.startswith('Façade lights') or name.startswith('Aerial lights'):
            # Deform the late geometry, in world metres, to let different
            # streaks settle and move downwind. No light shares a flat plane.
            from finale import tower_radius
            blocks=ob.data.shape_keys.key_blocks
            if len(blocks)>1:
                base=blocks[len(blocks)//2].data
                zmean=sum(v.co.z for v in base)/len(base)
                wander=rng.uniform(-13.,15.);drop=rng.uniform(15.,58.)
                for k in range(2,len(blocks)):
                    sk=blocks[k];age=k/(len(blocks)-1)
                    if age<.27:continue
                    coords=np.empty(3*len(sk.data),dtype=np.float32);sk.data.foreach_get('co',coords)
                    xyz=coords.reshape((-1,3));radial=np.hypot(xyz[:,0],xyz[:,1])
                    factor=np.clip((radial-tower_radius(zmean)+2)/88.,0.,1.3)
                    if name.startswith('Aerial lights'):factor=.40+np.minimum(.8,radial/135.)
                    xyz[:,0]+=wander*factor*(age**2.2)
                    xyz[:,1]+=7.3*factor*(age**1.9)
                    xyz[:,2]-=drop*factor*max(0,(age-.27)/.73)**1.6
                    sk.data.foreach_set('co',coords)
        for m in ob.data.materials:used.add(m)
    for mat in used:
        g=Graph(mat.node_tree)
        emission=next(n for n in mat.node_tree.nodes if n.type=='EMISSION')
        obj=g.node('ShaderNodeObjectInfo')
        base=tuple(emission.inputs['Color'].default_value)
        factor=emission.inputs['Strength'].default_value
        g.put(emission.inputs['Color'],g.color('MULTIPLY',base,obj.outputs['Color']))
        g.put(emission.inputs['Strength'],g.math('MULTIPLY',g.math('MULTIPLY',obj.outputs['Alpha'],factor*1.3),_combustion(g)))


def _combustion(g):
    coords=g.node('ShaderNodeNewGeometry').outputs['Position']
    noise=g.node('ShaderNodeTexNoise');noise.noise_dimensions='4D'
    g.put(noise.inputs['Vector'],coords);noise.inputs['Scale'].default_value=.89
    noise.inputs['Detail'].default_value=2.
    _key(noise.inputs['W'],[(901,0.),(1152,8.04),(1489,8.04),(1536,8.82),(1584,9.05)])
    return g.ramp(noise.outputs['Fac'],[(.31,(.04,)*3),(.44,(.12,)*3),(.54,(.73,)*3),(.68,(1.,)*3)])


def _stroke_material():
    m=bpy.data.materials.new('Photography | incandescent and cooling drawn streaks')
    m.use_nodes=True;tree=m.node_tree;tree.nodes.clear()
    g=Graph(tree);obj=g.node('ShaderNodeObjectInfo');e=g.node('ShaderNodeEmission')
    g.put(e.inputs['Color'],obj.outputs['Color'])
    g.put(e.inputs['Strength'],g.math('MULTIPLY',g.math('MULTIPLY',obj.outputs['Alpha'],21.),_combustion(g)))
    out=g.node('ShaderNodeOutputMaterial');g.put(out.inputs['Surface'],e.outputs[0])
    if hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
    return m


def _streaks(collection,material,rng,name,birth,duration,paths,tint,power):
    data=bpy.data.curves.new(name,'CURVE');data.dimensions='3D'
    data.resolution_u=1;data.bevel_resolution=1;data.bevel_depth=1.;data.materials.append(material)
    for coords,diameter in paths:
        if len(coords)<2:continue
        spl=data.splines.new('POLY');spl.points.add(len(coords)-1)
        for i,(p,co) in enumerate(zip(spl.points,coords)):
            u=i/(len(coords)-1);p.co=(*co,1)
            # A continuous trail begins thin, carries a core, and tapers at its tip.
            p.radius=diameter*(.21+.84*sin(pi*(.06+.83*u))**.70)*(.73+.27*rng.random())
    o=bpy.data.objects.new(name,data);collection.objects.link(o)
    o.visible_shadow=False;o.visible_diffuse=False
    for f,end,start in ((birth,0.,0.),(birth+duration*.13,.28,0.),(birth+duration*.33,.66,.05),
                        (birth+duration*.58,.93,.20),(birth+duration*.76,1.,.49),(birth+duration,1.,1.)):
        data.bevel_factor_end=end;data.keyframe_insert('bevel_factor_end',frame=f)
        data.bevel_factor_start=start;data.keyframe_insert('bevel_factor_start',frame=f)
    for f,fac,k in ((birth,.27,.19),(birth+duration*.14,1.0,1.),(birth+duration*.36,.91,.84),
                    (birth+duration*.61,.7,.53),(birth+duration*.83,.40,.24),(birth+duration,.16,.03)):
        # Cooler cores at peak, copper embers a moment later.
        o.color=(tint[0],tint[1]*fac,tint[2]*fac*fac,k*power)
        o.keyframe_insert('color',frame=f)
    _hide(o,[(1,True),(birth-1,True),(birth,False),(birth+duration+1,True)])
    interpolate(data);_motion(o)
    _cinders(collection,material,rng,name,birth,duration,paths,tint,power)
    return o


def _cinders(collection,material,r,name,birth,duration,paths,tint,power):
    # A dispersed skirt of separate glints, with different offsets and tails
    # from the underlying curves. The last visible phase is small deep embers.
    verts=[];aged=[];faces=[]
    for coords,weight in paths:
        for i in range(r.randint(8,23)):
            u=r.uniform(.05,.99)*(len(coords)-1)
            j=int(u);a=Vector(coords[j]);b=Vector(coords[min(j+1,len(coords)-1)])
            iota=u-j
            pt=a.lerp(b,iota)
            dx=r.gauss(0,.7+2.2*iota);dy=r.gauss(0,1.0+2.0*iota);dz=r.gauss(0,1.1+1.8*iota)
            p=pt+Vector((dx,dy,dz))
            reach=r.uniform(.26,1.70);wide=r.uniform(.075,.23)
            d=(b-a).normalized()*reach+Vector((.03,0,-.21*r.random()))
            axis=d.orthogonal().normalized()*wide
            side=d.normalized().cross(axis)
            off=len(verts)
            drift=Vector((3.1+.15*dx,1.92,-r.uniform(2.3,5.8)))
            for v in (axis,side,-axis,-side,d):
                verts.append(tuple(p+v))
                aged.append(tuple(p+drift+v*.38))
            faces.extend((off+n,off+(n+1)%4,off+4) for n in range(4))
    me=bpy.data.meshes.new(name+' embers');me.from_pydata(verts,[],faces);me.materials.append(material)
    o=bpy.data.objects.new(name+' : loose cinders',me);collection.objects.link(o)
    o.visible_shadow=False;o.visible_diffuse=False
    o.shape_key_add(name='Bright');key=o.shape_key_add(name='Settling')
    key.data.foreach_set('co',np.asarray(aged,dtype=np.float32).ravel())
    start=birth+int(duration*.39);end=min(1152,birth+int(duration*1.17))
    for f,v,intensity,green,blue in ((start,0.,.16,.75,.46),(start+6,.08,.94,.87,.54),
                                     (start+16,.28,.82,.65,.33),(end-4,.94,.19,.3,.07),(end,1.,.055,.18,.042)):
        key.value=v;key.keyframe_insert('value',frame=f)
        o.color=(1.,green,blue,intensity*power*1.15);o.keyframe_insert('color',frame=f)
    _hide(o,[(1,True),(start-1,True),(start,False),(end+1,True)])


def _trails(collection):
    from finale import tower_radius
    m=_stroke_material();r=Random(4192017)
    for index,(birth,z,life) in enumerate(((914,147,47),(923,245,54),(931,359,58),(938,445,62),
        (947,510,61),(955,188,63),(964,302,68),(972,405,72),(981,489,65),(997,507,69),
        (1018,296,74),(1027,373,78),(1038,460,80),(1050,507,80),(1063,279,75),
        (1070,389,73),(1077,477,69))):
        for side in (-1,1):
            # A slightly different axis and drift per group; the far side remains in depth.
            az=.91+(1.17 if index in (8,9,12,14,16) else 0.)+r.uniform(-.15,.16)+(0 if side==1 else pi)
            paths=[]
            for j in range(r.randrange(11,21)):
                theta=az+r.uniform(-.31,.28);z0=z+r.uniform(-7.2,8.5)
                rad=tower_radius(z0)+r.uniform(-1.5,.8);reach=r.uniform(24,75)
                sag=r.uniform(41,117);lift=r.uniform(12,33);phase=r.uniform(0,tau)
                start=r.uniform(.10,.48);end=r.uniform(.73,1.)
                for part in range(2 if j%3==0 else 1):
                    pts=[]
                    a=(start if not part else end-.14)
                    b=(end if j%3 or part else end-.19)
                    for q in range(14):
                        u=a+(b-a)*q/13
                        radius=rad+reach*(1-exp(-2.15*u))+.69*sin(8*u+phase)
                        x=radius*cos(theta)+8*u*u+.62*sin(19*u+phase)*u
                        y=radius*sin(theta)+4*u*u+.42*cos(13*u+phase)
                        h=z0+lift*sin(pi*.88*u)-sag*u*u+.44*sin(27*u+phase)*u*u
                        pts.append((x,y,h))
                    paths.append((pts,r.uniform(.055,.125)))
            _streaks(collection,m,r,'Falling light | bank %02d %s'%(index,'A' if side>0 else 'B'),
                     birth+r.randint(0,4),life+r.randrange(-5,5),paths,(1.,r.uniform(.57,.80),r.uniform(.23,.42)),r.uniform(.53,1.0))
    # A few longer pearl-gold residues fall through the top of the warm canopy.
    for k,(birth,cx,cy,z,spread) in enumerate(((1029,22,17,555,62),(1043,-8,25,598,74),
                                (1059,8,-31,582,85),(1068,-29,7,621,93),(1078,30,10,610,73))):
        ptslist=[]
        for j in range(34):
            az=r.uniform(0,tau);reach=r.uniform(.38,1.17)*spread
            v0=r.uniform(-12,67);fall=r.uniform(55,138);phase=r.uniform(0,tau)
            start=r.uniform(.07,.50);end=r.uniform(.78,1.)
            pts=[]
            for i in range(20):
                u=start+(end-start)*i/19
                rr=reach*(1-exp(-1.8*u))
                pts.append((cx+rr*cos(az)+11*u*u+.76*sin(17*u+phase)*u,
                            cy+rr*sin(az)+7*u*u+.60*cos(23*u+phase)*u,
                            z+v0*u-fall*u*u+.98*sin(16*u+phase)*u))
            ptslist.append((pts,r.uniform(.055,.14)))
        _streaks(collection,m,r,'Crown | long falling remnants %02d'%k,birth,74+r.randrange(12),ptslist,(1.,.80,.48),.86)


def _plumes(collection):
    r=Random(621943)
    material=bpy.data.materials.new('Photography | fine haze after the bursts');material.use_nodes=True
    tree=material.node_tree;tree.nodes.clear();g=Graph(tree)
    coord=g.node('ShaderNodeTexCoord').outputs['Generated']
    centered=g.node('ShaderNodeVectorMath',operation='SUBTRACT');g.put(centered.inputs[0],coord);centered.inputs[1].default_value=(.5,.5,.5)
    radius=g.node('ShaderNodeVectorMath',operation='LENGTH');g.put(radius.inputs[0],centered.outputs[0])
    feather=g.node('ShaderNodeMapRange');feather.clamp=True;feather.interpolation_type='SMOOTHSTEP'
    feather.inputs['From Min'].default_value=.14;feather.inputs['From Max'].default_value=.47
    feather.inputs['To Min'].default_value=1;feather.inputs['To Max'].default_value=0;g.put(feather.inputs[0],radius.outputs['Value'])
    rough=g.noise(coord,3.76,4.8);veil=g.node('ShaderNodeMapRange');veil.clamp=True
    veil.inputs['From Min'].default_value=.35;veil.inputs['From Max'].default_value=.66;g.put(veil.inputs[0],rough)
    obinfo=g.node('ShaderNodeObjectInfo');dens=g.math('MULTIPLY',feather.outputs[0],veil.outputs[0])
    vol=g.node('ShaderNodeVolumePrincipled');vol.inputs['Color'].default_value=(.48,.49,.52,1)
    vol.inputs['Anisotropy'].default_value=.27
    g.put(vol.inputs['Density'],g.math('MULTIPLY',dens,.0122))
    g.put(vol.inputs['Emission Color'],obinfo.outputs['Color'])
    g.put(vol.inputs['Emission Strength'],g.math('MULTIPLY',g.math('MULTIPLY',dens,obinfo.outputs['Alpha']),.0063))
    output=g.node('ShaderNodeOutputMaterial');g.put(output.inputs['Volume'],vol.outputs[0])
    verts=[(i,j,k) for i in (-1,1) for j in (-1,1) for k in (-1,1)]
    faces=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    mesh=bpy.data.meshes.new('Local cloud volume');mesh.from_pydata(verts,[],faces);mesh.materials.append(material)
    cues=((922,-37,20,171,28),(943,28,14,368,47),(956,-37,22,433,50),(976,38,-7,470,46),
          (988,-52,13,322,39),(1006,14,12,535,48),(1028,-28,-4,547,60),(1043,36,19,570,65),
          (1052,-61,23,574,68),(1064,24,-22,610,72),(1075,-21,-1,627,81),(1094,47,21,592,75))
    for i,(birth,x,y,z,sz) in enumerate(cues):
        ob=bpy.data.objects.new('Residual air | %02d'%i,mesh);collection.objects.link(ob);ob.display_type='WIRE'
        ob.rotation_euler=(r.uniform(-.20,.20),r.uniform(-.34,.34),r.uniform(-.4,.4))
        for age,scale,light in ((0,.13,.05),(12,.43,.98),(31,.73,.78),(57,1.,.43),(90,1.19,.18),(130,1.44,.045)):
            f=birth+age
            if f>1152:continue
            ob.location=(x+.50*age,y+.16*age,z+.084*age)
            ob.scale=(sz*scale*1.31,sz*scale*.73,sz*scale*.89)
            ob.color=(1.,.66+.13*age/130,.36+.18*age/130,light)
            for prop in ('location','scale','color'):ob.keyframe_insert(prop,frame=f)
        _hide(ob,[(1,True),(birth-1,True),(birth,False),(min(birth+137,1153),True)])
        if birth+137>1152:
            age=1152-birth;scale=1.18;dx,dy=.50,.16
            for f,extra,alpha in ((1152,0,.077 if age<78 else .038),(1489,0,.069 if age<78 else .030),(1537,44,.005),(1584,85,.0009)):
                ob.location=(x+dx*(age+extra),y+dy*(age+extra),z+.084*(age+extra))
                ob.scale=(sz*(scale+extra*.003)*1.31,sz*(scale+extra*.003)*.73,sz*(scale+extra*.003)*.89)
                ob.color=(.61,.65,.68,alpha)
                for prop in ('location','scale','color'):ob.keyframe_insert(prop,frame=f)
            _hide(ob,[(1488,True),(1489,False),(1585,True)])
        _motion(ob)


def apply(scene):
    if bpy.data.collections.get('Photography | east lake portrait, west bank and city-glass reflections'):
        return
    _glazing(scene);_water(scene)
    coll=_air_and_lens(scene)
    _tint_existing(scene);_trails(coll);_plumes(coll)
    scene.frame_set(scene.frame_current)
