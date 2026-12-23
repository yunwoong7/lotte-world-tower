"""A fixed construction time-lapse, followed by the narrow 100th-floor core.

The 35F work floor, 71F intermediate milestone and 100F core are distinct
construction states. Intermediate glass and active-floor heights are pictorial
estimates. The March 23 site visit records that levels 88–100 had core walls only.
"""
from math import cos, pi, sin, tau
from random import Random
import re

import bpy
from mathutils import Vector

from photography import lens
from tower import Mesh, N, hlevel, local_xy, mat, pt, radius


GROUP = 'Construction ascent | core, floor fronts and glazing'
START, END = 2785, 2976
WIDE_IN, WIDE_OUT = 2197, 2352
# For the first pose the steel delivery is on 35F and the jumpform is ahead.
# The middle and end poses are defined by the height of the core.
BEATS = (
    (2785, 39, 35, 22), (2807, 39, 35, 22),
    (2864, 71, 63, 51), (2885, 71, 63, 51),
    (2944, 100, 87, 78), (2976, 100, 87, 78),
)
LEVEL = re.compile(r'\bL(\d+)')


def progress(frame, column):
    for left, right in zip(BEATS, BEATS[1:]):
        if frame <= right[0]:
            a = (frame-left[0])/(right[0]-left[0])
            return left[column]*(1-a)+right[column]*a
    return BEATS[-1][column]


def start_at(level, column):
    return next((f for f in range(START, END+1) if progress(f, column)+1.e-7 >= level), END+1)


def curve_list(action):
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                yield from bag.fcurves


def extend_daylight():
    # Hold the actual lake-shot set, materials, sunlight and camera-ray effects
    # for the new native range. Preserve the last Bezier tangent before the cut.
    for action in list(bpy.data.actions):
        for curve in curve_list(action):
            pts = curve.keyframe_points
            if not len(pts) or 'sequence_editor' in curve.data_path:
                continue
            target = curve.evaluate(2290)
            if abs(target-curve.evaluate(START)) < 1.e-7:
                continue
            last = pts[-1]
            if last.co.x >= START:
                continue
            left, right = last.handle_left.copy(), last.handle_right.copy()
            last.handle_left_type = last.handle_right_type = 'FREE'
            last.handle_left, last.handle_right = left, right
            for frame, val in ((START-1,curve.evaluate(START-1)),(START,target)):
                key = pts.insert(frame,val,options={'FAST'})
                key.interpolation = 'CONSTANT'
            curve.update()


def hide_keys(ob, keys):
    for frame,value in keys:
        for attribute in ('hide_render', 'hide_viewport'):
            setattr(ob,attribute,value)
            ob.keyframe_insert(data_path=attribute,frame=frame)


def hidden_intervals(ob, milestones, previously, new_start):
    # The approved edit resumes at WIDE_OUT+1, independently of the three new poses.
    before, after, tail = previously.get(ob.name, (True,True,True))
    hide_keys(ob,[(WIDE_IN-1,before),(WIDE_IN,milestones),(WIDE_OUT,milestones),
                  (WIDE_OUT+1,after),(START-1,tail),(START,new_start>START)])
    if START < new_start <= END:
        hide_keys(ob,[(new_start,False)])


def source_mesh_level(ob):
    match = LEVEL.search(ob.name)
    return int(match[1]) if match else None


def concrete_core(col, original, level, materials):
    # Each storey mesh in tower_structure ends with eight mega-column boxes,
    # five polygons each. They stay on the working-floor schedule. Reuse the
    # original shaft surfaces and openings for the part that climbs ahead.
    source = original.data
    if len(source.polygons) != 140:
        raise ValueError(f'Unexpected concrete geometry in {original.name}: {len(source.polygons)} polygons')
    mesh=Mesh()
    for poly in list(source.polygons)[:-40]:
        mesh.face([source.vertices[i].co.copy() for i in poly.vertices], source.materials[poly.material_index])
    lo,hi=hlevel(level-1),hlevel(level)
    half=min(16.45,.458*radius((lo+hi)/2)-.08,12.95 if level>72 else 16.45)
    outer=half+(.55 if level<=42 else .38)
    for side in range(4):
        def at(x,out,z):
            u,v=((x,-out),(out,x),(-x,out),(-out,-x))[side]
            return Vector(local_xy(u,v,z))
        for a,b in ((-half,-4.7),(-2.99,3.1),(4.85,half)):
            mesh.face([at(a,outer+.012,hi-.048),at(b,outer+.012,hi-.048),
                       at(b,outer+.012,hi-.015),at(a,outer+.012,hi-.015)],materials['seam'])
            for i in range(max(1,round((b-a)/1.7))):
                u=a+.5+i*1.7
                if u>=b-.17: continue
                for ratio in (.32,.78):
                    z=lo+(hi-lo)*ratio
                    mesh.face([at(u+.049*cos(tau*k/8),outer+.015,z+.049*sin(tau*k/8)) for k in range(8)],
                              materials['holes'])
        for j,center in enumerate((-3.83,3.97)):
            if (level+j+2*side)%4==0:continue
            low,high=lo+.12,hi-1.
            # Temporary dust mesh tied inside the lift openings. The darker
            # reveal remains exposed around it, including full open bays.
            mesh.face([at(center-.75,outer-.12,low),at(center+.75,outer-.12,low+.045),
                       at(center+.74,outer-.12,high),at(center-.73,outer-.12,high-.055)],
                      materials['opening'][(j+level+side)%2])
            z=.5*(low+high)
            mesh.bar(at(center-.76,outer-.07,z),at(center+.76,outer-.07,z+.025),.018,materials['clamp'],5)
    return mesh.object(col,f'Core front | advance walls L{level:03}')


def stage_independent_fronts(scene, col, old, materials):
    orig=list(scene.objects)
    for ob in orig:
        name=ob.name
        level=source_mesh_level(ob)
        if level is not None:
            if name.startswith(('Floor system |','Hotel |','Outrigger and belt truss |',
                                'Tower structure |','Common tower | anchored mast')):
                column = 2
                if name.startswith('Common tower'):
                    # Each mast piece spans two floors. Keep the last piece
                    # tied to a completed broad working floor.
                    level += 1
                if name.startswith('Tower structure') and 35 < level <= 100:
                    part=concrete_core(col,ob,level,materials)
                    core_at, floor_at = start_at(level,1),start_at(level,2)
                    keys={1:True, WIDE_IN:level<=87,WIDE_OUT+1:True,
                          START:not (core_at==START and floor_at>START)}
                    if START < core_at <= END:
                        keys[core_at]=False
                    if START < floor_at <= END:
                        keys[floor_at]=True
                    hide_keys(part,sorted(keys.items()))
            elif name.startswith(('Curtain wall |','Glazing craft | L')):
                column=3
            else:
                column=0
            if column:
                hidden_intervals(ob,level>BEATS[-1][column],old,start_at(level,column))
                continue
        if name.startswith(('Climbing screens |','Climbing rig |','Perimeter work enclosure |',
                            'Work protection |','35F | working-floor delivery balcony',
                            'Common tower | rack lift cage')):
            hidden_intervals(ob,True,old,END+1)
        elif name.startswith('Lotte World Mall |'):
            hidden_intervals(ob,False,old,2906)
        elif name.startswith('Podium works |'):
            hide_keys(ob,[(START-1,old[name][2]),(START,False),(2906,True)])


def texture_palette():
    mats=bpy.data.materials
    fabric=[mat('Ascent shroud '+s,hi,.86,.025,lo,2.3,.0015) for s,hi,lo in (
        ('sand',(.61,.409,.133),(.40,.237,.057)),
        ('folded ochre',(.49,.323,.086),(.29,.176,.040)),
        ('sunlit hems',(.70,.495,.208),(.47,.301,.115)))]
    return dict(fabric=fabric, holes=mat('Ascent recessed tie holes',(.079,.074,.061),.92),
                seam=mat('Ascent lift seam',(.163,.156,.129),.88),
                opening=[mat('Ascent temporary opening '+str(i),c,.87,.02) for i,c in enumerate(
                    ((.084,.175,.126),(.131,.205,.150)))], net=mat('Ascent woven green scrim',(.029,.222,.128),.9,.01,(.016,.090,.056),4.3,.001),
                yellow=mat('Ascent perimeter shield',(.68,.425,.054),.58,.24,(.383,.235,.036),2.0,.001),
                primer=mat('Ascent iron-oxide edge steel',(.235,.056,.031),.70,.39,(.096,.029,.017),1.45,.001),
                frame=mats['Tower | rolled steel'],clamp=mats['Tower | mud steel'],
                tie=mats['Tower | oxidised bar'],work=mats['Tower | fresh concrete'])


def core_shroud(col,m):
    half=11.
    fabric,framing=Mesh(),Mesh()
    rng=Random(555019)
    for side in range(4):
        def at(s,out,z):
            x,y=((s,-out),(out,s),(-s,out),(-out,-s))[side]
            return Vector(local_xy(x,y,z))
        for unit in range(5):
            a=-half+unit*2*half/5
            b=a+2*half/5-.09
            phase=rng.random()*tau
            rail=half+.82
            framing.bar(at(a,rail,-5.65),at(a,rail,3.88),.060,m['frame'],7)
            for z in (-5.62,-2.10,.74,3.52):
                framing.bar(at(a,rail-.10,z),at(b+.08,rail-.10,z),.07,m['clamp'],6)
                framing.face([at(a,rail-2.05,z-.12),at(b,rail-2.05,z-.12),
                              at(b,rail+.23,z-.12),at(a,rail+.23,z-.12)],m['clamp'])
            for row,(low,high) in enumerate(((-5.5,-3.40),(-3.40,.03),(.07,3.40))):
                width,height=b-a,high-low
                nx,ny=10,7
                def sheet(ix,iy):
                    u,v=ix/nx,iy/ny
                    slack=sin(pi*u)*sin(pi*v)
                    wrinkle=.15*sin(16*u-4*v+phase)+.058*sin(33*u+7*v+phase)
                    dz=-.22*sin(pi*u)*(.9-.65*v)+.07*sin(2*pi*u+phase)
                    return at(a+u*width,rail+.19+slack*(.27+wrinkle),low+height*v+dz)
                material=m['net'] if row==0 else m['fabric'][(unit+side+row)%3]
                for ix in range(nx):
                    for iy in range(ny):
                        fabric.face([sheet(ix,iy),sheet(ix+1,iy),sheet(ix+1,iy+1),sheet(ix,iy+1)],material,True)
                for ix in range(nx):
                    framing.bar(sheet(ix,0),sheet(ix+1,0),.028,m['clamp'],5)
                for iy in range(ny):
                    framing.bar(sheet(0,iy),sheet(0,iy+1),.024,m['fabric'][2],5)
                for u in (a+.20,b-.20):
                    framing.bar(at(u,rail+.17,low+.12),at(u-.14,rail-.09,low-.13),.021,m['tie'],5)
        # Clearly visible steel starters where formwork reaches the top.
        for i in range(22):
            s=-half+.3+i*(2*half-.60)/21
            pos=at(s,half-.55,2.9)
            framing.bar(pos,pos+Vector((0,0,1.35+.60*rng.random())),.035,m['tie'],6)
    # Distinguish the folded red concrete placing boom from both tower cranes.
    for x in (-.31,.31):
        framing.bar((4+x,-4.4,3.1),(4+x,-4.4,7.5),.16,m['primer'],8)
        framing.bar((4+x,-4.4,7.5),(1+x,-3.9,14.9),.18,m['primer'],8)
        framing.bar((1+x,-3.9,14.9),(2.25+x,-4.1,7.55),.15,m['primer'],8)
    return [fabric.object(col,'Jumpform | laced cloth panels and green lower skirts'),
            framing.object(col,'Jumpform | projecting decks, ties, starters and folded placing boom')]


def edge_screens(col,m):
    screens,frame=Mesh(),Mesh()
    # Work about a single reference profile, contracting the rig around the
    # tapered plate as the floor front climbs. Each bay travels on its own shoes.
    refz=hlevel(87)
    for j in range(0,N,2):
        k=j//2
        top=-3.8 if (k//4)%4==0 else -6.0 if (k//4)%4==1 else -4.9
        bottom=top-(8.0 if (k//3)%5==2 else 10.4)
        left=Vector(pt(refz,j,.88));right=Vector(pt(refz,j+2,.88))
        direction=right-left
        normal=Vector((direction.y,-direction.x,0)).normalized()
        def at(u,off,z):
            v=left+u*direction+normal*off
            return Vector((v.x,v.y,z))
        for z in (-7.7,-3.77,-.08):
            frame.bar(at(0,-.66,z),at(1,-.66,z),.205,m['primer'],4,smooth=False)
            frame.bar(at(0,-.66,z+.10),at(1,-.66,z+.10),.120,m['primer'],4,smooth=False)
        if k%2==0:
            frame.bar(at(.03,-.66,-10.5),at(.03,-.66,1.1),.17,m['primer'],4,smooth=False)
        if (k//3)%7==0:
            for z in (top-.19,top-.86):
                frame.bar(at(0,.38,z),at(1,.38,z),.052,m['frame'],6)
            screens.face([at(.01,.29,top-2.1),at(.99,.29,top-2.1),at(.99,.29,top),at(.01,.29,top)],m['net'])
            continue
        for row in range(3):
            upper=top-row*(top-bottom)/3
            lower=top-(row+1)*(top-bottom)/3+.075
            points=[at(.015,.38,lower),at(.985,.38,lower),at(.985,.38,upper),at(.015,.38,upper)]
            screens.face(points,m['yellow'])
            for h in (lower,lower+.54*(upper-lower),upper-.16):
                frame.bar(at(0,.42,h),at(1,.42,h),.026,m['clamp'],5)
            for t in (.025,.976):
                frame.bar(at(t,.45,lower),at(t,.45,upper),.041,m['frame'],5)
        frame.bar(at(.13,.44,top-.04),at(.25,.44,top-.52),.028,m['frame'],5)
        frame.bar(at(.87,.44,top-.04),at(.76,.44,top-.52),.028,m['frame'],5)
        screens.face([at(.01,.27,top),at(.99,.27,top),at(.99,.24,top+1.2),at(.01,.24,top+1.2)],m['net'])
    return [screens.object(col,'Working floor | staggered yellow perimeter bays and mesh gaps'),
            frame.object(col,'Working floor | iron-oxide edge framing and panel shoes')]


def rig_motion(objects,column,scale_at):
    keys={WIDE_IN:BEATS[-1][column],WIDE_OUT:BEATS[-1][column]}
    # Move between real level heights in time-lapse, tracking the same keys as
    # the concrete and steel. Full-size rig first shown on the existing wide.
    for frame in range(START,END+1):
        keys[frame]=progress(frame,column)
    for obj in objects:
        hide_keys(obj,[(1,True),(WIDE_IN-1,True),(WIDE_IN,False),(WIDE_OUT,False),
                      (WIDE_OUT+1,True),(START-1,True),(START,False)])
        for frame,level in sorted(keys.items()):
            z=hlevel(level)
            obj.location.z=z
            scale=scale_at(level,z)
            obj.scale=(scale,scale,1)
            obj.keyframe_insert('location',index=2,frame=frame)
            for axis in (0,1):
                obj.keyframe_insert('scale',index=axis,frame=frame)
        for curve in curve_list(obj.animation_data.action):
            if curve.data_path in ('location','scale'):
                for key in curve.keyframe_points:
                    key.interpolation='LINEAR'


def working_deck_dress(col,m):
    # A few discrete site bays establish scale around the broad floor. These
    # follow the work front; their placement is a photographic reconstruction.
    deck=Mesh()
    z=hlevel(87)
    for number,j in enumerate((33,43,49,57,64,70,76,89)):
        a=Vector(pt(z,j,-2.7));b=Vector(pt(z,j+3,-2.7))
        side=(b-a).normalized()
        inward=Vector((-side.y,side.x,0))
        a.z=0
        def at(x,y,up):
            return a+side*x+inward*y+Vector((0,0,up))
        for x in (0,2.8,5.6):
            deck.bar(at(x,0,-.2),at(x,0,1.13),.045,m['clamp'],7)
        for h in (.53,1.08):
            deck.bar(at(0,0,h),at(5.6,0,h),.040,m['yellow'],7)
        if number%2:
            for k in range(4):
                for r in range(2):
                    lo=at(-.45+k*.32,.88+r*.34,.08)
                    deck.bar(lo,lo+Vector((0,0,2.25+(k+r)%2*.24)),.043,m['tie'],7)
            for h in (.39,.78,1.18,1.58):
                for u,v in (((-.5,.84),(.58,.84)),((.58,.84),(.58,1.29)),
                            ((.58,1.29),(-.5,1.29)),((-.5,1.29),(-.5,.84))):
                    deck.bar(at(*u,h),at(*v,h),.023,m['tie'],5)
        else:
            for i in range(9):
                for tier in range(1+(2<i<7)):
                    low=at(-1,1.25+i*.12,.03+tier*.11)
                    deck.bar(low,low+side*(4.40-(i%3)*.19),.064,m['frame'],6)
            for x in (-.38,2.45):
                deck.bar(at(x,1.21,.10),at(x,2.27,.13),.032,m['clamp'],6)
    return deck.object(col,'Working floor | starter cages, guardrails and bundled tubes')


def crane_motion(scene):
    for index in (1,2):
        obj=scene.objects[f'Climbing tower crane | {index:02d}']
        z_curve=next(curve for curve in curve_list(obj.animation_data.action)
                     if curve.data_path=='location' and curve.array_index==2)
        original_end=z_curve.evaluate(START-1)
        last=z_curve.keyframe_points[-1]
        left,right=last.handle_left.copy(),last.handle_right.copy()
        last.handle_left_type=last.handle_right_type='FREE'
        last.handle_left,last.handle_right=left,right
        boundary=z_curve.keyframe_points.insert(START-1,original_end,options={'FAST'})
        boundary.interpolation='CONSTANT'
        z_curve.update()
        for frame in range(START,END+1):
            obj.location.z=hlevel(progress(frame,1))+6-4*(index-1)
            obj.keyframe_insert('location',index=2,frame=frame)
        for curve in curve_list(obj.animation_data.action):
            if curve.data_path=='location' and curve.array_index==2:
                for key in curve.keyframe_points:
                    if key.co.x>=START:
                        key.interpolation='LINEAR'


def apply(scene):
    if bpy.data.collections.get(GROUP):
        raise ValueError('The ascent pickup has already been added')
    col=bpy.data.collections.new(GROUP)
    scene.collection.children.link(col)
    current=scene.frame_current
    # Snapshot the outgoing approved objects before patching any shared actions.
    old={}
    for i,f in enumerate((WIDE_IN-1,WIDE_OUT+1,START-1)):
        scene.frame_set(f)
        for ob in scene.objects:
            old.setdefault(ob.name,[]).append(ob.hide_render)
    extend_daylight()
    m=texture_palette()
    stage_independent_fronts(scene,col,old,m)
    rig_motion(core_shroud(col,m),1,
               lambda lev,z:(min(16.45,.458*radius(z)-.08,12.95 if lev>72 else 16.45)+.55)/11.)
    rig_motion(edge_screens(col,m)+[working_deck_dress(col,m)],2,lambda lev,z:radius(z)/radius(hlevel(87)))
    crane_motion(scene)
    lens(scene,col,'Ascent · 한 시점에서 본 35층에서 100층 코어까지',[
        (START,(-370,-512,124),(0,0,266),35.5,9.0)],clip=.14,dof=False)
    scene.frame_end=END
    scene.frame_set(current)
    col['Shot']='Fixed southwest view. 35F work deck, 71F milestone, 100F core.'
    col['Historical constraint']='2015-03-23: only the core walls had reached floors 88 to 100. Glass heights are reconstructed.'
    return col
