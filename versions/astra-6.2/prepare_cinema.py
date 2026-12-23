"""Prepare native Cycles segments for the film editor without re-encoding them."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

def info(path):
    cmd=['ffprobe','-v','error','-select_streams','v:0','-show_entries',
         'stream=width,height,r_frame_rate,nb_frames','-of','json',str(path)]
    video=json.loads(subprocess.check_output(cmd))['streams'][0]
    return video['width'],video['height'],video['r_frame_rate'],int(video['nb_frames'])


def prepare(sources,main,additional):
    names=re.compile(r'clip-(\d{4})-(\d{4})\.mp4')
    ranges=[]
    for src in sources.rglob('clip-*.mp4'):
        match=names.fullmatch(src.name)
        if match:ranges.append((int(match[1]),int(match[2]),src.resolve()))
    frame=1;size=None
    for a,b,path in sorted(ranges):
        w,h,rate,count=info(path)
        if not size:size=(w,h)
        if a!=frame or b<a or count!=b-a+1 or size!=(w,h) or rate!='24/1':
            raise ValueError(f'Invalid camera range {a}–{b} at {path}')
        frame=b+1
    if frame!=1585:raise ValueError(f'Expected 1,584 native frames; next frame is {frame}')
    main.mkdir(parents=True,exist_ok=True);additional.mkdir(parents=True,exist_ok=True)
    pieces=((1,1152,None),(1153,1320,'foundation-film.mp4'),(1321,1488,'crown-film.mp4'),
            (1489,1584,'afterglow-film.mp4'))
    for start,end,title in pieces:
        selected=sorted((a,b,p) for a,b,p in ranges if start<=a<=end)
        if not selected or selected[0][0]!=start or selected[-1][1]!=end:
            raise ValueError('A render spans a camera edit point')
        if title is None:
            expected={p.name for _,_,p in selected}
            extras={p.name for p in main.glob('clip-*.mp4')}-expected
            if extras:raise ValueError(f'Old overlapping camera ranges in {main}: {sorted(extras)}')
            for _,_,p in selected:
                dest=main/p.name
                if dest.exists() and os.path.samefile(p,dest):continue
                staged=dest.with_suffix('.joining')
                staged.unlink(missing_ok=True);os.link(p,staged);os.replace(staged,dest)
            continue
        with tempfile.TemporaryDirectory(dir=additional) as tmp:
            tmp=Path(tmp);out=tmp/title
            entries=[]
            for a,b,p in selected:
                escaped=p.as_posix().replace("'","'\\''")
                entries.extend((f"file '{escaped}'",f"duration {(b-a+1)/24:.9f}"))
            listing=tmp/'clips.ffconcat'
            listing.write_text('ffconcat version 1.0\n'+'\n'.join(entries)+'\n')
            subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-xerror','-f','concat','-safe','0',
                            '-i',str(listing),'-map','0:v:0','-c:v','copy','-an','-video_track_timescale',
                            '24000','-movflags','+faststart',str(out)],check=True)
            if info(out)!=(*size,'24/1',end-start+1):raise ValueError(f'Incomplete pickup: {title}')
            os.replace(out,additional/title)
    print(f'{len(ranges)} camera segments · {size[0]}x{size[1]} · 1584 native frames')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sources',type=Path)
    parser.add_argument('--main',type=Path,default=Path('build/cinematic-main'))
    parser.add_argument('--additional',type=Path,default=Path('build/cinematic-inserts'))
    args=parser.parse_args()
    prepare(args.sources,args.main,args.additional)
