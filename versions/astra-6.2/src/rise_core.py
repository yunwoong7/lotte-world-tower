"""The inner-face formwork of the lower core. Native frames 1669–1836 at 24 fps.

The lift is a compressed illustration of a hydraulic climb, photographed against
the early construction state. No frame handler or external file is required.
"""
from math import cos, sin, tau
from random import Random

import bpy
from mathutils import Vector

from cinematic_details import _area, _camera, _gate, _tube
from site_craft import paint, scanned_steel
from site_works import Parts
from tower import AZ, Mesh, hlevel, local_xy, radius

INTERVAL=(1669,1836)
CASTING_H=4.50
LEVEL_TOP=hlevel(19)
MID_WALL=(hlevel(18)+LEVEL_TOP)/2
CH=min(16.45,.458*radius(MID_WALL)-.08)
INNER_Y=-CH+.55
WALL_X=9.68
MODULE='Rise | south core inner face'
Z=Vector((0,0,1))
RAILS=(-1.38,1.38)
STROKES=[(1684+19*k,1697+19*k,1703+19*k) for k in range(6)]


def world(s,n,z):
    return Vector(local_xy(WALL_X+s,INNER_Y+n,LEVEL_TOP+z))


def beam(q,a,b,width,depth,mat):
    a,b=Vector(a),Vector(b)
    direction=(b-a).normalized()
    ref=Vector((1,0,0)) if abs(direction.x)<.92 else Vector((0,1,0))
    side=(ref-direction*ref.dot(direction)).normalized()
    fore=direction.cross(side)
    q.add([p+side*(width*x/2)+fore*(depth*y/2) for p in (a,b) for x,y in ((-1,-1),(1,-1),(1,1),(-1,1))],
          [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)


def create(part,name,collection,parent):
    o=part.obj('SKE study | '+name,collection,parent)
    _gate(o,INTERVAL)
    return o


def empty(name,collection,parent=None):
    ob=bpy.data.objects.new('SKE study | '+name,None)
    collection.objects.link(ob);ob.parent=parent
    return ob


def smooth(a):
    a=max(0,min(1,a));return a*a*(3-2*a)


def displacement(f):
    moved=sum(smooth((f-on)/(stop-on))*.75 for on,stop,_ in STROKES)
    extension=0.
    for on,stop,release in STROKES:
        if on<=f<release:
            extension=.75*(smooth((f-on)/(stop-on)) if f<=stop else 1-smooth((f-stop)/(release-stop)))
            break
    # Brief bearing of the completed unit on its lock shoes after the sixth stroke.
    moved+=.007*smooth((f-1784)/8)*(1-smooth((f-1805)/4))
    return moved,extension


def finishes():
    mats={k:bpy.data.materials.get(v) for k,v in {
        'steel':'Craft | exposed rolled angles','galv':'Craft | galvanized sheeting',
        'rust':'Craft | iron oxide primer','bright':'Craft | cool rolled weld reinforcement',
        'chalk':'Craft | soapstone fit-up mark','redbar':'Tower | oxidised bar',
        'rubber':'Site works | rubber','wood':'RCS | work deck boards','mud':'Tower | mud steel'
    }.items()}
    for key,old in mats.items():
        if old is None:mats[key]=paint('inner core '+key,(.16,.16,.15),.62,.30)
    mats.update({
        'blue':scanned_steel('climber graphite-blue frame',(.020,.045,.056),(.081,.157,.176),.38,1.12),
        'yellow':scanned_steel('scuffed climbing cylinders',(.370,.203,.024),(.81,.505,.075),.25,.87),
        'orange':scanned_steel('climbing shoe ochre paint',(.231,.061,.012),(.619,.224,.037),.28,.58),
        'rod':paint('burnished hard-chromed piston',(.54,.60,.61),.16,.94),
        'shoe':scanned_steel('machined guide and jaws',(.073,.079,.073),(.323,.317,.265),.81,.46,.00026),
        'black':paint('cone recess',(.046,.044,.037),.91,0),
        'hole':paint('tie hole cement edges',(.209,.204,.176),.91,.01),
        'joint':paint('weathered form impression',(.160,.147,.117),.89,0),
        'ply':scanned_steel('delaminated shutter film',(.088,.044,.025),(.261,.130,.071),.04,1.53),
    })
    # Veneer grain is photographic and in physical metres. A face-specific
    # projection runs it down the beams rather than across the metalwork.
    grain=next((im for im in bpy.data.images if 'weathered_planks' in im.name and 'diff' in im.name.lower()),None)
    if grain:
        for key,lo,hi in [('ply',(.074,.037,.023),(.216,.108,.052)),('wood',(.126,.083,.044),(.318,.228,.132))]:
            src=mats[key].copy();src.name='SKE study | longitudinal shutter timber '+key
            tree=src.node_tree;sh=tree.nodes.get('Principled BSDF');tc=tree.nodes.new('ShaderNodeTexCoord')
            sep=tree.nodes.new('ShaderNodeSeparateXYZ');tree.links.new(tc.outputs['Object'],sep.inputs[0])
            uv=tree.nodes.new('ShaderNodeCombineXYZ')
            for chan,fac,output in [('X',.42,'X'),('Z',.33,'Y')]:
                facn=tree.nodes.new('ShaderNodeMath');facn.operation='MULTIPLY';facn.inputs[1].default_value=fac
                tree.links.new(sep.outputs[chan],facn.inputs[0]);tree.links.new(facn.outputs[0],uv.inputs[output])
            n=tree.nodes.new('ShaderNodeTexImage');n.image=grain;tree.links.new(uv.outputs[0],n.inputs['Vector'])
            from realism_construction import ramp
            tree.links.new(ramp(tree,n.outputs[0],lo,hi,.036,.37),sh.inputs['Base Color'])
            mats[key]=src
    return mats


def cone(q,x,z,m):
    """Recess appearance on the existing wall: shaded cone, thin arris and plug."""
    n=18;rows=[(.039,.0020),(.034,.0032),(.029,.0019),(.012,.0012)]
    vs=[(x+r*cos(tau*j/n),dep,z+r*sin(tau*j/n)) for r,dep in rows for j in range(n)]
    for i,mat in enumerate((m['hole'],m['joint'],m['black'])):
        q.add(vs,[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for j in range(n)],mat,True)
    q.add(vs,[tuple(3*n+j for j in range(n))],m['black'])


def wall_details(col,root,m):
    q=Parts();rng=Random(707)
    for z in (-8.96,-4.51,-.025):
        for x in range(-4,5):
            q.box((x*.87,.003,z+.0008*sin(x)),(.869,.004,.009),m['joint'])
    for i in range(-3,4):
        x=i*1.29+.10
        q.box((x,.003,-2.28),(.007,.003,4.46),m['joint'])
        for z in (-8.15,-6.69,-5.21,-3.8,-2.33,-.82):
            cone(q,x+.48+rng.uniform(-.009,.009),z,m)
    create(q,'shutter lines and tie cone recesses',col,root)
    steel=Parts()
    for row,n in enumerate((-.17,-.84)):
        for j in range(28):
            x=-3.78+j*.28
            top=2.74+(.75 if j%4<2 else .09)+rng.uniform(-.14,.14)
            steel.rod((x,n,-.055),(x+.01*sin(j*1.5),n,top),.0185,m['redbar'],8)
            if not row and j%3==0:
                steel.rod((x,n-.012,.12),(x,n-.012,.63),.0235,m['mud'],8)
        for j in range(12):
            z=.15+j*.216
            steel.rod((-3.79,n+.024,z),(3.78,n+.024,z+.015*sin(j)),.0125,m['redbar'],8)
    for j in range(13):
        x=-3.60+j*.59
        for z in (.21,1.12,2.02):
            steel.rod((x,-.15,z),(x,-.85,z+.012),.010,m['redbar'],6)
    create(steel,'two curtains of starter bars and closed cross ties',col,root)


def fixed_guides(col,root,m):
    q=Parts()
    for x in RAILS:
        # Paired channel rails, apertures for the climbing pins, wall-side anchors.
        for xx in (x-.108,x+.108):
            q.box((xx,.226,-2.51),(.022,.168,10.2),m['shoe'])
            for y in (.146,.306):q.box((xx,y,-2.51),(.061,.025,10.2),m['blue'])
        for k in range(22):
            z=-7.4+k*.465
            q.rod((x-.115,.23,z),(x+.115,.23,z),.027,m['bright'],12)
        for zz in (-6.32,-1.82):
            q.box((x,.036,zz),(.61,.075,.69),m['blue'])
            for xx in (-.219,.219):
                for dz in (-.245,.245):
                    q.rod((x+xx,.070,zz+dz),(x+xx,.108,zz+dz),.042,m['shoe'],6)
            for xx in (-.159,.159):
                beam(q,(x+xx,.079,zz-.18),(x+xx,.348,zz+.028),.078,.009,m['orange'])
                q.box((x+xx,.27,zz+.088),(.055,.266,.204),m['orange'])
            q.rod((x-.224,.317,zz+.096),(x+.224,.317,zz+.096),.048,m['shoe'],24)
            q.rod((x-.227,.317,zz+.096),(x-.207,.317,zz+.096),.065,m['orange'],6)
    create(q,'wall anchors, machined guide channels, rungs and catches',col,root)


def moving_form(col,moving,m):
    q=Parts()
    # Shutters have withdrawn 0.65 m from the finished wall during this lift.
    for panel in range(3):
        x=(panel-1)*1.57
        q.box((x,.654,-2.195),(1.552,.096,4.29),m['ply'])
        for offset in (-.66,-.22,.22,.66):
            xx=x+offset
            q.box((xx,.745,-2.195),(.071,.115,4.29),m['wood'])
            q.box((xx,.819,-2.195),(.120,.038,4.29),m['yellow'])
        for z in (-4.25,-3.29,-1.93,-.58,-.078):
            q.box((x,.886,z),(1.557,.155,.098),m['blue'])
            for xx in (-.62,0,.62):
                q.rod((x+xx,.950,z),(x+xx,.984,z),.026,m['bright'],6)
    for x in RAILS:
        q.box((x,.916,-4.612),(.15,.239,.452),m['blue'])
        beam(q,(x,.86,-5.115),(x,1.09,-4.61),.097,.122,m['blue'])
        beam(q,(x,.94,-4.62),(x,2.38,-4.62),.116,.148,m['blue'])
        beam(q,(x,.53,-6.13),(x,2.30,-4.62),.106,.124,m['blue'])
        for y in (1.16,2.18):
            q.rod((x-.115,y,-4.54),(x+.115,y,-4.54),.085,m['shoe'],16)
    # Dedicated trailing working deck; top guard rails have attached metal
    # toe boards and layered lumber with grain running down their length.
    for j in range(10):
        y=.84+j*.169
        q.box((0,y,-4.49),(5.46,.158,.075),m['wood'])
    for xx in (-2.71,-1.35,.0,1.35,2.71):
        q.rod((xx,2.405,-4.53),(xx,2.405,-3.30),.029,m['galv'],12)
    for zz in (-3.37,-3.91):
        q.rod((-2.72,2.405,zz),(2.72,2.405,zz),.032,m['galv'],12)
    q.box((0,2.411,-4.367),(5.44,.045,.186),m['orange'])
    for xx in (-2.71,2.71):
        q.rod((xx,.77,-3.39),(xx,2.405,-3.39),.030,m['galv'],10)
        q.rod((xx,.77,-4.49),(xx,.77,-3.35),.030,m['galv'],10)
    # A short ladder fixed to the return allows the scale of the module to be read.
    for xx in (1.85,2.25):beam(q,(xx,1.06,-4.47),(xx,1.06,-.14),.059,.050,m['galv'])
    for k in range(14):
        zz=-4.35+k*.298
        q.rod((1.85,1.06,zz),(2.25,1.06,zz),.016,m['galv'],10)
    create(q,'withdrawn plywood shutter, timber beams and trailing deck',col,moving)


def drive_unit(col,root,index,x,m):
    body=empty('lower climbing grip '+str(index),col,root)
    head=empty('carrier hinge '+str(index),col,root)
    rod=empty('extendible piston '+str(index),col,root)
    q=Parts()
    for xx in (-.174,.174):
        q.box((xx,.281,-.03),(.040,.255,.267),m['orange'])
    q.rod((-.223,.408,-.01),(.223,.408,-.01),.063,m['shoe'],28)
    q.rod((0,.412,.055),(0,.412,.734),.096,m['yellow'],32)
    q.rod((0,.412,.725),(0,.412,.771),.108,m['shoe'],32)
    q.rod((0,.412,.759),(0,.412,.78),.077,m['rubber'],26)
    for h in (.125,.236,.616,.705):
        q.rod((0,.412,h),(0,.412,h+.012),.099,m['yellow'] if h<.60 else m['blue'],24)
    for h in (.184,.655):
        q.rod((-.10,.412,h),(-.157,.412,h),.019,m['bright'],6)
    create(q,'hydraulic barrel, seals, trunnion and lower grip '+str(index),col,body)
    q=Parts();q.rod((0,0,0),(0,0,1),.0475,m['rod'],40)
    create(q,'chrome piston shaft '+str(index),col,rod)
    q=Parts()
    q.rod((-.21,.413,0),(.21,.413,0),.071,m['shoe'],30)
    q.rod((-.228,.413,0),(-.207,.413,0),.078,m['bright'],6)
    q.rod((.207,.413,0),(.228,.413,0),.078,m['bright'],6)
    for xx in (-.145,.145):
        q.box((xx,.40,.070),(.054,.23,.24),m['orange'])
        beam(q,(xx,.441,.015),(xx,.86,.15),.08,.10,m['blue'])
    q.box((0,.86,.14),(.39,.12,.12),m['blue'])
    create(q,'pinned carriage clevis, socket and jaws '+str(index),col,head)
    line=Mesh()
    points=[(-.15,.412,.185),(-.21,.409,.188),(-.25,.444,.285),(-.258,.468,.521),
            (-.211,.494,.70),(-.164,.473,.707),(-.133,.423,.65)]
    _tube(line,points,.0124,m['rubber'],9)
    h=line.object(col,'SKE study | working hose on the cylinder '+str(index))
    h.parent=body;_gate(h,INTERVAL)
    # Relative extensions are illustrative. The repeated reset closes the
    # shaft into the barrel while the upper carriage holds each gained step.
    for frame in range(INTERVAL[0],INTERVAL[1]+1,2):
        lift,extension=displacement(frame)
        grip_z=-6.135+lift-extension
        body.location=(x,0,grip_z)
        head.location=(x,0,-5.115+lift)
        rod.location=(x,.412,grip_z+.762);rod.scale.z=.259+extension
        for obj in (body,head,rod):
            obj.keyframe_insert('location',frame=frame)
        rod.keyframe_insert('scale',frame=frame)
    return body,head


def landing_locks(col,root,m):
    # A spring-loaded retaining pawl pursues the carriage only when the
    # receiver is at the upper landing. Its stop closes at the final pin.
    for x in RAILS:
        pivot=empty('final landing pawl',col,root)
        pivot.location=(x,.326,-.620)
        q=Parts()
        beam(q,(-.058,0,0),(-.058,.289,.005),.051,.071,m['orange'])
        beam(q,(.058,0,0),(.058,.289,.005),.051,.071,m['orange'])
        q.rod((-.091,.287,.004),(.091,.287,.004),.039,m['shoe'],16)
        q.rod((-.105,0,0),(.105,0,0),.034,m['bright'],18)
        o=create(q,'final landing pawl and pivot pin',col,pivot)
        for f,a in [(1669,-1.42),(1796,-1.42),(1803,-.59),(1808,0),(1810,.022),(1817,0),(1836,0)]:
            pivot.rotation_euler.x=a;pivot.keyframe_insert('rotation_euler',frame=f)


def make_camera(scene,col):
    # A local-camera dolly leaves the near shoe, cranes past the trailing deck,
    # and comes around its side at the top. Focus is on the joint, then the form.
    stations=[
        (0.00,(2.25,1.55,-5.12),(1.385,.399,-5.28),48,4.6),
        (0.13,(2.36,1.65,-5.05),(1.38,.40,-5.24),46,5.0),
        (0.32,(3.20,2.33,-4.22),(1.30,.46,-3.92),43,5.6),
        (0.55,(5.82,4.55,-1.79),(1.00,.57,-1.23),38,6.8),
        (0.78,(7.28,6.90,.88),(.38,.82,.18),34,8.0),
        (1.00,(6.25,9.82,4.64),(.10,.86,1.57),29,5.6)]
    def poses(t):
        i=next((i for i,v in enumerate(stations[1:]) if t<=v[0]),len(stations)-2)
        lo,hi=stations[i:i+2]
        u=(t-lo[0])/(hi[0]-lo[0])
        # Cubic Hermite station tangents give the dolly continuous velocity.
        a=stations[max(0,i-1)];b=stations[min(len(stations)-1,i+2)]
        def sample(k):
            vv=lambda rec:Vector(rec[k]) if k<3 else rec[k]
            p,q=vv(lo),vv(hi);m=(q-vv(a))*(hi[0]-lo[0])/(hi[0]-a[0]);n=(vv(b)-p)*(hi[0]-lo[0])/(b[0]-lo[0])
            return p*(2*u**3-3*u*u+1)+m*(u**3-2*u*u+u)+q*(-2*u**3+3*u*u)+n*(u**3-u*u)
        eye,focus=world(*sample(1)),world(*sample(2))
        return eye,focus,focus,sample(3),sample(4)
    _camera(scene,col,'17 · The climbing shoe and the next lift',INTERVAL,poses)


def apply_patch(scene):
    """Register a duplicate camera for the move past the right-angled core wall.

    Sample the preceding camera before registering the new markers. Its original
    action and all its frames outside this move remain available verbatim.
    """
    name='17B · Core rise inside the clear shaft'
    existing=bpy.data.objects.get(name)
    if existing:return existing
    previous=scene.frame_current
    original=next(mark.camera for mark in scene.timeline_markers
                  if mark.frame==INTERVAL[0] and mark.camera)
    patched=original.copy()
    patched.data=original.data
    patched.animation_data_clear()
    patched.name=name
    original.users_collection[0].objects.link(patched)
    outward=Vector((cos(AZ),sin(AZ),0))
    last_rot=None
    start,finish=1748,1815
    for frame in range(start,finish+1):
        scene.frame_set(frame)
        source=original.matrix_world
        eye=source.translation.copy()
        forward=source.to_quaternion()@Vector((0,0,-1))
        pitch_target=eye+forward*original.data.dof.focus_distance
        # Keep the lens inside u=15.74 m until it passes the wall crest.
        # A rolling detour starts before the former crossing; after z=90.5
        # the dolly rises enough to see over the near horizontal reinforcing.
        avoidance=smooth((frame-1748)/24)*(1-smooth((frame-1791)/24))
        clearance=smooth((frame-1754)/39)*(1-smooth((frame-1793)/22))
        corrected=eye-outward*(1.70*avoidance)+Z*(.69*clearance)
        aim=pitch_target+Z*(.14*clearance)
        q=(aim-corrected).to_track_quat('-Z','Y')
        rot=q.to_euler('XYZ',last_rot) if last_rot is not None else q.to_euler()
        last_rot=rot.copy()
        patched.location=corrected;patched.rotation_euler=rot
        patched.keyframe_insert('location',frame=frame);patched.keyframe_insert('rotation_euler',frame=frame)
    from photography import interpolate
    interpolate(patched)
    for frame,cam,label in ((start,patched,name),(finish,original,'17 · Core rise, clear of landing')):
        marker=scene.timeline_markers.new(label,frame=frame);marker.camera=cam
    scene.frame_set(previous)
    return patched


def apply(scene):
    previous=scene.frame_current
    if bpy.data.collections.get(MODULE):return
    col=bpy.data.collections.new(MODULE);scene.collection.children.link(col)
    m=finishes()
    root=empty('inner wall datum +90.50 m',col);root.location=world(0,0,0);root.rotation_euler.z=AZ
    # Pure rotation/translation locates each child in s,n,z construction axes.
    stationary=empty('wall-fixed parts',col,root)
    moving=empty('climbing unit 4.50 m',col,root)
    wall_details(col,stationary,m);fixed_guides(col,stationary,m);moving_form(col,moving,m);landing_locks(col,stationary,m)
    for i,x in enumerate(RAILS):drive_unit(col,stationary,i,x,m)
    for f in range(INTERVAL[0],INTERVAL[1]+1):
        moving.location.z=displacement(f)[0];moving.keyframe_insert('location',frame=f)
    _area(col,'Core rise | broad cool opening inside shaft',world(2.6,6.6,1.9),world(.3,.4,-2.5),(5.8,3.5),1300,(.76,.86,1.),INTERVAL)
    _area(col,'Core rise | warm reflected beam across rods',world(4.8,2.3,-3.9),world(.5,.2,-3.8),(2.8,.83),344,(1.,.78,.51),INTERVAL)
    make_camera(scene,col)
    apply_patch(scene)
    scene.frame_set(previous)
