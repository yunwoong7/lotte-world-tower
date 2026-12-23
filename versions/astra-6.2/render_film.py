"""Render each native cut locally and resume completed cuts.
python render_film.py build/segments --width 1920 --height 1080
"""
import argparse
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
CUTS=[(1,102),(103,200),(201,305),(306,378),(379,480),(481,570),
      (571,628),(629,690),(691,790),(791,900),(901,1008),(1009,1152),
      (1153,1320),(1321,1488),(1489,1584)]

def valid(path,count,w,h):
    if not path.is_file():return False
    r=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,r_frame_rate,nb_frames','-of','json',str(path)],text=True,capture_output=True)
    if r.returncode:return False
    v=json.loads(r.stdout)['streams'][0]
    return (v['width'],v['height'],v['r_frame_rate'],int(v.get('nb_frames',0)))==(w,h,'24/1',count)

def digest(path):
    with path.open('rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()

def render(folder,w,h,scale,only):
    out=folder.resolve();out.mkdir(exist_ok=True,parents=True)
    base=ROOT/'Seoul 555.blend'
    signature=digest(base)+digest(ROOT/'render.py')
    timings=[];t=time.time()
    for idx,(a,b) in enumerate(CUTS):
        if only and idx+1 not in only:continue
        limit=320 if w>=3840 else 96
        options={'output':str(out),'blend':str(base),'ranges':CUTS,'index':idx,'size':[w,h],
                 'samples':max(3,round(limit*scale)),'min_samples':24 if w>=3840 else 8,
                 'threshold':.016 if w>=3840 else .030,'prefilter':'ACCURATE'}
        tag=out/f'profile-{idx:02d}.txt';token=signature+json.dumps(options,sort_keys=True)
        dst=out/f'clip-{a:04d}-{b:04d}.mp4'
        if not (tag.is_file() and tag.read_text()==token and valid(dst,b-a+1,w,h)):
            with (out/f'cut-{idx:02d}.log').open('w') as log:
                subprocess.run(['blender','-b','--python-exit-code','1','-P',str(ROOT/'render.py')],cwd=ROOT,env={**os.environ,'SEOUL_RENDER':json.dumps(options)},stdout=log,stderr=log,check=True)
            if not valid(dst,b-a+1,w,h):raise RuntimeError(f'Incomplete cut {idx+1}')
            tag.write_text(token)
        timings.append(json.loads((out/f'timing-{idx:03d}.json').read_text()))
        (out/'render-report.json').write_text(json.dumps({'start_utc_unix':t,'elapsed_seconds':round(time.time()-t,2),'parts':timings},indent=2))
        print(f'{a}–{b} complete',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',type=Path);p.add_argument('--width',type=int,default=1920);p.add_argument('--height',type=int,default=1080);p.add_argument('--samples-factor',type=float,default=1.0);p.add_argument('--cuts',nargs='+',type=int)
    q=p.parse_args();render(q.folder,q.width,q.height,q.samples_factor,q.cuts)
