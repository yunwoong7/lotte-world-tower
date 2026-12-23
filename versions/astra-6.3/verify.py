from finish import *
import shutil
def audio(p):
    return hashlib.sha256(sp.check_output(['ffmpeg','-v','error','-i',p,'-map','0:a','-c:a','copy','-f','adts','-'])).hexdigest()
def check(label,w):
    p=stage/f'Jamsil - {label}.mp4'
    info=probe(p)
    v,a=info['streams'][:2]
    assert [v['width'],v['height'],v['avg_frame_rate'],int(v['nb_frames']),v['color_space']]==[w,w*9//16,'24/1',2184,'bt709']
    assert [a['channels'],int(a['sample_rate']),float(a['duration']),float(v['duration'])]==[2,48000,91,91]
    assert audio(p)==audio(work/'track.m4a')
    assert len(info['chapters'])==20
    for c,t,u,title in zip(info['chapters'],cuts,cuts[1:],chapters):
        assert (float(c['start_time']),float(c['end_time']),c['tags']['title'])==(t,u,title)
    raw=sp.check_output(['ffmpeg','-v','error','-xerror','-i',p,'-map','0:v','-vf','scale=96:54,format=gray','-fps_mode','passthrough','-f','rawvideo','-','-map','0:a','-f','null',os.devnull])
    n=96*54
    assert len(raw)==2184*n
    prev=bytes(n)
    with open(work/f'levels-{label}.csv','w') as f:
        print('frame,mean,delta',file=f)
        for i in range(2184):
            x=raw[i*n:(i+1)*n];mean=sum(x)/n
            diff=sum(abs(y-z) for y,z in zip(x,prev))/n
            print(i+1,round(mean,3),round(diff,3),sep=',',file=f)
            if 17<=i<2154:assert 4<mean<250,(i,mean)
            if i in (0,2183):assert mean<3,mean
            prev=x
    return {'file':p.name,'sha256':sha(p),'width':w,'height':v['height'],'decoded':len(raw)//n,'audio':audio(p)}
if __name__=='__main__':
    results=[check('1080p',1920),check('4K',3840)]
    for r in results:
        target=film/r['file']
        os.replace(stage/r['file'],target)
        assert sha(target)==r['sha256']
    Path('verification.json').write_text(json.dumps(dict(seconds=91,fps=24,channels=2,sample_rate=48000,chapters=20,outputs=results),indent=2))
    print('Verified both masters')
