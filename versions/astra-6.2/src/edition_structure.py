"""Film insert: a seated office-floor girder receives a bolted web restraint.

The three hole centres are read from the released girder's construction datum.
Bracket, M24-scale hardware, work platform, tools, movement and time compression
are an architectural reconstruction and are not a connection design.
"""
import gzip
import json
from math import cos, exp, pi, radians, sin, sqrt, tau
from random import Random

import bpy
from mathutils import Matrix, Quaternion, Vector
from mathutils.geometry import delaunay_2d_cdt

from cinematic_details import _area, _camera, _gate, _tube
from photography import interpolate
from realism_construction import add_grain, ramp, scanned_finish
from site_craft import paint, scanned_steel
from site_works import Parts
from tower import Mesh
from worker_body import AnatomyPose, DATA, Z, align_pair

FIRST,LAST=2353,2496
INTERVAL=(FIRST,LAST)
GROUP='Edition | one seated web connection at level 35'
X=Vector((1.,0.,0.))
Y=Vector((0.,1.,0.))
HERO=.426
PITCH=.003
NUT_T=.020
WASHER_SEAT=.0252
ORIGIN=Vector((-.247,.732,-.55268))
SEAL=((-1,0),(2353,0),(2366,0),(2392,.072),(2402,.081),(2435,.081),
      (2451,.081),(2467,.0),(2496,0))


def ease(a):
    q=max(0,min(1,a))
    return q*q*(3-2*q)


def lerpkeys(f, keys):
    for (t,a),(u,b) in zip(keys,keys[1:]):
        if f<=u:return a+(b-a)*ease((f-t)/(u-t))
    return keys[-1][1]


def pose_params(f):
    lead=lerpkeys(f,SEAL)
    turn=lerpkeys(f,[(2353,0),(2405,0),(2414,.64),(2425,2.10),(2438,3.05),(2444,3.25),(2496,3.25)])
    jitter=(sin(f*2.01)+.46*cos(f*2.81))*.0008*ease((f-2404)/5)*(1-ease((f-2445)/4))
    advance=max(0,1-ease((f-2451)/16))
    return .125-lead-.0084*turn/3.25*advance+jitter,turn


def make_part(q,label,coll,parent,interval=INTERVAL,bevel=0):
    ob=q.obj('35F | '+label,coll,parent)
    _gate(ob,interval)
    if bevel:
        b=ob.modifiers.new('Softened machined or pressed edges','BEVEL')
        b.width=bevel;b.segments=2;b.harden_normals=True
    return ob


def extra_collection(scene):
    col=bpy.data.collections.new(GROUP);scene.collection.children.link(col)
    return col


def point(col,name,parent,co):
    ob=bpy.data.objects.new('35F | '+name,None);col.objects.link(ob);ob.parent=parent;ob.location=co
    return ob


def surface_materials():
    mats={
        'cast':paint('blackened driver socket',(.055,.063,.066),.37,.79),
        'silver':paint('cold worked zinc and relief',(.464,.482,.453),.36,.85),
        'oxide':paint('rolled connection-angle primer',(.245,.096,.055),.65,.19),
        'edge':scanned_steel('clean reamed hole and worn contact',(.131,.133,.119),(.365,.369,.314),.83,.28,.00012),
        'thread':paint('cold-rolled fastener flank',(.338,.352,.325),.28,.90),
        'face':paint('dressed bolt end and nut edge',(.386,.392,.360),.36,.84),
        'case':paint('driver burgundy moulded resin',(.233,.038,.022),.54,.06),
        'rubber':paint('fluted charcoal tool overmould',(.023,.030,.030),.77,.01),
        'strap':paint('faded safety-orange lanyard braid',(.282,.097,.024),.83,.005),
        'ink':paint('used white lacquer witness',(.668,.658,.534),.82,.01),
        'navy':paint('grey blue oil-stained industrial enamel',(.061,.114,.128),.63,.31),
        'dust':paint('cement laitance',(.327,.313,.260),.94,.01),
    }
    scanned_finish(mats['oxide'],'rusty_metal_04',.48,(.128,.050,.034),(.352,.154,.084),
                   (.021,.39),(.56,.78),.00022,.56)
    scanned_finish(mats['cast'],'rusty_metal_04',.16,(.029,.035,.037),(.092,.106,.108),
                   (.021,.39),(.32,.50),.00008,.43)
    # Grain is defined in metres. Die finish, peened zinc and moulded resin
    # carry smaller relief than the painted angle behind the joint.
    for key,scale,colour_a,colour_b,roughness,bump in (
        ('silver',490,(.398,.413,.393),(.471,.481,.453),(.25,.39),.000035),
        ('thread',1120,(.315,.328,.307),(.389,.399,.370),(.22,.31),.000012),
        ('face',630,(.348,.356,.333),(.420,.427,.402),(.26,.35),.000019),
        ('case',1220,(.180,.032,.020),(.261,.048,.028),(.43,.59),.00013),
        ('rubber',840,(.018,.022,.022),(.038,.043,.041),(.65,.84),.00019)):
        material=mats[key]
        tree=material.node_tree;shader=tree.nodes.get('Principled BSDF')
        coord=tree.nodes.new('ShaderNodeTexCoord')
        grain=tree.nodes.new('ShaderNodeTexNoise')
        grain.inputs['Scale'].default_value=scale;grain.inputs['Detail'].default_value=2.4
        tree.links.new(coord.outputs['Object'],grain.inputs['Vector'])
        tree.links.new(ramp(tree,grain.outputs['Fac'],colour_a,colour_b,.20,.80),shader.inputs['Base Color'])
        tree.links.new(ramp(tree,grain.outputs['Fac'],(roughness[0],)*3,(roughness[1],)*3,.20,.80),shader.inputs['Roughness'])
        add_grain(tree,shader,grain.outputs['Fac'],bump,.30)
    return mats


def section(q,c,rows,mat,segments=36):
    """Revolve around Y. Explicit radii describe bores, collars and turned chamfers."""
    x,y,z=c;vs=[]
    for yy,rr in rows:
        vs.extend((x+rr*cos(tau*j/segments),y+yy,z+rr*sin(tau*j/segments)) for j in range(segments))
    faces=[(k*segments+j,(k+1)*segments+j,(k+1)*segments+(j+1)%segments,k*segments+(j+1)%segments)
           for k in range(len(rows)-1) for j in range(segments)]
    q.add(vs,faces,mat,True)


def annular_nut(q,base,across,thick,bore,m):
    """Hexagonal crown, open circular bore and narrow die-cut bevel."""
    center=Vector(base);count=48;r=across/sqrt(3)
    def outer(t):
        return r*cos(pi/6)/cos((t+pi/6)%(pi/3)-pi/6)
    profile=[(0,bore,False),(0,.949,True),(.0012,1,True),(thick-.0023,1,True),
             (thick,.937,True),(thick,bore+.0008,False),(thick-.00065,bore,False),(0,bore,False)]
    vs=[]
    for h,rad,hexagon in profile:
        for k in range(count):
            t=tau*k/count
            rr=outer(t)*rad if hexagon else rad
            vs.append(tuple(center+Vector((rr*cos(t),h,rr*sin(t)))))
    for k in range(len(profile)-1):
        mat=m['face'] if k in (1,3,5) else m['silver']
        q.add(vs[k*count:(k+2)*count],[(j,j+count,(j+1)%count+count,(j+1)%count) for j in range(count)],mat)


def rolled_thread(q,height,m):
    # A continuous thread has truncated crests and inclined bearing flanks.
    # Its profiled surface blends into the lead chamfer before the solid end.
    segments=60
    start,end=.022,.063
    profile=((0,.01008),(.13,.01008),(.44,.01180),(.57,.01180),(.94,.01008),(1,.01008))
    for k,(a,b) in enumerate(zip(profile,profile[1:])):
        verts=[];faces=[]
        for j in range(-segments,15*segments+1):
            angle=tau*j/segments
            for frac,radius in (a,b):
                y=max(start,min(end,start+PITCH*(j/segments+frac)))
                radius=min(radius,.00945+max(0,end-y))
                verts.append((radius*cos(angle),y,height+radius*sin(angle)))
            i=len(verts)-2
            if i and start<max(verts[i][1],verts[i+1][1]) and verts[i-2][1]<end:
                faces.append((i-2,i-1,i+1,i))
        q.add(verts,faces,m['face'] if k==2 else m['thread'],True)
    cap=[(.00946*cos(-tau*k/segments),end,height+.00946*sin(-tau*k/segments)) for k in range(segments)]
    q.add(cap,[tuple(range(segments))],m['face'])
    for radius in (.0051,.0071,.0084):
        arc=[]
        for j in range(43):
            t=-.20+j*.098
            for width in (-.000035,.000035):
                arc.append(((radius+width)*cos(t),end+.000004,height+(radius+width)*sin(t)))
        q.add(arc,[(2*j,2*j+1,2*j+3,2*j+2) for j in range(42)],m['thread'])


def plate(q,outline,holes,y0,y1,mat,edge):
    verts=[];edges=[];rings=[]
    for loop in [outline]+[[(x+r*cos(j*tau/36),z+r*sin(j*tau/36)) for j in range(36)] for x,z,r in holes]:
        offset=len(verts);verts.extend(loop);edges.extend((offset+j,offset+(j+1)%len(loop)) for j in range(len(loop)));rings.append(loop)
    vs,_,fs,_,_,_=delaunay_2d_cdt([Vector(p) for p in verts],edges,[],0,.000002)
    coords=[(p.x,y,p.y) for y in (y0,y1) for p in vs];n=len(vs)
    for ids in fs:
        test=sum((vs[i] for i in ids),Vector((0,0)))/len(ids)
        if any((test.x-x)**2+(test.y-z)**2<r*r*.994 for x,z,r in holes):continue
        q.add([coords[i] for i in ids], [tuple(reversed(range(len(ids))))],mat)
        q.add([coords[n+i] for i in ids],[tuple(range(len(ids)))],mat)
    for i,loop in enumerate(rings):
        for a,b in zip(loop,loop[1:]+loop[:1]):
            q.add([(a[0],y0,a[1]),(a[0],y1,a[1]),(b[0],y1,b[1]),(b[0],y0,b[1])],[(0,1,2,3)],edge if i else mat)


def fasteners(coll,root,m):
    # root X=0 is exactly the column-end shop-drilled web line; bearing blocks
    # and nut spacings are referenced to the preceding girder, in metres.
    q=Parts();holes=[(0,h,.0145) for h in (.272,.426,.580)]
    outline=[(-.091,.218),(-.077,.204),(.171,.204),(.171,.642),(-.077,.642),(-.091,.628)]
    plate(q,outline,holes,.008,.020,m['oxide'],m['edge'])
    q.box((.164,.074,.423),(.018,.116,.438),m['oxide'])
    for z in (.28,.565):
        q.rod((.151,.095,z),(.161,.095,z),.025,m['silver'],6)
        q.rod((.153,.117,z),(.165,.117,z),.014,m['cast'],6)
    for zz in (.272,HERO,.580):
        section(q,(0,.020,zz),[(0,.0131),(0,.0237),(.0006,.025),(.0045,.025),(.0052,.0241),(.0052,.0231),(.0052,.0131),(0,.0131)],m['silver'],60)
        # Captured external head on reverse, smooth shaft through existing bore.
        q.rod((0,-.028,zz),(0,.023,zz),.01004,m['cast'],32)
        q.rod((0,-.025,zz),(0,-.009,zz),.0208,m['silver'],6)
        rolled_thread(q,zz,m)
        if zz!=HERO:annular_nut(q,(0,WASHER_SEAT,zz),.036,NUT_T,.0112,m)
    # Thin, interrupted lacquer sits on the face, including the chipped ends.
    # A rod would cast a wire-shaped shadow at this reproduction scale.
    def face_mark(part,a,b,width,y,material):
        dx,dz=b[0]-a[0],b[1]-a[1]
        length=sqrt(dx*dx+dz*dz);nx,nz=-dz/length,dx/length
        verts=[]
        for t,w in ((0,.32),(.09,.85),(.41,1),(.74,.78),(1,.23)):
            x,z=a[0]+dx*t,a[1]+dz*t
            verts.extend(((x+nx*w*width,y,z+nz*w*width),(x-nx*w*width,y,z-nz*w*width)))
        part.add(verts,[(i+1,i,i+2,i+3) for i in (0,2,4,6)],material)
    for a,b in [((-.084,.377),(-.069,.379)),((-.084,.377),(-.082,.389)),
                ((-.082,.391),(-.080,.402)),((-.056,.382),(-.048,.395))]:
        face_mark(q,a,b,.00118,.020025,m['ink'])
    wear=Random(617)
    for i in range(43):
        x=wear.uniform(-.082,.151);z=wear.uniform(.211,.634)
        if min(x*x+(z-h)**2 for _,h,_ in holes)<.036**2:continue
        face_mark(q,(x,z),(x+wear.uniform(.001,.010),z+wear.uniform(-.002,.002)),wear.uniform(.00010,.00032),.020020,m['edge'])
    plate_obj=make_part(q,'drilled clip angle, cold-formed washers and captured bolts',coll,root)
    nut=Parts();annular_nut(nut,(0,0,0),.036,NUT_T,.0112,m)
    face_mark(nut,(.0134,.004),(.0165,.0015),.00042,NUT_T+.000017,m['ink'])
    working=make_part(nut,'turning middle nut with visible crown and bore',coll,root)
    for f in list(range(FIRST,LAST+1,2))+[LAST]:
        _,turn=pose_params(f)
        working.location=(0,WASHER_SEAT+PITCH*(3.25-turn),HERO);working.rotation_euler.y=turn*tau
        working.keyframe_insert('location',frame=f);working.keyframe_insert('rotation_euler',frame=f)
    interpolate(working)
    return working


def housing_ring(q,profiles,m):
    vs=[];n=24
    for y,width,height,cz in profiles:
        for k in range(n):
            a=tau*k/n;xx=cos(a);zz=sin(a)
            vs.append((width*.5*(1 if xx>=0 else -1)*abs(xx)**.66,y,cz+height*.5*(1 if zz>=0 else -1)*abs(zz)**.66))
    q.add(vs,[(j*n+k,j*n+(k+1)%n,(j+1)*n+(k+1)%n,(j+1)*n+k) for j in range(len(profiles)-1) for k in range(n)],m,True)
    q.add(vs,[tuple(reversed(range(n))),tuple(range((len(profiles)-1)*n,len(profiles)*n))],m)


def impact_driver(col,root,m):
    drive=point(col,'battery impact driver axis',root,(0,.125,HERO));q=Parts()
    wheel=Parts()
    # All six broached flats track the nut, including the blackened tool and
    # its pale rubbed rim. The 36 mm nut fits a socket with 0.6 mm side play.
    profile=((.036,.0112,False),(.031,.0186,True),(.0023,.0186,True),(0,.0196,True),
             (0,.0248,False),(.002,.0264,False),(.0031,.0272,False),(.0088,.0272,False),
             (.0093,.02685,False),(.0099,.0272,False),(.0388,.0272,False),
             (.0401,.0269,False),(.0411,.0270,False),(.044,.0257,False),(.047,.023,False),
             (.066,.022,False),(.070,.0185,False),(.070,.011,False),(.057,.011,False))
    count=72
    for k,(a,b) in enumerate(zip(profile,profile[1:])):
        verts=[]
        for y,rad,hexagon in (a,b):
            for j in range(count):
                t=tau*j/count
                r=rad/cos((t+pi/6)%(pi/3)-pi/6) if hexagon else rad
                verts.append((r*cos(t),y,r*sin(t)))
        mat=m['face'] if k in (2,4,7,11) else m['cast']
        wheel.add(verts,[(j,j+count,(j+1)%count+count,(j+1)%count) for j in range(count)],mat,k>4)
    section(wheel,(0,0,0),[(.013,.0271),(.0138,.02745),(.0184,.02745),(.0191,.0271)],m['face'],72)
    for y0,y1 in ((.0037,.0085),(.0102,.0120),(.0207,.033)):
        stripe=[(.027220*cos(a),y,.027220*sin(a))
                for y,a in ((y0,.068),(y0,.140),(y1,.134),(y1,.073))]
        wheel.add(stripe,[(0,1,2,3)],m['ink'])
    # The size mark is etched around the barrel. Its ink follows the cylinder
    # when the tool turns, and its scale is anchored to the broached opening.
    numerals=(((0,.84),(.19,1),(.66,1),(.92,.80),(.92,.66),(.70,.50),(.42,.50)),
              ((.69,.51),(.96,.33),(.96,.16),(.76,0),(.18,0),(0,.14)),
              ((1.95,.91),(1.72,1),(1.40,.90),(1.20,.63),(1.20,.20),(1.38,0),(1.73,0),(1.96,.18),(1.96,.40),(1.77,.54),(1.48,.54),(1.24,.40)))
    for theta in (2.83,5.88):
        for path in numerals:
            for a,b in zip(path,path[1:]):
                vec=Vector(b)-Vector(a);perp=Vector((-vec.y,vec.x)).normalized()*.055
                verts=[]
                for part in range(4):
                    mid=Vector(a).lerp(Vector(b),part/3)
                    for pathpoint in (mid+perp,mid-perp):
                        ang=theta-(pathpoint.y-.5)*.0075/.02721
                        verts.append((.027223*cos(ang),.0352-.0054*pathpoint.x,.027223*sin(ang)))
                wheel.add(verts,[(i,i+1,i+3,i+2) for i in (0,2,4)],m['silver'])
    # The deep mouth covers almost the full nut height while the square drive
    # stays seated against the same anvil and the hands retain their positions.
    wheel.v=[(x,y-.0085*max(0,1-y/.05),z) for x,y,z in wheel.v]
    socket=make_part(wheel,'turning socket witness and machined collar',col,drive)
    for f in list(range(FIRST,LAST+1,2))+[LAST]:
        _,turn=pose_params(f);socket.rotation_euler.y=turn*tau;socket.keyframe_insert('rotation_euler',frame=f)
    interpolate(socket)
    q.rod((0,.066,0),(0,.103,0),.012,m['silver'],8)
    section(q,(0,.084,0),[(0,.015),(.011,.018),(.028,.029),(.052,.041),(.074,.048),(.102,.048)],m['silver'],44)
    section(q,(0,.084,0),[(.022,.0248),(.0229,.0265),(.0262,.0279),(.0268,.0274)],m['face'],48)
    section(q,(0,.084,0),[(.063,.0448),(.064,.0472),(.067,.0479),(.068,.0462)],m['silver'],48)
    for j in range(8):
        theta=tau*j/8+.18
        for u,v,ra,rb in ((.121,.143,.035,.0435),(.143,.156,.0435,.047)):
            q.rod((ra*cos(theta),u,ra*sin(theta)),(rb*cos(theta),v,rb*sin(theta)),.0034,m['silver'],10,.0041)
    housing_ring(q,[(.158,.089,.093,0),(.179,.100,.110,.001),(.226,.099,.103,.001),(.253,.087,.093,.001),(.264,.073,.078,.001)],m['case'])
    housing_ring(q,[(.232,.098,.103,.001),(.244,.095,.099,.001),(.255,.088,.093,.001)],m['rubber'])
    # Narrow split in the injection moulding, raised sacrificial ribs and the
    # three recessed head screws remain legible on the left casing during fit-up.
    for y,x,z in ((.180,-.042,.028),(.192,-.047,-.023),(.245,-.038,.027)):
        q.rod((x+.0022,y,z),(x-.0005,y,z),.0042,m['rubber'],24)
        q.rod((x-.0005,y,z),(x-.0009,y,z),.00265,m['face'],18)
        for tilt in (-1.,1.):
            q.rod((x-.0011,y-.00165,z-.00165*tilt),(x-.0011,y+.00165,z+.00165*tilt),.00033,m['cast'],5)
    for i in range(3):
        q.rod((-.0465,.225+i*.0047,.023),(-.0470,.224+i*.0047,-.017),.00165,m['rubber'],8)
    # Pistol grip rakes forward of the battery shoe. A rear support grip gives
    # the second hand a real surface to carry and deform against.
    for k in range(8):
        z=-.030-k*.012;ym=.207+k*.0027
        q.rod((0,ym,z+.005),(0,ym+.0027,z-.012),.022,m['rubber'],14)
    q.box((-.001,.192,-.057),(.021,.014,.024),m['case'])
    housing_ring(q,[(.158,.062,.033,-.151),(.183,.075,.039,-.148),(.247,.082,.043,-.146),(.277,.072,.041,-.148)],m['rubber'])
    q.rod((0,.138,-.004),(.071,.138,-.014),.011,m['silver'],16)
    q.rod((.071,.138,-.014),(.149,.138,-.021),.0175,m['rubber'],20)
    for i in range(7):
        x=.075+i*.0097;q.rod((x,.138,-.014),(x+.0028,.138,-.015),.0186,m['rubber'],20)
    for x in (-.049,.049):
        for j in range(6):
            q.box((x,.197+j*.0064,.013),(.0017,.002,.033-.0037*(j%3)),m['cast'])
        q.rod((x,-.0+.176,.028),(x+(1 if x>0 else -1)*.0019,.176,.028),.0037,m['silver'],8)
    tool=make_part(q,'impact driver with anvil, auxiliary grip, trigger and battery',col,drive,bevel=.00065)
    # Operating state is driven by the same keys as the rotating nut.
    for f in list(range(FIRST,LAST+1,2))+[LAST]:
        yy,_=pose_params(f);drive.location=(0,yy,HERO);drive.keyframe_insert('location',frame=f)
    interpolate(drive)
    return drive


def angled_tread(col,root,m):
    q=Parts()
    # Bracket platform below this seated flange. Bearing cheeks and uprights
    # return into the concrete bracket, leaving clearance to the beam flange.
    top=-.55;wood=bpy.data.materials['On site | split-grain scaffold board']
    for j in range(9):q.box((-.615,.19+j*.146,top-.027),(1.43,.139,.054),wood)
    for xx in (-1.22,.075):
        q.box((xx,.756,top-.10),(.068,1.29,.105),m['navy'])
        q.rod((xx,.21,top-.66),(xx,1.30,top-.15),.038,m['navy'],8)
        q.rod((xx,.21,top-.66),(xx,.21,top-.15),.04,m['navy'],7)
    for y in (.32,1.34):
        q.box((-.60,y,top-.15),(1.46,.10,.081),m['silver'])
        q.box((.12,y,-.44),(.12,.16,.57),m['oxide'])
        q.rod((.045,y,-.385),(.072,y,-.385),.032,m['silver'],6)
    for k in range(3):
        xx=-1.30+k*.70
        q.rod((xx,1.438,top),(xx,1.438,top+.96),.024,m['navy'],10)
    for h in (.55,.96):q.rod((-1.31,1.438,top+h),(.11,1.438,top+h),.022,m['navy'],10)
    for j in range(6):
        xx=-1.16+j*.223
        for y in (.271,1.285):q.rod((xx,y,top+.0001),(xx,y,top+.0028),.0062,m['edge'],8)
    platform=make_part(q,'bracketed standing platform below the landed end',col,root,bevel=.002)
    mesh=platform.data;uv=mesh.uv_layers.new(name='Sawn board faces')
    slot=mesh.materials.find(wood.name)
    strips=(.036,.214,.324,.444,.673,.214,.444,.036,.324)
    for poly in mesh.polygons:
        if poly.material_index!=slot:continue
        board=max(0,min(8,round((poly.center.y-.19)/.146)))
        middle=.19+board*.146
        for idx in poly.loop_indices:
            x,y,z=mesh.vertices[mesh.loops[idx].vertex_index].co
            if abs(poly.normal.x)>.8:
                u,v=strips[board]+(y-middle)*.35,.12+(z-top)*2.3
            else:
                cross=(y-middle) if abs(poly.normal.z)>.8 else (z-top)
                u,v=strips[board]+cross*.31,(x+1.36)*.62+board*.184
            uv.data[idx].uv=(u,v)
    return platform


def hand_pose(p,side,centroid,forward,across,wrap):
    """Fit the actual weighted HM08 hand frame, then flex each phalanx around its grip."""
    wrist='wrist.'+side;suffix='.'+side
    digit_names=['finger%d-1.%s'%(n,side) for n in (2,3,4,5)]
    knuckles=sum((p.rest(n) for n in digit_names),Vector())/4
    flat=knuckles-p.rest(wrist)
    across0=p.rest(digit_names[-1])-p.rest(digit_names[0])
    fr=align_pair(flat,across0,forward,across)
    wrist_target=centroid-fr@flat
    arm_names=[n+suffix for n in ('upperarm01','upperarm02','lowerarm01','lowerarm02')]
    pole=Vector((-.60,.43,-.68) if side=='R' else (-.18,.81,-.65)).normalized()
    achieved=p.pair(*arm_names,wrist,wrist_target,pole);p.add(wrist,fr,achieved)
    for finger in range(2,6):
        p.add('metacarpal%d.%s'%(finger-1,side))
        for k in (1,2,3):
            key='finger%d-%d.%s'%(finger,k,side)
            v=p.rest(key,True)-p.rest(key)
            front,turn=((.63,.79),(-.34,.94),(-.94,-.17))[k-1]
            target=forward*front+wrap*turn+across*((finger-3.5)*.024)
            p.add(key,align_pair(v,across0,target,across))
    for k,(fw,cl,ax) in enumerate(((.55,.08,-.81),(.85,.39,-.24),(.37,.86,.32)),1):
        key='finger1-%d.%s'%(k,side)
        v=p.rest(key,True)-p.rest(key)
        p.add(key,align_pair(v,flat,forward*fw+wrap*cl+across*ax,forward-wrap*.18))


def animate_actor(arm,bones):
    order=[];todo=list(bones)
    while todo:
        for n in todo[:]:
            if bones[n][0] is None or bones[n][0] in order:
                todo.remove(n);order.append(n)
    rest={n:arm.data.bones[n].matrix_local.copy() for n in order}
    remap={n:rest[n].inverted()@rest[bones[n][0]] if bones[n][0] else rest[n].inverted() for n in order}
    last={};errors={}
    for f in sorted(set(range(FIRST,LAST+1,3))|{LAST}):
        y,turn=pose_params(f);u=(f-FIRST)/(LAST-FIRST)
        loaded=ease((f-2392)/20)*(1-ease((f-2448)/14))
        drift=sin(u*pi*1.7)*.9
        p=AnatomyPose(bones);yaw=radians(12+drift*.8+loaded*1.8)
        around=Quaternion(Z,yaw);lean=lambda t:around@Quaternion(X,radians(t+drift))
        p.add('root',lean(6),Vector((.002*drift,.006-.012*loaded,.857)))
        for s in ['R','L']:p.add('pelvis.'+s)
        for n,t in zip(('spine05','spine04','spine03','spine02','spine01','neck01','neck02','neck03','head'),
                       (11,17,23,28,34,19,10,5,15)):
            rotation=lean(t+(1.7 if 'spine' in n else 1.05)*loaded)
            if n=='head':rotation=Quaternion(Z,radians(29+2.1*loaded))@Quaternion(X,radians(34+drift+1.8*loaded))
            p.add(n,rotation)
        for s in ['R','L']:
            p.add('clavicle.'+s);p.add('shoulder01.'+s)
        for s,sign in [('R',-1),('L',1)]:
            ankle=Vector((sign*.169-.05,.112 if s=='R' else -.118,.0727))
            stem=[n+'.'+s for n in ('upperleg01','upperleg02','lowerleg01','lowerleg02')]
            foot='foot.'+s;leg=p.pair(*stem,foot,ankle,around@Vector((.15*sign,-1,.18)).normalized())
            p.add(foot,Quaternion(Z,yaw+sign*.16),leg)
        right=Vector((-.020,y+.209,HERO-.070))-ORIGIN
        left=Vector((.106,y+.153,HERO+.020))-ORIGIN
        hand_pose(p,'R',right,Vector((.87,-.42,-.125)).normalized(),Vector((.04,.09,-.99)).normalized(),Vector((.26,.935,-.01)).normalized())
        hand_pose(p,'L',left,Vector((-.20,-.97,-.11)).normalized(),Vector((.98,-.21,.15)).normalized(),Vector((.01,.04,-1)).normalized())
        for n in order:
            if n not in p.positions:p.add(n)
        mats={}
        for n in order:
            q=p.rotations[n];mat=(q.to_matrix()@rest[n].to_3x3()).to_4x4();mat.translation=p.positions[n];mats[n]=mat
            # Facial bones, toes and unposed helper bones inherit deformation, with neutral basis.
            if n!='root' and not n.startswith(('spine','neck','head','clavicle','shoulder','upperarm','lowerarm','upperleg','lowerleg','foot','wrist','metacarpal','finger','pelvis')):continue
            parent=bones[n][0];local=remap[n]@mats[parent].inverted()@mat if parent else remap[n]@mat
            loc,rot,sc=local.decompose()
            if n in last:rot.make_compatible(last[n])
            last[n]=rot.copy();pb=arm.pose.bones[n];pb.rotation_mode='QUATERNION';pb.location=loc;pb.rotation_quaternion=rot
            pb.keyframe_insert('rotation_quaternion',frame=f,group=n)
            # Translation is retained for independent origins on the split limb bones.
            if n=='root' or loc.length>1e-5:pb.keyframe_insert('location',frame=f,group=n)
        for k,v in p.reach_errors.items():errors[k]=max(errors.get(k,0),v)
    arm['Maximum IK offset metres']=json.dumps(errors)
    return errors


def crew(col,axis,m):
    # Use the prepared, licensed full-body mesh, garments and shoes as a second
    # performance. The new armature, action, instance transforms and materials
    # are independent; the original performer keeps its old action and contact.
    old=bpy.data.objects['107F fitter | stance']
    body_root=point(col,'fitter braced on working platform',axis,ORIGIN)
    source_arm=bpy.data.objects['107F fitter | articulated skeleton']
    arm=source_arm.copy();arm.data=source_arm.data.copy();arm.animation_data_clear()
    arm.name='35F | steelworker articulated rig';col.objects.link(arm);arm.parent=body_root
    arm.matrix_parent_inverse=Matrix.Identity(4);arm.matrix_basis=Matrix.Identity(4)
    for b in arm.pose.bones:
        b.matrix_basis=Matrix.Identity(4)
    faces=[]
    for src in old.children_recursive:
        if src.type!='MESH':continue
        ob=src.copy();ob.animation_data_clear();ob.name='35F | '+src.name.split('|')[-1].strip()
        col.objects.link(ob);ob.parent=body_root;ob.matrix_parent_inverse=Matrix.Identity(4);ob.matrix_basis=Matrix.Identity(4)
        for mod in ob.modifiers:
            if mod.type=='ARMATURE':mod.object=arm
        _gate(ob,INTERVAL)
        faces.append(ob)
    with gzip.open(DATA,'rt') as stream:d=json.load(stream)
    errs=animate_actor(arm,d['bones'])
    return arm,faces


def camera_and_light(scene,col,root):
    # Start from the same camera side as frame 2004. The lens moves past the
    # worker's right side to the web, keeping the torque tool between camera
    # and the last seated end that was seen in the preceding cut.
    scene.frame_set(FIRST);global_matrix=root.matrix_world.copy()
    def P(v):return global_matrix@Vector(v)
    # First see the entire worker and the anchored platform; cut on wrist
    # advance to the open side of the flange before the anvil reaches the nut.
    wide=[(2353,(-3.16,.86,.92),(-.17,.56,.19),28,7.4),
          (2367,(-3.05,.80,.90),(-.16,.52,.20),29,7.3),
          (2388,(-2.88,.70,.85),(-.13,.48,.23),30.5,7.1)]
    close=[(2389,(-.70,.364,.64),(-.025,.167,.418),43,7.0),
           (2401,(-.62,.347,.650),(-.012,.131,.430),45,7.3),
           (2420,(-.48,.319,.669),(-.010,.095,.434),50,7.8),
           (2445,(-.391,.292,.686),(-.004,.075,.432),54,8.0),
           (2468,(-.341,.233,.730),(0,.044,.438),55,8.5),
           (2496,(-.283,.196,.689),(-.003,.031,.438),58,9.)]
    def path(keys,cut_interval):
        def poses(t):
            f=cut_interval[0]+(cut_interval[1]-cut_interval[0])*t
            i=next((i for i,k in enumerate(keys[1:]) if f<=k[0]),len(keys)-2)
            a,b=keys[i:i+2];prev=keys[max(0,i-1)];nxt=keys[min(len(keys)-1,i+2)]
            u=(f-a[0])/(b[0]-a[0])
            def sample(k):
                v=lambda row:Vector(row[k]) if k in (1,2) else row[k]
                lo,hi=v(a),v(b)
                d0=(hi-v(prev))*(b[0]-a[0])/(b[0]-prev[0]);d1=(v(nxt)-lo)*(b[0]-a[0])/(nxt[0]-a[0])
                return lo*(2*u**3-3*u*u+1)+hi*(-2*u**3+3*u*u)+d0*(u**3-2*u*u+u)+d1*(u**3-u*u)
            eye=P(sample(1));focus=P(sample(2));return eye,focus,focus,sample(3),sample(4)
        return poses
    _camera(scene,col,'Edition 01a · 35층 보의 받침 발판',(2353,2388),path(wide,(2353,2388)))
    cam=_camera(scene,col,'Edition 01b · 볼트와 소켓의 맞물림',(2389,2496),path(close,(2389,2496)))
    _area(col,'35F | daylight across the bearing face',P((-.84,.73,1.64)),P((.03,.07,.42)),(.90,.65),36,(.83,.93,1.),INTERVAL)
    _area(col,'35F | warmer light below the flange',P((-.49,-.18,.07)),P((.02,.09,.43)),(.50,.15),14,(1.,.76,.51),INTERVAL)
    _area(col,'35F | strip of open sky under the flange',P((-.21,.43,.74)),P((0,.048,.426)),(.32,.065),6.8,(.88,.92,1.),(2389,2496))
    return cam


def duplicate_material(obj,contains):
    for index,mat in enumerate(obj.data.materials):
        if mat and contains in mat.name:
            new=mat.copy();new.name='Edition | '+obj.name.split('|')[-1].strip()[:28]+' '+contains
            obj.material_slots[index].link='OBJECT';obj.material_slots[index].material=new
            return new
    return None


def photo_streak(material,scale_x,scale_y,scale_z,colour,weight,noise_scale=1.):
    t=material.node_tree;p=t.nodes.get('Principled BSDF')
    old=p.inputs['Base Color'].links[0].from_socket if p.inputs['Base Color'].is_linked else None
    tc=t.nodes.new('ShaderNodeTexCoord')
    stretch=t.nodes.new('ShaderNodeVectorMath');stretch.operation='MULTIPLY';stretch.inputs[1].default_value=(scale_x,scale_y,scale_z)
    t.links.new(tc.outputs['Object'],stretch.inputs[0])
    n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=noise_scale;n.inputs['Detail'].default_value=4.0;n.inputs['Roughness'].default_value=.68
    t.links.new(stretch.outputs[0],n.inputs['Vector'])
    r=t.nodes.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.34;r.color_ramp.elements[1].position=.68
    r.color_ramp.elements[0].color=(weight,weight,weight,1);r.color_ramp.elements[1].color=(0,0,0,1)
    t.links.new(n.outputs[0],r.inputs[0])
    mix=t.nodes.new('ShaderNodeMixRGB');t.links.new(r.outputs[0],mix.inputs[0]);mix.inputs[2].default_value=(*colour,1)
    if old:t.links.new(old,mix.inputs[1])
    else:mix.inputs[1].default_value=p.inputs['Base Color'].default_value
    t.links.new(mix.outputs[0],p.inputs['Base Color'])
    add_grain(t,p,n.outputs[0],.00043,.31)


def practical_surfaces(col,m):
    rng=Random(420735)
    work=bpy.data.objects['SKE study | inner wall datum +90.50 m']
    carrier=bpy.data.objects['SKE study | climbing unit 4.50 m']
    fixed=Parts();wear=Mesh();wash=paint('vertical leaching and form residue',(.235,.222,.182),.92,.015)
    # Each lift leaves a thin concrete fin under the plywood shutter joint.
    # At the tie cones these intermittent trails soften into the wall hue.
    for k in range(41):
        xx=rng.uniform(-3.85,3.85);w=rng.uniform(.002,.020);z=rng.choice((-.028,-4.515,-8.964))+.003* rng.random()
        length=rng.uniform(.045,.43)
        verts=[]
        for j in range(7):
            t=j/6;zj=z-length*t;wav=.0028*sin(j*1.14+k)
            verts.extend(((xx+wav-w*(1-t*.83),.0035,zj),(xx+wav+w*(1-t*.83),.0037,zj)))
        wear.group(verts,[(j*2,j*2+1,j*2+3,j*2+2) for j in range(6)],wash)
    haze=wear.object(col,'Edition | lift trails below formed joints');haze.parent=work;_gate(haze,(1669,1836))
    for side in (-1,1):
        x=1.38*side
        # Matched notches, clevis circlip and lubrication nipples on the stopped shoe.
        for zz in (-1.82,-6.32):
            fixed.rod((x+.225,.317,zz+.096),(x+.238,.317,zz+.096),.057,m['edge'],24)
            fixed.rod((x+.236,.317,zz+.096),(x+.242,.317,zz+.096),.046,m['cast'],26)
            fixed.rod((x+.240,.31,zz+.113),(x+.261,.304,zz+.114),.0051,m['silver'],8)
        for i in range(19):
            z=-7.28+i*.461
            fixed.rod((x+.123,.295,z),(x+.123,.295,z+.042),.0022,m['ink'],5)
        for child in bpy.data.objects:
            if child.name.startswith('SKE study | hydraulic barrel, seals, trunnion and lower grip'):
                if child.get('Edition oil traces'):continue
                child['Edition oil traces']=True
                q=Parts()
                for h in (.184,.655):
                    q.rod((-.153,.411,h),(-.168,.411,h),.0225,m['edge'],6)
                    q.rod((-.169,.411,h),(-.173,.411,h),.014,m['silver'],14)
                for i in range(7):
                    az=-2.35+.12*i;z=.286+.020*sin(i*.73)
                    pt=Vector((.0975*cos(az),.412+.0975*sin(az),z))
                    q.rod(pt,pt+Z*(.009+.008*(i%3)),.0017,m['silver'],6)
                make_part(q,'cylinder test points and worn paint at the sling side',col,child.parent,(1669,1836))
    make_part(fixed,'grease points and lifting station marks',col,work,(1669,1836))
    deck=Parts()
    for j in range(10):
        y=.84+j*.169
        for xx in (-2.50,-1.38,1.38,2.52):
            deck.rod((xx,y,-4.4515),(xx,y,-4.4485),.0085,m['edge'],10)
            deck.box((xx,y,-4.4482),(.0063,.0010,.0005),m['cast'])
    for i in range(37):
        x=rng.uniform(-2.45,2.45);z=rng.uniform(-4.44,-4.30)
        deck.rod((x,2.434,z),(x+rng.uniform(.010,.084),2.435,z+.0018*sin(i)),.0016,m['edge'],6)
    make_part(deck,'deck fasteners and battered toe board',col,carrier,(1669,1836))
    formed=bpy.data.objects['SKE study | withdrawn plywood shutter, timber beams and trailing deck']
    for nm,c in [('longitudinal shutter timber ply',(.324,.295,.222)),('longitudinal shutter timber wood',(.152,.105,.062))]:
        material=duplicate_material(formed,nm)
        if material:photo_streak(material,22,8,1.3,c,.57)
    wall=bpy.data.objects['Tower structure | core and eight mega-columns L019']
    concrete=duplicate_material(wall,'fresh concrete')
    if concrete:photo_streak(concrete,4.4,4.4,.28,(.172,.167,.146),.29)
    for ob in list(bpy.data.objects):
        if ob.name.startswith('SKE study | chrome piston shaft'):
            mat=duplicate_material(ob,'hard-chromed')
            if mat:photo_streak(mat,35,29,.59,(.188,.204,.161),.27)


def floor_and_steel(col,root,end,m):
    rng=Random(350)
    # Beams retain the original lowering animation. New witness geometry is
    # built in their own web datum and follows it through the actual landing.
    moving=bpy.data.objects['Floor beam | moving web datum'];q=Parts()
    for side in (-1,1):
        for k in range(23):
            xx=side*(end-rng.uniform(.027,.64));yy=rng.uniform(-.163,.162)
            ln=rng.uniform(.005,.051)
            q.rod((xx,yy,.81215),(xx+ln,yy+.0015*cos(k),.81225),rng.uniform(.0006,.0014),m['edge'],5)
        for dz in (.24,.43,.606):
            q.rod((side*(end-.215),.0083,dz),(side*(end-.167),.0085,dz+.013),.0019,m['ink'],6)
    loaded=make_part(q,'burnished lower and upper bearing marks',col,moving,(1837,2196))
    for f,v in [(2352,True),(2353,False),(2496,False),(2497,True)]:
        for prop in ('hide_viewport','hide_render'):
            setattr(loaded,prop,v);loaded.keyframe_insert(prop,frame=f)
    girder=bpy.data.objects['Office frame | deep blue-grey composite girder with drilled web and lifting lugs']
    finish=duplicate_material(girder,'Floor bay / mill')
    if finish:photo_streak(finish,.41,7,22,(.209,.225,.221),.32)
    plate_obj=bpy.data.objects['Office frame | paired embed plates, bearing seats, triangular brackets and levelling marks']
    primer=duplicate_material(plate_obj,'Floor bay / primer')
    if primer:photo_streak(primer,4,9,13,(.237,.123,.065),.32)
    q=Parts()
    for xx in (-end+.17,end-.17):
        for sy in (-1,1):
            for j in range(7):
                x=xx+(j-3)*.030
                q.rod((x,sy*.283,.0029),(x+.015,sy*.292,.003),.00175,m['silver'],6)
    seat=make_part(q,'galvanized transfer marks at bearing toes',col,root,(1837,2196))
    for frame,value in ((2352,True),(2353,False),(2496,False),(2497,True)):
        for prop in ('hide_render','hide_viewport'):
            setattr(seat,prop,value);seat.keyframe_insert(prop,frame=frame)
    # Purlin/deck connections remain under the rebar. Rendered zinc, washer
    # relief and old cement particles have distinct scales.
    field=bpy.data.objects['Floor pour | folded galvanized flutes, edge pan, stud heads and adjoining slab']
    zinc=duplicate_material(field,'Floor bay / deck')
    if zinc:photo_streak(zinc,17.7,.53,19,(.436,.444,.421),.49)
    panel=bpy.data.objects['Floor pour | one decking sheet arriving at the open bay']
    mat=duplicate_material(panel,'Floor bay / deck')
    if mat:photo_streak(mat,16,.50,2,(.368,.389,.386),.54)
    near=Parts()
    for xx in [-2.585,-1.594,-.61,.38,1.37,2.36]:
        for y in [-1.23,-2.30,-3.46,-4.29]:
            near.rod((xx,y,.877),(xx,y,.8799),.0125,m['edge'],14)
            near.rod((xx,y,.88),(xx,y,.887),.0083,m['silver'],6)
    make_part(near,'lapped deck stitching and galvanised fastener heads',col,root,(2005,2196))
    from rise_floor import outlet
    import numpy as np
    wet=bpy.data.objects['Floor pour | growing concrete edge closing around the mesh']
    flow=bpy.data.objects['Floor pour | irregular free-falling pump discharge']
    for ob,label in ((wet,'wet cement paste'),(flow,'falling cement and sand')):
        mat=duplicate_material(ob,label)
        tree=mat.node_tree;shader=tree.nodes.get('Principled BSDF')
        photo_streak(mat,9.4,14,3,(.087,.098,.089),.38)
        finish=tree.nodes.new('ShaderNodeMixRGB');finish.blend_type='MULTIPLY'
        finish.inputs[0].default_value=1;finish.inputs[2].default_value=(.70,.75,.76,1)
        tree.links.new(shader.inputs['Base Color'].links[0].from_socket,finish.inputs[1])
        tree.links.new(finish.outputs[0],shader.inputs['Base Color'])
        source=shader.inputs['Coat Weight'].links[0].from_socket
        gain=tree.nodes.new('ShaderNodeMath');gain.operation='MULTIPLY_ADD'
        gain.inputs[1].default_value=1.48;gain.inputs[2].default_value=.085
        tree.links.new(source,gain.inputs[0]);tree.links.new(gain.outputs[0],shader.inputs['Coat Weight'])
        shader.inputs['Coat Roughness'].default_value=.235
        # Water over the grains reflects a continuous patch of sky. The particle
        # bump still shades the paste underneath the water/air interface.
        normals=tree.nodes.new('ShaderNodeNewGeometry')
        tc=tree.nodes.new('ShaderNodeTexCoord');sand=tree.nodes.new('ShaderNodeTexNoise')
        sand.inputs['Scale'].default_value=143;sand.inputs['Detail'].default_value=2.0
        tree.links.new(tc.outputs['Object'],sand.inputs['Vector'])
        meniscus=tree.nodes.new('ShaderNodeBump');meniscus.inputs['Distance'].default_value=.00036
        meniscus.inputs['Strength'].default_value=.32
        tree.links.new(sand.outputs['Fac'],meniscus.inputs['Height']);tree.links.new(normals.outputs['Normal'],meniscus.inputs['Normal'])
        tree.links.new(meniscus.outputs['Normal'],shader.inputs['Coat Normal'])
        if ob==flow:
            if tree.animation_data and tree.animation_data.action:
                tree.animation_data.action=tree.animation_data.action.copy()
            for tex in [n for n in tree.nodes if n.type=='TEX_COORD']:
                downstream=[link.to_socket for link in tex.outputs['Object'].links]
                if not downstream:continue
                advect=tree.nodes.new('ShaderNodeVectorMath');advect.operation='ADD'
                tree.links.new(tex.outputs['Object'],advect.inputs[0])
                for socket in downstream:tree.links.new(advect.outputs[0],socket)
                for frame,rise in ((2075,0),(2193,3.35)):
                    advect.inputs[1].default_value=(0,0,rise)
                    advect.inputs[1].keyframe_insert('default_value',frame=frame)
            interpolate(tree)
    w=lambda p:root.matrix_world@Vector(p)
    reflected=_area(col,'35F | open strip of sky in wet cement',w((-2.12,-4.48,2.64)),w((-.82,-1.90,1.06)),
                    (2.30,.56),54,(.79,.87,1.),(2075,2196))
    reflected.data.diffuse_factor=.18
    for block in wet.data.shape_keys.key_blocks:
        digits=block.name.split()[-1];f=int(digits) if digits.isdigit() else 2075
        pts=np.empty((len(block.data),3),dtype=np.float32);block.data.foreach_get('co',pts.ravel())
        x,y,z=pts.T;ox,oy,_=outlet(f);rh=np.hypot(x-ox,(y-oy)*1.2)
        plume=np.clip((z-.888)/.104,0,1)
        p=.010*np.maximum(0,np.sin(32*rh+4.3*np.sin(5.8*y)-.07*f))**2
        p+=.0041*np.sin(54*x+11*y+2.8*np.cos(y*21))*.6+.0020*np.cos(80*y-31*x)
        pts[:,2]+=p*plume;block.data.foreach_set('co',pts.ravel())
    hose=bpy.data.objects['Floor pour | flexible suspended delivery hose and clamp'];hosemat=duplicate_material(hose,'woven rubber')
    if hosemat:photo_streak(hosemat,31,34,1.1,(.094,.095,.078),.40)
    q=Parts()
    for k in range(29):
        ang=rng.uniform(0,tau);h=rng.uniform(.01,.388);w=rng.uniform(.0014,.0062)
        p=Vector(((.080+(.005 if .16<h<.20 else 0))*cos(ang),(.080+(.005 if .16<h<.20 else 0))*sin(ang),h))
        q.rod(p,p+Z*rng.uniform(.003,.024),w,m['dust'],7,w*.32)
    make_part(q,'old dry concrete adhered around the pump lip',col,hose,(2075,2196))


def workface_and_clothing(col,m):
    from rise_core import beam
    # A removable projecting receiving platform on two completed levels. The
    # back end of each cantilever is fixed across the existing slab edge.
    for interval,level,idx in [((1585,1668),16,65),((2197,2352),96,68)]:
        from tower import hlevel,pt
        zz=hlevel(level)-.15
        face=Vector(pt(zz,idx,-.72));rad=Vector((face.x,face.y,0)).normalized();lat=Vector((-rad.y,rad.x,0))
        P=lambda x,y,z:face+lat*x+rad*y+Z*z
        q=Parts()
        for x in (-1.95,1.95):
            beam(q,P(x,-1.81,-.14),P(x,3.27,-.14),.153,.201,m['oxide'])
            q.rod(P(x,3.13,-.11),P(x,.08,-2.38),.092,m['edge'],9)
            q.rod(P(x,2.67,.028),P(x,-.64,2.70),.022,m['cast'],8)
        for i in range(14):
            u=-1.99+i*.295
            q.add([P(u,-.35,.025),P(u+.283,-.35,.025),P(u+.283,3.19,.025),P(u,3.19,.025)],[(0,1,2,3)],m['edge'])
        for side in (-1,1):
            x=side*2.03
            for v in (-.10,1.44,3.17):q.rod(P(x,v,.022),P(x,v,1.195),.037,m['navy'],9)
            for h in (.61,1.14):q.rod(P(x,-.10,h),P(x,3.17,h),.034,m['oxide'],9)
        for k in range(9):
            x=(k-4)*.13;y=1.05+.03*(k%3)
            beam(q,P(x,y,.11),P(x,y+1.38,.11),.113,.152,m['oxide'])
        for u in (-1.86,1.86):
            q.rod(P(u,3.22,.03),P(u,3.22,.39),.057,m['edge'],7)
        for dz in (.065,.330):
            beam(q,P(-2.01,3.21,dz),P(2.01,3.21,dz),.081,.071,m['oxide'])
        make_part(q,'working-floor delivery balcony and strapped steel pack L%d'%level,col,None,interval)

    # Independent bonded labels and stencils on actual 107F props. Shared shot
    # materials are copied at the object level before altering their response.
    old=bpy.data.objects['107F fitter | stance']
    for ob in [o for o in old.children_recursive if o.type=='MESH']:
        if 'Tailored orange' in ob.name:
            for mat in list(ob.data.materials):
                if mat and ('orange' in mat.name.lower() or 'shell' in mat.name.lower()):
                    mm=duplicate_material(ob,mat.name)
                    if mm:photo_streak(mm,15,18,8,(.125,.099,.069),.26)
        if 'continuous HM08' in ob.name:
            # The underlying continuous mannequin also contains the feet. End
            # the trouser shell below each 185 mm boot collar so neither foot
            # can break through its separate leather upper as the ankle flexes.
            cuff=ob.vertex_groups.new(name='Trouser shell above the safety boots')
            for vertex in ob.data.vertices:
                w=max(0,min(1,.5+(vertex.co.z-.166)*14))
                if w:cuff.add([vertex.index],w,'REPLACE')
            hem=ob.modifiers.new('Trouser hems through the leather collars','MASK')
            hem.mode='VERTEX_GROUP';hem.vertex_group=cuff.name;hem.threshold=.5;hem.use_smooth=True
            for key,c,wt in [('charcoal drill',(.105,.105,.087),.24),('sand knit glove backs',(.156,.126,.088),.29),
                              ('weathered nitrile palm',(.055,.036,.031),.27),('faded navy duck',(.110,.121,.111),.17)]:
                mm=duplicate_material(ob,key)
                if mm:photo_streak(mm,40,22,35,c,wt)
    # Tool tray and a rolled sleeve through both elbows are visible together
    # from the original full-figure camera. The tray is clear of the old hand cycle.
    deck=bpy.data.objects['Deck datum | above the 107th floor'];q=Parts()
    for i in range(3):
        x=-2.786+i*.041;y=.998
        q.rod((x,y,.848),(x,y,.853),.015,m['cast'],20)
        q.rod((x,y,.853),(x,y,.870+i*.002),.0102,m['silver'],14)
        q.rod((x,y,.870+i*.002),(x,y,.871+i*.002),.0069,m['cast'],12)
    q.box((-2.740,.943,.8495),(.16,.076,.0045),m['navy'])
    for xx in (-2.815,-2.664):q.box((xx,.943,.856),(.004,.076,.016),m['navy'])
    for yy in (.905,.981):q.box((-2.740,yy,.856),(.154,.003,.016),m['navy'])
    make_part(q,'107F field tray, three drive bits and return lips',col,deck,(481,570))
    # A coiled nylon sling at the foot of the inspection table is a useful
    # foreground scale cue from the old wide lens without entering the work boots.
    line=Mesh()
    for k in range(3):
        pts=[]
        for j in range(45):
            a=j*tau/44;rr=.119+.009*k+.005*sin(3*a+k)
            pts.append(Vector((-2.72+rr*cos(a),1.47+rr*.74*sin(a),.052+.008*k+.0035*sin(a+k))))
        _tube(line,pts,.0054,m['strap'],8)
    ob=line.object(col,'107F | rolled textile sling below bench');ob.parent=deck;_gate(ob,(481,570))


def apply(scene):
    if bpy.data.collections.get(GROUP):return
    previous=scene.frame_current;scene.frame_set(2004)
    floor=bpy.data.objects['Floor 35 bay | structural datum']
    end=floor['Length between ends, m']*.5
    col=extra_collection(scene);joint=point(col,'registered web hole',floor,(end-.163,0,0))
    m=surface_materials();workface_and_clothing(col,m);practical_surfaces(col,m);floor_and_steel(col,floor,end,m);fasteners(col,joint,m);impact_driver(col,joint,m);angled_tread(col,joint,m);crew(col,joint,m)
    camera_and_light(scene,col,joint);scene.frame_set(previous)
    return col
