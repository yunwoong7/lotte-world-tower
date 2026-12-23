"""Native pickup: a reconstruction of one office-floor steel girder lift.

The documented core and mega-column system determines the support coordinates.
Connection, lift, finish and lens are interpretive, not erection specifications.
"""
from math import atan2, cos, pi, radians, sin, tau

import bpy
from mathutils import Euler, Vector

from photography import interpolate
from realism_construction import scanned_finish, solid
from site_works import Parts, gate
from tower import AZ, hlevel, interp, radius


FIRST,LAST=1837,2004
GROUP='Growth | one office girder set on two seats'
TITLE='Growth 03 · From the core to the mega-column'
LEVEL=35
Z=Vector((0,0,1))
D=.812
FLANGE=.022
WIDTH=.365
MAT_T=.016
HOT=(1837,1862,1887,1912,1931,1944,1954,1961,1966,1977,1989,2004)
# Horizontal offset along/across the bay, base clearance, yaw, pitch and
# roll. A slight pitch gives the near seat its own audible first touch.
CUES=((.07,3.18,4.06,7.25,-1.05,-1.26),(.04,2.53,3.61,5.55,-.81,-.75),
      (.025,1.83,3.11,3.22,-.54,.20),(.014,.97,2.30,1.90,-.40,.43),
      (.006,.41,1.48,.85,-.26,.18),(.002,.17,.76,.43,-.15,-.11),
      (0,.055,.23,.125,.11,.028),(0,.007,.01146,.018,.091,0),
      (0,0,0,0,0,0),(0,0,0,0,0,0),(0,0,0,0,0,0),(0,0,0,0,0,0))


def materials():
    m={}
    for k,col,rough,metal in (
            ('mill',(.051,.083,.105),.49,.60),('primer',(.207,.078,.042),.67,.33),
            ('amber',(.42,.23,.057),.58,.32),('bare',(.226,.23,.204),.37,.75),
            ('dark',(.041,.047,.045),.70,.38),('rope',(.31,.265,.173),.38,.66),
            ('galv',(.355,.356,.304),.36,.76),('deck',(.32,.344,.326),.48,.61),
            ('wood',(.196,.127,.068),.77,.03),('dust',(.28,.257,.202),.90,.04),
            ('chalk',(.46,.454,.351),.80,.04),('ink',(.018,.027,.028),.72,.08),
            ('cut',(.125,.156,.161),.49,.63),('strap',(.302,.159,.038),.64,.39)):
        m[k]=solid('Floor bay / '+k,col,rough,metal)
    for key,lo,hi,pct in (
            ('mill',(.029,.043,.051),(.134,.166,.176),.65),
            ('primer',(.093,.038,.022),(.355,.147,.069),.64),
            ('bare',(.077,.083,.078),(.385,.388,.336),.51),
            ('deck',(.112,.129,.131),(.49,.50,.458),.46),
            ('cut',(.055,.076,.085),(.244,.254,.238),.61)):
        scanned_finish(m[key],'rusty_metal_04',.61,lo,hi,(.055,.48),(.30,.67),.00019,pct)
    return m


def fitted(ob,root,first=FIRST,last=LAST):
    ob.parent=root
    gate(ob,first,last)
    return ob


def made(q,name,col,root,bevel=0):
    ob=q.obj('Office frame | '+name,col,root);gate(ob,FIRST,LAST)
    if bevel:
        mod=ob.modifiers.new('Small rolled and sawn edges','BEVEL');mod.width=bevel;mod.segments=2
        mod.harden_normals=True
    return ob


def datum(col):
    # Align local +X from the west face of the actual core to the east face
    # of the 285-frame outside mega-column, not an invented pair of towers.
    mid=(hlevel(LEVEL-1)+hlevel(LEVEL))*.5;r=radius(mid)
    core=.458*r-.08+.55
    column=.92*r-interp(LEVEL,[(1,3.50),(38,2.8),(71,2.0),(103,1.35),(106,1.15)])*.50
    length=column-core-.086
    x=(column+core)*.5;y=.43*r
    ref=bpy.data.objects.new('Floor 35 bay | structural datum',None);col.objects.link(ref)
    rot=AZ+pi
    # Both coordinate signs are reversed to use the actual (-.92,-.43) column.
    ref.location=(-x*cos(AZ)+y*sin(AZ),-x*sin(AZ)-y*cos(AZ),hlevel(LEVEL)-1.045)
    ref.rotation_euler.z=rot;ref.empty_display_size=.27
    ref['Resolved floor and support elevation']=[LEVEL,hlevel(LEVEL),ref.location.z]
    ref['Length between ends, m']=length
    return ref,length


def hex_fastener(q,point,axis,size,m,length=.022):
    p=Vector(point);a=Vector(axis).normalized()
    q.rod(p,p+a*.0032,size*1.35,m['dark'],20)
    q.rod(p+a*.0033,p+a*.007,size*1.38,m['galv'],20)
    q.rod(p+a*.0071,p+a*(.007+length),size,m['bare'],6)
    q.rod(p+a*(.007+length),p+a*(.011+length),size*.50,m['cut'],12)


def channel(q,x0,x1,y,z,depth,width,flange,web,m):
    c=(x0+x1)*.5;span=x1-x0
    q.box((c,y,z+flange*.5),(span,width,flange),m)
    q.box((c,y,z+depth-flange*.5),(span,width,flange),m)
    q.box((c,y,z+depth*.5),(span,web,depth-flange*2),m)


def punched_web(mesh,x0,x1,height,t,holes,m):
    # Full-thickness drilled plate from a triangulated sheet. Its cut ends
    # and the insides of the holes remain visible from the seating camera.
    from mathutils.geometry import delaunay_2d_cdt
    edges=[];points=[]
    def loop(poly):
        at=len(points);points.extend(poly)
        edges.extend((at+j,at+(j+1)%len(poly)) for j in range(len(poly)))
    loop([(x0,FLANGE),(x1,FLANGE),(x1,height-FLANGE),(x0,height-FLANGE)])
    for x,z,r in holes:
        loop([(x+r*cos(j*tau/14),z+r*sin(j*tau/14)) for j in range(14)])
    vs,_,faces,_,_,_=delaunay_2d_cdt([Vector(a) for a in points],edges,[],0,.00001)
    verts=[(p.x,y,p.y) for y in (-t/2,t/2) for p in vs];n=len(vs)
    faces2=[]
    for f in faces:
        cx=sum(vs[j].x for j in f)/len(f);cz=sum(vs[j].y for j in f)/len(f)
        if not any((cx-a)**2+(cz-b)**2<r*r*.973 for a,b,r in holes):
            faces2.append(tuple(f));faces2.append(tuple(n+j for j in reversed(f)))
    mesh.add(verts,faces2,m['mill'])
    for x,z,r in holes:
        ring=[(x+r*cos(j*tau/14),z+r*sin(j*tau/14)) for j in range(14)]
        for a,b in zip(ring,ring[1:]+ring[:1]):
            mesh.add([(a[0],-t/2,a[1]),(b[0],-t/2,b[1]),(b[0],t/2,b[1]),(a[0],t/2,a[1])],[(0,1,2,3)],m['cut'])


def lifting_ear(q,x,m):
    # Squared pad-eye base and a rounded 44 mm through bore. Each cheek
    # follows the ring rather than a drawn black disc on a solid plate.
    z=D+.164;r=.028
    for j in range(32):
        a=j*tau/32;b=(j+1)*tau/32
        def outside(t):
            if sin(t)>=0:return (x+.082*cos(t),z+.084*sin(t))
            v=.082/max(abs(cos(t)),.01);w=.164/max(-sin(t),.01);l=min(v,w)
            return (x+l*cos(t),z+l*sin(t))
        aa=outside(a);bb=outside(b);ia=(x+r*cos(a),z+r*sin(a));ib=(x+r*cos(b),z+r*sin(b))
        poly=[aa,bb,ib,ia];y0,y1=-.014,.014
        q.add([(u,y,v) for y in (y0,y1) for u,v in poly],
              [(0,1,2,3),(7,6,5,4),(0,4,5,1),(2,6,7,3)],m['primer'])
    q.rod((x-.086,-.020,D+.004),(x+.086,-.020,D+.004),.0062,m['bare'],7)
    q.rod((x-.086,.020,D+.004),(x+.086,.020,D+.004),.0062,m['bare'],7)


def member(col,root,L,m):
    pivot=bpy.data.objects.new('Floor beam | moving web datum',None);col.objects.link(pivot);fitted(pivot,root)
    q=Parts();end=L/2
    q.box((0,0,FLANGE/2),(L,WIDTH,FLANGE),m['mill'])
    q.box((0,0,D-FLANGE/2),(L,WIDTH,FLANGE),m['mill'])
    holes=[(s*(end-.163),z,.0145) for s in (-1,1) for z in (.272,.426,.58)]
    punched_web(q,-end,end,D,MAT_T,holes,m)
    # Paired diaphragm stiffeners end short of the fillet. Small clipped
    # corners avoid a heavy applied plate on top of the rolled radius.
    for x in (-end+.46,-L*.255,L*.255,end-.46):
        for sy in (-1,1):
            y1=sy*.012;y2=sy*.144
            poly=[(y1,D-.061),(y1+.011*sy,D-.033),(y2,D-.033),
                  (y2,.039),(y1+.012*sy,.039),(y1,.066)]
            v=[(x+xx,y,z) for xx in (-.0065,.0065) for y,z in poly];n=len(poly)
            q.add(v,[tuple(range(n)),tuple(reversed(range(n,n*2)))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)],m['primer'])
    for s in (-1,1):
        # Mill edge and a restrained scuff along the toe of each flange.
        q.rod((-end+.02,s*(WIDTH/2-.005),.021),(end-.02,s*(WIDTH/2-.005),.021),.0028,m['cut'],6)
        q.rod((-end+.02,s*.015,D-.028),(end-.02,s*.015,D-.028),.0059,m['cut'],6)
        for j in range(2):
            x=s*(end-.96-j*.14)
            q.box((x,-MAT_T*.5-.001,.44),(.013,.0017,.104-.025*j),m['chalk'])
    for x in (-L*.255,L*.255):lifting_ear(q,x,m)
    made(q,'deep blue-grey composite girder with drilled web and lifting lugs',col,pivot,.0016)
    pivot['Actual contact planes']=[-end,end,0,D]
    for f,(dx,dy,dz,yaw,pitch,roll) in zip(HOT,CUES):
        pivot.location=(dx,dy,dz);pivot.rotation_euler=(radians(roll),radians(pitch),radians(yaw))
        pivot.keyframe_insert('location',frame=f);pivot.keyframe_insert('rotation_euler',frame=f)
    interpolate(pivot)
    return pivot


def supports(col,root,L,m):
    q=Parts();bed=L/2+.043
    # XY are in the bay basis. The anchor backplates stop at the existing
    # concrete face. The open receiving seat projects inwards by 410 mm.
    for side in (-1,1):
        x=side*bed
        def local(d,y,z):return (x-side*d,y,z)
        q.box(local(.013,0,.27),(.027,.80,1.19),m['primer'])
        q.box(local(.207,0,-.021),(.412,.66,.042),m['bare'])
        q.box(local(.202,0,-.045),(.396,.654,.008),m['dark'])
        for y in (-.226,.226):
            verts=[local(d,y+dy,z) for dy in (-.012,.012) for d,z in ((.029,-.056),(.408,-.056),(.029,-.38))]
            q.add(verts,[(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)],m['primer'])
        for sign in (-1,1):
            for zz in (-.20,.22,.69):
                hex_fastener(q,local(.027,sign*.325,zz),(-side,0,0),.027,m,.020)
        # A single guide on the far side of the web has an entering bevel.
        # It is clear of both flanges while the member drops into its seat.
        for sy in (-1,1):
            ys=sy*.249
            q.box(local(.135,ys,.026),(.207,.030,.053),m['bare'])
            for j in range(3):
                q.rod(local(.073+j*.046,ys-.015,-.041),local(.101+j*.046,ys-.015,-.041),.0037,m['dark'],5)
        for k in (-1,1):
            q.box(local(.19,k*.274,.0014),(.21,.018,.003),m['chalk'])
    made(q,'paired embed plates, bearing seats, triangular brackets and levelling marks',col,root,.0025)
    # The adjacent steel/deck is a separate completed bay, below and beside
    # the lift lane, giving the intended floor plane a visible architectural edge.
    deck=Parts()
    for y in (-4.65,-8.05):
        channel(deck,-bed,bed,y,D-.56,.53,.204,.014,.009,m['mill'])
    for x in (-L*.37,0,L*.37):
        # Secondary angles along the side of the decking.
        deck.box((x,-6.35,D-.16),(.154,3.54,.095),m['bare'])
    for seg in range(34):
        x=-bed+2*bed*seg/34;period=2*bed/34
        for k in range(4):
            y=-8.31+1.01*k
            xy=[(x,y,D+.00),(x+period*.17,y,D+.05),(x+period*.58,y,D+.05),
                (x+period*.75,y,D+.00),(x+period,y,D+.00)]
            for a,b in zip(xy,xy[1:]):
                deck.add([a,b,(b[0],y+.998,b[2]),(a[0],y+.998,a[2])],[(0,1,2,3)],m['deck'])
        if seg%4==0:
            v=Vector((x+.13,-4.63,D+.056));deck.rod(v,v+Z*.009,.010,m['bare'],8)
    for y in (-4.38,-8.39):
        deck.box((0,y,D+.066),(2*bed,.08,.129),m['deck'])
    # End sill and temporary edge guard on the incomplete neighbouring run.
    for x in (-bed+.8,-bed+3.1,-bed+5.4,-bed+7.7,-bed+10,-bed+12.3):
        deck.rod((x,-4.4,D+.07),(x,-4.4,D+1.16),.024,m['amber'],8)
    for z in (D+.63,D+1.16):deck.rod((-bed+.60,-4.4,z),(bed-.62,-4.4,z),.022,m['amber'],8)
    made(deck,'neighbouring metal deck spanning the installed floor beams',col,root,.001)


def cable_points(a,b,sag,sign,n=20):
    return [a.lerp(b,i/n)+Vector((0,sin(pi*i/n)*sag*.60*sign,-sin(pi*i/n)*sag)) for i in range(n+1)]


def curved_sling(name,col,root,paths,radius,material):
    data=bpy.data.curves.new(name,'CURVE');data.dimensions='3D';data.resolution_u=1
    data.bevel_resolution=2;data.bevel_depth=radius
    spl=data.splines.new('POLY');spl.points.add(len(paths[0][1])-1)
    for pt,co in zip(spl.points,paths[0][1]):pt.co=(*co,1)
    data.materials.append(material)
    ob=bpy.data.objects.new(name,data);col.objects.link(ob);fitted(ob,root)
    for f,co in paths:
        for point,vec in zip(spl.points,co):
            point.co=(*vec,1);point.keyframe_insert('co',frame=f)
    interpolate(data)
    return ob


def hoist(col,root,L,m):
    shackles=[]
    for side in (-1,1):
        q=Parts();x=side*L*.255;z=D+.164
        # Threaded pin passes through the real bore. The forged U-shaped
        # bow sits above it, in the plane of the sling.
        ys=.041
        q.rod((x,-.066,z),(x,.072,z),.0225,m['galv'],16)
        q.rod((x,-.079,z),(x,-.064,z),.0335,m['bare'],6)
        q.rod((x,.067,z),(x,.081,z),.0265,m['bare'],14)
        for sig in (-1,1):
            q.rod((x,sig*ys,z),(x,sig*.060,z+.087),.014,m['rope'],12)
        curve=[Vector((x,.060*cos(j*pi/18),z+.087+.060*sin(j*pi/18))) for j in range(19)]
        for a,b in zip(curve,curve[1:]):q.rod(a,b,.014,m['rope'],10)
        shackles.append(q)
    travelling=bpy.data.objects['Floor beam | moving web datum']
    for q in shackles:made(q,'forged bow shackle and transverse locking pin',col,travelling)
    # The travelling block follows the centre of gravity. Excess length
    # appears below the hook only after the flange transfers to both seats.
    tr=Parts()
    for y in (-.067,.067):
        tr.rod((-.14,y,.29),(.14,y,.29),.069,m['amber'],10)
        tr.box((0,y,.20),(.28,.044,.23),m['amber'])
        tr.rod((0,y-.032,.226),(0,y+.032,.226),.082,m['dark'],22)
    tr.rod((0,-.129,.226),(0,.129,.226),.033,m['galv'],12)
    for a,b in [((0,0,.14),(-.042,0,.063)),((-.042,0,.063),(-.040,0,-.024)),
                ((-.040,0,-.024),(.009,0,-.071)),((.009,0,-.071),(.059,0,-.036)),
                ((.059,0,-.036),(.073,0,.008))]:
        tr.rod(a,b,.021,m['bare'],12)
    block=made(tr,'moving double-sheave hook block with open throat',col,root)
    pathset=[[],[]];wraps=[[],[]];falls=[[],[]]
    for f,(dx,dy,dz,yaw,pitch,roll) in zip(HOT,CUES):
        rot=Euler((radians(roll),radians(pitch),radians(yaw)),'XYZ').to_matrix()
        trans=Vector((dx,dy,dz))
        slack=0 if f<1966 else interp(f,[(1966,0),(1977,.082),(1989,.183),(2004,.251)])
        peak=trans+rot@Vector((0,0,D+.164+.147))+Z*(3.55-slack)+Vector((.016*slack,.011*slack,0))
        block.location=peak+Z*.067;block.keyframe_insert('location',frame=f)
        for index,side in enumerate((-1,1)):
            at=trans+rot@Vector((side*L*.255,0.,D+.164+.147))
            # In release the actual span remains in the bow while the slack
            # catenary settles, instead of shrinking the sling or disconnecting.
            span=peak-at
            # Preserve rope length while the hook lowers. Search sag against
            # the actual changing chord to remove the fake elastic stretch.
            desired=(Vector((-side*L*.255,0,3.55))).length
            sag=.0015
            if slack>.001:
                lo,hi=0.,1.4
                for _ in range(14):
                    sag=(lo+hi)/2
                    curve=cable_points(at,peak,sag,side)
                    actual=sum((b-a).length for a,b in zip(curve,curve[1:]))
                    if actual>desired:hi=sag
                    else:lo=sag
            line=cable_points(at,peak,sag,side)
            pathset[index].append((f,line))
            # A short pressed ferrule follows the tangent at the load end.
            direction=(line[1]-line[0]).normalized()
            wraps[index].append((f,[at+direction*.19,at+direction*.39]))
            offset=Vector((side*.102,0,0))
            falls[index].append((f,[peak+offset+Z*.33,peak+offset+Z*22.0]))
    interpolate(block)
    for side in (0,1):
        curved_sling('Steel rope | six-strand lifting leg '+str(side+1),col,root,pathset[side],.0165,m['rope'])
        curved_sling('Steel rope | zinc pressed ferrule '+str(side+1),col,root,wraps[side],.024,m['galv'])
        curved_sling('Upper sheave | vertical crane fall '+str(side+1),col,root,falls[side],.012,m['rope'])


def camera(scene,col,root,L):
    camd=bpy.data.cameras.new('Floor lift | 28 to 47 mm');camd.sensor_width=36;camd.clip_start=.025;camd.clip_end=38000
    camd.dof.use_dof=True;camd.dof.aperture_blades=9
    ob=bpy.data.objects.new(TITLE,camd);col.objects.link(ob);ob.parent=root
    mark=scene.timeline_markers.new(TITLE,frame=FIRST);mark.camera=ob
    end=L*.5
    takes=((1837,(end+.35,14.8,10.4),(-.08,1.21,4.94),23.2,9.0),
           (1872,(end+.14,12.85,9.13),(.27,.83,4.14),25.8,8.0),
           (1908,(end-.55,9.78,7.07),(1.26,.47,2.35),29.8,7.1),
           (1931,(end-1.35,7.4,4.75),(end-1.40,.17,1.24),32.8,7.0),
           (1951,(end-2.38,4.26,2.64),(end-.62,.040,.64),38.0,7.1),
           (1966,(end-2.36,3.27,1.87),(end-.27,-.005,.43),42.5,7.5),
           (1975,(end-2.26,3.30,1.74),(end-.30,-.005,.43),42.0,7.5),
           (1989,(end-2.02,4.58,1.98),(end-1.25,-.008,.62),38.0,7.5),
           (2004,(end-1.82,6.2,2.26),(end-1.86,-.010,.93),34.5,8.0))
    prev=None
    for f,eye,target,mm,stop in takes:
        p,t=Vector(eye),Vector(target);ob.location=p
        rot=(t-p).to_track_quat('-Z','Y').to_euler('XYZ',prev);prev=rot.copy();ob.rotation_euler=rot
        camd.lens=mm;camd.dof.aperture_fstop=stop;camd.dof.focus_distance=(t-p).length
        for prop in ('location','rotation_euler'):ob.keyframe_insert(prop,frame=f)
        camd.keyframe_insert('lens',frame=f);camd.dof.keyframe_insert('aperture_fstop',frame=f);camd.dof.keyframe_insert('focus_distance',frame=f)
    return ob


def worklight(col,root,name,eye,aim,power,color,size):
    data=bpy.data.lights.new(name,'AREA');data.shape='RECTANGLE';data.size,data.size_y=size
    data.energy=power;data.color=color
    ob=bpy.data.objects.new(name,data);col.objects.link(ob);fitted(ob,root);ob.location=eye
    ob.rotation_euler=(Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()


def apply(scene):
    if bpy.data.collections.get(GROUP):raise RuntimeError('The office-floor girder lift is already installed')
    original=scene.frame_current
    col=bpy.data.collections.new(GROUP);scene.collection.children.link(col)
    root,L=datum(col);m=materials()
    supports(col,root,L,m);member(col,root,L,m);hoist(col,root,L,m);camera(scene,col,root,L)
    worklight(col,root,'Bay | soft sky at the top flange',(-2.,2.8,9.6),(0,0,1.7),1150,(.88,.94,1),(7.2,5.4))
    worklight(col,root,'Bay | low bounce on the bearing seat',(L*.5-1.3,2.2,1.7),(L*.5-.16,0,.15),147,(1,.75,.48),(1.9,1.2))
    col['Context native frame']=285;col['Location']='Level 35. Model’s south-west mega-column face to the exterior face of the core, below the L36–L37 belt-truss level.'
    col['Sound cues']='1887 sling travel slows; 1931 final approach; 1961 first bearing; 1966 lower flange seated; 1977–2004 cable relaxation.'
    col['Historical source']='W. Gibbons, M. Cruz & C. Yeo, Structural Innovations of Lotte World Tower, STRUCTURE, Aug 2017. Office composite floor and core/mega-column system are documented. Bay detail, colour and lift choreography are interpreted.'
    scene.frame_set(original)
    return col
