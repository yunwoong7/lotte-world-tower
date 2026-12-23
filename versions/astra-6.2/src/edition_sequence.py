"""A 24 fps release edit, including the previously locked 368-frame opening."""
from pathlib import Path

import bpy

ROOT=Path(__file__).resolve().parents[1]
PROGRAM=2504
NATIVE_LAST=2784
OPENING=368
REEL=(
    (1,102,'잠실 굴착'),(1153,1320,'기초 철근 결속'),(103,200,'매트 기초 타설'),
    (1585,2004,'코어와 35층 철골보'),(2353,2496,'35층 거치 접합'),
    (2005,2352,'바닥판과 100층'),(481,628,'107층 작업과 상부 부재 안착'),
    (2497,2640,'열린 강관과 상부 접합부'),(1321,1488,'절단면에서 크라운으로'),
    (629,790,'철골 최고점과 외장 인양'),(2641,2784,'유리 유닛의 안쪽'),
    (791,1152,'준공과 개장 전야'),(1489,1584,'서호의 잔광'),
)
SNAPSHOTS=((2353,2004),(2497,1412),(2641,776))


def establish_context(scene):
    if scene.get('Edition construction states'):
        return
    for action in list(bpy.data.actions):
        for layer in action.layers:
            for strip in layer.strips:
                for channel in strip.channelbags:
                    for curve in channel.fcurves:
                        points=curve.keyframe_points
                        if not len(points):continue
                        old_end=curve.evaluate(2352)
                        states=[(new,curve.evaluate(old)) for new,old in SNAPSHOTS]
                        if all(abs(value-old_end)<1.e-8 for _,value in states):continue
                        last=points[-1]
                        left,right=last.handle_left.copy(),last.handle_right.copy()
                        last.handle_left_type='FREE';last.handle_right_type='FREE'
                        last.handle_left=left;last.handle_right=right
                        for frame,value in ((2352,old_end),*states):
                            key=points.insert(frame,value,options={'FAST'})
                            key.interpolation='CONSTANT'
                        curve.update()
    scene.frame_end=NATIVE_LAST
    scene['Edition construction states']='2004 / seated girder, 1412 / open upper steel bay, 776 / glazed unit, all held for their matching pickups.'
    scene.frame_set(2353)


def geometry(scene):
    from edition_structure import apply as structure
    from edition_crown import apply as crown
    from edition_envelope import apply as envelope
    from edition_surroundings import apply as surroundings
    from edition_light import daylight
    from edition_placement import apply as refine_placement
    from edition_continuity import apply as hold_background
    establish_context(scene)
    daylight(scene)
    structure(scene)
    crown(scene)
    envelope(scene)
    surroundings(scene)
    refine_placement(scene)
    hold_background(scene)
    scene.frame_end=NATIVE_LAST
    scene.cycles.samples=384;scene.cycles.adaptive_min_samples=32;scene.cycles.adaptive_threshold=.012
    scene.cycles.max_bounces=10;scene.cycles.diffuse_bounces=3;scene.cycles.glossy_bounces=5
    scene.cycles.transmission_bounces=7;scene.cycles.volume_bounces=2;scene.cycles.transparent_max_bounces=8
    scene.cycles.denoising_prefilter='ACCURATE'
    scene['Film']='104 seconds and 8 frames at 24fps, 368-frame opening and 2136 frames of new photography.'
    scene['Release']='Material and construction detail edition'
    scene.frame_set(2424)


def edit_scene(native,wave):
    edit=next((s for s in bpy.data.scenes if s.get('Film role')=='Camera edit'),None)
    if edit is None:edit=bpy.data.scenes.new('상영 순서 | 서울, 555미터')
    if edit.sequence_editor:edit.sequence_editor_clear()
    edit.timeline_markers.clear()
    edit['Film role']='Camera edit'
    edit.frame_start=1;edit.frame_end=PROGRAM
    edit.render.resolution_x=3840;edit.render.resolution_y=2160;edit.render.resolution_percentage=100
    edit.render.fps=24
    edit.view_settings.view_transform=native.view_settings.view_transform
    seq=edit.sequence_editor_create();start=1
    for c,(a,b,name) in enumerate(REEL,1):
        st=seq.strips.new_scene(name,native,channel=c,frame_start=start-a+1)
        st.frame_offset_start=a-1;st.frame_offset_end=native.frame_end-b
        assert (st.frame_final_start,st.frame_final_end)==(start,start+b-a+1)
        st['Native in/out']=[a,b]
        for m in native.timeline_markers:
            if m.camera and a<=m.frame<=b:edit.timeline_markers.new(m.name,frame=start+m.frame-a)
        start+=b-a+1
    assert start==PROGRAM+1
    st=seq.strips.new_sound('서울, 555미터 | 현장음과 음악',str(Path(wave).resolve()),channel=len(REEL)+1,frame_start=1)
    assert st.frame_final_duration==PROGRAM
    st.sound.pack();st.sound.filepath='//Seoul 555 - Documentary.wav'
    edit['Picture']='2504 frames. Korean release titles, rolling credits, exposure and optics are applied in edition_finish.py.'
    return edit
