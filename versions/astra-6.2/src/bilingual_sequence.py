"""Prepare release artwork or stage its editable, packed Blender timeline.

    python src/bilingual_sequence.py prepare
    python src/bilingual_sequence.py stage

Only `prepare` requires Pillow and the typefaces used for the finished film.
The Blender build calls apply_to_edit(edit) with the project artwork on disk.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'assets/bilingual_titles/manifest.json'
STAGE = ROOT / 'build/bilingual-source'
PREVIOUS = ROOT / 'build/edition-refined-source/Seoul 555.blend'
OWNER = 'Korean–English release'


def digest(file):
    with file.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write_json(file, value):
    file.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def prepare(manifest=ART):
    from bilingual_titles import CHAPTER_TITLES, TITLE_EN, TITLE_KO, picture_plates, text_regions

    manifest = Path(manifest).resolve()
    manifest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=manifest.parent) as scratch:
        temp = Path(scratch)
        plates = []
        regions = text_regions()
        for first, last, fade_in, fade_out, x, y, label, image in picture_plates():
            path = temp / f'plate-{first:04d}.png'
            image.save(path)
            plates.append(dict(first=first, last=last, fade_in=fade_in, fade_out=fade_out,
                               x=x, y=y, width=image.width, height=image.height, label=label,
                               file=path.name, sha256=digest(path), regions=regions[label]))
        result = dict(size=[3840, 2160], fps=24, frames=2504, title_ko=TITLE_KO, title_en=TITLE_EN,
                      chapters=CHAPTER_TITLES, fade_to_black=[2468, 2504], plates=plates)
        write_json(temp / manifest.name, result)
        for plate in plates:
            (temp / plate['file']).replace(manifest.parent / plate['file'])
        (temp / manifest.name).replace(manifest)
    return result


# Blender limits strip/marker names to 63 UTF-8 bytes. Keep the full two
# chapter titles on each strip and give longer chapter names a readable label.
SHORT_CHAPTERS = {
    '35층 거치 접합': 'Bolting the seated girder',
    '107층 작업과 상부 부재 안착': '107F and upper steel',
    '열린 강관과 상부 접합부': 'Open tube connection',
    '철골 최고점과 외장 인양': 'Topping out and cladding',
}
SHOT_MARKERS = {
    453: '상승 장치 | Climbing shoe', 532: '코어 안쪽 | Inside the core',
    599: '발판 안착 | Formwork landing', 621: '코어와 메가기둥 | Core to mega-column',
    825: '볼트와 소켓 | Bolt and socket', 1003: '슬래브 타설 | Pouring the slab',
    1125: '작업층 | The working floor', 1185: '호수에서 본 100층 | 100 floors from the lake',
    1371: '상부 철골 접합 | Upper steel connection', 1803: '외장 인양 | Hoisting the façade',
    2157: '동쪽 외벽의 빛 | Light on the east face', 2265: '금빛 불꽃 | Gold fireworks',
}


def packed_digest(packed_file):
    return hashlib.sha256(packed_file.data).hexdigest()


def rename_navigation(edit, chapters, shot_markers=None, short_chapters=None):
    markers = dict(SHOT_MARKERS if shot_markers is None else shot_markers)
    short_chapters = SHORT_CHAPTERS if short_chapters is None else short_chapters
    seq = edit.sequence_editor
    for strip in seq.strips:
        if strip.type == 'SOUND':
            strip.name = '현장음과 음악 | Site sound and score'
        if strip.type != 'SCENE':
            continue
        ko = strip.get('Chapter KO', strip.name)
        en = chapters[ko]
        label = ko + ' | ' + short_chapters.get(ko, en)
        if len(label.encode()) > 63:
            raise ValueError(f'Chapter label exceeds Blender’s name limit: {label}')
        strip['Chapter KO'], strip['Chapter EN'] = ko, en
        strip.name = label
        markers[strip.frame_final_start] = label
    existing = {m.frame for m in edit.timeline_markers}
    if existing != set(markers):
        raise ValueError('The camera edit has different shot boundaries')
    for marker in edit.timeline_markers:
        marker.name = markers[marker.frame]


def plate_keys(plate):
    first, last = plate['first'], plate['last']
    keys = {first: 1.0}
    if plate['fade_in']:
        keys.update({first: 0.0, first + plate['fade_in']: 1.0})
    if plate['fade_out']:
        keys.update({last - plate['fade_out']: 1.0, last: 0.0})
    return sorted(keys.items())


def opacity_keys(strip, keys):
    from bpy_extras.anim_utils import animdata_get_channelbag_for_assigned_slot

    for frame, value in keys:
        strip.blend_alpha = value
        strip.keyframe_insert(data_path='blend_alpha', frame=frame)
    bag = animdata_get_channelbag_for_assigned_slot(strip.id_data.animation_data)
    curve = bag.fcurves.find(strip.path_from_id('blend_alpha'))
    for point in curve.keyframe_points:
        point.interpolation = 'LINEAR'
    curve.update()
    strip['Opacity frames'] = [frame for frame, _ in keys]


def remove_previous_artwork(edit):
    import bpy

    seq = edit.sequence_editor
    for strip in list(seq.strips):
        if not strip.get(OWNER):
            continue
        group = getattr(strip, 'node_group', None)
        image = next((node.image for node in group.nodes if node.type == 'IMAGE'), None) if group else None
        for frame in strip['Opacity frames']:
            strip.keyframe_delete(data_path='blend_alpha', frame=frame)
        if group:
            strip.node_group = None
        seq.strips.remove(strip)
        if group and not group.users:
            bpy.data.node_groups.remove(group)
        if image and not image.users:
            bpy.data.images.remove(image)


def new_plate(edit, plate, manifest, title_channel=15):
    import bpy

    first, last = plate['first'], plate['last']
    path = manifest.parent / plate['file']
    if digest(path) != plate['sha256']:
        raise ValueError(f'Artwork does not match the printed master: {path}')
    role = plate.get('role', {2337:'credits',2414:'closing'}.get(first, 'caption'))
    if role == 'credits':
        name, channel = '자료 출처 | Credits', title_channel+1
    elif role == 'closing':
        name, channel = '서울, 555미터 | Seoul, 555 Metres', title_channel
    else:
        lines = plate['label'].split(' / ')
        name, channel = str(first) + ' · ' + lines[-2], title_channel
    strip = edit.sequence_editor.strips.new_effect(name, 'COMPOSITOR', channel, first, length=last-first+1)
    strip[OWNER] = True
    strip['Text KO / EN'] = plate['label']
    strip['Artwork SHA-256'] = plate['sha256']
    strip['UHD left, top'] = [plate['x'], plate['y']]
    strip.blend_type = 'ALPHA_OVER'
    strip.color_tag = 'COLOR_04'
    strip.use_float = True
    group = bpy.data.node_groups.new(name, 'CompositorNodeTree')
    group.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    image = bpy.data.images.load(str(path), check_existing=False)
    # These PNGs are already printed for the display. Invert the native edit’s
    # AgX transform to preserve their appearance without altering the cameras.
    image.colorspace_settings.name = 'AgX Base sRGB'
    image.pack()
    image.filepath = '//' + path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else '//' + path.name
    source = group.nodes.new('CompositorNodeImage')
    source.image = image
    source.location = (-320, 0)
    scale = group.nodes.new('CompositorNodeScale')
    scale.inputs['Type'].default_value = 'Scene Size'
    scale.location = (-75, 0)
    output = group.nodes.new('NodeGroupOutput')
    output.location = (140, 0)
    group.links.new(source.outputs['Image'], scale.inputs['Image'])
    group.links.new(scale.outputs['Image'], output.inputs['Image'])
    strip.node_group = group
    width, height = edit.render.resolution_x, edit.render.resolution_y
    strip.transform.offset_x = plate['x'] + (plate['width'] - width)/2
    strip.transform.offset_y = (height - plate['height'])/2 - plate['y']
    opacity_keys(strip, plate_keys(plate))
    return strip


def apply_to_edit(edit, manifest=ART, *, shot_markers=None, short_chapters=None, title_channel=15):
    """Add portable, editable title strips to the existing camera-and-sound sequence."""
    import bpy

    manifest = Path(manifest).resolve()
    data = json.loads(manifest.read_text(encoding='utf-8'))
    if ((edit.frame_end, edit.render.fps) != (data['frames'], data['fps']) or
            [edit.render.resolution_x, edit.render.resolution_y] != data['size'] or
            edit.view_settings.view_transform != 'AgX'):
        raise ValueError('Expected the original UHD, 24 fps AgX camera edit')
    remove_previous_artwork(edit)
    rename_navigation(edit, data['chapters'], shot_markers, short_chapters)
    last_title_channel = title_channel
    for plate in data['plates']:
        strip = new_plate(edit, plate, manifest, title_channel)
        last_title_channel = max(last_title_channel, strip.channel)
    start, end = data['fade_to_black']
    black = edit.sequence_editor.strips.new_effect('암전 | Fade to black', 'COLOR', last_title_channel+1, start, length=end-start+1)
    black[OWNER] = True
    black.color = (0, 0, 0)
    black.color_tag = 'COLOR_09'
    black.blend_type = 'ALPHA_OVER'
    opacity_keys(black, [(start, 0.0), (end, 1.0)])
    channels = edit.sequence_editor.channels
    channels[title_channel-1].name = '현장음과 음악 | Sound'
    channels[title_channel].name = '자막과 제목 | Titles'
    if last_title_channel > title_channel:
        channels[last_title_channel].name = '자료 출처 | Credits'
    channels[black.channel].name = '암전 | Fade'
    edit['Title KO'], edit['Title EN'] = data['title_ko'], data['title_en']
    edit['Picture'] = (f'{edit.frame_end} frames. Packed Korean and English title artwork with editable placement and opacity. '
                       'The final optical grade is applied by the release conform.')
    edit['Titles source'] = 'src/bilingual_titles.py · python src/bilingual_sequence.py prepare'
    edit['Printed title manifest SHA-256'] = digest(manifest)
    edit.frame_set(edit.frame_current)
    return edit


def current_edit():
    import bpy

    return next(sc for sc in bpy.data.scenes if sc.get('Film role') == 'Camera edit')


def camera_sound_signature(edit):
    import bpy

    pictures = sorted((s for s in edit.sequence_editor.strips if s.type == 'SCENE'),
                      key=lambda s: s.frame_final_start)
    native = pictures[0].scene
    if any(strip.scene != native for strip in pictures):
        raise ValueError('Camera source is inconsistent across scene strips')
    sound, = (s for s in edit.sequence_editor.strips if s.type == 'SOUND')
    return dict(scene=native.name, scenes=len(bpy.data.scenes), objects=len(native.objects),
                mesh_faces=sum(len(mesh.polygons) for mesh in bpy.data.meshes),
                camera_markers=[[m.frame, m.name, m.camera.name] for m in native.timeline_markers if m.camera],
                picture_ranges=[[s.frame_final_start, s.frame_final_end - 1, *s['Native in/out']] for s in pictures],
                sound_frames=sound.frame_final_duration, sound_sha256=packed_digest(sound.sound.packed_file))


def stage_source(manifest, output, signature):
    import bpy

    edit = current_edit()
    write_json(signature, camera_sound_signature(edit))
    apply_to_edit(edit, manifest)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True, relative_remap=False)


def sample_pixels(edit, data, manifest, scratch):
    import bpy
    import numpy as np
    import OpenImageIO as oiio

    def pixels(file):
        reader = oiio.ImageInput.open(str(file))
        if not reader:
            raise OSError(f'Cannot read {file}')
        try:
            return reader.read_image(format=oiio.UINT8)
        finally:
            reader.close()

    for strip in edit.sequence_editor.strips:
        if not strip.get(OWNER):
            strip.mute = True
    edit.render.resolution_percentage = 100
    edit.render.image_settings.file_format = 'PNG'
    edit.render.image_settings.color_mode = 'RGBA'
    edit.render.image_settings.color_depth = '8'
    edit.render.image_settings.compression = 1
    edit.render.film_transparent = True
    edit.render.use_sequencer = True
    target = scratch / 'artwork-preview.png'
    edit.render.filepath = str(target)
    results = {}
    for plate in data['plates']:
        # Choose a full-opacity frame before the common end fade. The title and
        # credits occupy separate rectangles during their brief shared shot.
        frame = plate['first'] + plate['fade_in'] + 1
        edit.frame_set(frame)
        bpy.ops.render.render(write_still=True, scene=edit.name)
        x, y, w, h = (plate[k] for k in ('x', 'y', 'width', 'height'))
        actual = pixels(target)[y:y+h, x:x+w]
        reference = pixels(manifest.parent / plate['file'])
        mask = (reference[:, :, 3] == 255) & (reference[:, :, 0] > 200)
        selected = actual[:, :, :3][mask].astype(np.int16)
        expected = reference[:, :, :3][mask].astype(np.int16)
        error = np.max(np.abs(selected - expected), axis=1)
        agreement = float(np.mean(error <= 5))
        if len(selected) < 100 or agreement < .99:
            raise ValueError(f'Packed VSE plate {frame} differs from printed art: {agreement}')
        results[str(plate['first'])] = dict(frame=frame, samples=len(selected), within_5_rgb=round(agreement, 6))
    return results


def verify(manifest, output, signature, report):
    import bpy

    edit = current_edit()
    bpy.context.window.scene = edit
    data = json.loads(manifest.read_text(encoding='utf-8'))
    camera = camera_sound_signature(edit)
    if camera != json.loads(signature.read_text(encoding='utf-8')):
        raise ValueError('Camera edit, native scene inventory or original audio changed during staging')
    strips = [s for s in edit.sequence_editor.strips if s.type == 'COMPOSITOR' and s.get(OWNER)]
    by_frame = {s.frame_final_start: s for s in strips}
    if len(strips) != len(data['plates']) or len(by_frame) != len(strips):
        raise ValueError('The packed timeline has missing or duplicate titles')
    hashes = {}
    for p in data['plates']:
        strip = by_frame[p['first']]
        node, = (node for node in strip.node_group.nodes if node.type == 'IMAGE')
        image = node.image
        hashes[p['file']] = packed_digest(image.packed_file)
        x = strip.transform.offset_x + (data['size'][0] - p['width']) / 2
        y = (data['size'][1] - p['height']) / 2 - strip.transform.offset_y
        if (hashes[p['file']] != p['sha256'] or strip.frame_final_end != p['last'] + 1 or
                [x, y] != [p['x'], p['y']] or list(image.size) != [p['width'], p['height']] or
                strip['Text KO / EN'] != p['label']):
            raise ValueError(f'Packed art, timing or position has changed for {p["file"]}')
        keys = plate_keys(p)
        for (first, low), (last, high) in zip(keys, keys[1:]):
            for frame in (first, (first + last) // 2, last):
                edit.frame_set(frame)
                target = low + (high-low)*(frame-first)/(last-first)
                if abs(strip.blend_alpha - target) > 1e-5:
                    raise ValueError(f'Wrong fade on frame {frame} of {p["file"]}: {strip.blend_alpha} versus {target}')
    fade, = (s for s in edit.sequence_editor.strips if s.type == 'COLOR' and s.get(OWNER))
    start, end = data['fade_to_black']
    for f in (start, (start+end)//2, end):
        edit.frame_set(f)
        if abs(fade.blend_alpha - (f-start)/(end-start)) > 1e-5:
            raise ValueError(f'Closing fade mismatch at frame {f}')
    chapters = {s['Chapter KO']:s['Chapter EN'] for s in edit.sequence_editor.strips if s.type == 'SCENE'}
    if chapters != data['chapters']:
        raise ValueError('Embedded chapter titles are incomplete')
    with tempfile.TemporaryDirectory(dir=report.parent) as temp:
        samples = sample_pixels(edit, data, manifest, Path(temp))
    write_json(report, dict(file=output.name, sha256=digest(output), blender=bpy.app.version_string,
                            manifest_sha256=digest(manifest), packed_title_pngs=hashes,
                            artwork_midtones=samples, chapters=chapters,
                            edit_markers=[[m.frame, m.name] for m in edit.timeline_markers],
                            native_and_sound=camera, fade_to_black=[start, end],
                            programme_frames=edit.frame_end, fps=edit.render.fps))


def stage(manifest, source, output, blender):
    if source == output:
        raise ValueError('Stage a separate source file')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        folder = Path(temp)
        staged = folder / output.name
        signature = folder / 'camera-sound.json'
        report = folder / 'verification.json'
        base = [blender, '--factory-startup', '--disable-autoexec', '-b']
        script = ['--python-exit-code', '1', '-P', str(Path(__file__).resolve()), '--']
        subprocess.run([*base, str(source), *script, '_pack', str(manifest), str(staged), str(signature)], check=True)
        subprocess.run([*base, str(staged), *script, '_verify', str(manifest), str(staged), str(signature), str(report)], check=True)
        staged.replace(output)
        report.replace(output.parent / 'verification.json')


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if argv and argv[0] in ('_pack', '_verify'):
        function = stage_source if argv[0] == '_pack' else verify
        function(*(Path(arg).resolve() for arg in argv[1:]))
    else:
        cli = argparse.ArgumentParser(description=__doc__)
        commands = cli.add_subparsers(dest='action', required=True)
        for action in ('prepare', 'stage'):
            sub = commands.add_parser(action)
            sub.add_argument('--manifest', type=Path, default=ART)
        sub.add_argument('--source', type=Path, default=PREVIOUS)
        sub.add_argument('--output', type=Path, default=STAGE / 'Seoul 555.blend')
        sub.add_argument('--blender', default='blender')
        options = cli.parse_args(argv)
        if options.action == 'prepare':
            prepare(options.manifest)
        else:
            stage(options.manifest.resolve(), options.source.resolve(), options.output.resolve(), options.blender)
