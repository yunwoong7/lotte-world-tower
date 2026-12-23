"""Editable 66-second camera edit. All image strips reference the native 3D scene."""
from pathlib import Path

import bpy


REEL = (
    (1,102,'잠실 굴착'),
    (1153,1320,'철근 결속'),
    (103,628,'기초 타설부터 상부 접합까지'),
    (1321,1488,'강관 절단면에서 크라운으로'),
    (629,1152,'철골 최고점부터 개장 전야까지'),
    (1489,1584,'석촌호수의 잔광'),
)


def build_sequence(source):
    edit=bpy.data.scenes.new('상영 순서 | 서울, 555미터')
    edit['Film role']='Camera edit'
    edit.frame_start=1;edit.frame_end=1584
    edit.render.resolution_x=3840;edit.render.resolution_y=2160
    edit.render.resolution_percentage=100;edit.render.fps=24
    edit.view_settings.view_transform=source.view_settings.view_transform
    seq=edit.sequence_editor_create()
    start=1
    for channel,(a,b,name) in enumerate(REEL,1):
        strip=seq.strips.new_scene(name,source,channel=channel,frame_start=start-a+1)
        strip.frame_offset_start=a-1
        strip.frame_offset_end=source.frame_end-b
        assert strip.frame_final_start==start and strip.frame_final_end==start+b-a+1
        for shot in source.timeline_markers:
            if shot.camera and a<=shot.frame<=b:
                edit.timeline_markers.new(shot.name,frame=start+shot.frame-a)
        start+=b-a+1
    assert start==1585
    edit['Picture']='Native cameras in release order. Colour, final titles and output encoding are in finish.py.'
    return edit


def add_mix(edit,path):
    audio=edit.sequence_editor.strips.new_sound('서울, 555미터 | 현장음과 음악',str(Path(path).resolve()),channel=7,frame_start=1)
    if audio.frame_final_duration!=1584:raise ValueError('The final mix must span 1,584 frames')
    audio.sound.pack()
