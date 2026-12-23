"""The film's lenses. Coordinates are in metres, east/north/up from the base of the tower."""
from pathlib import Path
from math import radians
import bpy
from mathutils import Vector

SHOTS=[
 (1,102,'01 · The excavation'),(103,200,'02 · The mat'),
 (201,305,'03 · Above ground'),(306,378,'04 · The climbing core'),
 (379,480,'05 · One hundred floors'),(481,570,'06 · The upper frame'),
 (571,628,'07 · The connection'),(629,690,'08 · Topping out'),
 (691,790,'09 · Closing the skin'),(791,900,'10 · Blue hour'),
 (901,1008,'11 · Opening eve'),(1009,1152,'12 · Seoul, 555 metres')]
FPS=24
END=1152


def interpolate(owner):
    if not owner.animation_data or not owner.animation_data.action:
        return
    for layer in owner.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for key in fc.keyframe_points:
                        key.interpolation='LINEAR'


def socket_keys(socket, values):
    for frame,value in values:
        socket.default_value=value
        socket.keyframe_insert(data_path='default_value',frame=frame)


def atmosphere(scene, hdri):
    world=bpy.data.worlds.new('Songpa sky | afternoon to opening eve')
    scene.world=world;world.use_nodes=True
    t=world.node_tree;t.nodes.clear()
    def node(kind,xy):
        n=t.nodes.new(kind);n.location=xy;return n
    pos=node('ShaderNodeTexCoord',(-1080,290))
    mapping=node('ShaderNodeMapping',(-890,290))
    mapping.inputs['Rotation'].default_value[2]=radians(-61)
    t.links.new(pos.outputs['Generated'],mapping.inputs['Vector'])
    env=node('ShaderNodeTexEnvironment',(-680,290));env.image=bpy.data.images.load(str(hdri),check_existing=True)
    if not env.image.packed_file:env.image.pack()
    t.links.new(mapping.outputs[0],env.inputs['Vector'])
    day=node('ShaderNodeBackground',(-210,310));t.links.new(env.outputs[0],day.inputs[0])
    socket_keys(day.inputs['Strength'],[(1,.66),(789,.66),(828,.46),(855,.30),(884,.20)])
    sep=node('ShaderNodeSeparateXYZ',(-865,-20));t.links.new(pos.outputs['Generated'],sep.inputs[0])
    absolute=node('ShaderNodeMath',(-695,-70));absolute.operation='ABSOLUTE';t.links.new(sep.outputs['Z'],absolute.inputs[0])
    col=node('ShaderNodeValToRGB',(-430,-90));r=col.color_ramp
    for i,(z,rgb) in enumerate([(0.,(.070,.072,.091)),(.085,(.039,.046,.071)),(.26,(.014,.022,.046)),(.70,(.0036,.0074,.019))]):
        e=r.elements[i] if i<2 else r.elements.new(z);e.position=z;e.color=(*rgb,1)
    t.links.new(absolute.outputs[0],col.inputs[0])
    night=node('ShaderNodeBackground',(-200,-40));night.inputs[1].default_value=.83
    t.links.new(col.outputs[0],night.inputs[0])
    mix=node('ShaderNodeMixShader',(35,170))
    t.links.new(day.outputs[0],mix.inputs[1]);t.links.new(night.outputs[0],mix.inputs[2])
    socket_keys(mix.inputs[0],[(1,0.),(791,0.),(825,.10),(848,.43),(873,.88),(900,1.)])
    out=node('ShaderNodeOutputWorld',(260,170));t.links.new(mix.outputs[0],out.inputs[0])
    interpolate(t)
    data=bpy.data.lights.new('West light over the lake','SUN')
    ob=bpy.data.objects.new(data.name,data);scene.collection.objects.link(ob)
    data.angle=radians(1.5)
    for f,direction,energy,tint in [
       (1,(-.82,-.40,.45),3.55,(1.,.845,.69)),
       (790,(-.82,-.40,.45),3.55,(1.,.845,.69)),
       (820,(-.90,-.30,.29),2.0,(1.,.71,.51)),
       (855,(-.96,-.25,.10),.53,(1.,.49,.29)),
       (888,(-.99,-.23,-.02),.0,(1.,.42,.27))]:
        ob.rotation_euler=Vector(direction).to_track_quat('Z','Y').to_euler()
        ob.keyframe_insert(data_path='rotation_euler',frame=f)
        data.energy=energy;data.keyframe_insert(data_path='energy',frame=f)
        data.color=tint;data.keyframe_insert(data_path='color',frame=f)
    interpolate(ob);interpolate(data)
    world['Day sky']='Poly Haven, Kloppenheim 06 Pure Sky. CC0. Lighting is interpreted.'


def lens(scene,collection,name,poses,clip=.12,dof=True):
    data=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,data);collection.objects.link(o)
    data.sensor_width=36;data.clip_start=clip;data.clip_end=38000
    data.dof.use_dof=dof;data.dof.aperture_blades=9
    previous=None
    for f,eye,aim,mm,stop in poses:
        p,q=Vector(eye),Vector(aim);o.location=p
        quat=(q-p).to_track_quat('-Z','Y')
        rot=quat.to_euler('XYZ',previous) if previous is not None else quat.to_euler()
        previous=rot.copy();o.rotation_euler=rot
        for key in ('location','rotation_euler'):o.keyframe_insert(data_path=key,frame=f)
        data.lens=mm;data.keyframe_insert(data_path='lens',frame=f)
        data.dof.focus_distance=(q-p).length
        data.dof.keyframe_insert(data_path='focus_distance',frame=f)
        data.dof.aperture_fstop=stop;data.dof.keyframe_insert(data_path='aperture_fstop',frame=f)
    interpolate(o);interpolate(data)
    m=scene.timeline_markers.new(name,frame=poses[0][0]);m.camera=o
    return o


def cameras(scene):
    c=bpy.data.collections.new('Photography | twelve shots');scene.collection.children.link(c)
    S=[x[2] for x in SHOTS]
    first=lens(scene,c,S[0],[
      (1,(-142,-142,82),(0,0,-5),43,11),(102,(-112,-120,70),(-5,0,-7),43,11)])
    lens(scene,c,S[1],[
      (103,(-24.8,-25.4,-7.72),(-17.85,-19.87,-11.0),43,5.6),
      (200,(-26.6,-24.6,-7.17),(-17.90,-19.28,-10.88),40,6.3)])
    lens(scene,c,S[2],[
      (201,(-299,-391,122),(0,0,15),43,10),
      (257,(-300,-404,128),(0,0,61),43,10),
      (305,(-293,-438,123),(0,0,105),40,10)])
    lens(scene,c,S[3],[
      (306,(-108,-116,204),(0,0,160),40,8.0),
      (350,(-115,-120,322),(0,0,280),41,8.0),
      (378,(-123,-119,369),(0,0,330),42,8.0)])
    lens(scene,c,S[4],[
      (379,(-451,-682,95),(0,0,206),33,11),
      (480,(-461,-706,112),(0,0,215),33,11)])
    lens(scene,c,S[5],[
      (481,(83,-90,457),(3,0,423),32,9),
      (570,(79,-99,535),(2,0,496),33,9)])
    lens(scene,c,S[6],[
      (571,(-15.7,-13.4,524.2),(-8.25,-7.04,522.15),43,6.3),
      (628,(-13.9,-13.75,523.85),(-8.02,-7.18,522.35),46,7.1)])
    lens(scene,c,S[7],[
      (629,(112,-139,537),(0,0,509),35,8),
      (690,(118,-151,552),(0,0,521),35,8)])
    lens(scene,c,S[8],[
      (691,(-20.417,-11.577,497.15),(-9.152,-11.499,498.78),34,8),
      (790,(-18.650,-11.590,495.70),(-8.556,-11.178,497.15),37,8)])
    lens(scene,c,S[9],[
      (791,(195,-286,19),(0,0,169),14.4,10),
      (900,(181,-290,22),(0,0,169),14.7,10)])
    lens(scene,c,S[10],[
      (901,(252,-201,30),(0,0,173),14.6,10),
      (1008,(260,-202,30),(0,0,178),14.5,10)])
    lens(scene,c,S[11],[
      (1009,(-375,-552,24),(0,0,240),16.2,11),
      (1152,(-383,-556,30),(0,0,242),16.2,11)])
    scene.camera=first


def configure(scene):
    scene.render.engine='CYCLES'
    scene.cycles.samples=64;scene.cycles.use_denoising=True
    scene.cycles.denoising_prefilter='FAST'
    scene.cycles.use_adaptive_sampling=True;scene.cycles.adaptive_threshold=.038;scene.cycles.adaptive_min_samples=6
    scene.cycles.max_bounces=5;scene.cycles.diffuse_bounces=2;scene.cycles.glossy_bounces=3
    scene.cycles.transmission_bounces=4;scene.cycles.volume_bounces=1;scene.cycles.sample_clamp_indirect=4.
    scene.cycles.volume_biased=True;scene.cycles.volume_step_rate=1.0
    scene.cycles.use_animated_seed=False;scene.cycles.filter_width=1.23
    scene.render.resolution_x,scene.render.resolution_y=3840,2160
    scene.render.resolution_percentage=100;scene.render.fps=FPS;scene.render.fps_base=1.
    scene.frame_start=1;scene.frame_end=END
    # The fine light trails are geometry integrated over each frame by the finale material.
    scene.render.use_motion_blur=False
    scene.render.film_transparent=False
    scene.render.use_sequencer=False
    scene.view_settings.view_transform='AgX'
    scene.view_settings.exposure=.0
    scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB'
