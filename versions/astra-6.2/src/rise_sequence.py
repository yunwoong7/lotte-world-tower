"""Extended construction chapter in the native camera scene and in release order."""
from pathlib import Path

import bpy
from mathutils import Vector

from photography import lens

ROOT=Path(__file__).resolve().parents[1]
FIRST,LAST=1585,2352
PROGRAM=2072
SOUND_NAME='Seoul 555 - Documentary.wav'
# The three pieces of the old timeline before 201 and the ending after 481
# retain their original picture and stereo mix. The new chapter lives at the
# end of native time, independently of its position in the release sequence.
REEL=(
    (1,102,'잠실 굴착'),(1153,1320,'기초 철근 결속'),(103,200,'매트 기초 타설'),
    (1585,2352,'한 층이 만들어지는 과정'),(481,628,'107층 철골 작업'),
    (1321,1488,'강관 절단면에서 크라운으로'),(629,1152,'철골 최고점부터 개장 전야까지'),
    (1489,1584,'석촌호수의 잔광'),
)


def extend_context(scene):
    """Re-expose the original floor stages at the pickup frames without replaying the original growth."""
    stages=((1585,245),(1669,245),(1837,285),(2005,285),(2197,430))
    for action in list(bpy.data.actions):
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        points=curve.keyframe_points
                        if not len(points):continue
                        old_end=curve.evaluate(1584)
                        states=[(f,curve.evaluate(t)) for f,t in stages]
                        if all(abs(x-old_end)<1e-8 for _,x in states):
                            continue
                        # Keep the incoming left tangent of the old action's
                        # last key, so frames prior to the new pickups retain
                        # their original trajectory as well as their values.
                        final=points[-1];right=final.handle_right.copy();left=final.handle_left.copy()
                        final.handle_left_type='FREE';final.handle_right_type='FREE'
                        final.handle_left=left;final.handle_right=right
                        for frame,value in [(1584,old_end),*states]:
                            k=points.insert(frame,value,options={'FAST'})
                            k.interpolation='CONSTANT'
                        curve.update()
    scene.frame_end=LAST
    scene.frame_set(1585)
    scene['Growth chapter']='Native 1585–2352. The public edit plays this 32-second chapter directly after the mat pour.'


def site_wides(scene):
    group=bpy.data.collections.new('Growth | work floor established and 100-floor milestone')
    scene.collection.children.link(group)
    # The opening looks past the nearer crane mast: three concrete core lifts
    # lead the working floor. The height is held for the entire camera move.
    lens(scene,group,'Growth 01 · 코어가 바닥보다 앞서다',[
        (1585,(-132,-145,96),(-2.5,-1.5,57),34,8.0),
        (1625,(-124,-139,100),(-2,-2,61),34.8,8.0),
        (1668,(-115,-130,104),(-1.5,-2,65),35.8,8.0)],clip=.12)
    # Complete the visual argument at a real construction milestone. The
    # first camera resolves the repeated working floors, then a lake camera
    # locates the result among the roofs of Jamsil.
    lens(scene,group,'Growth 06 · 반복된 작업층과 백 번째 바닥',[
        (2197,(-141,-154,414),(-8,-8,387),45,7.1),
        (2228,(-147,-163,418),(-7,-7,377),44,7.1),
        (2256,(-154,-175,419),(-6,-5,363),41.5,8)],clip=.14)
    cam=lens(scene,group,'Growth 07 · 석촌호수에서 본 100층',[
        (2257,(-384.5,-555.4,9.1),(-1.3,0,160),26.5,8),
        (2301,(-382.8,-554.2,9.4),(0,0,166),26.8,8),
        (2352,(-380.9,-552.9,9.7),(0,1,172),27.4,8)],clip=.12)
    cam.data.shift_y=.075
    return group


def source_scene(scene):
    from rise_core import apply as core
    from rise_beam import apply as beam
    from rise_floor import apply as floor
    if scene.timeline_markers.get('Growth 01 · 코어가 바닥보다 앞서다'):
        raise ValueError('The floor cycle is already present')
    extend_context(scene)
    site_wides(scene)
    core(scene);beam(scene);floor(scene)
    scene['Film']='86 seconds and 8 frames at 24 fps. The camera edit moves the new growth chapter to programme frame 369.'
    scene['Release']='Construction chapter with a held core, a 35th-floor girder and slab bay, and the 100-floor milestone.'
    scene.frame_set(1966)


def edit_scene(native,path):
    path=Path(path).resolve()
    edit=next((s for s in bpy.data.scenes if s.get('Film role')=='Camera edit'),None)
    if edit is None:
        edit=bpy.data.scenes.new('상영 순서 | 서울, 555미터')
    if edit.sequence_editor:edit.sequence_editor_clear()
    edit.timeline_markers.clear()
    edit['Film role']='Camera edit';edit.frame_start=1;edit.frame_end=PROGRAM
    edit.render.resolution_x=3840;edit.render.resolution_y=2160
    edit.render.resolution_percentage=100;edit.render.fps=24
    edit.view_settings.view_transform=native.view_settings.view_transform
    seq=edit.sequence_editor_create();start=1
    for ch,(a,b,name) in enumerate(REEL,1):
        st=seq.strips.new_scene(name,native,channel=ch,frame_start=start-a+1)
        st.frame_offset_start=a-1;st.frame_offset_end=native.frame_end-b
        assert (st.frame_final_start,st.frame_final_end)==(start,start+b-a+1)
        for cam in native.timeline_markers:
            if cam.camera and a<=cam.frame<=b:edit.timeline_markers.new(cam.name,frame=start+cam.frame-a)
        st['Native in/out']=[a,b]
        start+=b-a+1
    assert start==PROGRAM+1
    audio=seq.strips.new_sound('서울, 555미터 | 오리지널 믹스와 작업층 현장음',str(path),channel=9,frame_start=1)
    assert audio.frame_final_duration==PROGRAM
    audio.sound.pack()
    audio.sound.filepath='//'+SOUND_NAME
    edit['Picture']='2072 frames. The 32-second construction chapter begins at 00:15:08. Title and output grading are rendered in rise_finish.py.'
    return edit
