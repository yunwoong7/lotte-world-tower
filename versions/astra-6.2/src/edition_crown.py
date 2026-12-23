"""Close photography of the open lantern chord and its neighbouring seated member.

The tower geometry follows the published diagrid study. The internal root bead,
inspection light, temporary backing ring and individual handling marks are a
metre-scale film reconstruction. No historical field-inspection event is implied.
"""
from math import cos, exp, sin, pi, tau
from random import Random
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from cinematic_night_city import Nodes
from cinematic_details import _tube
from photography import interpolate
from realism_construction import scanned_finish
from site_works import Parts
from tower import Mesh, pt, cross_limit

NEW=(2497,2640)
ACTIVE=((571,690),(1321,1488),NEW)
Z=Vector((0.,0.,1.))
GROUP='Lantern | steel surfaces and inspection light'


def visibility(obj,intervals):
    states={1:True}
    for a,b in intervals:
        states[a-1]=True;states[a]=False;states[b]=False;states[b+1]=True
    for f,v in sorted(states.items()):
        for p in ('hide_render','hide_viewport'):
            setattr(obj,p,v);obj.keyframe_insert(p,frame=f)


def steel(name,low,high,metal,rough,size,grain):
    m=bpy.data.materials.new('Lantern finish | '+name)
    m.diffuse_color=(*high,1.);m.use_nodes=True
    b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*high,1)
    b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    scanned_finish(m,'rusty_metal_04',size,low,high,(.042,.47),(max(.18,rough-.14),min(.94,rough+.19)),grain,.79)
    return m


def finishes():
    iron=steel('oxygen-darkened inner steel',(.035,.044,.049),(.141,.147,.133),.77,.54,.44,.00036)
    rubbed=steel('drawn and locally polished steel',(.146,.161,.163),(.422,.427,.383),.86,.31,.38,.00012)
    weld=steel('cooled fill metal',(.076,.083,.079),(.256,.260,.224),.78,.44,.18,.00026)
    heat=steel('blue-brown heat affected scale',(.064,.061,.067),(.251,.208,.127),.73,.52,.24,.00021)
    primer=steel('iron oxide shop coat',(.093,.031,.022),(.269,.094,.055),.25,.68,.54,.00037)
    zinc=steel('guardrail coupler galvanizing',(.113,.119,.110),(.335,.353,.320),.67,.47,.29,.00032)
    chalk=steel('abraded line on assembly steel',(.179,.154,.075),(.541,.465,.275),.04,.83,.30,.00017)
    return dict(iron=iron,rubbed=rubbed,weld=weld,heat=heat,primer=primer,zinc=zinc,chalk=chalk)


def bearing():
    a=Vector(pt(520.6,56,-1));out=Vector((a.x,a.y,0)).normalized();right=Vector((-out.y,out.x,0))
    at=lambda x,y,z:a+right*x+out*y+Z*z
    foot=at(-.16,-.06,0.);mouth=at(-1.18,-.27,2.3)
    axis=(mouth-foot).normalized()
    u=(right-axis*axis.dot(right)).normalized()
    v=axis.cross(u).normalized()
    return at,mouth,axis,u,v


def ruled_surface(mesh,point,rows,n,materials):
    for k,((z0,r0),(z1,r1)) in enumerate(zip(rows,rows[1:])):
        ring=[]
        for z,r in ((z0,r0),(z1,r1)):
            for j in range(n):
                ang=tau*j/n
                ring.append(point(z,ang,r))
        mesh.group(ring,[(j,n+j,n+(j+1)%n,(j+1)%n) for j in range(n)],materials[k],True)


def open_collars(base):
    # The original distant mesh used solid cylinders for four short sleeves.
    # Hollow only these caps, retaining their exterior, rolled ends and all
    # other parts of the fitting. A lens can now travel inside the actual bore.
    _,mouth,axis,u,v=base
    obj=bpy.data.objects['Crown connection | gussets, witness welds, four guides']
    import bmesh
    bm=bmesh.new();bm.from_mesh(obj.data)
    discs=[]
    for face in bm.faces:
        if len(face.verts)!=30:continue
        centre=face.calc_center_median()
        delta=centre-mouth;z=delta.dot(axis)
        if -2.6 < z < -.1 and (delta-axis*z).length<.003:
            discs.append((face,centre))
    if len(discs)!=8:
        raise ValueError(f'Unexpected number of solid collar ends, {len(discs)}')
    for face,centre in discs:
        outer=list(face.verts);index=face.material_index
        inner=[bm.verts.new(centre+(v.co-centre).normalized()*.2438) for v in outer]
        for j,ov in enumerate(outer):
            k=(j+1)%len(outer)
            new=bm.faces.new((ov,outer[k],inner[k],inner[j]))
            new.material_index=index
        bm.faces.remove(face)
    bm.to_mesh(obj.data);bm.free();obj.data.update()


def bore(collection,m,base):
    at,mouth,axis,u,v=base
    def point(s,ang,r):
        return mouth+axis*s+(u*cos(ang)+v*sin(ang))*r
    work=Mesh()
    # Tubular skin stays structurally continuous all around. The inner shell
    # follows the original bore and encloses the rim of the backing strip.
    profile=[(-2.22,.241),(-1.88,.2407),(-1.443,.2411),(-.99,.2416),(-.616,.24145),(-.215,.2420),(-.048,.2422)]
    ruled_surface(work,point,profile,192,[m['iron']]*6)
    for centre,width in ((-.940,.052),(-1.70,.046)):
        rows=[(centre-width,.2415),(centre-width+.0018,.2358),(centre-width+.006,.2333),
              (centre+width-.003,.2335),(centre+width,.2359),(centre+width+.001,.2414)]
        ruled_surface(work,point,rows,192,[m['heat'],m['rubbed'],m['iron'],m['rubbed'],m['heat']])
    # Model the advancing solidification front across the curved bead. The toe
    # and the discoloured parent metal blend back into the bore at both edges.
    bead=Mesh();across_bead=[]
    for centre in (-.504,-1.346):
        n=1248;across=32;vs=[];fac=[]
        for j in range(n):
            theta=tau*j/n;drift=.0015*sin(theta*9)+.0007*cos(22*theta)
            width=.021*(1+.066*sin(13*theta)+.035*sin(23*theta))
            for k in range(across+1):
                t=(k/across-.5)*2;dist=t*width*1.44
                # The ripple curves back at its margins. A narrow crest throws a
                # shadow across the previous pool as the off-axis light passes.
                phase=119*theta+10.3*t*t+.72*sin(11*theta)+.33*sin(32*theta)
                crest=(.5+.5*cos(phase))**5
                body=max(0.,1-(t/.74)**2)**1.45
                heat=.00015+.00021*exp(-((abs(t)-.80)/.13)**2)
                rad=.24134-heat-body*(.0060+.00205*crest+.00062*sin(3*theta))
                vs.append(point(centre+dist+drift,theta,rad))
                across_bead.append(abs(t))
        for j in range(n):
            for k in range(across):
                a=j*(across+1)+k;b=((j+1)%n)*(across+1)+k
                fac.append((a,a+1,b+1,b))
        bead.group(vs,fac,m['iron'],True)
    obj=bead.object(collection,'Lantern | overlapping weld pools and heat-affected steel')
    gradient=obj.data.attributes.new('Distance from bead centre','FLOAT','POINT')
    gradient.data.foreach_set('value',across_bead)
    glaze=m['iron'].copy();glaze.name='Lantern finish | polished weld fading into heat-affected steel'
    obj.data.materials[0]=glaze
    g=Nodes(glaze.node_tree);bs=g.t.nodes['Principled BSDF']
    height=g.n('ShaderNodeAttribute',attribute_name=gradient.name).outputs['Fac']
    color=bs.inputs['Base Color'].links[0].from_socket
    roughness=bs.inputs['Roughness'].links[0].from_socket
    band=g.ramp(height,[(0,(.00,)*3),(.39,(.01,)*3),(.61,(.57,)*3),(.71,(.76,)*3),(.88,(.28,)*3),(1,(0,)*3)],'Temper colour')
    polish=g.ramp(height,[(0,(.54,)*3),(.44,(.50,)*3),(.71,(.02,)*3),(1,(0,)*3)],'Weld face')
    g.set(bs.inputs['Base Color'],g.rgb('MIX',g.rgb('MIX',color,(.097,.074,.061,1),band),(.205,.217,.208,1),polish))
    g.set(bs.inputs['Roughness'],g.rgb('MIX',roughness,(.29,.29,.29,1),polish))
    micro=g.n('ShaderNodeTexNoise');micro.inputs['Scale'].default_value=1150;micro.inputs['Detail'].default_value=2.5
    g.set(micro.inputs[0],g.n('ShaderNodeNewGeometry').outputs['Position'])
    grain=g.n('ShaderNodeBump');grain.inputs['Distance'].default_value=.00022;grain.inputs['Strength'].default_value=.24
    g.set(grain.inputs['Normal'],bs.inputs['Normal'].links[0].from_socket);g.set(grain.inputs['Height'],micro.outputs['Fac'])
    g.set(bs.inputs['Normal'],grain.outputs[0]);visibility(obj,ACTIVE)
    # An axial seam may still be traced between the two circumferential bands.
    for theta in (.67,):
        pts=[point(-1.98+t*.0063,theta+.003*sin(t*.19),.2410) for t in range(304)]
        _tube(work,pts,.0037,m['weld'],10)
    rng=Random(32871)
    for _ in range(148):
        s=rng.uniform(-1.88,-.07);az=rng.uniform(0,tau);length=rng.uniform(.012,.13)
        pts=[point(s+length*i/5,az+.007*sin(pi*i/5)+i*.0003,.2400) for i in range(6)]
        _tube(work,pts,rng.uniform(.00017,.00065),m['rubbed'] if rng.random()<.61 else m['heat'],4,True)
    ob=work.object(collection,'Lantern | rolled inner wall, backing land, root seams and handling scratches')
    visibility(ob,ACTIVE)
    # Localised abrasion and axial match marks are specific to the upper steelwork.
    rim=Mesh()
    for j in range(7):
        ang=.9+j*.046
        pts=[point(-.014-i*.0021,ang+.004*sin(i/2),.3113) for i in range(7)]
        _tube(rim,pts,.0006,m['chalk'],5,True)
    rimobj=rim.object(collection,'Lantern | shop-layout marks at the open chord')
    visibility(rimobj,ACTIVE)


def access_plate(collection,base):
    at,mouth,axis,u,v=base
    folder=Path(__file__).resolve().parents[1]/'assets/edition_crown'
    mat=bpy.data.materials.new('Lantern finish | worn diamond plate walkway')
    mat.use_nodes=True
    t=mat.node_tree;shader=t.nodes['Principled BSDF'];shader.inputs['Metallic'].default_value=.62
    uv=t.nodes.new('ShaderNodeUVMap');uv.uv_map='Rolled tread metres'
    values={}
    for field in ('diff','rough','disp'):
        path=folder/f'metal_plate_{field}_4k.jpg'
        img=bpy.data.images.load(str(path),check_existing=True)
        img.colorspace_settings.name='sRGB' if field=='diff' else 'Non-Color'
        img['Licence and source']='Rob Tuytel · CC0 1.0 · https://polyhaven.com/a/metal_plate'
        img.pack();img.filepath='//assets/edition_crown/'+path.name
        node=t.nodes.new('ShaderNodeTexImage');node.image=img
        t.links.new(uv.outputs[0],node.inputs[0]);values[field]=node.outputs['Color']
    t.links.new(values['diff'],shader.inputs['Base Color']);t.links.new(values['rough'],shader.inputs['Roughness'])
    bump=t.nodes.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.0046;bump.inputs['Strength'].default_value=.73
    t.links.new(values['disp'],bump.inputs['Height']);t.links.new(bump.outputs['Normal'],shader.inputs['Normal'])
    q=Mesh();coords=[]
    for i in range(7):
        x0,x1=-3.995+i*1.2,-3.995+(i+1)*1.2-.009
        for j in range(2):
            y0,y1=-.794+j*1.30,-.794+(j+1)*1.30-.009
            xy=((x0,y0),(x1,y0),(x1,y1),(x0,y1))
            q.face([at(x,y,-1.1845) for x,y in xy],mat)
            coords.extend([(x/.50+.19*i,y/.50+.12*j) for x,y in xy])
    ob=q.object(collection,'Lantern | bolted access tread plates between the crane and the joint')
    layer=ob.data.uv_layers.new(name='Rolled tread metres')
    layer.data.foreach_set('uv',[n for xy in coords for n in xy])
    visibility(ob,((571,678),(1321,1488),NEW))


def landing(collection,m,base):
    at,mouth,axis,u,v=base
    q=Parts()
    # Clip plates join the temporary grating on its supporting angle. The
    # cable hangs from two separate retainers rather than floating in air.
    for x in (-3.8,-2.2,-.6,1.0,2.6,4.2):
        for z in (-.14,-.69):
            q.rod(at(x-.077,1.73,z),at(x+.077,1.73,z),.043,m['zinc'],20)
            q.rod(at(x,1.697,z),at(x,1.677,z),.017,m['rubbed'],6)
    for x in (-2.9,-1.8,-.7,.4,1.5,2.6):
        for y in (.31,1.31):
            q.rod(at(x,y,-1.184),at(x,y,-1.168),.040,m['zinc'],20)
            q.rod(at(x,y,-1.168),at(x,y,-1.149),.019,m['rubbed'],6)
    obj=q.obj('Lantern | galvanized couplers and clips on construction landing',collection)
    visibility(obj,((571,678),(1321,1488),NEW))
    # Neck plates and real bolts on the upper collar rings read when the
    # macro camera finally releases the member and the apex comes into view.
    for idx,(z0,z1) in enumerate(zip((509.,520.6,531.2,541.,548.5),(520.6,531.2,541.,548.5,555.))):
        p=Parts();realring=5+idx
        for j in range(8):
            i=j*14+(7 if realring%2 else 0)
            if not cross_limit(z0,i*tau/112):continue
            o=Vector(pt(z0,i,-1));outside=Vector((o.x,o.y,0)).normalized()
            side=Z.cross(outside)
            for sign in (-1,1):
                a=o+sign*side*.056+Z*.055;b=o+sign*side*.225+Z*.419
                p.rod(a+outside*.195,b+outside*.195,.046,m['iron'],8)
                for t in (.22,.77):
                    v0=a.lerp(b,t)+outside*.223
                    p.rod(v0,v0+outside*.022,.031,m['zinc'],20)
                    p.rod(v0+outside*.022,v0+outside*.046,.023,m['rubbed'],6)
        ob=p.obj('Lantern | collar connection returns on ring %02d'%realring,collection)
        original=bpy.data.objects['Diagrid | paired diagonals and collar ring %02d'%realring]
        if original.animation_data:
            ob.animation_data_create()
            ob.animation_data.action=original.animation_data.action
            ob.animation_data.action_slot=original.animation_data.action_slot


def head_and_camera(scene,coll,base):
    at,mouth,axis,u,v=base
    # A slender camera can follow the clear axis. The open throat is about
    # half a metre across. The lamp stays inside the clear radius, a little
    # behind and beside the lens as a practical inspection head would be.
    stations=[
        (2497,(-.165,.165,.61),(.094,-.166,-.17),34,5.0),
        (2517,(.022,.007,.22),(.107,-.193,-.39),32,5.0),
        (2538,(.025,-.015,-.145),(.189,-.151,-.504),29,5.6),
        (2559,(.060,-.060,-.333),(.227,-.072,-.504),32,7.1),
        (2579,(.054,-.084,-.402),(.216,.090,-.505),34,8.0),
        (2596,(.014,-.029,-.55),(.198,.133,-.673),32,6.3),
        (2611,(-.011,-.009,-.40),(.200,.114,-.70),27,6.3),
        (2628,(-.062,.108,.19),(.127,.140,-.43),30,6.0),
        (2640,(-.255,.449,.58),(.059,.120,-.19),32,6.3),
    ]
    point=lambda p:mouth+u*p[0]+v*p[1]+axis*p[2]
    data=bpy.data.cameras.new('Inspection | probe travel, close focus');data.sensor_width=36
    data.clip_start=.008;data.clip_end=40000;data.dof.use_dof=True;data.dof.aperture_blades=9
    cam=bpy.data.objects.new('Crown · 열린 강관의 접합 턱을 따라서',data);coll.objects.link(cam)
    light=bpy.data.lights.new('Inspection head | two close emitters','AREA')
    light.shape='DISK';light.size=.052
    lamp=bpy.data.objects.new('Inspection | small offset lamp following the lens',light);coll.objects.link(lamp)
    visibility(lamp,(NEW,))
    focus_surfaces=[BVHTree.FromPolygons([v.co for v in ob.data.vertices],[p.vertices[:] for p in ob.data.polygons])
                    for ob in coll.objects if ob.name.startswith(('Lantern | overlapping weld pools','Lantern | rolled inner wall'))]
    last_euler=None
    def sample(f,idx):
        if f<=stations[0][0]:return Vector(stations[0][idx]) if idx<3 else stations[0][idx]
        if f>=stations[-1][0]:return Vector(stations[-1][idx]) if idx<3 else stations[-1][idx]
        j=next(i for i in range(len(stations)-1) if stations[i+1][0]>=f)
        a,b=stations[j],stations[j+1];before=stations[max(j-1,0)];after=stations[min(j+2,len(stations)-1)]
        val=lambda row: Vector(row[idx]) if idx<3 else row[idx]
        t=(f-a[0])/(b[0]-a[0]);span=b[0]-a[0]
        ma=(val(b)-val(before))*span/(b[0]-before[0]);mb=(val(after)-val(a))*span/(after[0]-a[0])
        return (2*t**3-3*t*t+1)*val(a)+(t**3-2*t*t+t)*ma+(-2*t**3+3*t*t)*val(b)+(t**3-t*t)*mb
    for f in [*range(2497,2640,2),2640]:
        eye=point(sample(f,1));aim=point(sample(f,2));target=aim-eye
        rot=target.to_track_quat('-Z','Y').to_euler('XYZ',last_euler)
        last_euler=rot.copy();cam.location=eye;cam.rotation_euler=rot
        cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_euler',frame=f)
        data.lens=sample(f,3);data.keyframe_insert('lens',frame=f)
        focus=target.length
        macro=max(0.,min(1.,(f-2525)/11.,(2621-f)/12.))
        if macro:
            hits=[distance for surface in focus_surfaces
                  for point_hit,normal,face,distance in [surface.ray_cast(eye,target.normalized())] if point_hit is not None]
            if hits:focus+=macro*(min(hits)-focus)
        data.dof.focus_distance=focus;data.dof.aperture_fstop=sample(f,4)+3.*macro
        data.dof.keyframe_insert('focus_distance',frame=f);data.dof.keyframe_insert('aperture_fstop',frame=f)
        # The short arc of the beam makes the weld toe readable on the side
        # wall even while the lens points along the chord.
        lamp.location=eye-u*.068+v*.071-target.normalized()*.045
        sweep=sin(pi*(f-2497)/143)
        lamp.rotation_euler=(aim+v*.035*sweep-lamp.location).to_track_quat('-Z','Y').to_euler()
        lamp.keyframe_insert('location',frame=f);lamp.keyframe_insert('rotation_euler',frame=f)
        light.energy=2.3+1.7*sweep;light.color=(1.,.89,.75)
        light.keyframe_insert('energy',frame=f)
    interpolate(cam);interpolate(data);interpolate(lamp)
    scene.timeline_markers.new(cam.name,frame=NEW[0]).camera=cam


def apply(scene):
    if bpy.data.collections.get(GROUP):raise ValueError('Lantern close photography already installed')
    frame=scene.frame_current;coll=bpy.data.collections.new(GROUP);scene.collection.children.link(coll)
    m=finishes();base=bearing()
    open_collars(base)
    bore(coll,m,base);landing(coll,m,base);access_plate(coll,base);head_and_camera(scene,coll,base)
    coll['Sources']='Chang Minwoo Structural Consultants · MIDAS SQUARE 24, pp. 32–33. Lotte E&C, pp. 10, 21 and 26. Shop surface and inspection photography are interpreted.'
    scene.frame_set(frame)
    return coll
