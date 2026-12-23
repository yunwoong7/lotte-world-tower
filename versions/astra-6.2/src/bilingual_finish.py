"""Stage the Korean–English edition locally using the approved camera and audio assets.

Run `python src/bilingual_finish.py` with Pillow, NumPy, ffmpeg and ffprobe available.
`--verify-only` repeats delivery checks on the completed staging directory.
"""
import argparse
from contextlib import contextmanager
import fcntl
import json
import os
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
from pathlib import Path
import shutil
import subprocess
import tempfile

import numpy as np
from PIL import Image

import edition_finish as ed


STAGE = ed.BUILD / 'bilingual-staged'
PRIOR = ed.REFINED_STAGE / 'film'
ART = ed.ROOT / 'assets' / 'bilingual_titles' / 'manifest.json'
UHD = (3840, 2160)
HD = (1920, 1080)
EDITIONS = {'4K': UHD, '1080p': HD}
FPS = 24
EXCERPT_TITLES = {
    ed.CHAPTER: '한 층이 자라는 과정 | Building a Tower Floor',
    ed.WORKER: '107층 작업 발판 | Working Platform on the 107th Floor',
    ed.STUDIES: '접합·강관·유리 | Connections, Tubes and Glass',
}
KOREAN_RIGHTS = (
    '건축 공정과 불꽃은 재구성 영상이다. 지도 데이터 © OpenStreetMap 기여자, ODbL. '
    '2017년 Copernicus Sentinel 데이터를 수정해 사용했다. '
    '서울 전망 사진은 Christophe95(2018)와 Tristan Surtel(2019)이 촬영했다. '
    '사진을 자르고 시선 방향에 맞게 투영한 뒤 색을 조정했다. 두 사진 자료의 이용 조건은 CC BY-SA 4.0이다.'
)
DISPLAY = 'setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709'


def probe(path, *options):
    return json.loads(subprocess.check_output(['ffprobe', '-v', 'error', *options, '-of', 'json', str(path)]))


def original_release():
    prior = ed.rise.load_json(ed.REFINED_STAGE / 'verification.json')
    for item in [*prior['files'].values(), *prior['excerpts'].values(), prior['poster']]:
        path = PRIOR / item['file']
        if ed.real.digest(path) != item['sha256']:
            raise ValueError(f'The checked refined edition has changed at {path}')
    return prior


def load_artwork():
    manifest = ed.rise.load_json(ART)
    if (tuple(manifest['size']), manifest['fps'], manifest['frames']) != (UHD, FPS, ed.TOTAL):
        raise ValueError('The frozen lettering does not match this picture format')
    plates, regions = [], {}
    for row in manifest['plates']:
        filename = row['file']
        if Path(filename).name != filename:
            raise ValueError(f'Expected a local PNG filename, got {filename}')
        path = ART.parent / filename
        if ed.real.digest(path) != row['sha256']:
            raise ValueError(f'Frozen title pixels changed in {path}')
        with Image.open(path) as file:
            if file.mode != 'RGBA' or file.size != (row['width'],row['height']):
                raise ValueError(f'Invalid RGBA title raster at {path}')
            image = file.copy()
        label = row['label']
        if label in regions:
            raise ValueError(f'Duplicate plate label: {label}')
        regions[label] = row['regions']
        params = [row[k] for k in ('first','last','fade_in','fade_out','x','y')]
        plates.append((*params, label, image))
    return plates, regions, manifest['chapters'], manifest['title_ko']+' | '+manifest['title_en']


def native_program():
    craft_request = ed.rise.load_json(ed.craft.MANIFEST)
    if ed.real.digest(ed.ROOT / craft_request['source']) != craft_request['source_sha256']:
        raise ValueError('The opening source differs from its recorded Blender scene')
    craft = ed.craft.native_files(craft_request)
    opening = []
    for first, last, _ in ed.REEL[:3]:
        ranges = sorted((a, b, path) for (a, b), path in craft.items() if first <= a <= last)
        if ranges[0][0] != first or ranges[-1][1] != last:
            raise ValueError(f'A craft camera range crosses the opening edit {first}–{last}')
        opening.extend((path, b - a + 1) for a, b, path in ranges)
    if sum(length for _, length in opening) != ed.OPENING:
        raise ValueError('Opening native frame count differs from the approved cut')
    base = ed.rise.load_json(ed.MANIFEST)
    refined = ed.rise.load_json(ed.BUILD / 'edition-refined-render-request.json')
    clips = opening + ed.native_ranges(base, refined)
    position = 0
    timeline = []
    for path, length in clips:
        timeline.append((position, position + length, path))
        position += length
    if position != ed.TOTAL:
        raise ValueError('Native edit is incomplete')
    return timeline


def video_keys(path):
    data = probe(path, '-select_streams', 'v:0', '-show_packets', '-show_entries', 'packet=pts_time,flags')
    return {round(FPS * float(row['pts_time'])) for row in data['packets'] if 'K' in row['flags']}


def groups(plates):
    keys = sorted(set.intersection(*(video_keys(PRIOR / n) for n in ed.real.VIDEO.values())) | {ed.TOTAL})
    if keys[0] != 0:
        raise ValueError('Both source editions must begin on a keyframe')
    cues = [(a, b) for a, b, *_ in plates]
    # Rebuild any group that contained original type, even if a later revision moves its timing.
    cues.extend((ed.PROGRAM_AT[a], ed.PROGRAM_AT[b]) for a, b, *_ in (*ed.finish.LOWER_THIRDS[:2], *ed.TITLE_CARDS))
    cues.append((ed.PROGRAM_AT[1489] + 5, ed.TOTAL))
    return [(a, b, any(first <= b and last > a for first, last in cues)) for a, b in zip(keys, keys[1:])]


def native_slice(work, timeline, a, b):
    pieces = [(start, end, path) for start, end, path in timeline if start < b and end > a]
    skip = a - pieces[0][0]
    listing = ed.worker.concat_file(work / 'camera.ffconcat', [(path, end - start) for start, end, path in pieces])
    return listing, skip


def encode_options(edition, frames):
    return ['-an', '-r', FPS, '-frames:v', frames, '-c:v', 'libx264', '-threads', 6, '-preset', 'slow',
            '-crf', 16 if edition == '4K' else 19, '-pix_fmt', 'yuv420p', *ed.finish.COLOR,
            '-video_track_timescale', ed.worker.TIMESCALE, '-movflags', '+faststart']


def render_group(work, timeline, plates, a, b, grade, programme_frames=ed.TOTAL):
    work.mkdir()
    listing, skip = native_slice(work, timeline, a, b)
    inputs = ['-filter_complex_threads', 3, '-threads', 2, '-f', 'concat', '-safe', 0, '-i', listing]
    graph = [f'[0:v]trim=start_frame={skip}:end_frame={skip+b-a},settb=1/24,setpts=N,setsar=1,{grade}[s0]']
    active = [p for p in plates if p[0] <= b and p[1] > a]
    for index, (first, last, enter, leave, x, y, _, image) in enumerate(active, 1):
        img = work / f'card-{index}.png'
        image.save(img)
        length = last - first + 1
        inputs.extend(['-threads', 1, '-loop', 1, '-framerate', FPS, '-i', img])
        filters = ['format=rgba']
        if enter:
            filters.append(f'fade=t=in:s=0:n={enter}:alpha=1')
        if leave:
            filters.append(f'fade=t=out:s={length-1-leave}:n={leave}:alpha=1')
        start = max(first - 1, a)
        filters += [f'trim=start_frame={start-first+1}:end_frame={min(last,b)-first+1}',
                    'scale=in_range=pc:out_range=tv:out_color_matrix=bt709', 'format=yuva420p',
                    f'settb=1/24,setpts=PTS-STARTPTS+{start-a}']
        graph.append(f'[{index}:v]' + ','.join(filters) + f'[card{index}]')
        graph.append(f'[s{index-1}][card{index}]overlay=x={x}:y={y}:eof_action=pass:repeatlast=0[s{index}]')
    fade = f'fade=t=out:s={programme_frames-37-a}:n=36,' if b == programme_frames else ''
    if fade and programme_frames - 37 < a:
        raise ValueError('The final picture fade crosses an unexpected source keyframe')
    graph.append(f'[s{len(active)}]{fade}{DISPLAY}[finished]')
    master = work / '4K.mp4'
    ed.worker.ff(*inputs, '-filter_complex', ';'.join(graph), '-map', '[finished]', *encode_options('4K', b-a), master)
    ed.worker.ff('-threads', 4, '-i', master, '-map', '0:v:0', '-vf', 'scale=1920:1080:flags=lanczos,' + DISPLAY,
                 *encode_options('1080p', b-a), work / '1080p.mp4')
    print(f'Composited programme frames {a+1}–{b} at both sizes.', flush=True)


def full_chapters(titles):
    if set(titles) != {name for _, _, name in ed.REEL}:
        raise ValueError('One or more chapter translations are missing')
    return [(ed.PROGRAM_AT[a]-1, ed.PROGRAM_AT[b], name + ' | ' + titles[name]) for a, b, name in ed.REEL]


def clip_chapters(ranges, chapters, name):
    if name == ed.WORKER:
        return [(0, ranges[0][1]-ranges[0][0]+1, EXCERPT_TITLES[name])]
    position = 0
    result = []
    for first, last in ranges:
        start = first-1
        for a, b, label in chapters:
            if a < last and b > start:
                result.append((position+max(a,start)-start, position+min(b,last)-start, label))
        position += last-start
    return result


def mux(work, clips, old, target, chapters, title, rights):
    work.mkdir()
    order = ed.worker.concat_file(work / 'picture.ffconcat', clips)
    navigation = ed.write_chapters(work / 'chapters.ffmetadata', chapters)
    ed.worker.ff('-f', 'concat', '-safe', 0, '-auto_convert', 0, '-i', order, '-i', old,
                 '-f', 'ffmetadata', '-i', navigation, '-map', '0:v:0', '-map', '1:a:0', '-map_metadata', 1,
                 '-map_chapters', 2, '-c', 'copy', '-metadata', 'title=' + title, '-metadata', 'comment=' + rights,
                 '-metadata:s:v:0', 'language=mul', '-metadata:s:a:0', 'language=zxx',
                 '-video_track_timescale', ed.worker.TIMESCALE, '-movie_timescale', 48000, '-movflags', '+faststart', target)


def make_films(work, films, timeline, plates, plan, chapters, film_title, rights):
    grade = ed.real.camera_filter(work, ed.craft.KERNEL)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(render_group, work / f'group-{a}', timeline, plates, a, b, grade) for a, b, changed in plan if changed]
        for job in jobs:
            job.result()
    for edition, name in ed.real.VIDEO.items():
        old = PRIOR / name
        config = ed.worker.avc_configuration(old)
        pieces = []
        for a, b, changed in plan:
            if changed:
                path = work / f'group-{a}' / f'{edition}.mp4'
                if ed.worker.avc_configuration(path) != config:
                    raise ValueError(f'AVC configuration differs at {path}')
            else:
                path = work / f'{edition}-{a}.mp4'
                ed.picture_excerpt(old, a+1, b, path)
            pieces.append((path, b-a))
        mux(work / ('mux-' + edition), pieces, old, films / name, chapters, film_title + ' — 롯데월드타워 | Lotte World Tower', rights)
    hd = films / ed.real.VIDEO['1080p']
    for index, (name, ranges) in enumerate(excerpt_ranges().items()):
        pieces = []
        for start, end in ranges:
            path = work / f'excerpt-{index}-{start}.mp4'
            ed.picture_excerpt(hd, start, end, path)
            pieces.append((path, end-start+1))
        mux(work / f'mux-excerpt-{index}', pieces, PRIOR / name, films / name, clip_chapters(ranges, chapters, name),
            film_title + ' — ' + EXCERPT_TITLES[name], rights)


def excerpt_ranges():
    return {**{name: [span] for name, span in ed.EXCERPTS.items()}, ed.STUDIES: ed.PICKUP_PROGRAM}


def navigation(path):
    result = []
    for row in probe(path, '-show_chapters')['chapters']:
        unit = FPS * Fraction(row['time_base'])
        result.append((round(row['start']*unit), round(row['end']*unit), row['tags']['title']))
    return result


def audio_packets(path):
    return probe(path, '-select_streams', 'a:0', '-show_packets', '-show_entries',
                 'packet=pts,dts,duration,flags,data_hash:packet_side_data', '-show_data_hash', 'sha256')['packets']


def validate_file(path, size, length, chapters, title, rights):
    old = PRIOR / path.name
    ed.rise.video_format(path, size, length)
    ed.rise.audio_format(path, length)
    data = probe(path, '-show_format', '-show_streams')
    streams = {stream['codec_type']: stream for stream in data['streams']}
    if (data['format']['tags']['title'] != title or data['format']['tags']['comment'] != rights or
        streams['video']['tags']['language'] != 'mul' or streams['audio']['tags']['language'] != 'zxx'):
        raise ValueError(f'Bilingual metadata or attribution differs at {path.name}')
    if navigation(path) != chapters:
        raise ValueError(f'Bilingual chapter timing differs at {path.name}')
    if audio_packets(path) != audio_packets(old):
        raise ValueError(f'AAC payload, edit timing or priming changed at {path.name}')
    return {'file': path.name, 'frames': length, 'size': list(size), 'bytes': path.stat().st_size,
            'sha256': ed.real.digest(path), 'audio_sha256': ed.real.audio_hash(path),
            'audio_packets_and_timing_match_refined_edition': True, 'audio_samples_per_channel': length*ed.mix.SPF,
            'title': title, 'chapters': chapters, 'rights': rights}


def verify_titles(path, size, plates, regions, programme_frames=ed.TOTAL):
    results = []
    scale = size[0] / UHD[0]
    for first, last, _, _, x, y, label, plate in plates:
        frame = min((first+last)//2, programme_frames-42)
        video = ed.real.read_luma(path, size, frame)
        w, h = round(plate.width*scale), round(plate.height*scale)
        pixels = np.asarray(plate.resize((w, h), Image.Resampling.LANCZOS))
        roi = video[round(y*scale):round(y*scale)+h, round(x*scale):round(x*scale)+w]
        rows = {}
        for key, bounds in regions[label].items():
            l, t, r, b = (round(v*scale) for v in bounds)
            inkmap = pixels[t:b, l:r]
            sample = roi[t:b, l:r]
            ink = sample[(inkmap[:,:,0] > 213) & (inkmap[:,:,3] > 219)]
            shadow = sample[(inkmap[:,:,0] < 65) & (inkmap[:,:,3] > 165)]
            if min(len(ink), len(shadow)) < 12:
                raise ValueError(f'Insufficient glyph pixels for {label}, {key} at {path.name}')
            light, edge = float(np.median(ink)), float(np.median(shadow))
            if light < 144 or light-edge < 44:
                raise ValueError(f'Unreadable {key} at frame {frame} of {path.name}: {light}, {edge}')
            rows[key] = {'median_ink': light, 'median_shadow': edge}
        results.append({'text': label, 'program_range': [first,last], 'measured_frame': frame, 'rows': rows})
    return results


def source_reference(work, timeline):
    listing = ed.worker.concat_file(work / 'all-native.ffconcat', [(p, b-a) for a,b,p in timeline])
    video = subprocess.check_output([*ed.real.FFMPEG, '-threads', '4', '-f', 'concat', '-safe', '0', '-i', str(listing),
                                     '-map', '0:v:0', '-an', '-vf', 'settb=1/24,setpts=N,scale=160:90:flags=area',
                                     '-r', str(FPS), '-pix_fmt', 'gray', '-c:v', 'rawvideo', '-f', 'rawvideo', '-'])
    frames = np.frombuffer(video, 'uint8').reshape(-1, 90, 160)
    if len(frames) != ed.TOTAL or np.any(frames.std(axis=(1,2)) < .45):
        raise ValueError('Native frame count or content differs from the approved reel')
    return frames


def compare_sequence(source, final, apply_fade):
    if len(final) != ed.TOTAL or len(source) != ed.TOTAL or final[-1].max() > 2:
        raise ValueError('The reel is incomplete or its fade to black is missing')
    errors, correlations = [], []
    for index, (base, target) in enumerate(zip(source, final, strict=True)):
        # All on-screen lettering lies below this region, at either resolution.
        base = base[:60].astype('float32').ravel()
        target = target[:60].astype('float32').ravel()
        if apply_fade:
            base *= min(1., (ed.TOTAL-index-1)/36)
        errors.append(float(np.mean(np.abs(base-target))))
        if base.std() > 2:
            correlations.append((float(np.corrcoef(base,target)[0,1]),index+1))
    r, frame = min(correlations)
    max_error = max(errors)
    if not np.isfinite(r) or r < (.91 if apply_fade else .97) or max_error > (9 if apply_fade else 3):
        raise ValueError(f'Camera, edit or grade mismatch at frame {frame}: r={r}, maximum luma error={max_error}')
    return {'compared_frames': len(source), 'minimum_correlation': round(r,6), 'minimum_program_frame': frame,
            'maximum_mean_absolute_luma_error': round(max_error, 4)}


def original_cards():
    # Bounding rectangles of the original postproduction artwork. Detect actual lost
    # ink using the prior decoded movie and the matching unlettered camera below.
    lower = (160, 1868, 2080, 2013)
    cards = [(ed.PROGRAM_AT[a], ed.PROGRAM_AT[b], lower, date+' '+label)
             for a,b,date,label in (*ed.finish.LOWER_THIRDS[:2], *ed.TITLE_CARDS)]
    cards.extend([(ed.PROGRAM_AT[1489]+5, ed.TOTAL, (160,1714,2080,1962), '서울, 555미터 / 2017.04.03'),
                  (ed.PROGRAM_AT[1489]+18, ed.TOTAL, (2154,2026,3690,2156), 'Location credits')])
    return cards


def check_replacements(work, path, timeline, plates):
    """Compare old-only letter pixels to the clean grade at every former title or credit."""
    grade = ed.real.camera_filter(work, ed.craft.KERNEL)
    results = []
    for a, b, bounds, old_label in original_cards():
        frame = (a+b)//2 if b < ed.TOTAL else 2450
        s, _, movie = next(row for row in timeline if row[0] <= frame-1 < row[1])
        raw = subprocess.check_output([*ed.real.FFMPEG, '-threads', '2', '-ss', f'{(frame-s-1)/FPS:.9f}',
                                       '-i', str(movie), '-vf', grade, '-frames:v', '1', '-pix_fmt', 'gray',
                                       '-c:v', 'rawvideo', '-f', 'rawvideo', '-'])
        clean = np.frombuffer(raw, 'uint8').reshape(UHD[::-1]).astype('int16')
        released = ed.real.read_luma(PRIOR/path.name, UHD, frame).astype('int16')
        done = ed.real.read_luma(path, UHD, frame).astype('int16')
        mask = Image.new('RGBA', UHD)
        for first, last, _, _, tx, ty, _, plate in plates:
            if first <= frame <= last:
                mask.alpha_composite(plate, (tx,ty))
        x, y, right, bottom = bounds
        roi = np.s_[y:bottom, x:right]
        bare = (released[roi] > 184) & (released[roi]-clean[roi] > 50) & (np.asarray(mask)[roi][:,:,3] < 5)
        remaining = np.abs(done[roi]-clean[roi])[bare]
        if len(remaining) < 35 or float(np.median(remaining)) > 13 or float(np.quantile(remaining,.9)) > 37:
            raise ValueError(f'Former caption remains visible at frame {frame}: {old_label}')
        results.append({'former_caption': old_label, 'program_frame': frame, 'tested_ink_pixels': int(bare.sum()),
                        'median_absolute_luma_error_to_clean_native': float(np.median(remaining))})
    return results


def verify(work, films, prior, timeline, plates, plan, chapters, title, rights, regions):
    reference = source_reference(work, timeline)
    proof = {'frames': ed.TOTAL, 'fps': FPS, 'mix_sha256': prior['mix_sha256'],
             'artwork_manifest_sha256': ed.real.digest(ART),
             'base_native_job': prior['native_job'], 'refined_native_job': prior['refinement']['job_id'],
             'refined_native_frames': prior['refinement']['revised_frames'], 'refined_native_indices': prior['refinement']['indices'],
             'opening_native_job': ed.rise.load_json(ed.craft.MANIFEST)['job_id'],
             'opening_native_order': [list(r[:2]) for r in ed.REEL[:3]], 'grade_kernel': ed.craft.KERNEL,
             'recomposited_program_ranges': [[a+1,b] for a,b,changed in plan if changed],
             'stream_copied_program_ranges': [[a+1,b] for a,b,changed in plan if not changed], 'files': {}, 'excerpts': {}}
    for edition, name in ed.real.VIDEO.items():
        print(f'Checking {edition} picture, digital audio, bilingual lettering and chapters.', flush=True)
        path = films/name
        size = EDITIONS[edition]
        item = validate_file(path, size, ed.TOTAL, chapters, title+' — 롯데월드타워 | Lotte World Tower', rights)
        before = ed.worker.packet_digests(PRIOR/name)
        after = ed.worker.packet_digests(path)
        if len(before) != ed.TOTAL or len(after) != ed.TOTAL or any(before[a:b] != after[a:b] for a,b,c in plan if not c):
            raise ValueError(f'An untouched image packet or timestamp changed in {name}')
        item['unchanged_picture_packets_with_timing'] = sum(b-a for a,b,c in plan if not c)
        final = ed.real.moving_gray(path)
        item['comparison_with_native'] = compare_sequence(reference, final, True)
        item['comparison_with_approved_picture'] = compare_sequence(ed.real.moving_gray(PRIOR/name), final, False)
        item['supers'] = verify_titles(path, size, plates, regions)
        if edition == '4K':
            item['former_type_removed'] = check_replacements(work, path, timeline, plates)
        proof['files'][edition] = item
    if len({p['audio_sha256'] for p in proof['files'].values()}) != 1:
        raise ValueError('4K and HD audio differ')
    hd = ed.worker.frame_digests(films/ed.real.VIDEO['1080p'])
    for name, ranges in excerpt_ranges().items():
        path = films/name
        digests = [h for a,b in ranges for h in hd[a-1:b]]
        item = validate_file(path, HD, len(digests), clip_chapters(ranges, chapters, name), title+' — '+EXCERPT_TITLES[name], rights)
        if ed.worker.frame_digests(path) != digests:
            raise ValueError(f'{name} differs from its corresponding mastered HD pictures')
        item.update({'program_ranges': ranges, 'exact_hd_pictures': True})
        proof['excerpts'][name] = item
    poster = films/ed.POSTER
    with Image.open(poster) as image:
        if image.size != HD or ed.real.digest(poster) != prior['poster']['sha256']:
            raise ValueError('The approved, typography-free poster has changed')
    proof['poster'] = {**prior['poster'], 'source': 'Unlettered, approved photographic poster before bilingual titles'}
    return proof


@contextmanager
def staging_lock():
    STAGE.mkdir(parents=True, exist_ok=True)
    directory = os.open(STAGE, os.O_RDONLY)
    try:
        fcntl.flock(directory, fcntl.LOCK_EX)
        yield
    finally:
        os.close(directory)


def install_checked(work, films, report):
    """Keep the previous checked staging files until their replacements are all ready."""
    target = STAGE/'film'
    target.mkdir(exist_ok=True)
    entries = [(films/name, target/name) for name in (*ed.real.VIDEO.values(), *excerpt_ranges(), ed.POSTER)]
    entries.append((report, STAGE/'verification.json'))
    backup = work/'previous'
    backup.mkdir()
    for _, dest in entries:
        if dest.exists():
            os.link(dest, backup/dest.name)
    replaced = []
    try:
        for source, dest in entries:
            os.replace(source, dest)
            replaced.append(dest)
    except BaseException:
        for dest in reversed(replaced):
            old = backup/dest.name
            if old.exists():
                os.replace(old, dest)
            else:
                dest.unlink()
        raise


def main(verify_only):
    prior = original_release()
    timeline = native_program()
    plates, regions, chapter_titles, title = load_artwork()
    plan = groups(plates)
    chapters = full_chapters(chapter_titles)
    rights = KOREAN_RIGHTS + '\n\n' + prior['files']['4K']['comment']
    with staging_lock(), tempfile.TemporaryDirectory(dir=STAGE, prefix='conform-') as temporary:
        work = Path(temporary)
        films = STAGE/'film' if verify_only else work/'film'
        if not verify_only:
            films.mkdir()
            make_films(work, films, timeline, plates, plan, chapters, title, rights)
            shutil.copyfile(PRIOR/ed.POSTER, films/ed.POSTER)
        result = verify(work, films, prior, timeline, plates, plan, chapters, title, rights, regions)
        out = work/'verification.json'
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        if verify_only:
            out.replace(STAGE/'verification.json')
        else:
            install_checked(work, films, out)
    print('Verified both 2,504-frame films, three HD excerpts and the original photographic poster.', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify-only', action='store_true')
    main(parser.parse_args().verify_only)

