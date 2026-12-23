"""Build the bilingual title sheet and eight seconds of stereo location sound."""
import hashlib
import json
import os
import tempfile
import wave

import numpy as np
import bilingual_titles as ty
from ascent_edit import ART, AT, CUT, FRAMES, INSERT, MIX, NEW_CHAPTERS, ORIGINAL, ROOT
from bilingual_sequence import ART as OLD_ART, digest
from extended_sound import RATE, SPF, TAU, noise, place
from rise_audio import read_pcm


def artwork():
    old = json.loads(OLD_ART.read_text())
    ART.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ART.parent) as temp:
        from pathlib import Path
        work = Path(temp)
        plates = []
        def print_cue(first,last,date,ko,en,enter=5,leave=5):
            c = ty.Caption(first,last,date,ko,en)
            lines = ty._caption_lines(c)
            x,y,image,regions = ty._letterpress(lines)
            name = f'plate-{first:04d}.png'
            image.save(work/name)
            plates.append(dict(first=first,last=last,fade_in=enter,fade_out=leave,x=x,y=y,width=image.width,height=image.height,
                               label=' / '.join(line.text for line in lines),file=name,sha256=digest(work/name),regions=regions,role='caption'))
        for row in old['plates']:
            first = row['first']
            if first == 1187:
                print_cue(first+INSERT,row['last']+INSERT,'2015.03.24','중앙 코어 100층 도달','The concrete core reaches the 100th floor',7,7)
                continue
            row = dict(row)
            row['role'] = {2337:'credits',2414:'closing'}.get(first,'caption')
            if first > CUT:
                row['first'] += INSERT
                row['last'] += INSERT
            name = f"plate-{row['first']:04d}.png"
            prior = OLD_ART.parent/row['file']
            if digest(prior) != row['sha256']:
                raise ValueError(f'Changed original art: {prior}')
            os.link(prior,work/name)
            row['file'] = name
            plates.append(row)
        print_cue(AT[2012],AT[2093],'','35층 트러스 데크','Truss deck on the 35th floor')
        print_cue(AT[2790],AT[2841],'','35층 작업 바닥','Work deck on the 35th floor')
        print_cue(AT[2863],AT[2919],'2014.04.30','71층 · 높이 305m','71st floor · 305 m')
        chapters = dict(old['chapters'])
        del chapters['바닥판과 100층']
        chapters.update(NEW_CHAPTERS)
        data = {**old,'frames':FRAMES,'chapters':chapters,'plates':sorted(plates,key=lambda r:r['first']),
                'fade_to_black':[v+INSERT for v in old['fade_to_black']]}
        for row in plates:
            (work/row['file']).replace(ART.parent/row['file'])
        for target in (ART, ART.with_name('film.json')):
            sheet = data if target == ART else {
                **data, 'plates': [plate for plate in data['plates'] if plate['role'] != 'credits']
            }
            manifest = work/target.name
            manifest.write_text(json.dumps(sheet,ensure_ascii=False,indent=2)+'\n')
            manifest.replace(target)


def sound():
    name = MIX.name
    old = read_pcm(ORIGINAL/name)
    if len(old) != (FRAMES-INSERT)*SPF:
        raise ValueError('Unexpected previous film length')
    cut = CUT*SPF
    n = INSERT*SPF
    t = np.arange(n)/RATE
    bed = np.zeros((n,2),np.float32)
    rng = np.random.default_rng(20150324)
    for pan,phase in ((-.82,.2),(.80,2.3)):
        gust = .8+.14*np.sin(.92*t+phase)+.06*np.cos(2.07*t-phase)
        place(bed,0,.014*gust*noise(n,80,1200,rng),pan)
        place(bed,0,.0087*gust*noise(n,42,240,rng),pan)
    for i,hz in enumerate((55.,82.4069,110.,164.8138)):
        swell = .8+.16*np.cos((t-3.7)*.61)+.04*np.cos(t*.91+i)
        place(bed,0,.005* swell*np.sin(TAU*hz*t+.10*np.sin(t*.77+i))/(1+i*.48),-.53+i*.34)
    # Crossfades are entirely within the added shot. Existing production audio
    # resumes sample-accurately when the camera returns to the working floors.
    for incoming in (True,False):
        length = round((.42 if incoming else .48)*RATE)
        w = (np.sin(np.linspace(0,np.pi/2,length))**2)[:,None]
        if incoming:
            bed[:length] = old[cut-length:cut][::-1].astype('float32')/32768*(1-w) + bed[:length]*w
        else:
            bed[-length:] = bed[-length:]*(1-w) + old[cut:cut+length][::-1].astype('float32')/32768*w
    assert np.max(np.abs(bed)) < .96
    result = np.concatenate((old[:cut],np.rint(bed*32768).astype('<i2'),old[cut:]))
    assert len(result)==FRAMES*SPF
    MIX.parent.mkdir(parents=True,exist_ok=True)
    tmp = MIX.with_suffix('.tmp')
    with wave.open(str(tmp),'wb') as out:
        out.setparams((2,2,RATE,0,'NONE','not compressed'))
        out.writeframes(result.tobytes())
    os.replace(tmp,MIX)
    decoded = read_pcm(MIX)
    assert np.array_equal(decoded[:cut],old[:cut]) and np.array_equal(decoded[cut+n:],old[cut:])
    (MIX.parent/'mix.json').write_text(json.dumps(dict(fps=24,frames=FRAMES,inserted_frames=INSERT,insert_after=CUT,
          sha256=digest(MIX),source=digest(ORIGINAL/name),peak_insert=float(np.abs(bed).max())),indent=2)+'\n')


if __name__=='__main__':
    artwork()
    sound()
