"""Conform recorded shots. No footage is read from earlier editions."""
from programme import *
import json,hashlib,subprocess as sp,sys
from concurrent.futures import ThreadPoolExecutor
stage=work/'staged'
stage.mkdir(exist_ok=True)
def sha(path):
    with open(path,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def probe(path):
    return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_chapters','-of','json',path]))
def clip(path,n):
    s=probe(path)['streams'][0]
    assert [s['width'],s['height'],s['r_frame_rate'],int(s['nb_frames']),s['time_base']]==[3840,2160,'24/1',n,'1/12288'],(path,s)
    assert (s['pix_fmt'],s['color_range'],s['color_space'])==('yuv420p','tv','bt709'),path
    return dict(file=str(path),frames=n,sha256=sha(path))
def inspect(i):
    k,j=divmod(i,12)
    folder,index='native',i
    for group,shots in [('day',[1,3,5,8,10,12,15,16]),('night',[0,17])]:
        if k in shots and (work/group).exists():folder,index=group,shots.index(k)*12+j
    d=work/folder/str(index)
    r=json.loads((d/'result.json').read_text());path=d/f'site{i:03}.mp4'
    assert r['exitCode']==0 and r['index']==index
    assert path.stat().st_size==next(f['bytes'] for f in r['files'] if f['name']==path.name)
    n=lengths[k]*2
    t=json.loads((d/f'render-{i:03}.json').read_text())
    assert t['device']=='GPU' and t['shot']==k and t['take']==i
    assert (t['start'],t['end'])==(j*n+1,j*n+n)
    assert t['samples']==(384 if k in (3,9,14) else 256)
    log=(d/'log.txt').read_text()
    frames=[int(a.rsplit(' ',1)[1]) for a in log.splitlines() if 'Video append frame' in a]
    assert frames==list(range(j*n+1,(j+1)*n+1)),(i,frames)
    gpu=next(a for a in log.splitlines() if 'Cycles on OPTIX' in a).split("'")[1]
    return dict(**clip(path,n),cycles=t,gpu=gpu,wall=r['seconds'])
def conform():
    sp.run(['shasum','-a','256','-c',work/'negative.sha256'],check=True)
    with ThreadPoolExecutor(5) as pool:records=list(pool.map(inspect,range(216)))
    assert sum(r['frames'] for r in records)==2040
    runs=[]
    for k in scenes:
        if k>1000:runs.append(clip(work/f'{k}.mp4',lengths[k]*24))
        else:runs.extend(records[k*12:(k+1)*12])
    assert sum(r['frames'] for r in runs)==2184
    (work/'cuts.json').write_text(json.dumps(runs,indent=1))
    (work/'negative.ffconcat').write_text('ffconcat version 1.0\n'+''.join("file '"+str(Path(r['file']).relative_to(work))+"'\n" for r in runs))
def encode(test=False):
    cmd=['ffmpeg','-y','-nostdin','-v','error','-xerror']
    sp.run(cmd+['-i',film/'Jamsil.wav','-c:a','aac','-b:a','320k','-movie_timescale','48000',work/'track.m4a'],check=True)
    meta=';FFMETADATA1\n'
    for a,b,n in zip(cuts,cuts[1:],chapters):
        meta+=f'[CHAPTER]\nTIMEBASE=1/48000\nSTART={a*48000}\nEND={b*48000}\ntitle={n}\n'
    (work/'chapters.ffmeta').write_text(meta)
    src=['-reinit_filter','0','-f','concat','-safe','0','-i',work/'negative.ffconcat'] if not test else ['-i',work/'2015.mp4']
    cmd+=['-stats_period','2','-progress',work/'encode.log']+src+['-i',work/'calendar.mov','-loop','1','-framerate','24','-t','6','-i',stills/'end.png','-i',work/'track.m4a','-f','ffmetadata','-i',work/'chapters.ffmeta']
    vf=('[0:v]settb=1/24,setpts=N,setsar=1,format=yuv420p,'
        'eq=brightness=.004:gamma=1.042:gamma_weight=.75:contrast=1.018:saturation=.96[v];'
        '[v][1:v]overlay=x=162:y=1856:format=yuv420:eof_action=pass[dated];'
        f'[2:v]format=yuva420p,fade=in:st=0:d=1:alpha=1,setpts=PTS+{0 if test else 85}/TB[title];'
        '[dated][title]overlay=x=266:y=610:format=yuv420:eof_action=pass,'
        f'fade=in:s=0:n=17,fade=out:s={114 if test else 2154}:n=29,split[uhd][full];'
        '[full]scale=1920:1080:flags=lanczos+accurate_rnd[hd]')
    cmd+=['-filter_complex',vf]
    for stream,label in [('uhd','4K'),('hd','1080p')]:
        cmd+=['-map',f'[{stream}]','-map','3:a:0','-map_metadata','4','-map_chapters','4',
              '-metadata','title=서울, 555미터 | 잠실 2010–2017','-metadata','album=Astra 6.3 · Jamsil',
              '-metadata','comment=Seoul • CG reconstruction. Views © Christophe95 (CC BY-SA 4.0), site © Mattun0211 (CC BY-SA 3.0), skyline © cloud.shepherd (CC BY 2.0), fireworks animated in Blender. Construction audio by Dsw4. Adaptations and film CC BY-SA 4.0. See CREDITS.md.',
              '-c:v','libx264','-preset','medium','-crf','15','-r','24','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','copy','-movie_timescale','48000','-movflags','+faststart']
        if test:cmd+=['-t','6']
        cmd+=[stage/(('short-' if test else 'Jamsil - ')+label+'.mp4')]
    sp.run(cmd,check=True)
if __name__=='__main__':
    test='test' in sys.argv
    if not test:conform()
    encode(test)
