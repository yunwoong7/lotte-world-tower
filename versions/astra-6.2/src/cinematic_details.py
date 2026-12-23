"""Two native photographic inserts for the construction edit (Blender 5.2)."""
from math import cos, pi, sin, tau
from random import Random

import bpy
from mathutils import Matrix, Quaternion, Vector

from tower import N, Mesh, cross_limit, mat, mix, pt, subcoll


FOUNDATION = (1153, 1320)
CROWN = (1321, 1488)


def _curves(action):
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                yield from bag.fcurves


def _snapshot_stages():
    # Only extend original completed actions. An already-authored later sequence
    # has its own timing and must keep its own state through these new cuts.
    for action in list(bpy.data.actions):
        curves = list(_curves(action))
        if any(any(k.co.x >= 1200 for k in fc.keyframe_points) for fc in curves):
            continue
        for fc in curves:
            if not fc.keyframe_points:
                continue
            base, mat_value, crown_value = (fc.evaluate(t) for t in (1152, 105, 628))
            if (fc.data_path not in ('hide_render','hide_viewport') and
                (action.name.startswith('Wind-softened light') or action.name.startswith('Aerial lights'))):
                # These meshes are invisible during both construction shots.
                # Keep the entire original light's curved wind/drift or age
                # track. Preserve its terminal tangent when returning the
                # original end pose for the new lakeshore cut.
                last=fc.keyframe_points[-1]
                old_left,old_right=last.handle_left.copy(),last.handle_right.copy()
                last.handle_left_type='FREE';last.handle_right_type='FREE'
                last.handle_left=old_left;last.handle_right=old_right
                fc.keyframe_points.insert(1489,base,options={'FAST'}).interpolation='CONSTANT'
                fc.update()
                continue
            # A few original light/haze actions finish just beyond the original
            # end. Their invisible tails must not materialise in the works shots.
            for key in reversed(list(fc.keyframe_points)):
                if key.co.x > 1152.001:
                    fc.keyframe_points.remove(key, fast=True)
            for f, val in ((1152, base), (1153, mat_value), (1321, crown_value), (1489, base)):
                key = fc.keyframe_points.insert(f, val, options={'FAST'})
                key.interpolation = 'CONSTANT'
            fc.update()


def _gate(obj, interval):
    a, b = interval
    for f, hide in ((1, True), (a-1, True), (a, False), (b, False), (b+1, True)):
        for path in ('hide_viewport', 'hide_render'):
            setattr(obj, path, hide)
            obj.keyframe_insert(path, frame=f)


def _tube(mesh, points, radius, material, sides=7, taper=False):
    points = list(map(Vector, points))
    rings, faces = [], []
    prev = None
    for j, p in enumerate(points):
        direction = (points[min(j+1,len(points)-1)] - points[max(0,j-1)]).normalized()
        u = (direction.orthogonal() if prev is None else prev-direction*prev.dot(direction)).normalized()
        v = direction.cross(u)
        prev = u
        r = radius * (.54 if taper and j in (0,len(points)-1) else 1.)
        rings.extend(p+r*(u*cos(tau*i/sides)+v*sin(tau*i/sides)) for i in range(sides))
        if j:
            for i in range(sides):
                n=(i+1)%sides
                faces.append(((j-1)*sides+i,(j-1)*sides+n,j*sides+n,j*sides+i))
    mesh.group(rings,faces,material,True)


def _steel(name,lo,hi,scale,bump,rough,metal):
    material=mat(name,hi,rough,metal,lo,scale,bump)
    tree=material.node_tree
    shader=tree.nodes.get('Principled BSDF')
    tex=next(n for n in tree.nodes if n.type=='TEX_COORD')
    macro=next(n for n in tree.nodes if n.type=='TEX_NOISE')
    # Meter-scale object coordinates keep oxidation, scale and pits meaningful at a close focus.
    texture=tree.nodes.new('ShaderNodeTexNoise')
    texture.inputs['Scale'].default_value=scale*12.
    texture.inputs['Detail'].default_value=2.6
    tree.links.new(tex.outputs['Object'],texture.inputs['Vector'])
    grain=tree.nodes.new('ShaderNodeBump')
    grain.inputs['Strength'].default_value=.24
    grain.inputs['Distance'].default_value=bump*.20
    tree.links.new(texture.outputs['Fac'],grain.inputs['Height'])
    coarse=next(n for n in tree.nodes if n.type=='BUMP' and n!=grain)
    tree.links.new(coarse.outputs['Normal'],grain.inputs['Normal'])
    tree.links.new(grain.outputs['Normal'],shader.inputs['Normal'])
    polish=tree.nodes.new('ShaderNodeMapRange')
    polish.inputs['To Min'].default_value=max(.15,rough-.20)
    polish.inputs['To Max'].default_value=min(.89,rough+.15)
    tree.links.new(macro.outputs['Fac'],polish.inputs['Value'])
    tree.links.new(polish.outputs['Result'],shader.inputs['Roughness'])
    return material


def _area(collection,name,eye,aim,size,power,tint,interval):
    light=bpy.data.lights.new(name,'AREA')
    light.shape='RECTANGLE';light.size=size[0];light.size_y=size[1]
    light.energy=power;light.color=tint
    obj=bpy.data.objects.new(name,light);collection.objects.link(obj)
    obj.location=eye;obj.rotation_euler=(Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    _gate(obj,interval)
    return obj


def _camera(scene,collection,name,interval,poses):
    cam=bpy.data.cameras.new(name);cam.sensor_width=36;cam.clip_start=.015;cam.clip_end=38000
    cam.dof.use_dof=True;cam.dof.aperture_blades=9;cam.dof.aperture_ratio=1.03
    ob=bpy.data.objects.new(name,cam);collection.objects.link(ob)
    a,b=interval
    last=None
    for f in sorted(set(range(a,b+1,3))|{b}):
        t=(f-a)/(b-a)
        eye,aim,focus,mm,stop=poses(t)
        eye,aim,focus=map(Vector,(eye,aim,focus))
        q=(aim-eye).to_track_quat('-Z','Y')
        rot=q.to_euler('XYZ',last) if last is not None else q.to_euler()
        last=rot.copy();ob.location=eye;ob.rotation_euler=rot
        ob.keyframe_insert('location',frame=f);ob.keyframe_insert('rotation_euler',frame=f)
        cam.lens=mm;cam.keyframe_insert('lens',frame=f)
        cam.dof.focus_distance=(focus-eye).length;cam.dof.aperture_fstop=stop
        cam.dof.keyframe_insert('focus_distance',frame=f);cam.dof.keyframe_insert('aperture_fstop',frame=f)
    scene.timeline_markers.new(name,frame=a).camera=ob
    return ob


def _tie_pincers(collection, origin, steel):
    dark=_steel('forged pincer jaws',(.026,.028,.026),(.093,.092,.075),131,.00027,.46,.77)
    handle=mat('dark oxide red tool grips',(.24,.067,.033),.77,.07,(.079,.034,.025),78,.0005)
    root=bpy.data.objects.new('Foundation | tie pincers finishing the twist',None)
    collection.objects.link(root)
    direction=Vector((.59,-.44,.68)).normalized()
    wide=Vector((.60,.78,0))
    wide=(wide-direction*direction.dot(wide)).normalized()
    depth=direction.cross(wide)
    rotation=Matrix((wide,depth,direction)).transposed().to_quaternion()
    working=(1153,1191)
    hinge=.050
    for side in (-1,1):
        metal=Mesh()
        # Plan profile of a forged, curved end-cutting jaw with its crossing handle.
        shape=[(.0004,.001),(.009,.002),(.018,.010),(.023,.023),(.021,.037),
               (.012,.049),(.003,.059),(-.006,.076),(-.013,.112),(-.020,.163),
               (-.027,.185),(-.033,.185),(-.029,.155),(-.021,.106),(-.015,.074),
               (-.007,.054),(.004,.039),(.011,.032),(.014,.023),(.010,.016),(.002,.012)]
        vs=[(side*x,y,z-hinge) for y in (-.0046,.0046) for x,z in shape]
        n=len(shape)
        faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
        faces += [(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
        metal.group(vs,faces,dark)
        metal.bar((side*.0005,-.0045,.003-hinge),(side*.0005,.0045,.003-hinge),.00115,steel,8)
        grip=[(-side*.012,0,.105-hinge),(-side*.020,0,.15-hinge),(-side*.032,0,.192-hinge),(-side*.043,0,.232-hinge)]
        _tube(metal,grip,.0088,handle,14)
        obj=metal.object(collection,'Pincers | relieved forged jaw and dipped grip')
        obj.parent=root;obj.location.z=hinge
        bevel=obj.modifiers.new('Edges ground round by use','BEVEL');bevel.width=.0009;bevel.segments=2
        for frame,angle in ((1153,0),(1169,0),(1176,.15),(1191,.19)):
            obj.rotation_euler.y=side*angle;obj.keyframe_insert('rotation_euler',frame=frame)
        _gate(obj,working)
    riv=Mesh()
    riv.bar((0,-.007,hinge),(0,.006,hinge),.0095,dark,36)
    riv.bar((0,-.008,hinge),(0,-.007,hinge),.0074,steel,32)
    pin=riv.object(collection,'Pincers | peened pivot')
    pin.parent=root;_gate(pin,working)
    for f,turn,offset in ((1153,-.30,(0,0,0)),(1162,-.08,(0,0,0)),(1169,.19,(.001,0,.002)),
                          (1174,.20,(.008,-.003,.013)),(1181,.24,(.092,-.039,.12)),(1191,.32,(.43,-.10,.46))):
        root.location=origin+Vector(offset)
        root.rotation_euler=(rotation@Quaternion((0,0,1),turn)).to_euler()
        root.keyframe_insert('location',frame=f);root.keyframe_insert('rotation_euler',frame=f)
    _gate(root,working)


def _foundation(scene,collection):
    center=Vector((-18.,-20.,-11.125))
    def local(x,y,z):
        return center+Vector((x,y,z))
    body=_steel('mill scale in shade',(.038,.033,.027),(.196,.095,.048),44,.00165,.53,.73)
    rib=_steel('polished crowns of rolled ribs',(.077,.050,.035),(.256,.151,.085),80,.00080,.45,.79)
    binder=_steel('annealed tie wire',(.063,.063,.054),(.285,.273,.221),101,.00040,.46,.82)
    lower=_steel('lower mat steel',(.045,.041,.038),(.161,.114,.077),46,.0011,.56,.67)
    mesh=Mesh()
    def rod(start,axis,length,lift,tint,seed):
        # Two opposed sets of rolled, angled transverse ribs straddle the bar's longitudinal seams.
        rnd=Random(seed)
        axis=Vector(axis)
        h=Vector((-axis.y,axis.x,0))
        up=Vector((0,0,1))
        start=Vector(start)+up*lift
        radius=.0255
        mesh.bar(start,start+length*axis,radius,tint,32)
        for edge in (-1,1):
            mesh.bar(start+edge*radius*h,start+axis*length+edge*radius*h,.0020,rib,7)
        for k in range(int((length-.045)/.034)):
            ax=.019+k*.034+rnd.uniform(-.0009,.0009)
            for half in (0,1):
                points=[]
                for j in range(12):
                    u=j/11
                    angle=(.11+u*(pi-.21))+half*pi
                    centerline=start+(ax+(.012 if not half else -.012)*(u-.5))*axis
                    points.append(centerline+(radius+.00085)*(h*cos(angle)+up*sin(angle)))
                _tube(mesh,points,.00225,rib,6,True)
    for j in range(-3,4):
        rod(local(-1.65,j*.39,0),(1,0,0),3.65,0.,body,92+j)
    for j in range(-3,6):
        rod(local(j*.40,-1.22,0),(0,1,0),2.65,-.051,lower,118+j)
    # Wires saddle both directions of steel. Two gathered ends twist together
    # before spreading apart, so the tie has an actual readable profile.
    for i in range(-3,6):
        for j in range(-3,4):
            x,y=i*.40,j*.39
            sign=1 if (i+j)%2==0 else -1
            def w(dx,dy,dz):
                return local(x+sign*dx,y+dy,dz)
            p=[w(-.027,-.030,.015),w(-.015,-.022,.029),w(.010,.008,.031),
               w(.030,.034,.019),w(.038,.041,-.020),w(.037,.035,-.055),
               w(.017,.019,-.080),w(-.005,.002,-.081),w(-.030,-.027,-.066),
               w(-.039,-.040,-.028),w(-.036,-.036,.006),w(-.025,-.027,.028)]
            _tube(mesh,p,.00225,binder,9)
            for offset in (0,pi):
                twist=[]
                for r in range(22):
                    u=r/21;t=3.1*tau*u+offset
                    twist.append(w(-.025-.006*u+.00235*cos(t),-.027-.009*u+.00235*sin(t),.028+.022*u))
                end=twist[-1]
                drift=Vector((.019 if offset else -.016,-.011 if offset else .011,.011))
                _tube(mesh,twist+[end+drift*.51,end+drift],.00225,binder,9)
    close=mesh.object(collection,'Foundation | 51 mm rib relief and wrapped annealed tie ends')
    _gate(close,FOUNDATION)
    _tie_pincers(collection,local(-.031,-.035,.055),binder)
    old=bpy.data.objects.get('Close study | tied full-size deformed bars and chairs')
    if old:
        for prop in ('hide_viewport','hide_render'):
            setattr(old,prop,True);old.keyframe_insert(prop,frame=FOUNDATION[0])
    _area(collection,'Foundation | raking work light',local(.72,.94,.67),local(0,0,0),(.72,.22),24.,(1.,.72,.52),FOUNDATION)
    _area(collection,'Foundation | cool sky return',local(-.74,-.21,1.15),local(0,0,0),(1.65,.88),10.,(.68,.80,1.),FOUNDATION)
    def poses(t):
        s=t*t*(3-2*t)
        aim=local(-.008+.56*s,.008+.15*s,.022)
        r=.415+.32*t+1.58*t**2.6
        az=-2.41+.34*s-.15*sin(pi*t)
        eye=aim+Vector((r*cos(az),r*sin(az),.138+.19*t+.77*t**2.5))
        focus=local(-.026+.62*s,-.024+.176*s,.041-.018*s)
        return eye,aim,focus,56-20*s,4.6+3.7*s
    _camera(scene,collection,'13 · At the rebar saddle',FOUNDATION,poses)


def _crown(scene,collection):
    A=Vector(pt(520.6,56,-1))
    up=Vector((0,0,1));out=Vector((A.x,A.y,0)).normalized();right=Vector((-out.y,out.x,0))
    def lab(x,y,z):
        return A+x*right+y*out+z*up
    bottom=lab(-.16,-.06,0.)
    mouth=lab(-1.18,-.27,2.3)
    axis=(mouth-bottom).normalized()
    a=axis.orthogonal().normalized();b=axis.cross(a)
    oxide=_steel('primer worn at the cut',(.105,.047,.027),(.32,.143,.066),28,.0016,.53,.68)
    cut=_steel('machined bevel and scored end grain',(.18,.17,.142),(.44,.42,.347),210,.00040,.32,.88)
    bore=_steel('sheltered mill scale inside the bore',(.068,.065,.051),(.16,.151,.102),64,.0013,.66,.59)
    detail=Mesh()
    rows=[(-.172,.31065),(-.138,.3107),(-.101,.31085),(-.018,.3112),(-.004,.3098),(.0012,.3000),(.0017,.2940),(.0018,.2590),(.0007,.2512),(-.003,.2465),(-.039,.2457),(-.171,.2456)]
    mats=[oxide,oxide,oxide,oxide,cut,cut,cut,cut,cut,bore,bore]
    n=176
    for k,((z0,r0),(z1,r1)) in enumerate(zip(rows,rows[1:])):
        verts=[];fs=[]
        for z,r in ((z0,r0),(z1,r1)):
            for j in range(n):
                angle=tau*j/n
                deviation=.00030*sin(17*angle+.3)+.00020*cos(29*angle)
                verts.append(mouth+axis*(z+deviation)+(r+.00016*sin(19*angle))*(a*cos(angle)+b*sin(angle)))
        for j in range(n):
            j1=(j+1)%n;fs.append((j,j1,n+j1,n+j))
        detail.group(verts,fs,mats[k],k not in (5,6,7))
    rng=Random(1960)
    for i in range(70):
        ang=rng.uniform(0,tau)
        p=a*cos(ang)+b*sin(ang);q=-a*sin(ang)+b*cos(ang)
        rad=rng.uniform(.268,.297);end=rad-rng.uniform(.003,.014);skew=rng.uniform(-.009,.009)
        _tube(detail,[mouth+p*rad+axis*.0023,mouth+p*(rad+end)*.5+q*skew*.45+axis*.0024,mouth+p*end+q*skew+axis*.0022],.00030,bore,5,True)
    ring=detail.object(collection,'Crown | bare bevel, machining scores, outer primer and inner bore')
    _gate(ring,CROWN)
    _open_crown_bay(collection,mouth)
    _area(collection,'Crown | sheet steel sky bounce',lab(-.5,1.6,4.9),mouth,(2.8,1.6),60.,(.77,.85,1.),CROWN)
    _area(collection,'Crown | sun glancing across the bevel',lab(-4.2,-1.7,3.6),mouth,(2.1,.62),91.,(1.,.75,.54),CROWN)
    def poses(t):
        s=t*t*(3-2*t)
        r=.74+.30*t+4.2*s*s+136*s**3.5
        az=-.16+.66*s
        aim=mouth.lerp(Vector((0,0,511.5)),s**2.5)
        eye=mouth+(cos(az)*out+sin(az)*right)*r+right*(-.29*(1-s))+up*(.76+4.0*s+.18*r)
        focus=mouth.lerp(Vector((0.,0.,508.)),s**1.25)
        return eye,aim,focus,59.-31.*s,6.3+3.8*s
    _camera(scene,collection,'14 · From cut steel to the lantern',CROWN,poses)


def _open_crown_bay(collection,mouth):
    # In the under-construction bay the near chord is still waiting to be
    # lifted, leaving the machined end of the stub physically open.
    original=bpy.data.objects['Diagrid | paired diagonals and collar ring 06']
    rolled=bpy.data.materials['Tower | rolled steel'];collar=bpy.data.materials['Tower | flange']
    z0,z1=520.6,531.2
    seg=Mesh()
    for j in range(8):
        i=j*14
        p=Vector(pt(z0,i,-.99))
        for delta in (-7,7):
            if not cross_limit((z0+z1)/2,tau*(i+delta/2)/N) or not cross_limit(z0,tau*i/N):
                continue
            q=Vector(pt(z1,i+delta,-1))
            vec=q-p
            foot=p+vec*max(0,min(1,(mouth-p).dot(vec)/vec.length_squared))
            if (foot-mouth).length<.70:
                continue
            seg.bar(p,q,.216,rolled,16)
            for low,high,extra,sides in ((.024,.044,.038,18),(.477,.486,.018,18),(.95,.968,.030,18)):
                seg.bar(mix(p,q,low),mix(p,q,high),.216+extra,collar,sides)
    for dz in (0,.43):
        z=z0+dz
        for i in range(0,N,4):
            if cross_limit(z,tau*(i+2)/N):
                seg.bar(pt(z,i,-1),pt(z,i+4,-1),.15 if dz==0 else .068,rolled,8)
    replacement=seg.object(collection,'Crown | temporarily open erection bay at the fit-up joint')
    _gate(replacement,CROWN)
    for prop in ('hide_render','hide_viewport'):
        setattr(original,prop,True);original.keyframe_insert(prop,frame=CROWN[0])


def build_cinematic_details(scene):
    name='Photography | structural macros in their construction states'
    if bpy.data.collections.get(name):
        return
    _snapshot_stages()
    collection=subcoll(scene.collection,name)
    _foundation(scene,collection)
    _crown(scene,collection)
    scene.frame_end=max(scene.frame_end,CROWN[1])
    scene.frame_set(scene.frame_current)
