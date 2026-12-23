"""Conform the photographed tower-rise pickups with the existing Korean–English release."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import tempfile

import numpy as np
from PIL import Image
import bilingual_finish as bf
from ascent_edit import ART, AT, BUILD, CHAPTER_CLIP, CUT, FRAMES, INSERT, MIX, ORIGINAL, PROGRAM, REEL, SHOTS

ed=bf.ed
stage=BUILD/'ascent-staged'
request_path=BUILD/'ascent-render-request.json'
native=BUILD/'ascent-native'
prior=ORIGINAL/'film'
UHD,HD=bf.UHD,bf.HD
orig=json.loads((ORIGINAL/'manifest.json').read_text())


def read_plates():
    manifest=json.loads(ART.read_text())
    result=[]
    regions={}
    for row in manifest['plates']:
        path=ART.parent/row['file']
        assert ed.real.digest(path)==row['sha256']
        with Image.open(path) as p:
            result.append(tuple(row[k] for k in ('first','last','fade_in','fade_out','x','y','label'))+(p.copy(),))
        regions[row['label']]=row['regions']
    return result,regions,manifest


def sources(request):
    if ed.real.digest(ed.ROOT/request['source'])!=request['source_sha256']:
        raise ValueError('The submitted Blender source differs from the staged source')
    movie_at={}
    expected={n for a,b in SHOTS for n in range(a,b+1)}
    for idx,(a,b) in enumerate(request['ranges']):
        folder=native/str(idx)
        info=json.loads((folder/f'timing-{idx:03d}.json').read_text())
        result=json.loads((folder/'result.json').read_text())
        first,=info['frames']
        path=folder/f'clip-{a:04d}-{b:04d}.mp4'
        bytecounts={f['name']:f['bytes'] for f in result['files']}
        assert result['exitCode']==0 and path.stat().st_size==bytecounts[path.name]
        assert info['source_sha256']==request['source_sha256'] and info['index']==idx
        assert (info['resolution'],info['max_samples'],info['min_samples'],info['max_bounces'],info['denoise_prefilter'])==([3840,2160],384,32,10,'ACCURATE')
        assert 'OPTIX' in info['device'] and abs(info['noise_threshold']-.012)<1e-6
        assert (first['first'],first['last'],first['frames'])==(a,b,b-a+1)
        assert all(n in expected and n not in movie_at for n in range(a,b+1))
        for n in range(a,b+1):
            movie_at[n]=(a,b,path)
    assert set(movie_at)==expected
    timeline=[]
    for a,b in sorted({(a,b) for a,b,_ in movie_at.values()},key=lambda r:AT[r[0]]):
        pos=AT[a]-1
        assert AT[b]-1==pos+b-a
        timeline.append((pos,AT[b],movie_at[a][2]))
    return timeline


def editing_plan():
    plan=[]
    current=0
    for start,end in sorted((AT[a]-1,AT[b]) for a,b in SHOTS):
        if start>current:
            plan.append((current,start,False))
        plan.append((start,end,True))
        current=end
    plan.append((current,FRAMES,False))
    return plan


def orig_range(a,b):
    if a>=CUT+INSERT:
        return a-INSERT,b-INSERT
    if b<=CUT:
        return a,b
    raise ValueError('The inserted shot has no preceding edition')


def mux(work,clips,audio,target,chapters,metadata_ref,title=None,audio_range=None):
    work.mkdir()
    listing=ed.worker.concat_file(work/'order.ffconcat',clips)
    chapter_file=ed.write_chapters(work/'chapters.ffmetadata',chapters)
    sound=['-c:a','copy'] if audio_range is None else [
        '-af',f'atrim=start_sample={audio_range[0]*2000}:end_sample={audio_range[1]*2000},asetpts=PTS-STARTPTS',
        '-c:a','aac','-ar','48000','-b:a','320k']
    metadata=bf.probe(metadata_ref,'-show_format')['format']['tags']
    ed.worker.ff('-f','concat','-safe',0,'-auto_convert',0,'-i',listing,'-i',audio,'-f','ffmetadata','-i',chapter_file,
        '-map','0:v:0','-map','1:a:0','-map_chapters',2,'-map_metadata','2','-c:v','copy',*sound,
        '-metadata','title='+(title or metadata['title']),'-metadata','comment='+metadata['comment'],
        '-metadata:s:v:0','language=mul','-metadata:s:a:0','language=zxx',
        '-video_track_timescale',12288,'-movie_timescale',48000,'-movflags','+faststart',target)


def make(work,films,timeline,plan,plates,chapters):
    grade=ed.real.camera_filter(work,ed.craft.KERNEL)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs=[pool.submit(bf.render_group,work/f'group-{a}',timeline,plates,a,b,grade,FRAMES) for a,b,rebuild in plan if rebuild]
        for future in jobs:
            future.result()
    audio=work/'master.m4a'
    ed.worker.ff('-i',MIX,'-map','0:a:0','-c:a','aac','-ar',48000,'-b:a','320k','-movie_timescale',48000,audio)
    for edition,name in ed.real.VIDEO.items():
        old=prior/name
        config=ed.worker.avc_configuration(old)
        keys=bf.video_keys(old)
        clips=[]
        for a,b,rebuild in plan:
            if rebuild:
                path=work/f'group-{a}'/f'{edition}.mp4'
                assert ed.worker.avc_configuration(path)==config
            else:
                start,end=orig_range(a,b)
                assert start in keys and (end in keys or end==FRAMES-INSERT)
                path=work/f'{edition}-{a}.mp4'
                ed.picture_excerpt(old,start+1,end,path)
            clips.append((path,b-a))
        mux(work/('mux-'+edition),clips,audio,films/name,chapters,old)
    a,b=CHAPTER_CLIP
    excerpt=work/'construction-pic.mp4'
    ed.picture_excerpt(films/ed.real.VIDEO['1080p'],a,b,excerpt)
    label=bf.EXCERPT_TITLES[ed.CHAPTER]
    ch=bf.clip_chapters([(a,b)],chapters,ed.CHAPTER)
    mux(work/'mux-construction',[(excerpt,b-a+1)],MIX,films/ed.CHAPTER,ch,prior/ed.CHAPTER,audio_range=(a-1,b))
    for name in (ed.WORKER,ed.STUDIES,ed.POSTER):
        os.link(prior/name,films/name)


def verify(work,films,timeline,plan,plates,regions,chapters,request):
    report={'frames':FRAMES,'fps':24,'source_sha256':request['source_sha256'],'job_id':request['job_id'],
            'rendered_frames':sum(b-a for a,b,changed in plan if changed),'native_ranges':SHOTS,'files':{},
            'mix_sha256':ed.real.digest(MIX),'artwork_manifest_sha256':ed.real.digest(ART)}
    pcm=ed.mix.read_pcm(MIX)
    oldpcm=ed.mix.read_pcm(ORIGINAL/MIX.name)
    assert np.array_equal(pcm[:CUT*2000],oldpcm[:CUT*2000]) and np.array_equal(pcm[(CUT+INSERT)*2000:],oldpcm[CUT*2000:])
    combo=ed.worker.concat_file(work/'native-test.ffconcat',[(p,b-a) for a,b,p in timeline])
    import subprocess
    gray=subprocess.check_output([*ed.real.FFMPEG,'-threads','4','-f','concat','-safe','0','-i',str(combo),
         '-an','-vf','settb=1/24,setpts=N,scale=160:90:flags=area','-r','24','-pix_fmt','gray','-c:v','rawvideo','-f','rawvideo','-'])
    native_gray=np.frombuffer(gray,'uint8').reshape(-1,90,160)
    assert len(native_gray)==report['rendered_frames'] and np.min(native_gray.std(axis=(1,2)))>2
    for edition,name in ed.real.VIDEO.items():
        movie=films/name
        size=bf.EDITIONS[edition]
        ed.rise.video_format(movie,size,FRAMES)
        ed.rise.audio_format(movie,FRAMES)
        assert bf.navigation(movie)==chapters and ed.rise.comment(movie)==ed.rise.comment(prior/name)
        packets=ed.worker.packet_digests(movie)
        old_packets=ed.worker.packet_digests(prior/name)
        final_gray=ed.real.moving_gray(movie)
        assert len(final_gray)==len(packets)==FRAMES
        fresh=np.concatenate([final_gray[a:b] for a,b,changed in plan if changed])
        assert len(fresh)==len(native_gray)
        min_corr=1
        for raw,new in zip(native_gray,fresh):
            corr=np.corrcoef(raw[:62].ravel(),new[:62].ravel())[0,1]
            if not np.isfinite(corr) or corr<.94:
                raise ValueError(f'Incorrect native frame at {edition}: correlation {corr}')
            min_corr=min(min_corr,corr)
        for a,b,rebuild in plan:
            if rebuild:continue
            start,end=orig_range(a,b)
            for old,new in zip(old_packets[start:end],packets[a:b],strict=True):
                offset=(a-start)*512
                assert (new['pts']-offset,new['dts']-offset,new['data_hash'])==(old['pts'],old['dts'],old['data_hash'])
        corr=ed.rise.channel_correlation(pcm,ed.rise.waveform(movie)[:len(pcm)])
        assert min(corr)>.99
        supers=bf.verify_titles(movie,size,plates,regions,FRAMES)
        report['files'][name]=dict(sha256=ed.real.digest(movie),size=list(size),frames=FRAMES,chapters=len(chapters),
            stereo_correlation=corr,source_correlation=float(min_corr),unchanged_video_packets=FRAMES-len(fresh),titles=supers)
    hd=ed.worker.frame_digests(films/ed.real.VIDEO['1080p'])
    old_picks={ed.CHAPTER:[CHAPTER_CLIP],ed.WORKER:[(AT[481],AT[570])],ed.STUDIES:[(AT[a],AT[b]) for a,b in ed.PICKUPS]}
    for name,ranges in old_picks.items():
        target=films/name
        expect=[s for a,b in ranges for s in hd[a-1:b]]
        ed.rise.video_format(target,HD,len(expect))
        ed.rise.audio_format(target,len(expect))
        assert ed.worker.frame_digests(target)==expect
        assert bf.navigation(target)==bf.clip_chapters(ranges,chapters,name)
        parts=np.concatenate([pcm[(a-1)*2000:b*2000] for a,b in ranges])
        corr=ed.rise.channel_correlation(parts,ed.rise.waveform(target)[:len(parts)])
        assert min(corr)>.98
        report['files'][name]=dict(sha256=ed.real.digest(target),size=list(HD),frames=len(expect),matches_hd=True,stereo_correlation=corr)
    assert ed.real.digest(films/ed.POSTER)==orig['film/'+ed.POSTER]
    return report


def main():
    request=json.loads(request_path.read_text())
    timeline=sources(request)
    plates,regions,manifest=read_plates()
    plan=editing_plan()
    chapters=[(AT[a]-1,AT[b],ko+' | '+manifest['chapters'][ko]) for a,b,ko in REEL]
    for name,sha in orig.items():
        if name.startswith('film/'):
            assert ed.real.digest(ORIGINAL/name)==sha
    with tempfile.TemporaryDirectory(dir=stage,prefix='print-') as temp:
        work=Path(temp)
        films=work/'film'
        films.mkdir()
        make(work,films,timeline,plan,plates,chapters)
        report=verify(work,films,timeline,plan,plates,regions,chapters,request)
        (work/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
        (stage/'film').mkdir(exist_ok=True)
        for f in films.iterdir():
            os.replace(f,stage/'film'/f.name)
        os.replace(work/'verification.json',stage/'verification.json')
    print('Ascent picture, audio, chapters and excerpts verified.',flush=True)


if __name__=='__main__':
    main()
