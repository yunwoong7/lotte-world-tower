"""A ten-and-a-half-second, original light animation above the completed tower.

All marks are pieces of three-dimensional drawn strokes, animated with shape keys.
Their placement is an artistic reconstruction of the appearance in photographs.
The ordinates, curves, timing, and palette do not describe a physical display.
"""
from bisect import bisect_right
from math import cos, exp, pi, sin, sqrt, tau
from random import Random

import bpy

FIRST, LAST = 901, 1152
# Front view from the south-east. Positions below are composed in this elevation.
RIGHT = (.604, .797, 0.0)
DEPTH = (-.797, .604, 0.0)


def world(v):
    x, y, z = v
    return (RIGHT[0]*x + DEPTH[0]*y, RIGHT[1]*x + DEPTH[1]*y, z)


def clamp(v):
    return max(0., min(1., v))


def fade_between(t, start, end):
    if t <= start or t >= end:
        return 0.
    a = clamp((t - start) / .065)
    b = clamp((end - t) / .16)
    return a*a*(3.-2.*a) * b*b*(3.-2.*b)


def interpolation(owner, mode):
    anim = owner.animation_data
    if not anim or not anim.action:
        return
    for layer in anim.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for k in curve.keyframe_points:
                        k.interpolation = mode


# Linear light colours: a scale from spent embers to pale hot cores.
TINTS = [(1., .17, .028), (1., .32, .055), (1., .52, .16),
         (1., .71, .36), (1., .88, .67), (1., .77, .50)]
POWERS = [2.8, 6.0, 11., 17., 24., 3.8]


def light_materials():
    materials = []
    for i,(rgb,power) in enumerate(zip(TINTS, POWERS)):
        m = bpy.data.materials.new('Evening light · '+('ember','amber','gold','champagne','pearl','halo')[i])
        m.diffuse_color=(*rgb,1.)
        m.use_nodes = True
        nodes=m.node_tree.nodes
        nodes.clear()
        emission=nodes.new('ShaderNodeEmission')
        emission.inputs['Color'].default_value=(*rgb,1.)
        emission.inputs['Strength'].default_value=power
        output=nodes.new('ShaderNodeOutputMaterial')
        m.node_tree.links.new(emission.outputs[0],output.inputs['Surface'])
        # Directly visible on both camera and glossy bounces. Thousands of tiny
        # strokes do not individually need to light the city's diffuse surfaces.
        if hasattr(m.cycles,'emission_sampling'):
            m.cycles.emission_sampling='NONE'
        materials.append(m)
    return materials


def detail_offset(p, t, seed, amount):
    # A low-amplitude, spatially continuous irregularity in an otherwise long line.
    f,phase=seed
    u=amount*t*t
    return (p[0] + u*(sin(f*t+phase)+.32*sin(f*2.8*t+phase)),
            p[1] + .42*u*sin(f*1.43*t+phase),
            p[2] + u*(.56*cos(f*.87*t+phase)+.28*sin(f*3.53*t+phase)))


def wing_path(x,y,z,direction,span,lift,sag,slant,phase):
    def path(t):
        t=clamp(t)
        a=t*(1.17-.17*t)
        p=(x+direction*span*a, y+slant*a+5.*sin(t*pi)*sin(phase),
           z+lift*sin(t*pi*.83)-sag*t*t)
        return detail_offset(p,t,(22.,phase),.48)
    return path


def rise_path(x,y,z,dx,dy,dz,phase):
    def path(t):
        t=clamp(t)
        p=(x+dx*t+8.*sin(pi*t)*cos(phase), y+dy*t+4.*sin(pi*t),
           z+dz*t-18.*t*t)
        return detail_offset(p,t,(20.,phase),.67)
    return path


def radial_path(center,dx,dy,dz,fall,drift,phase):
    x,y,z=center
    def path(t):
        t=clamp(t)
        u=(1-exp(-1.5*t)) / (1-exp(-1.5))
        p=(x+dx*u+drift*t*t, y+dy*u+3.*sin(t*pi)*sin(phase),
           z+dz*u-fall*t*t)
        return detail_offset(p,t,(22.,phase),1.13)
    return path


class Brush:
    """One mesh per visible event; triangles taper at the moving ends of ribbons."""
    def __init__(self, rng):
        self.rng=rng
        self.marks=[]
        self.tris=[]

    def stroke(self,path,at,length,width,tint,start,finish,segments=1):
        for j in range(segments):
            a=at+length*j/segments
            b=at+length*(j+1)/segments
            self.marks.append((False,path,a,b,width,start,finish))
            self.tris.extend([tint]*3)

    def fleck(self,path,at,size,tint,start,finish):
        self.marks.append((True,path,at,at,size,start,finish))
        self.tris.extend([tint]*4)

    def strand(self,path,length,weight,early,late,kind):
        r=self.rng
        if kind=='wing':
            intervals=(.060,.105)
            occupancy=(.50,.87)
        elif kind=='rise':
            intervals=(.035,.072)
            occupancy=(.40,.90)
        else:
            intervals=(.065,.128)
            occupancy=(.38,.86)
        s=r.uniform(.004,.065)
        while s<.986:
            inc=r.uniform(*intervals)
            end=min(.997,s+inc*r.uniform(*occupancy))
            tint=r.choices((0,1,2,3,4), weights=((4,12,40,35,9) if kind!='sky' else (11,19,44,23,3)))[0]
            vis=early+.24*s
            gone=late-.17*(1.-s)+r.uniform(-.10,.08)
            self.stroke(path,s,end-s,weight*r.uniform(.58,1.24),tint,vis,gone,2 if end-s>.055 else 1)
            # Scatter around the drawn centreline; neighbouring cinders share the broad curve.
            if r.random()<(.82 if kind=='sky' else .66):
                dd=r.uniform(.06,.76)*(s+.12)
                jitter=(r.uniform(-1,1)*dd,r.uniform(-.65,.65)*dd,r.uniform(-1.28,.7)*dd)
                self.fleck(lambda t, fn=path, q=jitter: tuple(x+y for x,y in zip(fn(t),q)),
                           min(.999,end+r.uniform(.002,.017)),r.uniform(.19,.62)*weight/.42,
                           r.choice((1,2,3)),vis+r.uniform(.025,.13),gone+r.uniform(.03,.16))
            s+=inc
        # An irregular, momentarily white pen nib at the front of some strokes.
        if kind!='sky' and r.random()<.78:
            self.fleck(path,.956,r.uniform(.26,.64)*max(1.,weight/.43),r.choice((3,4)),.31,late+.02)

    def key_vertices(self,t):
        out=[]
        growth=clamp(t/.61)
        growth=1.-(1.-growth)**1.50
        late=clamp((t-.56)/.60)
        for point,path,a,b,w,birth,death in self.marks:
            k=fade_between(t,birth,death)
            ra=a*growth
            rb=b*growth
            p=list(path(ra));q=list(path(rb))
            # The last phase gently settles, with greater drift at the trail ends.
            p[0]+=2.25*late*late*a;p[2]-=9.3*late*late*a
            q[0]+=2.25*late*late*b;q[2]-=9.3*late*late*b
            width=w*k
            if point:
                # A four-face, sub-pixel glint works in any observing direction.
                c=p
                out.extend(world((c[0]+dx*width,c[1]+dy*width,c[2]+dz*width)) for dx,dy,dz in
                           ((1,0,-.45),(-.59,.84,-.45),(-.59,-.84,-.45),(0,0,1.5)))
            else:
                if k<.00002:
                    q=p
                vx=q[0]-p[0];vz=q[2]-p[2]
                n=sqrt(vx*vx+vz*vz)
                nx=-vz/max(n,.000001);nz=vx/max(n,.000001)
                # The open three-sided needle has a tapered head and a closed
                # silhouette both in the camera and in the reflected view.
                out.extend(world((p[0]+dx,p[1]+dy,p[2]+dz)) for dx,dy,dz in
                           ((nx*width,0,nz*width),(-nx*width,0,-nz*width),(0,width,0)))
                out.append(world(q))
        return out

    def concept(self,scene,group,materials,name,begin,duration):
        if not self.marks:return None
        basis=self.key_vertices(0)
        faces=[]
        for j,mark in enumerate(self.marks):
            i=j*4
            faces.extend(((i,i+1,i+3),(i+1,i+2,i+3),(i+2,i,i+3)))
            if mark[0]:faces.append((i+2,i+1,i))
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(basis,[],faces);mesh.update()
        for m in materials:mesh.materials.append(m)
        mesh.polygons.foreach_set('material_index',self.tris)
        ob=bpy.data.objects.new(name,mesh);group.objects.link(ob)
        ob.visible_shadow=False;ob.visible_diffuse=False;ob.visible_transmission=True
        start=max(FIRST,begin)
        for frame,hidden in ((1,True),(start-1,True),(start,False),(begin+duration+1,True)):
            for prop in ('hide_render','hide_viewport'):
                setattr(ob,prop,hidden);ob.keyframe_insert(prop,frame=frame)
        interpolation(ob,'CONSTANT')
        ob.shape_key_add(name='Unlit')
        for t in (.10,.20,.32,.47,.61,.76,.91,1.08,1.20):
            sk=ob.shape_key_add(name='Age %.2f'%t)
            xyz=self.key_vertices(t)
            sk.data.foreach_set('co',[c for p in xyz for c in p])
        keys=mesh.shape_keys;keys.use_relative=False
        for shape in keys.key_blocks:shape.interpolation='KEY_LINEAR'
        # Shape frames are automatically spaced by ten Blender units.
        for idx,t in enumerate((0,.10,.20,.32,.47,.61,.76,.91,1.08,1.20)):
            keys.eval_time=idx*10.
            keys.keyframe_insert('eval_time',frame=begin+duration*t/1.20)
        interpolation(keys,'LINEAR')
        keys.eval_time=0.
        ob['Light cue (first frame)']=begin
        return ob


def tower_radius(z):
    keys=((80,48.),(190,42.),(300,34.),(410,27.),(485,20.),(542,10.),(555,3.))
    i=max(0,min(len(keys)-2,bisect_right([k[0] for k in keys],z)-1))
    z0,a=keys[i];z1,b=keys[i+1];return a+(b-a)*(z-z0)/(z1-z0)


def side_ribbons(scene,group,mats,r,begin,z,name,span,duration):
    fx=Brush(r)
    for side in (-1,1):
        for i in range(3):
            for j in range(3):
                lev=z+i*9.3+r.uniform(-.48,.48)
                x=side*(tower_radius(lev)*r.uniform(.955,1.04))
                path=wing_path(x, r.uniform(-7.,10.),lev,side,span*r.uniform(.74,1.19),
                               r.uniform(9,26),r.uniform(7,21),r.uniform(-11,16),r.uniform(0,tau))
                fx.strand(path,1.,r.uniform(.32,.57),r.uniform(.005,.13),r.uniform(.86,1.09),'wing')
    # A secondary pair wraps the crown in depth. From the south-west lake it is
    # seen in profile; viewed from the eastern shore it makes a narrower fan.
    # This preserves the same world-space sculpture across the camera change.
    if begin >= 987:
        turn=1.24
        ca,sa=cos(turn),sin(turn)
        for side in (-1,1):
            for j in range(5):
                lev=z+3.6*j+r.uniform(-.9,.9)
                path=wing_path(side*tower_radius(lev),r.uniform(-4.,7.),lev,side,
                               span*r.uniform(.82,1.08),r.uniform(7,20),
                               r.uniform(10,23),r.uniform(-8,10),r.uniform(0,tau))
                def oblique(t,fn=path):
                    x,y,z0=fn(t)
                    return ca*x-sa*y,sa*x+ca*y,z0
                fx.strand(oblique,1.,r.uniform(.24,.44),r.uniform(.018,.16),r.uniform(.87,1.10),'wing')
    return fx.concept(scene,group,mats,name,begin,duration)


def sky_flower(scene,group,mats,r,center,reach,number,name,begin,duration):
    fx=Brush(r)
    for i in range(number):
        # Stratified projected azimuth avoids a pinwheel with evenly spaced spokes.
        theta=(i+r.uniform(-.37,.37))*tau/number
        depth_angle=r.uniform(-1.,1.)
        radius=reach*r.uniform(.62,1.09)
        spread=sqrt(1.-depth_angle*depth_angle)
        dx=radius*spread*cos(theta);dz=radius*spread*sin(theta)
        dy=radius*depth_angle
        path=radial_path(center,dx,dy,dz,radius*r.uniform(.26,.66),r.uniform(-8,9),r.uniform(0,tau))
        fx.strand(path,1,r.uniform(.23,.50)*max(.80,(reach/69.)**.35),r.uniform(.001,.11),r.uniform(.78,1.12),'sky')
        if r.random()<.43:
            # A fork: a tiny streak of residue apparently peels off a larger ribbon.
            seed=r.uniform(0,tau);endp=r.uniform(.56,.83);shift=r.uniform(-7.4,7.4)
            def twig(t,fn=path,s=seed,k=shift,split=endp):
                p=fn(t);w=clamp((t-split)/(1.-split))
                return p[0]+k*w,p[1]+w*1.5*sin(s),p[2]-6.*w*w+2*w*cos(s)
            for j in range(4):
                t=endp+(1.-endp)*j/4.
                fx.stroke(twig,t,.034,r.uniform(.16,.33),r.choice((0,1,2)),.38,1.05)
    return fx.concept(scene,group,mats,name,begin,duration)


def light_haze(scene,group,r):
    """Low optical-density cloud banks; independent from changing flecks."""
    m=bpy.data.materials.new('Evening air · warm suspended haze')
    m.use_nodes=True;m.node_tree.nodes.clear()
    n=m.node_tree.nodes;l=m.node_tree.links
    out=n.new('ShaderNodeOutputMaterial');v=n.new('ShaderNodeVolumePrincipled')
    v.inputs['Color'].default_value=(.34,.22,.13,1)
    v.inputs['Emission Color'].default_value=(.63,.35,.12,1)
    co=n.new('ShaderNodeTexCoord')
    noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=4.3;noise.inputs['Detail'].default_value=3.
    l.new(co.outputs['Generated'],noise.inputs['Vector'])
    sub=n.new('ShaderNodeVectorMath');sub.operation='SUBTRACT';sub.inputs[1].default_value=(.50,.50,.50)
    l.new(co.outputs['Generated'],sub.inputs[0])
    rad=n.new('ShaderNodeVectorMath');rad.operation='LENGTH';l.new(sub.outputs[0],rad.inputs[0])
    edge=n.new('ShaderNodeMapRange');edge.clamp=True;edge.inputs['From Min'].default_value=.11;edge.inputs['From Max'].default_value=.50;edge.inputs['To Min'].default_value=1.;edge.inputs['To Max'].default_value=0.
    l.new(rad.outputs['Value'],edge.inputs['Value'])
    peak=n.new('ShaderNodeMapRange');peak.clamp=True;peak.inputs['From Min'].default_value=.34;peak.inputs['From Max'].default_value=.76
    l.new(noise.outputs['Fac'],peak.inputs['Value'])
    mul=n.new('ShaderNodeMath');mul.operation='MULTIPLY';l.new(peak.outputs[0],mul.inputs[0]);l.new(edge.outputs[0],mul.inputs[1])
    for socket,factor in [('Density',.00020),('Emission Strength',.00032)]:
        g=n.new('ShaderNodeMath');g.operation='MULTIPLY';l.new(mul.outputs[0],g.inputs[0]);g.inputs[1].default_value=factor;l.new(g.outputs[0],v.inputs[socket])
    l.new(v.outputs[0],out.inputs['Volume'])
    # Domain faces are never visible as surfaces. Ray paths see an edge-faded ellipsoid.
    verts=[(i,j,k) for i in (-1,1) for j in (-1,1) for k in (-1,1)]
    fs=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    mesh=bpy.data.meshes.new('Evening haze domains');mesh.from_pydata(verts,[],fs);mesh.materials.append(m)
    for i,(x,y,z,birth,sz) in enumerate(((-65,57,324,936,68),(51,64,465,960,82),(-40,92,575,1007,79),(78,85,612,1038,74),(-12,82,625,1056,100),(-110,57,524,1070,92))):
        ob=bpy.data.objects.new('Wind-softened light · %02d'%i,mesh);group.objects.link(ob);ob.display_type='WIRE'
        ob.location=world((x,y,z));ob.scale=(.01,.01,.01);ob.keyframe_insert('scale',frame=birth)
        for f,k in ((birth+24,.66),(birth+57,1.),(1153,1.13)):
            ob.scale=(sz*k,sz*.70*k,sz*.72*k);ob.keyframe_insert('scale',frame=f)
        ob.keyframe_insert('location',frame=birth)
        ob.location=world((x+16,y+11,z+11));ob.keyframe_insert('location',frame=1153)
        for f,b in ((1,True),(birth-1,True),(birth,False)):
            ob.hide_render=b;ob.keyframe_insert('hide_render',frame=f)
            ob.hide_viewport=b;ob.keyframe_insert('hide_viewport',frame=f)


def build_finale(scene):
    name='Opening eve · light over Seokchon'
    old=bpy.data.collections.get(name)
    if old:return old
    group=bpy.data.collections.new(name);scene.collection.children.link(group)
    group['Based on']='Seoul Metropolitan Government, Celebratory Fireworks at the Lotte World Tower. Event: April 2, 2017. Public opening: April 3.'
    group['Design']='Original visual score in animated Blender strokes. An interpretation of the opening-eve appearance.'
    r=Random(20170402);mats=light_materials()
    for i,(f,z,reach,duration) in enumerate((
        (909,123,56,37),(914,180,59,39),(919,245,60,38),(925,308,65,41),
        (931,376,62,38),(937,441,62,43),(943,500,50,42),(949,526,43,38),
        (955,165,70,44),(958,230,67,45),(961,292,77,43),(964,355,74,44),
        (967,419,70,43),(970,477,61,44),(973,516,47,42),
        (987,215,68,44),(990,283,79,48),(993,352,80,47),(996,416,69,46),
        (999,478,65,42),(1002,521,49,42),
        (1024,270,70,63),(1028,336,72,61),(1032,404,66,65),(1036,470,58,64),
        (1040,516,46,62),(1060,215,76,62),(1063,298,74,68),(1066,378,65,68),
        (1069,454,61,67),(1072,515,49,63))):
        side_ribbons(scene,group,mats,r,f,z,'Façade lights · %02d'%(i+1),reach,duration)
    for i,(f,z,side) in enumerate(((967,230,-1),(971,271,1),(975,338,-1),(979,359,1),(983,416,-1),(987,449,1),(992,472,-1),(996,487,1))):
        ctx=Brush(r)
        for j in range(7):
            path=rise_path(side*(tower_radius(z)+r.uniform(0,11)),r.uniform(-5,20),z,
                           side*r.uniform(16,46),r.uniform(-4,24),r.uniform(50,112),r.uniform(0,tau))
            ctx.strand(path,1,r.uniform(.28,.43),r.uniform(.01,.12),1.03,'rise')
        ctx.concept(scene,group,mats,'Ascending strokes · %02d'%(i+1),f,40)
    for i,(pos,span,density,start,duration) in enumerate((
        ((-79,25,535),43,36,1006,63),((61,-22,551),39,38,1016,62),
        ((-17,47,592),67,68,1034,100),((99,-65,536),54,49,1045,87),
        ((-97,75,555),67,68,1052,91),((54,-46,619),76,80,1063,90),
        ((-35,12,632),90,87,1070,85),((9,55,563),57,58,1083,79),
        ((-116,92,488),45,43,1086,71),((108,-86,483),38,41,1091,71))):
        sky_flower(scene,group,mats,r,pos,span,density,'Aerial lights · %02d'%(i+1),start,duration)
    light_haze(scene,group,r)
    scene.frame_set(scene.frame_current)
    return group
