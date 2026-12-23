"""Seat temporary perimeter works on the actual edges of the active tower slabs."""
from math import ceil, pi, sin

import bpy
from mathutils import Vector

from edition_crown import visibility
from tower import Mesh, N


GROUP = 'Temporary works | slab-mounted edge protection'
LOW = ((1585,1836),)
MID = ((1837,2196),(2353,2496))
UP = Vector((0.,0.,1.))


def mute_source(obj, intervals):
    """Preserve the source action and the other objects that share it."""
    anim = obj.animation_data
    if anim and anim.action and anim.action.users > 1:
        anim.action = anim.action.copy()
    for prop in ('hide_render','hide_viewport'):
        curves = (fc for layer in anim.action.layers for strip in layer.strips
                  for bag in strip.channelbags for fc in bag.fcurves if fc.data_path == prop)
        curve = next(curves)
        keys = {}
        for key in curve.keyframe_points:
            frame = round(key.co.x)
            if any(a <= frame <= b for a,b in intervals):
                keys[frame] = True
        for first,last in intervals:
            keys[first-1] = bool(round(curve.evaluate(first-1)))
            keys[last+1] = bool(round(curve.evaluate(last+1)))
            keys.update({first:True,last:True})
        for frame,value in sorted(keys.items()):
            setattr(obj,prop,value)
            obj.keyframe_insert(data_path=prop,frame=frame)


def cut_core_ring(scene, col, src, intervals):
    # Legacy core shutter and perimeter net share one mesh. All faces outboard
    # of the core are disconnected components, built separately in tower.py.
    retained=Mesh()
    for poly in src.data.polygons:
        vs=[src.data.vertices[i].co for i in poly.vertices]
        if max(v.x*v.x+v.y*v.y for v in vs)<30.**2:
            retained.face([v.copy() for v in vs],src.data.materials[poly.material_index],poly.use_smooth)
    if not retained.f or len(retained.f) == len(src.data.polygons):
        raise ValueError(f'Unable to separate the core shutter from {src.name}')
    kept=retained.object(col,'Core shutter | wall forms and their original trailing deck '+src.name.rsplit(' ',1)[-1])
    # The original location is driven by an earlier stage; these pickups are
    # held native states. Sample the pose inside each matching camera interval.
    for first,last in intervals:
        for f in (first,last):
            scene.frame_set(f)
            kept.matrix_world=src.matrix_world.copy()
            kept.keyframe_insert('location',frame=f)
    visibility(kept,intervals)
    mute_source(src,intervals)


def section(mesh,a,b,thick,height,mat):
    """Rectangular, capped member with its broad side toward the camera."""
    d=(b-a).normalized()
    side=Vector((-d.y,d.x,0))
    if side.length_squared<.00001: side=Vector((1,0,0))
    else: side.normalize()
    up=d.cross(side).normalized()
    points=[p+side*ss*thick*.5+up*sz*height*.5
            for p in (a,b) for sz in (-1,1) for ss in (-1,1)]
    mesh.group(points,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],mat)


def slab_and_posts(col, level, intervals, screened_floor=True):
    floor = bpy.data.objects[f'Floor system | L{level:03} slab and perimeter girders']
    mesh=floor.data
    top_poly=max(mesh.polygons,key=lambda p:len(p.vertices))
    if len(top_poly.vertices)!=N//4:
        raise ValueError(f'Unexpected slab perimeter on {floor.name}')
    rim=[floor.matrix_world@mesh.vertices[i].co for i in top_poly.vertices]
    steel=bpy.data.materials['Craft | galvanized sheeting']
    ochre=bpy.data.materials['Craft | scraped yellow gantry paint']
    red=bpy.data.materials['Craft | iron oxide primer']
    dark=bpy.data.materials['Craft | exposed rolled angles']
    board=bpy.data.materials['RCS | work deck boards']
    net=bpy.data.materials['Seoul roof | woven safety mesh']
    frames, beams, boards, textile = Mesh(), Mesh(), Mesh(), Mesh()
    coords=[]
    anchors=[]
    heights=(1.55,1.62,1.58,1.66)
    for j,a in enumerate(rim):
        b=rim[(j+1)%len(rim)]
        tangent=(b-a).normalized()
        outer=Vector((tangent.y,-tangent.x,0)).normalized()
        if outer.dot(a)<0: outer=-outer
        length=(b-a).length

        def point(u,d,h):
            return a.lerp(b,u)+outer*d+UP*h

        # Leave a complete access bay for the common hoist and two adjacent
        # guard-only work bays at the unfinished edge.
        hoist_bay=j==15
        low_guard=(j%7==2 or j==14)
        count=max(2,ceil(length/(2.45 if screened_floor else 2.82)))
        pad=.045/length
        for k in range(count):
            u0=k/count+pad;u1=(k+1)/count-pad
            if hoist_bay and abs((k+.5)/count-.50)<.24:
                continue
            screened=screened_floor and not (low_guard or hoist_bay)
            offset=.46 if screened else -.32
            height=heights[(j//3)%4] if screened else 1.17
            if screened:
                # A supported walkboard bridges from the slab face to the
                # screen. The slab itself uses polygon chords, not the nominal
                # superellipse, so calculate every shoe from this mesh edge.
                for v in range(3):
                    s=-.30+v*.260
                    section(boards,point(u0,s,-.058),point(u1,s,-.058),.248,.082,board)
                section(beams,point(u0,offset,-.104),point(u1,offset,-.104),.10,.16,dark)
            for u in (u0,u1):
                shoe=point(u,-.60 if screened else -.43,.0)
                anchors.append(tuple(shoe))
                section(frames,shoe-tangent*.095+UP*.028,shoe+tangent*.095+UP*.028,.31,.056,ochre)
                for dd in (-.085,.085):
                    axis=shoe+outer*dd
                    frames.bar(axis+UP*.05,axis+UP*.095,.034,dark,6,smooth=False)
                # Continuous bracket bearing on the shoe and slab nose.
                section(beams,shoe+UP*.084,point(u,offset,.084),.104,.064,steel)
                if screened:
                    section(beams,point(u,-.04,-.245),point(u,offset,.06),.064,.078,dark)
                    section(frames,point(u,-.09,-.246),point(u,-.09,.045),.14,.19,ochre)
                section(frames,point(u,offset,.05),point(u,offset,height+.055),.068,.068,ochre if screened else steel)
                # Small, visible base clamp/heel at the post-to-bracket joint.
                section(frames,point(u,offset-.075,.11),point(u,offset+.065,.11),.12,.16,red)
            for h,t in ((.18,.20),(.74,.054),(height,.082)):
                section(frames,point(u0,offset,h),point(u1,offset,h),.060,t,red if h==.18 else ochre)
            if not screened:continue
            # A cross brace and a porous, tensioned fabric insert share the
            # same four end posts as the deck. Add UVs in measured metres so
            # the existing woven net shader keeps real openings at UHD.
            if (j+k)%2==0:
                section(beams,point(u0,offset-.06,.24),point(u1,offset-.06,height-.06),.044,.054,steel)
            nx,ny=8,4
            w=length*(u1-u0)
            def weave(x,y):
                u=u0+(u1-u0)*x
                sag=.055*sin(pi*x)**2*(.4+.6*y)
                return point(u,offset-.045+.034*sin(pi*x)*sin(pi*y),.26+y*(height-.32)-sag)
            for x in range(nx):
                for y in range(ny):
                    uv=((x/nx,y/ny),((x+1)/nx,y/ny),((x+1)/nx,(y+1)/ny),(x/nx,(y+1)/ny))
                    textile.face([weave(u,v) for u,v in uv],net,True)
                    coords.extend((u*w,v*(height-.32)) for u,v in uv)
    items=[(frames,'clamp shoes, posts and framed guard panels'),(beams,'slab brackets and screen diagonal braces'),
           (boards,'slab-to-panel timber walkboards'),(textile,'permeable green screen infill')]
    created=[]
    for part,name in items:
        if not part.f:continue
        obj=part.object(col,f'Slab L{level:03} | {name}')
        if part is textile:
            uv_offset=obj.data.uv_layers.new(name='Net metres')
            uv_offset.data.foreach_set('uv',[n for uv in coords for n in uv])
        obj['Supporting slab']=floor.name
        visibility(obj,intervals)
        created.append(obj)
    created[0]['Shoe XY and slab elevation']=[n for pt in anchors for n in pt]
    created[0]['Number of anchored posts']=len(anchors)


def apply(scene):
    if scene.collection.children.get(GROUP):
        return
    saved_frame=scene.frame_current
    col=bpy.data.collections.new(GROUP)
    scene.collection.children.link(col)
    for floor,core_level,intervals,lower_levels in ((16,18,LOW,(8,10,12,14)),(34,36,MID,(26,28,30,32))):
        scene.frame_set(intervals[0][0])
        core=scene.objects[f'Climbing screens | ACS and edge platforms L{core_level:03}']
        grey=scene.objects[f'Perimeter work enclosure | lift L{floor:03}']
        cut_core_ring(scene,col,core,intervals)
        mute_source(grey,intervals)
        # The original rail posts lower on the building also followed a
        # smooth polar outline a short distance outside the faceted slab.
        for level in (*lower_levels,floor):
            rails=scene.objects[f'Deck cycle | temporary edge rails, toe boards and landed bundles L{level:03}']
            mute_source(rails,intervals)
            slab_and_posts(col,level,intervals,level==floor)
    scene.frame_set(saved_frame)
    return col
