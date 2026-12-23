"""A match cut from the seated level-35 beam to decking, reinforcement and placement.

The local bay datum and completed left-hand span come from rise_beam. Time is
compressed. Sizes for the film's sheet, connectors and pour are interpretive.
"""
from math import cos, pi, sin, tau

import bpy
import numpy as np
from mathutils import Vector

from photography import lens
from site_works import Parts, gate
from rise_beam import D


FIRST, POUR, LAST = 2005, 2075, 2196
GROUP = 'Growth | reinforced floor over the seated beam'
Z = Vector((0,0,1))


def show(obj):
    gate(obj,FIRST,LAST)
    return obj


def material(name,colour,roughness,metallic=0.):
    m=bpy.data.materials.new('Floor pour | '+name)
    m.diffuse_color=(*colour,1)
    m.use_nodes=True
    shader=m.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value=(*colour,1)
    shader.inputs['Roughness'].default_value=roughness
    shader.inputs['Metallic'].default_value=metallic
    return m


def extend_beam_set(scene):
    for name in ('Floor beam | moving web datum',
                 'Office frame | deep blue-grey composite girder with drilled web and lifting lugs',
                 'Office frame | paired embed plates, bearing seats, triangular brackets and levelling marks',
                 'Office frame | neighbouring metal deck spanning the installed floor beams'):
        obj=scene.objects[name]
        for frame,hidden in ((FIRST,False),(LAST,False),(LAST+1,True)):
            for attr in ('hide_render','hide_viewport'):
                setattr(obj,attr,hidden)
                obj.keyframe_insert(attr,frame=frame)
    return scene.objects['Floor 35 bay | structural datum']


def tube(q,points,r,mat,sides=16):
    points=[Vector(p) for p in points]
    v=[];faces=[]
    for i,p in enumerate(points):
        tangent=(points[min(i+1,len(points)-1)]-points[max(i-1,0)]).normalized()
        u=tangent.orthogonal().normalized() if i==0 else (u-tangent*tangent.dot(u)).normalized()
        n=tangent.cross(u)
        v.extend([p+r*(cos(tau*j/sides)*u+sin(tau*j/sides)*n) for j in range(sides)])
        if i:
            a=(i-1)*sides
            faces.extend((a+j,a+(j+1)%sides,a+sides+(j+1)%sides,a+sides+j) for j in range(sides))
    q.add(v,faces,mat,True)


def decking(collection,root,m):
    deck=Parts();loose=Parts();bars=Parts();ties=Parts()
    # Ribs run across the 4.65 m gap from the girder that just landed to the
    # adjoining deck. Every transverse section has a top flange and two webs.
    left,right=-7.14,7.14
    pitch=.165
    for col in range(87):
        x0=left+col*pitch
        sheet = loose if 60 <= col < 66 else deck
        strips=[(0,.006),(.185,.006),(.33,.066),(.69,.066),(.82,.006),(1,.006)]
        for (u,z0),(v,z1) in zip(strips,strips[1:]):
            xa,xb=x0+u*pitch,min(right,x0+v*pitch)
            if xb<=xa:continue
            sheet.add([(xa,.12,D+z0),(xb,.12,D+z1),(xb,-4.61,D+z1),(xa,-4.61,D+z0)],[(0,3,2,1)],m['zinc'] if col%7 else m['rib'])
        if col%6==0:
            sheet.box((x0,-2.245,D+.069),(.015,4.73,.005),m['rib'])
    # The incoming half-tonne-scale impression would be wrong for this thin
    # sheet. The light sheet sits in two small screw clamps with lifting lines.
    # Previously installed mesh ends on the far side of this unfinished sheet.
    sheet_center=Vector((3.255,-2.245,D+.04))
    mesh=loose.obj('Floor pour | one decking sheet arriving at the open bay',collection,root)
    for v in mesh.data.vertices:v.co-=sheet_center
    mesh.data.update();show(mesh)
    holding=Parts()
    for sign in (-1,1):
        x=sign*.34;y=sign*1.25
        holding.box((x,y,.038),(.049,.091,.049),m['stud'])
        holding.box((x-.004,y,.058),(.051,.137,.016),m['bright'])
        holding.rod((x,y,.052),(x,y,.088),.012,m['bright'],12)
        ax=Vector((x,y,.092));end=Vector((.015,.00,3.3))
        holding.rod(ax,end,.0045,m['wire'],12)
    lift=holding.obj('Floor pour | two sheet clamps and rising bridle',collection,mesh)
    gate(lift,FIRST,2062)
    for f,v in ((2005,0),(2056,0),(2060,.26),(2062,.56)):
        lift.location.z=v;lift.keyframe_insert('location',frame=f)
    for f,offset,rotation in ((2005,(.18,-.80,.64),(.065,-.034,.063)),
                              (2024,(.14,-.61,.49),(.050,-.028,.051)),
                              (2042,(.065,-.29,.245),(.031,-.016,.019)),
                              (2054,(.009,-.037,.036),(.010,-.006,.002)),
                              (2057,(0,0,0),(0,0,0))):
        mesh.location=sheet_center+Vector(offset);mesh.rotation_euler=rotation
        mesh.keyframe_insert('location',frame=f);mesh.keyframe_insert('rotation_euler',frame=f)
    # The bent edge strip holds the fresh slab at the open face. Its return
    # flange, spot fasteners and small kickers sit underneath the reinforcing mat.
    deck.box((0,.158,D+.094),(14.30,.009,.187),m['zinc'])
    deck.box((0,.130,D+.003),(14.30,.065,.006),m['rib'])
    for x in np.arange(-7.02,7.08,.31):
        deck.rod((x,.153,D+.04),(x,.161,D+.04),.0053,m['bright'],9)
    for x in np.arange(-6.77,7.0,.238):
        deck.rod((x,-.011,D+.002),(x,-.011,D+.142),.0098,m['stud'],12)
        deck.rod((x,-.011,D+.139),(x,-.011,D+.149),.0165,m['stud'],18)
    # A completed neighbouring slab gives the change in state a visible reference.
    deck.box((0,-6.55,D+.13),(14.29,3.78,.14),m['dry'])
    for x in np.arange(-6.87,7.0,1.2):
        deck.box((x,-4.64,D+.143),(.018,.015,.116),m['zinc'])
    p=show(deck.obj('Floor pour | folded galvanized flutes, edge pan, stud heads and adjoining slab',collection,root))
    edge=p.modifiers.new('Rolled sheet returns','BEVEL');edge.width=.0016;edge.segments=2;edge.limit_method='ANGLE'
    z1,z2=D+.116,D+.134
    xs=np.arange(-7.01,7.045,.20)
    ys=np.arange(-4.52,.101,.20)
    for x in xs:
        if x>2.62:continue
        bars.rod((x,-4.56,z1),(x,.095,z1),.0085,m['bar'],12)
    for y in ys:
        bars.rod((-7.07,y,z2),(2.64,y,z2),.0085,m['bar'],12)
    # The selected metre of the mat resolves rolled ribs and twisted tie ends.
    for k,y in enumerate(ys):
        for x in np.arange(-3.0,3.02,.040):
            centre=Vector((x,y,z2))
            ring=[centre+Vector((.006*(j/5-.5),.0090*cos(pi*j/5+.1),.0090*sin(pi*j/5+.1))) for j in range(6)]
            tube(ties,ring,.00135,m['bar_high'],4)
    for i,x in enumerate(xs):
        if x>2.62:continue
        for j,y in enumerate(ys):
            if (i+2*j)%6:continue
            points=[(x-.012,y-.016,z1-.007),(x+.014,y-.012,z1-.010),(x+.018,y+.014,z2+.004),
                    (x+.009,y+.013,z2+.013),(x-.015,y-.004,z2+.012),(x-.016,y-.016,z1+.001)]
            tube(ties,points,.00165,m['wire'],6)
            if i%4==0:ties.rod((x+.009,y+.013,z2+.013),(x+.025,y+.023,z2+.028),.00155,m['wire'],5)
        if i%5==1:
            for y in (-3.9,-2.6,-1.4,-.35):
                for side in (-1,1):
                    a=(x+side*.06,y-.06,D+.071);b=(x+side*.035,y,z1-.009)
                    ties.rod(a,b,.0045,m['wire'],8)
                    ties.rod(b,(x-side*.035,y,z1-.009),.0045,m['wire'],8)
    show(bars.obj('Floor pour | crossed rows of in-situ reinforcement',collection,root))
    show(ties.obj('Floor pour | rolled ribs, annealed ties and bent mesh supports',collection,root))


def animated_mesh(collection,root,name,first,last,geometry,faces,mat,step=6,smooth=True):
    sample=geometry(first)
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(sample.tolist(),[],faces)
    mesh.materials.append(mat)
    for p in mesh.polygons:p.use_smooth=smooth
    mesh.update()
    ob=bpy.data.objects.new(name,mesh);collection.objects.link(ob);ob.parent=root
    gate(ob,first,last)
    ob.shape_key_add(name='Rest')
    keys=ob.data.shape_keys
    keys.use_relative=False
    frames=list(range(first,last+1,step))
    if frames[-1]!=last:frames.append(last)
    for k,f in enumerate(frames):
        shape=ob.shape_key_add(name=f'Surface at {f}')
        shape.data.foreach_set('co',geometry(f).astype('f').ravel())
        shape.interpolation='KEY_LINEAR'
        keys.eval_time=shape.frame
        keys.keyframe_insert('eval_time',frame=f)
    from photography import interpolate
    interpolate(keys)
    return ob


def progress(f):
    t=max(0.,min(1.,(f-POUR)/(LAST-POUR)))
    return t*t*(3-2*t)


def outlet(f):
    t=progress(f)
    return np.array((-1.52+2.00*t,-2.04+.21*sin(t*1.25*pi),D+.73+.057*sin(t*tau-.4)+.12*max(0.,min(1.,(f-2191)/5))))


def fluting(x):
    phase=((x+7.14)/.165)%1
    return np.interp(phase,[0,.185,.33,.69,.82,1],[.006,.006,.066,.066,.006,.006])


def deposit(x,y,f):
    t=progress(f);length=.18+3.05*t
    along=np.clip((x+1.78)/max(length,.1),0,1)
    center_y=-2.04+.18*np.sin(along*t*1.25*pi)
    radius=.23+.75*np.sqrt(t)+.15*(1-along)
    dx=(x-(-1.76+length*.43))/(length*.54+.22)
    dy=(y-center_y)/radius
    angle=np.arctan2(dy,dx);r=np.sqrt(dx*dx+dy*dy)
    irregular=(.095*np.sin(3*angle+1.2)+.055*np.cos(5*angle-.65)+.034*np.sin(9*angle+1.1)+
               .019*np.sin(16*angle-.5)+.016*np.sin(6*x-4*y))
    edge=np.clip((1.07+irregular-r)/.61,0,1)
    edge=edge*edge*(3-2*edge)
    outlet_pos=outlet(f);impact=np.hypot(x-outlet_pos[0],y-outlet_pos[1])
    ribbon=np.sin(17*x-11*y+2.2*np.sin(9*y)+.9*np.sin(12*x))
    lumps=(.0075*np.sin(14*x+6*y)*np.sin(16*y-3*x)+.0048*np.sin(33*x+24*y)+
           .004*np.sin(51*y-28*x)*np.sin(31*x)+.0095*ribbon**3)
    # The liquid connects the valleys first. Flute peaks remain visible at
    # the thin advancing edge; the accumulated middle overtops the rebar.
    new_level=.012+(.142+.031*t)*edge+.035*np.exp(-9*(impact-.17)**2)*edge
    new_level-=.046*np.exp(-(impact/.072)**2)*edge
    ripple=.012*np.sin(39*impact-5.6*(f-POUR)/24)*np.exp(-2.6*impact)*edge
    height=np.maximum(.003,new_level+lumps*edge+ripple)
    # Exposed sheet crowns cut through paste at the thin, advancing toe.
    return D+height+.006*np.sin(5.8*x+10.7*y)*edge*(1-edge),edge


def surface_z(x,y,f):
    return deposit(x,y,f)[0]


def placement(collection,root,m):
    radial=48;angles=186
    A=np.tile(np.linspace(0,tau,angles,endpoint=False),radial+1)
    R=np.repeat(np.linspace(.0008,1,radial+1),angles)
    faces=[(k*angles+i,(k+1)*angles+i,(k+1)*angles+(i+1)%angles,k*angles+(i+1)%angles)
           for k in range(radial) for i in range(angles)]
    def geometry(f):
        t=progress(f);length=.18+3.05*t
        # The perimeter extends into the valleys and is below the deck at
        # the tip. There is no vertical side wall suspended over the bars.
        rad=(1.19+.093*np.sin(3*A+1.2)+.057*np.cos(5*A-.65)+.035*np.sin(9*A+1.1))
        x=-1.76+length*.43+(length*.54+.22)*np.cos(A)*R*rad
        along=np.clip((x+1.78)/max(length,.1),0,1)
        y=-2.04+.18*np.sin(along*t*1.25*pi)+(.23+.75*np.sqrt(t)+.15*(1-along))*np.sin(A)*R*rad
        z,inside=deposit(x,y,f)
        z-=.015*np.clip((R-.89)/.11,0,1)
        return np.column_stack((x,y,z))
    animated_mesh(collection,root,'Floor pour | growing concrete edge closing around the mesh',POUR,LAST,geometry,faces,m['wet'],4)
    # A curved rubber hose with a wall thickness at the mouth. The flexible
    # end swings from the supply above as its outlet moves down the row.
    p=Parts();N=30
    for i in range(29):
        a=i/29;b=(i+1)/29
        def center(t):return Vector((-.62*t*t+.17*sin(t*pi),.52*t*t,3.4*t))
        ca,cb=center(a),center(b)
        p.rod(ca,cb,.078,m['hose'],N)
    p.rod((0,0,-.002),(0,0,.048),.081,m['rubber'],36)
    p.rod((-.008,.004,.165),(-.011,.006,.195),.088,m['clamp'],32)
    for k in range(6):
        a=.27+k*.040;p.rod((.005,.001,a),(.008,.002,a+.003),.080,m['rubber'],32)
    hose=p.obj('Floor pour | flexible suspended delivery hose and clamp',collection,root)
    gate(hose,POUR,LAST)
    for f in list(range(POUR,LAST+1,4))+[LAST]:
        hose.location=outlet(f);hose.keyframe_insert('location',frame=f)
    from photography import interpolate
    interpolate(hose)
    row,col=23,28
    tvals=np.repeat(np.linspace(0,1,row),col);angles2=np.tile(np.linspace(0,tau,col,endpoint=False),row)
    fs=[(a*col+j,a*col+(j+1)%col,(a+1)*col+(j+1)%col,(a+1)*col+j) for a in range(row-1) for j in range(col)]
    def stream(f):
        o=outlet(f);s=((f-POUR)/24)
        rad=(.060-.011*np.sin(pi*tvals)+.021*tvals**5)*(1+.17*np.sin(3*angles2+23*tvals-12*s)+.078*np.sin(7*angles2-31*tvals+15*s))
        # The pump stops before the cut. The hanging column necks down and
        # its last slug falls into the existing depression.
        rad*=np.clip((2193.0-f+1.4*tvals)/5.0,0.,1.)
        dx=(.026+.014*sin(8*s))*tvals**1.45
        x=o[0]+dx+rad*np.cos(angles2);y=o[1]-.017*tvals+rad*np.sin(angles2)
        z=o[2]+.012+(surface_z(o[0],o[1],f)-o[2]-.036)*tvals
        return np.column_stack((x,y,z))
    animated_mesh(collection,root,'Floor pour | irregular free-falling pump discharge',POUR,2193,stream,fs,m['stream'],2)
    rng=np.random.default_rng(57031);count=1850
    sx=rng.uniform(-2.0,1.35,count);sy=rng.uniform(-2.89,-1.08,count)
    sizes=rng.uniform(.0045,.015,count);turns=rng.uniform(0,tau,count)
    gf=[]
    for i in range(count):
        for j in range(5):
            gf.append((i*6+j,i*6+(j+1)%5,i*6+5))
    def grain(f):
        height=surface_z(sx,sy,f)
        visible=np.clip((height-D-.115)*45,0,1)
        chunks=[]
        for j in range(5):
            theta=turns+tau*j/5
            chunks.append(np.column_stack((sx+visible*sizes*np.cos(theta),sy+visible*sizes*.75*np.sin(theta),height-.0015)))
        chunks.append(np.column_stack((sx,sy,height+visible*sizes*.55-.001)))
        return np.stack(chunks,axis=1).reshape(-1,3)
    animated_mesh(collection,root,'Floor pour | individual aggregate settling in wet ridges',POUR,LAST,grain,gf,m['grit'],9,False)


def apply(scene):
    if bpy.data.collections.get(GROUP):raise ValueError('Floor placement already installed')
    frame=scene.frame_current
    col=bpy.data.collections.new(GROUP);scene.collection.children.link(col)
    root=extend_beam_set(scene)
    m={key:bpy.data.materials[name] for key,name in (
        ('zinc','On site | Floor bay / deck'),('rib','On site | Floor bay / bare'),
        ('bright','On site | Floor bay / nut' if bpy.data.materials.get('On site | Floor bay / nut') else 'On site | Floor bay / bare'),
        ('stud','Craft | cool rolled weld reinforcement'),('bar','Tower | oxidised bar'),
        ('wire','Tower | rolled steel'),('dry','Tower | exposed slab edge'),
        ('wet','Placement | wet cement paste'),('stream','Placement | falling cement and sand'),
        ('hose','Placement | woven rubber hose sheath'),('rubber','Placement | worn rubber guard'),
        ('clamp','Placement | abraded clamp steel'),('grit','Placement | pale aggregate and dried cement'))}
    m['bar_high']=material('polished rolled rib',(.161,.095,.052),.54,.61)
    decking(col,root,m);placement(col,root,m)
    bpy.context.view_layer.update()
    w=lambda p:root.matrix_world@Vector(p)
    # Each camera lowers toward the floor until deck flutes, headed studs and the
    # two reinforcing layers give a clear cross section of this same bay.
    lens(scene,col,'Growth 04 · 보 위의 데크와 전단 스터드',[
        (2005,w((5.2,4.5,2.83)),w((4.4,-.29,1.03)),33,7.1),
        (2022,w((4.91,3.72,2.87)),w((3.43,-1.00,1.17)),33,7.1),
        (2055,w((2.85,2.21,2.70)),w((2.87,-1.41,1.02)),36,7.1),
        (2074,w((2.25,1.86,2.19)),w((2.30,-1.43,1.00)),38,6.3)],clip=.035)
    lens(scene,col,'Growth 05 · 철근을 덮는 슬래브 콘크리트',[
        (2075,w((-.18,.50,2.44)),w((-1.36,-1.94,.99)),50,5.6),
        (2127,w((.33,.41,2.39)),w((-.81,-1.90,1.0)),47,6.3),
        (2160,w((.84,.47,2.52)),w((-.39,-1.90,1.02)),43,7.1),
        (2196,w((1.34,.88,2.81)),w((-.03,-1.97,1.02)),40,7.1)],clip=.035)
    for name,eye,aim,power,size,colour in (
            ('Bounce from the sheet',(-3.7,-4.5,4.3),(-.55,-1.75,.91),197,3.4,(1,.82,.63)),
            ('Open-sky return',(1.92,.53,3.4),(-1.,-1.6,1.1),94,2.8,(.75,.86,1))):
        data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size;data.color=colour
        o=bpy.data.objects.new('Floor pour | '+name,data);col.objects.link(o);o.parent=root;o.location=eye
        o.rotation_euler=(Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler();show(o)
    col['Work level']=35
    col['Floor datum · finished SL35']=162.5
    scene.frame_set(frame)
    return col
