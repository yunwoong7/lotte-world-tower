"""Daylight continuity across the held construction states and the three pickups."""
import bpy
from mathutils import Vector


def daylight(scene):
    sun=scene.objects['West light over the lake']
    # Keep the west-facing sky as the reflected environment. A warm directional
    # component, at different heights for the different ages of the works, makes
    # concrete edges, rolled steel and the window recesses cast legible shadows.
    cues=(
        (481,570,(-.77,-.43,.36),3.35,(1.,.82,.68),.014),
        (571,690,(-.78,-.43,.39),3.42,(1.,.84,.69),.012),
        (691,790,(-.70,-.48,.42),3.15,(1.,.85,.73),.017),
        (1321,1488,(-.78,-.43,.39),3.42,(1.,.84,.69),.012),
        (1585,1836,(-.90,-.23,.44),3.47,(1.,.83,.69),.014),
        (1837,2196,(-.82,-.36,.52),3.62,(1.,.88,.75),.014),
        (2197,2352,(-.83,-.28,.36),3.38,(1.,.83,.68),.016),
        (2353,2496,(-.82,-.36,.52),3.62,(1.,.88,.75),.014),
        (2497,2640,(-.78,-.43,.39),3.42,(1.,.84,.69),.012),
        (2641,2784,(-.70,-.48,.42),3.15,(1.,.85,.73),.017),
    )
    frame=scene.frame_current
    # Copy actual neighbouring states before applying any overrides. The dusk
    # and opening-night choreography keeps its existing light curves.
    borders={p for a,b,*_ in cues for p in (a-1,b+1)}
    covered={p for a,b,*_ in cues for p in range(a,b+1)}
    states={}
    for f in sorted(borders-covered):
        scene.frame_set(f)
        states[f]=(sun.rotation_euler.copy(),sun.data.energy,tuple(sun.data.color),sun.data.angle)
    for a,b,ray,power,tint,angle in cues:
        rot=Vector(ray).to_track_quat('Z','Y').to_euler()
        for f in (a,b):states[f]=(rot,power,tint,angle)
    for f,(rot,power,tint,size) in sorted(states.items()):
        sun.rotation_euler=rot;sun.keyframe_insert('rotation_euler',frame=f)
        sun.data.energy=power;sun.data.color=tint;sun.data.angle=size
        for name in ('energy','color','angle'):sun.data.keyframe_insert(name,frame=f)
    scene.frame_set(frame)
