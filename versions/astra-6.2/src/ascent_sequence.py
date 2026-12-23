"""Apply the three photographed pickups and build the editable bilingual reel."""
from pathlib import Path
import bpy
import bilingual_sequence as titles
from ascent_edit import ART, AT, CUT, FRAMES, INSERT, MIX, NATIVE_END, REEL


def geometry(scene):
    from ascending_core import apply as core
    from ascending_deck import apply as deck
    from ascending_growth import apply as growth
    if scene.get('Ascent photography'):
        raise ValueError('The photographed ascent is already in this scene')
    # The appended tower chapter defines its states before local pickups are
    # applied so close-up objects can stay confined to their own camera ranges.
    growth(scene)
    core(scene)
    deck(scene)
    scene.frame_end = NATIVE_END
    scene['Ascent photography'] = '19F climbing form; 35F truss deck; fixed-view floor cycle and 100F core.'
    scene['Film'] = f'{FRAMES} programme frames at 24 fps.'
    scene['Release'] = '서울, 555미터 | The tower rises'
    scene.frame_set(2424)


def edit_scene(native, wave=MIX, *, artwork=ART):
    edit = next((s for s in bpy.data.scenes if s.get('Film role')=='Camera edit'),None)
    if edit is None:
        edit = bpy.data.scenes.new('상영 순서 | 서울, 555미터')
    if edit.sequence_editor:
        titles.remove_previous_artwork(edit)
        edit.sequence_editor_clear()
    edit.timeline_markers.clear()
    edit['Film role']='Camera edit'
    edit.frame_start,edit.frame_end=1,FRAMES
    edit.render.resolution_x,edit.render.resolution_y=3840,2160
    edit.render.resolution_percentage=100
    edit.render.fps=24
    edit.view_settings.view_transform=native.view_settings.view_transform
    seq=edit.sequence_editor_create()
    markers = {f+(INSERT if f>CUT else 0):label for f,label in titles.SHOT_MARKERS.items()}
    for i,(first,last,ko) in enumerate(REEL,1):
        start=AT[first]
        strip=seq.strips.new_scene(ko,native,channel=i,frame_start=start-first+1)
        strip.frame_offset_start=first-1
        strip.frame_offset_end=native.frame_end-last
        strip['Native in/out']=[first,last]
        assert (strip.frame_final_start,strip.frame_final_end)==(start,start+last-first+1)
        for marker in native.timeline_markers:
            if marker.camera and first<=marker.frame<=last:
                pos=start+marker.frame-first
                edit.timeline_markers.new(marker.name,frame=pos)
                if pos not in markers and pos!=start:
                    markers[pos]=marker.name
    channel=len(REEL)+1
    audio=seq.strips.new_sound('현장음과 음악 | Site sound and score',str(Path(wave).resolve()),channel=channel,frame_start=1)
    assert audio.frame_final_duration==FRAMES
    audio.sound.pack()
    audio.sound.filepath='//Seoul 555 - Documentary.wav'
    short=dict(titles.SHORT_CHAPTERS)
    short.update({'코어와 35층 철골보':'Core and 35F girder','절단면에서 크라운으로':'Cut end to crown','35층 트러스 데크와 타설':'35F truss deck and pour','35층에서 100층 코어까지':'35F to the 100F core','100층 코어와 작업층':'100F core and work deck'})
    # A replacement camera may cover two positions previously split by a cut.
    actual={marker.frame for marker in edit.timeline_markers}
    titles.apply_to_edit(edit,artwork,shot_markers={k:v for k,v in markers.items() if k in actual},
                         short_chapters=short,title_channel=channel+1)
    edit['Titles source']=f'src/ascent_assets.py · {artwork.relative_to(titles.ROOT).as_posix()}'
    return edit
