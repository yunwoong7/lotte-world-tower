"""Photograph the 19F form passing a fixed wall reference beside a shrouded bay."""
from math import cos, pi, sin, tau

import bpy
from mathutils import Vector

from cinematic_details import _gate, _tube
from rise_core import INTERVAL, beam, world
from site_craft import paint
from site_works import Parts
from tower import Mesh


GROUP = 'Core climb | neighbouring screened platform and wall reference'
HOLD = (1748, 1814)
LEFT, RIGHT = -6.22, -2.94


def fabric():
    material = paint('ochre climbing-platform weather cloth', (.59, .37, .070), .78, 0.)
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    shader = nodes['Principled BSDF']
    shader.inputs['Sheen Weight'].default_value = .21
    shader.inputs['Sheen Roughness'].default_value = .67
    coord = nodes.new('ShaderNodeTexCoord')
    weave = nodes.new('ShaderNodeTexNoise')
    weave.inputs['Scale'].default_value = 86
    weave.inputs['Detail'].default_value = 1.3
    links.new(coord.outputs['Object'], weave.inputs['Vector'])
    relief = nodes.new('ShaderNodeBump')
    relief.inputs['Distance'].default_value = .0018
    relief.inputs['Strength'].default_value = .15
    links.new(weave.outputs['Fac'], relief.inputs['Height'])
    links.new(relief.outputs[0], shader.inputs['Normal'])
    stain = nodes.new('ShaderNodeTexNoise')
    stain.inputs['Scale'].default_value = 2.1
    stain.inputs['Detail'].default_value = 3.5
    links.new(coord.outputs['Object'], stain.inputs['Vector'])
    dye = nodes.new('ShaderNodeValToRGB')
    for step, colour in zip(dye.color_ramp.elements, ((.30, .179, .044), (.80, .553, .109))):
        step.color = (*colour, 1.)
    links.new(stain.outputs['Fac'], dye.inputs[0])
    links.new(dye.outputs[0], shader.inputs['Base Color'])
    return material


def surface(col, root, name, x_pair, z_pair, y, width_steps, height_steps, mat, index):
    """Pinned edges and gathered folds give each cloth panel its own silhouette."""
    x0, x1 = x_pair
    z0, z1 = z_pair
    def point(u, v):
        across = sin(pi*u)
        sag = .048 * across * across
        swell = (.046 + .083*sin(pi*v)) * across
        fold = (.014*cos(tau*(4*u+.62*v)+index) +
                .019*sin(tau*(v*1.74-u*.86)+index)) * across
        tuck = .039*cos(tau*(5.6*u+.27*v)+index) * (1.-v)**2
        return x0+(x1-x0)*u, y+swell+fold+tuck, z0+(z1-z0)*v-sag
    stride = width_steps+1
    uv = [(ix/width_steps, iz/height_steps)
          for iz in range(height_steps+1) for ix in range(stride)]
    quad = [(i, i+1, i+stride+1, i+stride)
            for iz in range(height_steps) for ix in range(width_steps) for i in (iz*stride+ix,)]
    sheet = Parts()
    sheet.add([point(u,v) for u,v in uv], quad, mat, True)
    obj = sheet.obj('Ascent | '+name, col, root)
    mapping = obj.data.uv_layers.new(name='Net metres')
    mapping.data.foreach_set('uv', [value for loop in obj.data.loops
                                    for value in (uv[loop.vertex_index][0]*(x1-x0),
                                                  uv[loop.vertex_index][1]*(z1-z0))])
    _gate(obj, INTERVAL)
    return point


def adjacent_platform(col, root):
    m = bpy.data.materials
    steel = m['Craft | exposed rolled angles']
    silver = m['Craft | galvanized sheeting']
    wood = m['RCS | work deck boards']
    rust = m['Craft | iron oxide primer']
    green = m['Seoul roof | woven safety mesh']
    twine = paint('weathered platform lacing', (.34,.268,.132), .91, .0)
    edges = paint('bound hem of ochre tarpaulin', (.33,.216,.064), .84, .0)
    yellow = fabric()
    frame = Parts()
    cord = Mesh()
    # This bay stays parked while its neighbour climbs. Its feet and brackets
    # anchor into the solid strip of wall on either side of the lobby opening.
    bearings = (LEFT+.08, RIGHT-.08)
    left_solid = LEFT - .65
    for s,x_anchor in zip(bearings,(left_solid, bearings[1])):
        for z in (-1.38, -.40):
            frame.box((x_anchor,.09,z), (.22,.135,.34), steel)
            for sign in (-1,1):
                frame.rod((x_anchor,.15,z+sign*.104),(x_anchor,.19,z+sign*.104),.030,silver,6)
        beam(frame,(x_anchor,.15,-1.43),(s,2.06,-.38),.081,.095,steel)
        beam(frame,(x_anchor,.16,-.38),(s,2.11,-.38),.08,.13,steel)
        frame.rod((s,2.04,-.39),(s,2.04,2.39),.034,silver,12)
        frame.rod((s,.66,-.39),(s,.66,2.38),.028,silver,10)
        frame.rod((s,.66,1.06),(s,2.04,1.06),.028,silver,10)
    width = RIGHT-LEFT
    middle = (LEFT+RIGHT)*.5
    frame.rod((left_solid,.13,-1.43),(RIGHT-.08,.13,-1.43),.057,steel,8)
    frame.rod((left_solid,.13,-.40),(RIGHT-.08,.13,-.40),.057,steel,8)
    for i in range(9):
        frame.box((middle,.73+.155*i,-.303),(width,.145,.055),wood)
    frame.box((middle,2.05,-.206),(width,.05,.18),rust)
    for z in (-.14, .48,1.085,1.70,2.34):
        frame.rod((LEFT,2.02,z),(RIGHT,2.02,z),.027,silver,12)
    frame.rod((middle,2.02,-.37),(middle,2.02,2.38),.026,silver,12)
    frame.rod((LEFT+.08,2.015,-.15),(middle,2.015,1.91),.019,silver,10)
    frame.rod((middle,2.015,-.15),(RIGHT-.08,2.015,1.91),.019,silver,10)
    body = frame.obj('Ascent | neighbouring platform, deck and diagonal brackets', col, root)
    _gate(body, INTERVAL)
    for i,(a,b) in enumerate(((LEFT+.035,middle-.009), (middle+.014,RIGHT-.035))):
        surface(col,root,'green open net section '+str(i+1),(a,b),(-.12,.82),2.066,28,12,green,i)
        top = 2.30 - i*.054
        bottom = .82+i*.17
        flap = surface(col,root,'bound ochre cloth section '+str(i+1),(a,b),(bottom,top),2.070,32,22,yellow,i)
        for side in (0,1):
            points=[flap(k/24,side) for k in range(25)]
            _tube(cord,points,.014,edges,6)
        for u in (0.,.25,.5,.75,1.):
            tip=Vector(flap(u,1.))
            _tube(cord,[tip+Vector((-.019,.010,-.035)),tip+Vector((0,.012,.018)),
                        tip+Vector((.008,-.055,.054+i*.054)),tip+Vector((.019,-.097,.013+i*.054))],.0065,twine,6)
    trim = cord.object(col,'Ascent | cloth hems and lashings on upper handrail')
    trim.parent=root
    _gate(trim,INTERVAL)


def horizontal_joint(col, root):
    # Retain a thin, slightly ragged pour break and its light-catching lip at
    # the true top of the existing wall. The wider dark patch is confined to
    # one form-panel corner, just as with minor laitance under the shutter.
    dark=paint('set concrete at ragged lift joint',(.14,.128,.102),.91,0.)
    light=paint('chipped upper lip of cast face',(.40,.368,.302),.90,0.)
    seams=Parts()
    for z in (-4.51,-.026):
        verts=[]
        for i in range(83):
            x=-4.1+i*.121
            zz=z+.0045*sin(i*.89)+.003*sin(i*1.72)
            patch=.011*(.5+.5*sin(.13*i+2.))**5
            verts.extend(((x,.005,zz-.010-patch),(x,.009,zz+.003),(x,.004,zz+.009)))
        for i in range(82):
            j=3*i
            for k,mat in enumerate((dark,light)):
                corners=(j+k,j+k+3,j+k+4,j+k+1)
                seams.add([verts[c] for c in corners],[(0,1,2,3)],mat)
    # The previous plywood sheet's horizontal edge lies below the upper
    # deck landing. A slight grout ridge crosses the *stationary* concrete.
    # It stays in frame as the toe board rises past it.
    for n in range(76):
        x=-3.90+.12*n
        z0=-1.59+.003*sin(n*1.32)
        z1=-1.59+.003*sin((n+1)*1.32)
        seams.add([(x,.003,z0+.006),(x+.12,.003,z1+.006),
                   (x+.12,.010,z1+.002),(x,.010,z0+.002)],[(0,1,2,3)],light)
        seams.add([(x,.010,z0+.002),(x+.12,.010,z1+.002),
                   (x+.12,.003,z1-.009),(x,.003,z0-.009)],[(0,1,2,3)],dark)
    joint=seams.obj('Ascent | irregular concrete lift joint and mineral lip',col,root)
    _gate(joint,INTERVAL)


def apply(scene):
    if GROUP in bpy.data.collections:
        return
    collection=bpy.data.collections.new(GROUP)
    scene.collection.children.link(collection)
    fixed=bpy.data.objects['SKE study | wall-fixed parts']
    adjacent_platform(collection,fixed)
    horizontal_joint(collection,fixed)

    camera=bpy.data.cameras.new('Ascent | wall-fixed oblique, 19F')
    camera.sensor_width=36;camera.lens=34;camera.clip_start=.065;camera.clip_end=38000
    camera.dof.use_dof=True;camera.dof.aperture_fstop=9.0;camera.dof.aperture_blades=9
    shot=bpy.data.objects.new(camera.name,camera)
    collection.objects.link(shot)
    eye,aim=world(4.75,8.48,.57),world(-.21,.53,-.47)
    shot.location=eye
    shot.rotation_euler=(aim-eye).to_track_quat('-Z','Y').to_euler()
    camera.dof.focus_distance=(eye-aim).length
    marker=next(mark for mark in scene.timeline_markers if mark.frame==HOLD[0] and mark.camera)
    marker.camera=shot
    collection['Photography']='Hold the same wall seam while the trailing platform rises to the 19F landing.'
    collection['Reference']='Lotte World Tower, Doka (2012), and Mtfr (2013-12-04); individual platform layout reconstructed.'
    scene.frame_set(scene.frame_current)
