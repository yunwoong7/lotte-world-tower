"""Reprint the two closing shots from the original camera plates and stage both masters."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import fcntl
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

import ascent_finish as ascent
from ascent_edit import AT, BUILD, FRAMES, PROGRAM, ROOT

bf = ascent.bf
ed = bf.ed
ART = ROOT / 'assets/ascent_titles/film.json'
PRIOR = BUILD / 'perimeter-staged/film'
STAGE = BUILD / 'closing-staged'


def artwork():
    prior = ed.rise.load_json(ART.with_name('manifest.json'))
    active = ed.rise.load_json(ART)
    removed, = [p for p in prior['plates'] if p['role'] == 'credits']
    expected = {**prior, 'plates': [p for p in prior['plates'] if p != removed]}
    if active != expected or removed['fade_in'] == 0 or removed['last'] != FRAMES:
        raise ValueError('The closing edit must remove exactly the fading source-credit plate')
    closing, = [p for p in active['plates'] if p['role'] == 'closing']
    if any(p['last'] > removed['first'] and p != closing for p in active['plates']):
        raise ValueError('Unexpected additional title in the reprinted footage')
    path = ART.parent / closing['file']
    if ed.real.digest(path) != closing['sha256']:
        raise ValueError(f'Closing title changed at {path}')
    with Image.open(path) as image:
        plate = (*[closing[key] for key in ('first', 'last', 'fade_in', 'fade_out', 'x', 'y', 'label')], image.copy())
    return removed, [plate], {closing['label']: closing['regions']}


def camera_sources(prefix):
    base = ed.rise.load_json(ed.MANIFEST)
    overrides = ed.rise.load_json(BUILD / 'edition-refined-render-request.json')
    selected = set(overrides['indices'])
    timeline = []
    for index, (a, b) in enumerate(base['ranges']):
        start, end = AT[a] - 1, AT[b]
        if end <= prefix:
            continue
        folder = (ed.REFINED_NATIVE if index in selected else ed.NATIVE) / str(index)
        source_hash = (overrides if index in selected else base)['source_sha256']
        camera = ed.rise.load_json(folder / f'timing-{index:03}.json')
        frame_range, = camera['frames']
        name = f'clip-{a:04}-{b:04}.mp4'
        path = folder / name
        result = ed.rise.load_json(folder / 'result.json')
        sizes = {f['name']: f['bytes'] for f in result['files']}
        if (camera['source_sha256'] != source_hash or camera['index'] != index or
                camera['resolution'] != list(bf.UHD) or result['exitCode'] != 0 or
                path.stat().st_size != sizes[name] or
                (frame_range['first'], frame_range['last'], frame_range['frames']) != (a, b, b-a+1) or
                PROGRAM[start:end] != list(range(a, b+1))):
            raise ValueError(f'Camera source or its receipt differs at {path}')
        timeline.append((start, end, path))
    timeline.sort()
    if not timeline or not timeline[0][0] <= prefix < timeline[0][1] or timeline[-1][1] != FRAMES or any(
            a[1] != b[0] for a, b in zip(timeline, timeline[1:])):
        raise ValueError('Original camera clips do not cover the closing edit')
    return timeline


def render(work, films, prefix, plates):
    timeline = camera_sources(prefix)
    grade = ed.real.camera_filter(work, ed.craft.KERNEL)
    cut = AT[1489] - 1
    groups = [(prefix, cut), (cut, FRAMES)]
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(bf.render_group, work / f'group-{a}', timeline, plates, a, b, grade, FRAMES)
                for a, b in groups]
        for job in jobs:
            job.result()
    for edition, name in ed.real.VIDEO.items():
        old = PRIOR / name
        intro = work / f'prefix-{edition}.mp4'
        ed.picture_excerpt(old, 1, prefix, intro)
        pieces = [(intro, prefix)] + [(work / f'group-{a}' / f'{edition}.mp4', b-a) for a,b in groups]
        config = ed.worker.avc_configuration(old)
        if any(ed.worker.avc_configuration(p) != config for p,_ in pieces):
            raise ValueError(f'Incompatible AVC configuration in {name}')
        ascent.mux(work / f'mux-{edition}', pieces, old, films / name, bf.navigation(old), old)


def check_file(path, size, prefix, plates, regions):
    old = PRIOR / path.name
    ed.rise.video_format(path, size, FRAMES)
    ed.rise.audio_format(path, FRAMES)
    before, after = (ed.worker.packet_digests(p) for p in (old, path))
    if len(before) != FRAMES or len(after) != FRAMES or before[:prefix] != after[:prefix]:
        raise ValueError(f'Leading picture packets or timing changed in {path.name}')
    if any(a['pts'] != b['pts'] for a,b in zip(before[prefix:], after[prefix:])):
        raise ValueError(f'Closing presentation timestamps changed in {path.name}')
    if bf.audio_packets(path) != bf.audio_packets(old):
        raise ValueError(f'AAC data or timing changed in {path.name}')
    def metadata(p):
        probe = bf.probe(p, '-show_format', '-show_streams', '-show_chapters')
        return probe['format']['tags'], probe['chapters'], [s['tags'] for s in probe['streams']]
    if metadata(path) != metadata(old):
        raise ValueError(f'Container tags or chapter markers changed in {path.name}')
    if np.max(ed.real.read_luma(path, size, FRAMES)) > 2:
        raise ValueError(f'Missing final fade to black in {path.name}')
    return dict(sha256=ed.real.digest(path), bytes=path.stat().st_size, frames=FRAMES,
                size=list(size), unchanged_video_packets=prefix, audio_packets_and_timing_match=True,
                preserved_chapters=len(bf.navigation(path)), audio_sha256=ed.real.audio_hash(path),
                closing_type=bf.verify_titles(path, size, plates, regions, FRAMES))


def main():
    receipt = ed.rise.load_json(BUILD / 'perimeter-delivery-check.json')
    for name, row in receipt['files'].items():
        if ed.real.digest(PRIOR / name) != row['sha256']:
            raise ValueError(f'Expected the checked perimeter edition at {name}')
    removed, plates, regions = artwork()
    # First frame of the old fade has zero opacity. At this cut both streams'
    # decoder packet order already includes all pictures up to that frame.
    prefix = removed['first']
    STAGE.mkdir(parents=True, exist_ok=True)
    with (STAGE / '.lock').open('a') as lock, TemporaryDirectory(dir=STAGE, prefix='print-') as temp:
        fcntl.flock(lock, fcntl.LOCK_EX)
        work = Path(temp)
        films = work / 'film'
        films.mkdir()
        render(work, films, prefix, plates)
        report = dict(programme_frames=FRAMES, fps=24, composited_frames=FRAMES-prefix,
                      retained_camera_packets=prefix, removed_credit_range=[removed['first'], removed['last']],
                      artwork_manifest=str(ART.relative_to(ROOT)), artwork_manifest_sha256=ed.real.digest(ART),
                      parent_source_sha256=receipt['source_sha256'], files={})
        for edition, name in ed.real.VIDEO.items():
            report['files'][name] = check_file(films/name, bf.EDITIONS[edition], prefix, plates, regions)
        for name, row in receipt['files'].items():
            if name in report['files']:
                continue
            os.link(PRIOR/name, films/name)
            report['files'][name] = {**row, 'identical_to_perimeter_release': True}
        os.link(PRIOR/ed.POSTER, films/ed.POSTER)
        report['poster_sha256'] = ed.real.digest(films/ed.POSTER)
        proof = work / 'verification.json'
        proof.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n')
        target = STAGE / 'film'
        target.mkdir(exist_ok=True)
        entries = [(p, target/p.name) for p in films.iterdir()] + [(proof, STAGE/proof.name)]
        with ExitStack() as rollback:
            for index, (src, dest) in enumerate(entries):
                if dest.exists():
                    backup = work/f'backup-{index}'
                    os.link(dest, backup)
                    rollback.callback(os.replace, backup, dest)
                else:
                    rollback.callback(dest.unlink, missing_ok=True)
                os.replace(src, dest)
            rollback.pop_all()
    print(f'Checked both {FRAMES}-frame masters and retained all three excerpts.', flush=True)


if __name__ == '__main__':
    main()
