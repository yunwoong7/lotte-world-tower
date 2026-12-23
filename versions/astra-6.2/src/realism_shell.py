"""Photographic detail on roof service decks and temporary perimeter construction."""
from math import atan2, cos, hypot, sin
from random import Random

import bpy
from mathutils import Vector

from jamsil import Batch, ccw, in_ring, read_asset, shader, weather_mat
from tower import Mesh, N, hlevel, pt, stage


def service_roofs(col):
    metal = shader('Roof | galvanized cabinet',(.26,.285,.29),.52,.56)[0]
    dark = shader('Roof | internal heat exchanger',(.038,.043,.044),.73,.20)[0]
    returnpipe = shader('Roof | wrapped supply pipes',(.51,.49,.42),.56,.32)[0]
    parapet = weather_mat('Roof | sun-streaked parapet',(.18,.175,.146),(.41,.391,.342),.33,.81)
    green = weather_mat('Roof | coated waterproof walk',(.062,.114,.101),(.117,.185,.145),.20,.71)
    deck=Batch();piping=Mesh()
    for oid,kind,h,phase,outline in read_asset('jamsil-osm.json.gz')['buildings']:
        p=ccw(outline)
        xmin=min(x for x,y in p);xmax=max(x for x,y in p)
        ymin=min(y for x,y in p);ymax=max(y for x,y in p)
        x=(xmin+xmax)/2;y=(ymin+ymax)/2
        if phase or h<8 or hypot(x,y)>1100 or min(xmax-xmin,ymax-ymin)<8:continue
        rng=Random(oid+5133)
        # The parapet follows the measured polygon and catches its own grazing shadows.
        for a,b in zip(p,p[1:]+p[:1]):
            length=hypot(a[0]-b[0],a[1]-b[1])
            if length < 1.5:continue
            yaw=atan2(b[1]-a[1],b[0]-a[0])
            deck.box((a[0]+b[0])/2,(a[1]+b[1])/2,h,length,.18,.44 if h<32 else .66,parapet,yaw)
        yaw=atan2(p[1][1]-p[0][1],p[1][0]-p[0][0])
        ux,uy=cos(yaw),sin(yaw)
        for k in range(min(12,max(2,int((xmax-xmin)*(ymax-ymin)/155)))):
            cx=rng.uniform(xmin,xmax);cy=rng.uniform(ymin,ymax)
            if not all(in_ring(cx+dx,cy+dy,p) for dx in (-2,2) for dy in (-2,2)):continue
            long=rng.uniform(1.30,3.45);wide=rng.uniform(.85,1.48)
            deck.box(cx,cy,h+.025,long+.40,wide+.38,.20,green,yaw)
            deck.box(cx,cy,h+.22,long,wide,.94,metal,yaw)
            for m in range(5):
                t=(m-2)*long*.16
                deck.box(cx+ux*t,cy+uy*t,h+1.163,long*.095,wide*.81,.025,dark,yaw)
            if k%3:continue
            start=Vector((cx-uy*wide*.55,cy+ux*wide*.55,h+.54))
            elbow=start+Vector((-uy*.40,ux*.40,0))
            low=elbow+Vector((0,0,-.27));finish=low+Vector((ux*long*.95,uy*long*.95,0))
            for a,b in ((start,elbow),(elbow,low),(low,finish)):piping.bar(a,b,.071,returnpipe,7)
    deck.finish(col,'Surveyed roof edges and rooftop mechanical equipment')
    piping.object(col,'HVAC | short exposed runs and offsets')


def protection_screens(col):
    # Doka records a 20 m, 4.5-storey screen from June 2014.
    # Earlier open floors retain intermittent working platforms and edge protection.
    frame=shader('RCS | anodized frame darkened by rain',(.165,.195,.188),.51,.53)[0]
    canvas=[
        weather_mat('RCS | coated perforated screen '+str(i),low,high,2.8,.71,.14)
        for i,(low,high) in enumerate((
            ((.26,.177,.023),(.63,.473,.080)),
            ((.36,.241,.032),(.74,.552,.100)),
            ((.208,.158,.041),(.52,.395,.074)),
            ((.30,.219,.072),(.66,.494,.118)),
        ))
    ]
    timber=weather_mat('RCS | work deck boards',(.19,.114,.056),(.35,.234,.121),1.7,.84)
    yellow=weather_mat('RCS | lift lugs',(.25,.142,.041),(.63,.413,.112),2.7,.65)
    rng=Random(6188)
    for lvl in range(10,102,3):
        z=hlevel(lvl)
        begin=max(202,stage(z)-2)
        end=stage(hlevel(lvl+3))-2
        if end<=begin:continue
        m=Mesh()
        high = z>305
        depth=19.8 if high else 3.7
        for j in range(0,N,2):
            if not high and (j//2+lvl//3)%7 in (0,1):continue
            shift=rng.choice((0,.08,.16))
            top=z+1.75+shift
            bottom=top-depth
            # A telescoping section overlaps its adjacent panel at one vertical post.
            for row in range(4 if high else 1):
                rtop=top-row*(depth/(4 if high else 1))-.12
                rbase=top-(row+1)*(depth/(4 if high else 1))+.085
                a=Vector(pt(rbase,j,1.05));b=Vector(pt(rbase,j+2,1.05))
                c=Vector(pt(rtop,j+2,1.05));d=Vector(pt(rtop,j,1.05))
                sep=(b-a)*.015
                m.face((a+sep,b-sep,c-sep,d+sep),canvas[rng.choices(range(4),weights=(6,3,2,1))[0]] if high else frame)
                m.bar(a,b,.049,frame,5);m.bar(a,d,.044,frame,5)
                m.bar((a+b)*.5,(c+d)*.5,.037,frame,5)
                if high and row in (1,3):m.bar(a,c,.038,frame,5)
            a=Vector(pt(top,j,1.10));b=Vector(pt(top,j+2,1.10))
            m.bar(a,b,.065,frame,6)
            inner=Vector(pt(z,j,-.45));inner2=Vector(pt(z,j+2,-.45))
            outer=Vector(pt(z,j,1.22));outer2=Vector(pt(z,j+2,1.22))
            m.face((inner,inner2,outer2,outer),timber)
            if j%4==0:
                m.bar(Vector(pt(bottom+.10,j,.99)),Vector(pt(top+.19,j,.99)),.095,frame,6)
                m.bar(outer,outer+Vector((0,0,1.86)),.043,yellow,6)
        ob=m.object(col,'Perimeter work enclosure | lift L%03d'%lvl,begin,end)
        for f,offset in ((begin,0),(end-1,hlevel(lvl+2)-z)):
            ob.location.z=offset;ob.keyframe_insert('location',frame=f)


def apply(scene):
    col=bpy.data.collections.new('Construction sequence | visible enclosure and roof machinery')
    scene.collection.children.link(col)
    service_roofs(col)
    protection_screens(col)
    crossing_mixer(scene,col)


def street_cameras(scene):
    from photography import interpolate
    setups = {
        201: (
            (201,(-158,-116,4.3),(-3,0,4.7),30,.045),
            (253,(-155,-112,4.7),(-3,0,42),28,.10),
            (305,(-152,-107,5.1),(-3,0,87),24.8,.198),
        ),
        379: (
            (379,(-386,-557,8.2),(0,0,68),26.6,.139),
            (431,(-381,-554,8.5),(0,0,79),26.6,.168),
            (480,(-377,-551,8.6),(0,0,88),26.2,.184),
        )
    }
    for first,poses in setups.items():
        marker=next(m for m in scene.timeline_markers if m.camera and m.frame==first)
        prior=marker.camera
        cam=bpy.data.cameras.new('Service road, rising core' if first==201 else 'Hundred floors across the lake')
        obj=bpy.data.objects.new(cam.name,cam);prior.users_collection[0].objects.link(obj)
        cam.sensor_width=36;cam.clip_end=38000;cam.clip_start=.12
        cam.dof.use_dof=True;cam.dof.aperture_fstop=9;cam.dof.aperture_blades=9
        for f,eye,aim,mm,shift in poses:
            obj.location=eye
            obj.rotation_euler=(Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
            obj.keyframe_insert('location',frame=f);obj.keyframe_insert('rotation_euler',frame=f)
            cam.lens=mm;cam.keyframe_insert('lens',frame=f)
            cam.shift_y=shift;cam.keyframe_insert('shift_y',frame=f)
            cam.dof.focus_distance=(Vector(eye)-Vector(aim)).length
            cam.dof.keyframe_insert('focus_distance',frame=f)
        interpolate(obj);interpolate(cam);marker.camera=obj
    scene.render.use_motion_blur=True
    # Light trails already integrate their own visible exposure. Use a short shutter
    # on those plates, and a longer one for the tool, cable and suspended glass.
    for a,b,shutter in ((1,102,.31),(103,200,.37),(201,480,.19),(481,628,.40),
                        (629,690,.24),(691,790,.44),(791,900,.30),(901,1152,.09),
                        (1153,1320,.39),(1321,1488,.22),(1489,1584,.18)):
        for f in (a,b):
            scene.render.motion_blur_shutter=shutter
            scene.render.keyframe_insert('motion_blur_shutter',frame=f)
    scene.frame_set(scene.frame_current)


def crossing_mixer(scene, col):
    from photography import interpolate
    from site_works import Parts, gate
    original=next(o for o in scene.objects if o.name.startswith('Concrete delivery | drum, chute'))
    obj=bpy.data.objects.new('Passing mixer | service road, outward lane',original.data)
    col.objects.link(obj);gate(obj,201,305)
    lane=Vector((66.4,-104.3,0)).normalized()
    obj.rotation_euler.z=atan2(lane.y,lane.x)
    for f,dist in ((201,0),(253,22),(305,44)):
        obj.location=Vector((-143.1,-67.7,.036))+lane*dist
        obj.keyframe_insert('location',frame=f)
    interpolate(obj)
    glass=bpy.data.materials['Site works | glass']
    frame=bpy.data.materials['Site works | frame']
    chrome=bpy.data.materials['Site works | chrome']
    black=bpy.data.materials['Site works | rubber']
    trim=Parts()
    trim.add([(3.843,-1.025,2.12),(3.843,1.025,2.12),(3.585,.974,2.88),(3.585,-.974,2.88)],[(0,1,2,3)],glass)
    trim.rod((3.838,0,2.15),(3.588,0,2.884),.019,black,7)
    for sign in (-1,1):
        trim.rod((3.793,sign*.22,2.22),(3.786,sign*.81,2.305),.011,black,7)
        trim.rod((3.42,sign*1.12,2.77),(3.50,sign*1.39,2.72),.019,chrome,7)
        trim.box((3.50,sign*1.40,2.62),(.070,.14,.27),frame)
        for n in range(4):
            trim.rod((-3.43,sign*.78,1.24+n*.35),(-2.98,sign*.78,1.24+n*.35),.022,chrome,7)
    cab=trim.obj('Passing mixer | windshield and mirrors',col,obj)
    gate(cab,201,305)
