"""Print and verify the repaired perimeter shots against the checked ascent release."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import fcntl
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile

import numpy as np
import ascent_finish as ascent
from ascent_edit import ART, AT, BUILD, CHAPTER_CLIP, FRAMES, MIX, PROGRAM, ROOT


bf = ascent.bf
ed = bf.ed
PRIOR = BUILD / 'ascent-staged/film'
STAGE = BUILD / 'perimeter-staged'
REQUEST = BUILD / 'perimeter-render-request.json'
EXCERPTS = {
    ed.CHAPTER: [CHAPTER_CLIP],
    ed.WORKER: [(AT[481], AT[570])],
    ed.STUDIES: [(AT[a], AT[b]) for a,b in ed.PICKUPS],
}


def render_sources(request):
    if ed.real.digest(ROOT/request['source']) != request['source_sha256']:
        raise ValueError('Submitted packed scene does not match its receipt')
    segments = []
    for index, (first, last) in enumerate(request['ranges']):
        folder = BUILD/'perimeter-native'/str(index)
        clip = folder/f'clip-{first:04}-{last:04}.mp4'
        timing = ed.rise.load_json(folder/f'timing-{index:03}.json')
        result = ed.rise.load_json(folder/'result.json')
        by_name = {r['name']:r['bytes'] for r in result['files']}
        camera, = timing['frames']
        size = clip.stat().st_size
        if not (result['exitCode'] == 0 and size > 0 and size == by_name[clip.name]
                and timing['index'] == index and timing['source_sha256'] == request['source_sha256']
                and timing['resolution'] == list(bf.UHD) and 'OPTIX' in timing['device']
                and timing['max_samples'] == request['samples'] and timing['min_samples'] == request['min_samples']
                and timing['denoise_prefilter'] == request['prefilter'] and timing['max_bounces'] == request['max_bounces']
                and math.isclose(timing['noise_threshold'],request['threshold'],abs_tol=1.e-8)
                and (camera['first'],camera['last'],camera['frames']) == (first,last,last-first+1)):
            raise ValueError(f'Incomplete or mismatched native render at {clip}')
        a,b = AT[first]-1, AT[last]
        if PROGRAM[a:b] != list(range(first, last+1)):
            raise ValueError(f'The native render interval crosses a programme edit: {first}–{last}')
        segments.append((a,b,clip))
    segments.sort()
    if not segments or any(a[1] > b[0] for a,b in zip(segments,segments[1:])):
        raise ValueError('Expected non-overlapping native camera segments')
    return segments


def edit_groups(timeline):
    keys = set.intersection(*(bf.video_keys(PRIOR/name) for name in ed.real.VIDEO.values())) | {FRAMES}
    excerpt_boundaries = {f for spans in EXCERPTS.values() for a,b in spans for f in (a-1,b)}
    if not excerpt_boundaries <= keys:
        raise ValueError('An excerpt no longer starts or ends on a common keyframe')
    changed = {f for a,b,_ in timeline for f in range(a,b)}
    plan = []
    boundaries = sorted(keys)
    for a,b in zip(boundaries,boundaries[1:]):
        n = sum(f in changed for f in range(a,b))
        if n not in (0,b-a):
            raise ValueError(f'Native sources do not cover the complete changed picture group {a+1}–{b}')
        # A previous keyframe inside an untouched region need not be split.
        if not n and plan and not plan[-1][2]:
            plan[-1] = (plan[-1][0],b,False)
        else:
            plan.append((a,b,bool(n)))
    return plan


def compose(work, films, timeline, plan, plates):
    grade = ed.real.camera_filter(work, ed.craft.KERNEL)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(bf.render_group,work/f'camera-{a}',timeline,plates,a,b,grade,FRAMES)
                for a,b,changed in plan if changed]
        for job in jobs:
            job.result()
    for edition,name in ed.real.VIDEO.items():
        old = PRIOR/name
        config = ed.worker.avc_configuration(old)
        clips = []
        for a,b,changed in plan:
            if changed:
                path = work/f'camera-{a}'/f'{edition}.mp4'
                if ed.worker.avc_configuration(path) != config:
                    raise ValueError(f'Incompatible AVC configuration in {path}')
            else:
                path = work/f'{edition}-{a}.mp4'
                ed.picture_excerpt(old,a+1,b,path)
            clips.append((path,b-a))
        ascent.mux(work/f'mux-{edition}',clips,old,films/name,bf.navigation(old),old)
    hd = films/ed.real.VIDEO['1080p']
    for idx,(name,ranges) in enumerate(EXCERPTS.items()):
        old = PRIOR/name
        if not any(a < end and b >= start for a,b,replaced in plan if replaced for start,end in ranges):
            os.link(old,films/name)
            continue
        clips = []
        for a,b in ranges:
            path = work/f'excerpt-{idx}-{a}.mp4'
            ed.picture_excerpt(hd,a,b,path)
            clips.append((path,b-a+1))
        ascent.mux(work/f'mux-excerpt-{idx}',clips,old,films/name,bf.navigation(old),old)
    os.link(PRIOR/ed.POSTER,films/ed.POSTER)


def verify_container(file, size, frames):
    old = PRIOR/file.name
    ed.rise.video_format(file,size,frames)
    ed.rise.audio_format(file,frames)
    before,after = [bf.probe(p,'-show_format','-show_streams','-show_chapters') for p in (old,file)]
    for data in (before,after):
        streams = {s['codec_type']:s for s in data['streams']}
        if streams['video']['tags']['language'] != 'mul' or streams['audio']['tags']['language'] != 'zxx':
            raise ValueError(f'Incorrect language metadata for {file.name}')
    if (before['format']['tags'] != after['format']['tags'] or before['chapters'] != after['chapters']
            or bf.audio_packets(file) != bf.audio_packets(old)):
        raise ValueError(f'Metadata, chapter data, AAC priming, timestamps or audio payload changed: {file.name}')
    return {'sha256':ed.real.digest(file),'frames':frames,'size':list(size),'bytes':file.stat().st_size,
            'chapters':len(after['chapters']),'audio_packets_and_timing_match':True,
            'audio_sha256':ed.real.audio_hash(file)}


def verify(work,films,timeline,plan,plates,regions,request):
    order = ed.worker.concat_file(work/'native-check.ffconcat',[(clip,b-a) for a,b,clip in timeline])
    pixels = subprocess.check_output([*ed.real.FFMPEG,'-threads','4','-f','concat','-safe','0','-i',str(order),
             '-an','-vf','settb=1/24,setpts=N,scale=160:90:flags=area','-r','24','-pix_fmt','gray',
             '-c:v','rawvideo','-f','rawvideo','-'])
    native = np.frombuffer(pixels,'uint8').reshape(-1,90,160)
    changed = np.zeros(FRAMES,dtype=bool)
    for a,b,replaced in plan:
        changed[a:b] = replaced
    count = int(changed.sum())
    if len(native)!=count or int(request['native_frames'])!=count:
        raise ValueError('Wrong native frame count')
    report = {'job_id':request['job_id'],'source_sha256':request['source_sha256'],
              'frames':FRAMES,'fps':24,'rendered_frames':count,'picture_cues':len(plates),
              'mix_sha256':ed.real.digest(MIX),'artwork_manifest_sha256':ed.real.digest(ART),
              'programme_ranges':[[a+1,b] for a,b,c in plan if c], 'files':{}}
    for edition,name in ed.real.VIDEO.items():
        path = films/name
        info = verify_container(path,bf.EDITIONS[edition],FRAMES)
        before,after = (ed.worker.packet_digests(p/name) for p in (PRIOR,films))
        if len(before)!=FRAMES or len(after)!=FRAMES or any(before[i]!=after[i] for i in np.flatnonzero(~changed)):
            raise ValueError(f'An unmodified camera frame has a different packet or timestamp in {name}')
        final = ed.real.moving_gray(path)[changed]
        if len(final)!=len(native) or not np.all(final.std(axis=(1,2))>2):
            raise ValueError(f'Unexpected empty or missing frame in {name}')
        corr = [np.corrcoef(a[:62].ravel(),b[:62].ravel())[0,1] for a,b in zip(native,final,strict=True)]
        if not np.all(np.isfinite(corr)) or min(corr)<.94:
            raise ValueError(f'Native/master mismatch in {name}, at changed-frame index {np.argmin(corr)}')
        printed = bf.verify_titles(path,bf.EDITIONS[edition],plates,regions,FRAMES)
        info.update(unchanged_video_packets=FRAMES-count,minimum_native_correlation=float(min(corr)),titles=printed)
        report['files'][name] = info
    hd = ed.worker.frame_digests(films/ed.real.VIDEO['1080p'])
    for name,ranges in EXCERPTS.items():
        path = films/name
        expected = [d for a,b in ranges for d in hd[a-1:b]]
        if ed.worker.frame_digests(path)!=expected:
            raise ValueError(f'Excerpt differs from the final HD master at {name}')
        info = verify_container(path,bf.HD,len(expected))
        info.update(matches_hd=True,bit_identical_to_previous=(info['sha256']==ed.real.digest(PRIOR/name)))
        report['files'][name] = info
    report['poster_sha256'] = ed.real.digest(films/ed.POSTER)
    if report['poster_sha256'] != ed.real.digest(PRIOR/ed.POSTER):
        raise ValueError('The photographic poster changed')
    return report


def main():
    request = ed.rise.load_json(REQUEST)
    base = ed.rise.load_json(BUILD/'ascent-delivery-check.json')
    original = ed.rise.load_json(BUILD/'ascent-staged/verification.json')
    for name,info in base['files'].items():
        if ed.real.digest(PRIOR/name)!=info['sha256']:
            raise ValueError(f'Changed preceding release: {name}')
    if ed.real.digest(ART)!=original['artwork_manifest_sha256'] or ed.real.digest(MIX)!=base['mix_sha256']:
        raise ValueError('The original label artwork or stereo mix has changed')
    timeline = render_sources(request)
    plan = edit_groups(timeline)
    plates,regions,_ = ascent.read_plates()
    STAGE.mkdir(parents=True,exist_ok=True)
    with (STAGE/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with tempfile.TemporaryDirectory(dir=STAGE,prefix='conform-') as scratch:
            work = Path(scratch)
            films = work/'film'
            films.mkdir()
            compose(work,films,timeline,plan,plates)
            proof = verify(work,films,timeline,plan,plates,regions,request)
            report = work/'verification.json'
            report.write_text(json.dumps(proof,indent=2,ensure_ascii=False)+'\n')
            target = STAGE/'film'
            target.mkdir(exist_ok=True)
            entries = [(p,target/p.name) for p in films.iterdir()]+[(report,STAGE/report.name)]
            with ExitStack() as rollback:
                for i,(src,dest) in enumerate(entries):
                    if dest.is_file():
                        bak = work/f'previous-{i}'
                        os.link(dest,bak)
                        rollback.callback(os.replace,bak,dest)
                    else:
                        rollback.callback(dest.unlink,missing_ok=True)
                    os.replace(src,dest)
                rollback.pop_all()
    print(f'Verified {proof["rendered_frames"]} replaced frames, both masters, original AAC and three excerpts.',flush=True)


if __name__=='__main__':
    main()
