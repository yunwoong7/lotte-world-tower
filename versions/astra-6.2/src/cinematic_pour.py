"""Native macro photography for frames 103–200: pumped concrete meeting the upper mat."""
from math import cos, sin, tau
from random import Random

import bpy
import numpy as np
from mathutils import Vector

from photography import interpolate
from site_works import Parts

START, END = 103, 200
ORIGIN = (-18.15, -20.05, -11.15)


def shot_gate(obj):
    for f, hide in ((1,True),(102,True),(103,False),(200,False),(201,True),(1153,True),(1584,True)):
        for prop in ('hide_render','hide_viewport'):
            setattr(obj,prop,hide);obj.keyframe_insert(prop,frame=f)


def replace_original_pour(collection):
    # Only this cut substitutes the old cylinder, spreading disks and rectangular strip tops.
    group=bpy.data.node_groups.new('Placement | suppress coarse stand-ins within pour shot','GeometryNodeTree')
    group.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    group.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    group.nodes.new('NodeGroupOutput')
    # Reuse the rolled ribs and twisted ties from the immediately preceding
    # macro. Its material stays on screen as the upper reinforcement is embedded.
    old_rebar=bpy.data.objects['Close study | tied full-size deformed bars and chairs']
    close=bpy.data.objects.get('Foundation | 51 mm rib relief and wrapped annealed tie ends')
    camera_rebar=(close or old_rebar).copy();camera_rebar.name='Placement | continuous tied reinforcement'
    camera_rebar.animation_data_clear();camera_rebar.modifiers.clear();collection.objects.link(camera_rebar);shot_gate(camera_rebar)
    # The close-focus insert only models a short sample of each bar. As the
    # camera backs out, run each section into the mat so no sawn ends appear
    # to hang above the fresh concrete.
    q=Parts();upper=camera_rebar.data.materials[0]
    lower=next((m for m in camera_rebar.data.materials if 'lower mat' in m.name),upper)
    rib=next((m for m in camera_rebar.data.materials if 'polished crowns' in m.name),upper)
    top=-11.125
    upper_span=(-19.65,-16.) if close else (-21.10,-15.15)
    lower_span=(-21.22,-18.57) if close else (-22.,-18.)
    def continue_bar(start,end,material):
        start,end=Vector(start),Vector(end);direction=(end-start).normalized()
        q.rod(start,end,.02545,material,16)
        # Low rings carry the rolled outline past the seam until the bar is out of focus.
        length=(end-start).length
        for i in range(int(min(1.75,length)/.034)):
            c=start+direction*((i+.5)*.034)
            q.rod(c-direction*.0014,c+direction*.0014,.0268,rib,12)
    for j in (range(-3,4) if close else range(-4,5)):
        y=-20+j*.39
        for x,end in [(upper_span[0],-25.2),(upper_span[1],-11.2)]:
            continue_bar((x,y,top),(end,y,top),upper)
    for j in (range(-3,6) if close else range(-6,7)):
        x=-18+j*.40
        for y,end in [(lower_span[0],-27.2),(lower_span[1],-13.2)]:
            continue_bar((x,y,top-.051),(x,end,top-.051),lower)
    extra=q.obj('Placement | continuous bars extending through the working bay',collection);shot_gate(extra)
    for obj in bpy.context.scene.objects:
        if obj!=old_rebar and not obj.name.startswith(('Mat placement |','Mat | low heat concrete placing strip')):
            continue
        mod=obj.modifiers.new('Native placement close-up only','NODES');mod.node_group=group
        for f, active in ((1,False),(102,False),(103,True),(200,True),(201,False),(1153,False),(1584,False)):
            for prop in ('show_render','show_viewport'):
                setattr(mod,prop,active);mod.keyframe_insert(prop,frame=f)


def noise_material(name, low, high, grain, relief, rough, metallic=0., wet=False, advection=0.):
    m=bpy.data.materials.new('Placement | '+name);m.diffuse_color=(*high,1);m.use_nodes=True
    tree=m.node_tree;bs=tree.nodes.get('Principled BSDF')
    bs.inputs['Metallic'].default_value=metallic;bs.inputs['IOR'].default_value=1.46
    if wet:
        bs.inputs['Coat Weight'].default_value=.18
        bs.inputs['Coat Roughness'].default_value=.25
    pos=tree.nodes.new('ShaderNodeTexCoord').outputs['Object']
    if advection:
        offset=tree.nodes.new('ShaderNodeVectorMath');offset.operation='ADD'
        tree.links.new(pos,offset.inputs[0])
        for f,z in [(START,0.),(END,advection*(END-START)/24)]:
            offset.inputs[1].default_value=(0,0,z);offset.inputs[1].keyframe_insert('default_value',frame=f)
        pos=offset.outputs[0]
        interpolate(tree)
    def noise(size,detail):
        n=tree.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=size;n.inputs['Detail'].default_value=detail
        tree.links.new(pos,n.inputs['Vector']);return n.outputs['Fac']
    fine=noise(grain,2.2);stone=noise(grain*.21,3.3)
    if wet:
        patches=noise(4.2,2.4);coat=tree.nodes.new('ShaderNodeMapRange')
        coat.inputs['From Min'].default_value=.25;coat.inputs['From Max'].default_value=.73
        coat.inputs['To Min'].default_value=.045;coat.inputs['To Max'].default_value=.26
        tree.links.new(patches,coat.inputs['Value']);tree.links.new(coat.outputs['Result'],bs.inputs['Coat Weight'])
    color=tree.nodes.new('ShaderNodeValToRGB')
    color.color_ramp.elements[0].position=.23;color.color_ramp.elements[0].color=(*low,1)
    color.color_ramp.elements[1].position=.78;color.color_ramp.elements[1].color=(*high,1)
    tree.links.new(stone,color.inputs[0]);tree.links.new(color.outputs[0],bs.inputs['Base Color'])
    mapper=tree.nodes.new('ShaderNodeMapRange');mapper.inputs['To Min'].default_value=rough[0];mapper.inputs['To Max'].default_value=rough[1]
    tree.links.new(stone,mapper.inputs['Value']);tree.links.new(mapper.outputs['Result'],bs.inputs['Roughness'])
    bump=tree.nodes.new('ShaderNodeBump');bump.inputs['Distance'].default_value=relief;bump.inputs['Strength'].default_value=.31
    tree.links.new(fine,bump.inputs['Height']);tree.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
    return m


def animated_surface(collection,name,coordinate_fn,faces,mats,indices=None,every=4,smooth=True):
    frames=sorted(set(range(START,END+1,every))|{END})
    coords=np.ascontiguousarray(coordinate_fn(START),dtype=np.float32)
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(coords.tolist(),[],faces)
    for mat in mats:mesh.materials.append(mat)
    if indices is not None:mesh.polygons.foreach_set('material_index',indices)
    mesh.polygons.foreach_set('use_smooth',np.full(len(faces),smooth,dtype=np.bool_));mesh.update()
    obj=bpy.data.objects.new(name,mesh);collection.objects.link(obj);obj.location=ORIGIN;shot_gate(obj)
    basis=obj.shape_key_add(name='Placement start');keys=mesh.shape_keys;keys.use_relative=False
    basis.interpolation='KEY_LINEAR'
    for f in frames:
        if f==START:key=basis
        else:
            key=obj.shape_key_add(name='Pumped material %03d'%f,from_mix=False);key.interpolation='KEY_LINEAR'
            key.data.foreach_set('co',np.asarray(coordinate_fn(f),dtype=np.float32).ravel())
        keys.eval_time=key.frame;keys.keyframe_insert('eval_time',frame=f)
    interpolate(keys)
    return obj


def quads(rows, columns):
    return [(row*columns+j,row*columns+(j+1)%columns,(row+1)*columns+(j+1)%columns,(row+1)*columns+j)
            for row in range(rows-1) for j in range(columns)]


def progression(frame):
    return (frame-START)/(END-START), (frame-START)/24.


def outlet(frame):
    amount,t=progression(frame)
    x=-.115+.264*amount+.043*sin(t*1.43)+.008*sin(t*5.87)
    y=.105-.123*amount+.030*sin(t*1.76+.2)
    z=.83-.10*amount+.025*cos(t*2.52)
    return x,y,z


def perimeter(theta, f):
    u,t=progression(f)
    advance=max(0.,min(1.,(f-109)/(END-109)))**.69
    lobes=1+.090*np.sin(3*theta+.36)+.046*np.sin(5*theta-1.24)+.021*np.sin(8*theta+1.43)+.018*np.sin(13*theta-.53)
    split=.035*np.sin(2*theta-1.36*t)+.019*np.sin(6*theta+.95*t)
    return (.22+.856*advance)*lobes + advance*split


def pulp_height(x,y,f):
    u,t=progression(f);ox,oy,_=outlet(f)
    dep=max(0.,min(1.,(f-108)/18.))
    px=x-ox-.047;py=y-oy-.024
    r=np.sqrt((px*1.03)**2+(py*1.30)**2);a=np.arctan2(py,px)
    crest1=np.exp(-((r-.19-.027*np.sin(2*a+.57*t))/.101)**2)
    crest2=np.exp(-((r-.41-.065*np.cos(3*a-.65*t))/.100)**2)
    slump=(.50+.50*np.sin(14*r+5.5*r*r-1.55*a-1.56*t+.80*np.sin(3*a+.65)+1.62*np.sin(4.6*x+5.7*y)))**3
    rough=.007*np.sin(61*x+14*y+1.93*np.sin(15*y))+.0045*np.sin(38*y-27*x+.9*np.sin(31*x))
    return -.085+.112*u+dep*(.19*np.exp(-(r/.39)**2)+.047*crest1+.018*crest2+.019*slump*np.exp(-r*1.74)+rough)


def placing_surface(collection,m):
    cols=160;rings=44;angles=np.arange(cols)*tau/cols
    # A low, unsupported edge settles into the spaces between the bars. The
    # underside closes below the steel, so grazing views never reveal a floating sheet.
    fractions=np.linspace(.008,1,rings)[:,None]
    cs,ss=np.cos(angles),np.sin(angles)
    def geometry(f):
        u,t=progression(f);front=perimeter(angles,f)
        rr=fractions*front
        x=-.102+rr*cs*1.21+.037*fractions**2
        y=.065+rr*ss*.91-.063*fractions**2
        z=pulp_height(x,y,f)-.132*fractions**6-.056*fractions**24
        outer=np.column_stack((x[-1]*.998,y[-1]*.998,np.minimum(z[-1]-.069,-.24)))
        return np.vstack((np.stack((x,y,z),axis=-1).reshape(-1,3),outer,[[-.102,.065,pulp_height(-.102,.065,f)]]))
    faces=quads(rings+1,cols)
    faces += [(cols*(rings+1),j,(j+1)%cols) for j in range(cols)]
    # The visible normals face the sky.
    faces=[tuple(reversed(face)) for face in faces[:-cols]]+faces[-cols:]
    animated_surface(collection,'Concrete placement | folded contact mound and progressive slump front',geometry,faces,[m['paste']],every=3)

    # The previous lift is still below the top steel. It throws a soft
    # specular streak through the grid but never jumps to the finished level.
    nx,ny=39,51
    def bed(f):
        u,t=progression(f);pts=[]
        for j in range(ny):
            y=-5+10*j/(ny-1);lip=-.065+.18*sin(2*y+.6)+.112*sin(4.7*y-.4)+.58*u
            for i in range(nx):
                k=i/(nx-1);x=-5.4+(lip+5.4)*k
                z=-.093+.067*u-.147*k**11+.014*sin(6*x+1.3*y)+.008*sin(5.2*y-3.4*x)
                pts.append((x,y,z))
        return pts
    grid=[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(ny-1) for i in range(nx-1)]
    animated_surface(collection,'Concrete placement | wet lift visible between reinforcement',bed,grid,[m['bed']],every=14)


def delivery_end(collection,m):
    nr=48;phase=np.arange(nr)*tau/nr
    # A hollow cut rubber mouth, small steel ferrules and an external ribbed guard.
    profile=[(-.064,.073,'rubber'),(-.068,.084,'worn'),(-.054,.102,'worn'),(-.029,.108,'worn'),
             (.01,.109,'rubber'),(.039,.112,'rubber'),(.058,.109,'rubber')]
    for h in np.arange(.080,.369,.033):
        profile.extend([(h,.106,'rubber'),(h+.009,.111,'worn'),(h+.018,.105,'rubber')])
    profile.extend([(.379,.106,'rubber'),(.387,.116,'steel'),(.400,.117,'steel'),(.413,.109,'worn'),
                    (.457,.109,'rubber'),(.466,.119,'steel'),(.481,.121,'steel'),(.496,.107,'worn')])
    for h in np.linspace(.514,2.55,52):profile.append((h,.106+.002*np.sin(4*h), 'rubber'))
    def tube_axis(h,f):
        x,y,z=outlet(f);u,t=progression(f)
        return x-.20*h+.047*h*h+.017*sin(3*h+t*.68)*h, y-.10*h+.023*h*h, z+h
    def hose(f):
        result=[]
        for h,r,_ in profile:
            x,y,z=tube_axis(h,f)
            # Mild ovality and the fabric shell's raised longitudinal seam.
            radius=r*(1.0+.019*np.cos(2*phase+.44)+.012*np.maximum(np.cos(phase-.4),0.)**20)
            result.append(np.column_stack((x+radius*np.cos(phase),y+radius*np.sin(phase),np.full(nr,z))))
        return np.vstack(result)
    mats=[m['rubber'],m['worn'],m['steel']]
    ids=[['rubber','worn','steel'].index(profile[row][2]) for row in range(len(profile)-1) for _ in range(nr)]
    animated_surface(collection,'Pump delivery | textile rubber end, cut lip and steel ferrules',hose,quads(len(profile),nr),mats,ids,every=4)

    # Raised clamp lugs are fixed to the hose close to the ferrules.
    q=Parts()
    for z in (.398,.47):
        q.box((-.060,-.111,z),(.105,.068,.061),m['steel']);q.box((.053,-.109,z),(.060,.068,.061),m['steel'])
        q.rod((-.118,-.137,z),(.089,-.137,z),.021,m['steel'],12)
        q.rod((-.116,-.137,z),(-.076,-.137,z),.031,m['worn'],6)
    fitting=q.obj('Pump delivery | clamp ears, hinge and hexagonal bolts',collection)
    shot_gate(fitting)
    for f in range(START,END+3,3):
        x,y,z=tube_axis(.43,f);fitting.location=(ORIGIN[0]+x,ORIGIN[1]+y,ORIGIN[2]+z-.43);fitting.keyframe_insert('location',frame=f)

    cols=55;rows=42
    a=np.arange(cols)*tau/cols;s=np.linspace(0,1,rows)[:,None]
    def stream(f):
        u,t=progression(f);x,y,z=outlet(f);mouth=z-.045
        hit=float(pulp_height(x+.045,y+.025,f))
        extent=min(1.,.10+(f-START)*.129)
        drop=(mouth-hit+.019)*s*extent
        bend=s*s*.039;timephase=2.8*t
        xc=x+.032*s+bend+.010*s*np.sin(8*s-6.5*t)
        yc=y+.018*s+.009*s*np.cos(7*s-6.4*t+1.1)
        wave=.052*np.sin(15*s-7.6*t+2*a+.7*np.sin(4*a))+ .039*np.sin(24*s-12.6*t-3*a)
        ridges=.068*np.cos(5*a+4*s-timephase)+.042*np.sin(9*a-3*s+1.1*t)
        r=.0755*(1-.229*s+.50*s**9*extent)*(1+wave+ridges)
        body=np.stack((xc+r*np.cos(a),yc+r*np.sin(a),np.broadcast_to(mouth-drop,(rows,cols))),axis=-1).reshape(-1,3)
        # The first plug of paste has a rounded dropping nose until it reaches the mat.
        tip=[]
        for factor,advance in ((.84,.035),(.29,.066)):
            tip.append(np.column_stack((xc[-1,0]+r[-1]*factor*np.cos(a[0]), yc[-1,0]+r[-1]*factor*np.sin(a[0]),np.full(cols,mouth-drop[-1,0]-advance))))
        return np.vstack([body,*tip])
    faces=quads(rows+2,cols)
    # Row zero is the top of the falling stream.
    faces=[tuple(reversed(face)) for face in faces]
    last=(rows+1)*cols;faces.append(tuple(reversed(range(last,last+cols))))
    animated_surface(collection,'Pumped concrete | moving free-fall with granular broken surface',stream,faces,[m['flow']],every=2)


def aggregate(collection,m):
    rng=Random(101131)
    count=620;vertices=7
    angles=np.asarray([rng.uniform(0,tau) for _ in range(count)])
    frac=np.asarray([rng.random()**.57 for _ in range(count)])
    rub=np.asarray([rng.uniform(.15,1.) for _ in range(count)])
    radii=np.asarray([rng.uniform(.0032,.0108)*(1.70 if i%8==0 else 1.) for i in range(count)])
    seed=[]
    faces=[];indices=[]
    # Half-submerged, fractured seven-point pebbles. Several neighbouring flecks
    # share the paste colour where cement has covered the top of a stone.
    for i in range(count):
        rot=rng.uniform(0,tau)
        offsets=[]
        for j,(h,r) in enumerate([(-.45,.7),(-.4,.9),(-.4,1),(-.40,.82),(.25,.69),(.48,.54),(.21,.74)]):
            a=(tau*(j if j<4 else j-4)/(4 if j<4 else 3))+rot+(.24 if j>=4 else 0)
            offsets.append((r*cos(a),r*sin(a)*rng.uniform(.73,1.03),h*rng.uniform(.52,1.14)))
        seed.append(offsets)
        material=rng.choices(range(4),weights=(.42,.16,.14,.28))[0]
        for face in [(0,1,4),(1,5,4),(1,2,5),(2,3,6),(2,6,5),(3,0,6),(0,4,6),(4,5,6)]:
            faces.append(tuple(i*vertices+k for k in face));indices.append(material)
    seed=np.asarray(seed)*radii[:,None,None]
    def pebbles(f):
        u,t=progression(f);rr=frac*perimeter(angles,f)
        x=-.102+rr*np.cos(angles)*1.21+.037*frac*frac
        y=.065+rr*np.sin(angles)*.91-.063*frac*frac
        z=pulp_height(x,y,f)-.132*frac**6-.056*frac**24
        # A varying meniscus exposes or covers the chips as a fold passes.
        z-=radii*(-.06+.38*rub+.19*np.sin(.85*t+angles)*rub)
        return (np.stack((x,y,z),axis=-1)[:,None,:]+seed).reshape(-1,3)
    animated_surface(collection,'Concrete placement | angular aggregate embedded in the moving paste',pebbles,faces,[m['darkgrain'],m['lightgrain'],m['brownstone'],m['paste']],indices,every=4,smooth=False)

    # Adhered dry mortar on the lip and guard, mainly pin-sized chips with a few
    # irregular thumbnail-sized smears. All pieces remain attached to the rubber.
    chipv=[];chipfaces=[];chipidx=[]
    for i in range(65):
        a=rng.uniform(0,tau);h=rng.uniform(-.035,.34)*rng.random()
        radius=.108 if h>0 else .103
        w=rng.uniform(.0007,.0065)*(1.85 if i%11==0 else 1.)
        center=np.array([-.20*h+radius*cos(a),-.10*h+radius*sin(a),h])
        tangent=np.array([-sin(a),cos(a),0]);out=np.array([cos(a),sin(a),0]);up=np.array([0.,0,1.])
        pts=[center+np.cos(tau*j/6)*w*tangent+np.sin(tau*j/6)*w*rng.uniform(.8,2.2)*up for j in range(6)]
        base=len(chipv);chipv.extend(pts+[center+out*w*.52]);chipfaces.extend([(base+j,base+(j+1)%6,base+6) for j in range(6)])
        chipidx.extend([i%2]*6)
    seedv=np.asarray(chipv)
    def flecks(f):return seedv+np.asarray(outlet(f))
    animated_surface(collection,'Pump delivery | cement residue on the flexible guard',flecks,chipfaces,[m['bed'],m['lightgrain']],chipidx,every=4)


def source_light(collection,name,eye,aim,size,energy,tint):
    lamp=bpy.data.lights.new(name,'AREA');lamp.shape='RECTANGLE';lamp.size, lamp.size_y=size
    lamp.energy=energy;lamp.color=tint
    obj=bpy.data.objects.new(name,lamp);collection.objects.link(obj)
    obj.location=Vector(ORIGIN)+Vector(eye)
    obj.rotation_euler=(Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    shot_gate(obj)


def pour_camera(scene,collection):
    marker=next(marker for marker in scene.timeline_markers if marker.frame==START)
    source=marker.camera;cam=source.copy();cam.data=source.data.copy();cam.name='02 · Under the delivery hose'
    cam.animation_data_clear();cam.data.animation_data_clear();collection.objects.link(cam)
    for f,eye,aim,focus,lens,stop in [
        (103,(-1.61,-2.27,1.31),(.04,.04,.26),(.0,.055,.32),45,6.3),
        (149,(-1.85,-2.42,1.21),(.066,.027,.255),(.10,.033,.12),44,7.1),
        (200,(-2.53,-2.91,1.33),(.079,.05,.26),(.12,.05,.13),42,8.)]:
        cam.location=Vector(ORIGIN)+Vector(eye);cam.rotation_euler=(Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
        cam.data.lens=lens;cam.data.clip_start=.035;cam.data.dof.use_dof=True
        cam.data.dof.focus_distance=(Vector(focus)-Vector(eye)).length;cam.data.dof.aperture_fstop=stop
        for p in ('location','rotation_euler'):cam.keyframe_insert(p,frame=f)
        cam.data.keyframe_insert('lens',frame=f)
        for p in ('focus_distance','aperture_fstop'):cam.data.dof.keyframe_insert(p,frame=f)
    interpolate(cam);interpolate(cam.data)
    marker.camera=cam


def build_cinematic_pour(scene):
    """Improve the physical pour only in native frames 103–200, preserving all other cuts."""
    name='Cinematic placement | fresh concrete under the delivery hose'
    if bpy.data.collections.get(name):raise ValueError('Cinematic placement is already present')
    col=bpy.data.collections.new(name);scene.collection.children.link(col)
    m={
        'paste':noise_material('wet cement paste',(.079,.076,.067),(.181,.178,.159),408,.00265,(.29,.48),wet=True),
        'flow':noise_material('falling cement and sand',(.089,.087,.078),(.185,.181,.161),350,.0028,(.28,.46),wet=True,advection=.83),
        'bed':noise_material('cement below top steel',(.065,.066,.059),(.148,.145,.129),245,.003,(.36,.54),wet=True),
        'darkgrain':noise_material('paste-covered dark aggregate',(.066,.069,.067),(.135,.130,.119),244,.0012,(.37,.51),wet=True),
        'lightgrain':noise_material('pale aggregate and dried cement',(.145,.139,.120),(.259,.255,.229),320,.001,(.39,.59)),
        'brownstone':noise_material('iron-stained river aggregate',(.092,.077,.063),(.180,.153,.122),387,.0013,(.35,.49),wet=True),
        'rubber':noise_material('woven rubber hose sheath',(.013,.017,.018),(.054,.060,.056),490,.0016,(.46,.69)),
        'worn':noise_material('worn rubber guard',(.025,.027,.024),(.072,.068,.057),386,.0008,(.34,.50)),
        'steel':noise_material('abraded clamp steel',(.145,.142,.127),(.317,.313,.285),382,.0006,(.25,.46),metallic=.74)}
    replace_original_pour(col);placing_surface(col,m);delivery_end(col,m);aggregate(col,m)
    source_light(col,'Placement | raking surface light',(1.62,2.28,1.42),(.08,.13,.04),(1.95,.38),142.,(1.,.80,.61))
    source_light(col,'Placement | open sky return',(-1.23,.45,2.22),(0,.1,.1),(1.08,1.86),78.,(.72,.84,1.))
    pour_camera(scene,col)
    scene.frame_set(scene.frame_current)
    return col
