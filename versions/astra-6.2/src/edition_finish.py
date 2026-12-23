"""Conform 2,136 new native frames to the approved documentary opening.

python src/edition_audio.py
python src/edition_finish.py stage --wait
python src/edition_finish.py stage --overrides build/edition-refined-render-request.json --wait
python src/edition_finish.py publish --overrides build/edition-refined-render-request.json
"""
import argparse
import ast
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile
import time
import wave

import numpy as np
from PIL import Image

import edition_audio as mix
import rise_finish as rise

real=rise.real
finish=real.finish
worker=rise.worker
craft=rise.craft
ROOT=real.ROOT
BUILD=ROOT/"build"
FILM=ROOT/"film"
BACKUP=mix.BACKUP
MANIFEST=BUILD/"edition-render-request.json"
NATIVE=BUILD/"edition-native"
STAGE=BUILD/"edition-staged"
REFINED_NATIVE=BUILD/"edition-refined-native"
REFINED_STAGE=BUILD/"edition-refined-staged"
OPENING=368
TOTAL=mix.FRAMES
CHAPTER=rise.VIEW
WORKER=worker.REVIEW
EXCERPTS={CHAPTER:(369,1280),WORKER:(1281,1370)}
POSTER="opening-eve.jpg"
POSTER_NATIVE_FRAME=1090
PICKUPS=((2353,2496),(2497,2640),(2641,2784))
PICKUP_DIR=BUILD/"edition-review/three-pickups"
STUDIES="Seoul 555 - Material Studies.mp4"
TITLE_CARDS=(*rise.TITLES,*[c for c in finish.LOWER_THIRDS if c[0]>=481])


def edit_order():
    # Read the actual Blender edit definition without loading Blender or executing its scene builder.
    tree=ast.parse((ROOT/"src/edition_sequence.py").read_text())
    node=next(t for t in tree.body if isinstance(t,ast.Assign) and any(getattr(k,"id","")=="REEL" for k in t.targets))
    return ast.literal_eval(node.value)


REEL=edit_order()
PROGRAM=[f for a,b,name in REEL for f in range(a,b+1)]
if len(PROGRAM)!=TOTAL or len(set(PROGRAM))!=TOTAL:
    raise ValueError("The VSE edit is not a one-to-one native frame map")
PROGRAM_AT={f:i+1 for i,f in enumerate(PROGRAM)}
PICKUP_PROGRAM=[(PROGRAM_AT[a],PROGRAM_AT[b]) for a,b in PICKUPS]
EXCERPT_KEYS={f-OPENING for a,b in (*EXCERPTS.values(),*PICKUP_PROGRAM) for f in (a-1,b)}


def release_files():
    prev=rise.load_json(BUILD/"rise-staged/verification.json")
    previous_poster=rise.load_json(BUILD/"craft-delivery-check.json")["poster_sha256"]
    files={mix.NAME:prev["audio_reference_sha256"],"Seoul 555.blend":prev["source_sha256"],POSTER:previous_poster}
    for entry in (*prev["files"].values(),prev["chapter"],prev["existing_107F"]):
        files[entry["file"]]=entry["sha256"]
    return files


def backup():
    BACKUP.mkdir(exist_ok=True)
    for name,sha in release_files().items():
        locked=BACKUP/name
        if not locked.exists():
            current=(FILM if name.endswith((".mp4",".jpg")) else ROOT)/name
            if real.digest(current)!=sha:raise ValueError(f"Expected the approved file {current}")
            os.link(current,locked)
        if real.digest(locked)!=sha:raise ValueError(f"Changed backup of {name}")


def refined_indices(request,override):
    if override is None:return set()
    if override["parent_job_id"]!=request["job_id"]:
        raise ValueError("The refinement belongs to a different base render")
    indices=override["indices"]
    selected=set(indices)
    if not selected or len(selected)!=len(indices) or not selected<=set(range(len(request["ranges"]))):
        raise ValueError("Invalid or duplicated refinement range indices")
    ranges=[request["ranges"][i] for i in indices]
    if "ranges" in override and override["ranges"] not in (ranges,request["ranges"]):
        raise ValueError("Refinement boundaries differ from the base edit")
    for field in ("size","samples","min_samples","threshold","max_bounces","prefilter"):
        if field in override and override[field]!=request[field]:
            raise ValueError(f"Refinement changed the render setting {field}")
    if real.digest(ROOT/override["source"])!=override["source_sha256"]:
        raise ValueError("The refined Blender file changed after submission")
    return selected


def native_ranges(request,override=None):
    required=set(PROGRAM[OPENING:])
    if (request["native_frames"],request["programme_frames"],request["locked_opening_frames"],request["size"])!=(
            len(required),TOTAL,OPENING,[3840,2160]):
        raise ValueError("The render request does not match the released edit")
    if real.digest(ROOT/request["source"])!=request["source_sha256"]:
        raise ValueError("The packed Blender file changed after render submission")
    selected=refined_indices(request,override)
    settings={"max_samples":request["samples"],
              "min_samples":request["min_samples"],"max_bounces":request["max_bounces"],
              "denoise_prefilter":request["prefilter"],"resolution":request["size"]}
    found={}
    base_files=set();replacement_files=set()
    for i,(a,b) in enumerate(request["ranges"]):
        filename=Path(str(i))/f"clip-{a:04d}-{b:04d}.mp4"
        movie=NATIVE/filename;base_files.add(movie)
        source_hash=request["source_sha256"]
        if i in selected:
            movie=REFINED_NATIVE/filename;replacement_files.add(movie)
            source_hash=override["source_sha256"]
        timing=rise.load_json(movie.parent/f"timing-{i:03d}.json")
        if timing.get("source_sha256")!=source_hash or timing.get("index")!=i:
            raise ValueError(f"Incorrect source identity for {movie}")
        if any(timing.get(k)!=value for k,value in settings.items()) or not math.isclose(
                timing["noise_threshold"],request["threshold"],rel_tol=0,abs_tol=1.e-7):
            raise ValueError(f"Blender source or Cycles settings differ at {movie}")
        if len(timing["frames"])!=1:raise ValueError(f"Ambiguous native range at {movie}")
        detail=timing["frames"][0]
        if (detail["first"],detail["last"],detail["frames"],timing["resolution"])!=(a,b,b-a+1,[3840,2160]):
            raise ValueError(f"Unexpected source render metadata at {movie}")
        rise.video_format(movie,(3840,2160),b-a+1)
        if set(found).intersection(range(a,b+1)):raise ValueError(f"Duplicated source {a}")
        for f in range(a,b+1):found[f]=(a,b,movie)
    if set(found)!=required or set(NATIVE.rglob("clip-*.mp4"))!=base_files:
        raise ValueError("The native manifest does not exactly cover the unlocked 2,136 pictures")
    if selected and set(REFINED_NATIVE.rglob("clip-*.mp4"))!=replacement_files:
        raise ValueError("The replacement directory does not match the selected refinement ranges")
    listing=[]
    for a,b,_ in REEL:
        if PROGRAM_AT[a]<=OPENING:continue
        nodes=[]
        i=a
        while i<=b:
            start,end,movie=found[i]
            if start!=i or end>b:
                raise ValueError(f"The native clip at {i} crosses an editorial boundary")
            nodes.append((movie,end-start+1))
            i=end+1
        listing.extend(nodes)
    return listing


def native_pixels(clips):
    with ThreadPoolExecutor(max_workers=4) as pool:
        frames=list(pool.map(real.moving_gray,(p for p,_ in clips)))
    for decoded,(p,n) in zip(frames,clips,strict=True):
        if len(decoded)!=n:raise ValueError(f"Incomplete decoded input {p}")
        maxima=decoded.max(axis=(1,2))
        averages=decoded.mean(axis=(1,2))
        deviations=decoded.std(axis=(1,2))
        bad=np.flatnonzero((maxima<3)|(averages<1.3)|(deviations<.45))
        if len(bad):
            first=int(p.stem.split("-")[1])
            raise ValueError(f"Dark or blank native picture at {p}, native frames {list(map(int,first+bad))}")
    reference=np.concatenate(frames)
    if len(reference)!=TOTAL-OPENING:raise ValueError("Wrong native volume in the edit")
    return reference


def corrected_cut_motion(request,override,reference):
    check={}
    for f in (484,589,621):
        original=[];affected=False
        for number in (f-1,f):
            index=next(i for i,(a,b) in enumerate(request["ranges"]) if a<=number<=b)
            a,b=request["ranges"][index]
            affected=affected or index in override["indices"]
            path=NATIVE/str(index)/f"clip-{a:04d}-{b:04d}.mp4"
            original.append(real.moving_gray(path)[number-a])
        if not affected:continue
        position=PROGRAM_AT[f]-OPENING-1
        repaired=reference[position-1:position+1]
        values={}
        for label,(prior,current) in (("base",original),("refined",repaired)):
            delta=np.abs(current.astype(np.int16)-prior)
            values[label]={"mean_luma_step":round(float(delta.mean()),4),"fraction_over_32":round(float((delta>32).mean()),5)}
        if values["refined"]["mean_luma_step"]>=values["base"]["mean_luma_step"] or (
                values["refined"]["fraction_over_32"]>=values["base"]["fraction_over_32"]):
            raise ValueError(f"The background visibility discontinuity remains at native frame {f}")
        check[str(PROGRAM_AT[f])]={"native_frame":f,**values}
    return check


def picture_plates():
    cards=[]
    for a,b,date,label in TITLE_CARDS:
        cards.append((PROGRAM_AT[a],PROGRAM_AT[b],7,7,161,1868,date+" "+label,finish.typeset(3840,2160,date,label)))
    coda=PROGRAM_AT[1489]
    cards.append((coda+5,TOTAL,12,0,161,1715,"서울, 555미터 / 2017.04.03",finish.typeset(3840,2160)))
    cards.append((coda+18,TOTAL,10,0,2154,2026,"Location credits",real.closing_credits(3840,2160,craft.PHOTO_CREDIT)))
    return cards


def native_tails(work,clips):
    listing=worker.concat_file(work/"camera.ffconcat",clips)
    args=["-filter_complex_threads","3","-threads","2","-f","concat","-safe","0","-i",listing]
    graph=[f"[0:v]settb=1/24,setpts=N,setsar=1,{real.camera_filter(work,craft.KERNEL)}[s0]"]
    for i,(a,b,fade_in,fade_out,x,y,_,plate) in enumerate(picture_plates(),1):
        image=work/f"title-{i}.png";plate.save(image)
        length=b-a+1
        args.extend(["-threads","1","-loop","1","-framerate","24","-t",f"{length/24:.9f}","-i",image])
        render=f"[{i}:v]format=rgba"
        if fade_in:render+=f",fade=t=in:s=0:n={fade_in}:alpha=1"
        if fade_out:render+=f",fade=t=out:s={length-1-fade_out}:n={fade_out}:alpha=1"
        graph.append(render+f",scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuva420p,"
                       f"settb=1/24,setpts=PTS+{a-OPENING-1}[card{i}]")
        graph.append(f"[s{i-1}][card{i}]overlay=x={x}:y={y}:eof_action=pass:repeatlast=0[s{i}]")
    n=TOTAL-OPENING
    graph.append(f"[s{i}]fade=t=out:s={n-37}:n=36,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709[vid]")
    # Each excerpt has an IDR at its first frame and directly beyond its last frame.
    key=",".join(f"{f/24:.9f}" for f in sorted(EXCERPT_KEYS))
    for ed in real.VIDEO:
        dst=work/f"tail-{ed}.mp4"
        if ed=="4K":
            inputs=[*args,"-filter_complex",";".join(graph),"-map","[vid]"]
            crf=16
        else:
            inputs=["-threads","4","-i",work/"tail-4K.mp4","-map","0:v:0","-vf",
                    "scale=1920:1080:flags=lanczos,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709"]
            crf=19
        worker.ff(*inputs,"-an","-r","24","-frames:v",n,"-c:v","libx264","-threads","6","-preset","slow","-crf",crf,
                  "-force_key_frames",key,"-pix_fmt","yuv420p",*finish.COLOR,"-video_track_timescale",12288,"-movflags","+faststart",dst)
        print(f"Encoded {ed} tail, {n} frames.",flush=True)


def keyframes(path):
    cmd=["ffprobe","-v","error","-select_streams","v:0","-skip_frame","nokey","-show_frames",
         "-show_entries","frame=pts_time","-of","json",str(path)]
    return {round(float(r["pts_time"])*24) for r in json.loads(subprocess.check_output(cmd))["frames"] if "pts_time" in r}


def write_chapters(path,chapters):
    lines=[";FFMETADATA1"]
    for first,end,title in chapters:
        lines.extend(("[CHAPTER]","TIMEBASE=1/24",f"START={first}",f"END={end}",f"title={title}"))
    path.write_text("\n".join(lines)+"\n",encoding="utf-8")
    return path


def check_chapters(movie):
    info=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_chapters","-of","json",str(movie)]))
    chapters=[]
    for row in info["chapters"]:
        frame_time=24*Fraction(row["time_base"])
        chapters.append((round(int(row["start"])*frame_time),round(int(row["end"])*frame_time),row["tags"]["title"]))
    if chapters!=[(PROGRAM_AT[a]-1,PROGRAM_AT[b],name) for a,b,name in REEL]:
        raise ValueError(f"Incorrect navigation chapter timing in {movie}")
    return len(chapters)


def full_program(ed,work,aac,out):
    name=real.VIDEO[ed]; old=BACKUP/name; tail=work/f"tail-{ed}.mp4"
    if OPENING not in keyframes(old) or EXCERPT_KEYS-keyframes(tail):
        raise ValueError(f"Required independent keyframes are missing in {ed}")
    if worker.avc_configuration(old)!=worker.avc_configuration(tail):
        raise ValueError(f"AVC configuration changed in {ed}")
    prefix=work/f"opening-{ed}.mp4"
    worker.ff("-i",old,"-map","0:v:0","-an","-c:v","copy","-frames:v",OPENING,
              "-video_track_timescale",12288,"-movflags","+faststart",prefix)
    order=worker.concat_file(work/f"full-{ed}.ffconcat",[(prefix,OPENING),(tail,TOTAL-OPENING)])
    chapters=write_chapters(work/"chapters.ffmetadata",[(PROGRAM_AT[a]-1,PROGRAM_AT[b],title) for a,b,title in REEL])
    worker.ff("-f","concat","-safe","0","-auto_convert","0","-i",order,"-i",aac,"-i",old,
              "-f","ffmetadata","-i",chapters,"-map","0:v:0","-map","1:a:0","-map_metadata","2","-map_chapters","3",
              "-c","copy","-video_track_timescale",12288,"-movie_timescale",48000,"-movflags","+faststart",out)


def validate_opening(old,final,yuv):
    # Decode only the 368 locked frames from the former release; all new output video is decoded separately.
    raw=subprocess.check_output([*real.FFMPEG,"-threads","4","-i",str(old),"-an","-map","0:v:0","-frames:v",str(OPENING),
                                 "-f","framemd5","-hash","md5","-"])
    old_yuv=[row.rsplit(b",",1)[1].strip() for row in raw.splitlines() if row and not row.startswith(b"#")]
    if yuv[:OPENING]!=old_yuv:raise ValueError("Opening decoded pixels changed")
    a,b=worker.packet_digests(old)[:OPENING],worker.packet_digests(final)[:OPENING]
    if a!=b:raise ValueError("Opening compressed picture data or timestamps changed")
    return {"frames":len(old_yuv),"decoded_pixels_and_compressed_packets_equal":True,
            "sha256":hashlib.sha256(b"".join(old_yuv)).hexdigest()}


def validate_picture(picture,reference):
    done=real.moving_gray(picture)[OPENING:]
    if len(done)!=len(reference):raise ValueError(f"Frame count mismatch in {picture}")
    per_frame=[]
    absolute_error=[]
    for i,(original,graded) in enumerate(zip(reference,done,strict=True)):
        # Titles and credits occupy the lower quarter. Grade and final fade are deterministically measured
        # in a region that remains unobscured throughout all camera shots.
        a=original[:62].astype(np.float32).ravel()
        b=graded[:62].astype(np.float32).ravel()
        scale=min(1.,max(0.,(len(done)-i-1)/36))
        absolute_error.append(float(np.mean(np.abs(a*scale-b))))
        if scale>0.15 and np.std(a)>1:
            per_frame.append((i+1+OPENING,float(np.corrcoef(a,b)[0,1])))
    m=min(per_frame,key=lambda x:x[1]);highest=max(absolute_error)
    if not np.isfinite(m[1]) or m[1]<.91 or highest>9.0 or done[-1].max()>2:
        raise ValueError(f"Native/output image match failed at {m[0]}, r={m[1]}, error={highest}")
    movements=[]
    for a,b,name in REEL:
        p,q=PROGRAM_AT[a],PROGRAM_AT[b]
        if p<=OPENING:continue
        block=done[p-OPENING-1:q-OPENING]
        movement=int(np.any(block[:-1]!=block[1:],axis=(1,2)).sum())+1
        if movement<=1:raise ValueError(f"No visible motion in {name}")
        movements.append({"label":name,"native":[a,b],"program":[p,q],"distinct_consecutive_images":movement})
    return {"checked_native_frames":len(done),"minimum_source_correlation":round(m[1],6),"minimum_program_frame":m[0],
            "max_luma_error":round(highest,4),"reel":movements}


def supers(path,size):
    w,h=size
    result=[]
    for a,b,_,_,x,y,label,plate in picture_plates()[:-1]:
        f=(a+b)//2 if b!=TOTAL else PROGRAM_AT[1489]+41
        expected=Image.new("RGBA",(3840,2160))
        expected.alpha_composite(plate,(x,y))
        rgba=np.asarray(expected.resize(size,Image.Resampling.LANCZOS))
        image=real.read_luma(path,size,f)
        glyph=image[(rgba[:,:,0]>208)&(rgba[:,:,3]>213)]
        shadow=image[(rgba[:,:,0]<55)&(rgba[:,:,3]>145)]
        ink=float(np.median(glyph)); ink_edge=float(np.median(shadow))
        if min(len(glyph),len(shadow))<25 or ink-ink_edge<45:raise ValueError(f"Unreadable {label} in {path.name}")
        result.append({"text":label,"frame":f,"glyph_luma":ink,"shadow_luma":ink_edge})
    result.append({"frame":PROGRAM_AT[1489]+41,"credit_rows":real.closing_credit_check(path,size,PROGRAM_AT[1489]+41,craft.PHOTO_CREDIT)})
    return result


def full_sound(old,movie):
    previous=mix.read_pcm(BACKUP/mix.NAME)
    wav=mix.read_pcm(mix.OUTPUT)
    rendered=rise.waveform(movie)[:len(wav)]
    prev_audio=rise.waveform(old)[:len(previous)]
    if len(rendered)!=TOTAL*mix.SPF:raise ValueError("AAC decoder returned fewer samples than the movie timeline")
    bounds=(0,*mix.CUTS,2072)
    correlations=[]
    for i,(a,b) in enumerate(zip(bounds,bounds[1:])):
        old_slice=slice(a*mix.SPF,b*mix.SPF); new_slice=slice((a+i*144)*mix.SPF,(b+i*144)*mix.SPF)
        if not np.array_equal(previous[old_slice],wav[new_slice]):raise ValueError("Part of the locked PCM changed")
        correlations.append(rise.channel_correlation(prev_audio[old_slice],rendered[new_slice]))
    ref=rise.channel_correlation(wav,rendered)
    if min(min(c) for c in correlations+[ref])<.99:raise ValueError("Stereo mix or A/V alignment changed")
    return {"all_previous_pcm_samples_preserved":True,"locked_opening_samples_per_channel":OPENING*mix.SPF,
            "previous_section_aac_correlations":correlations,"whole_mix_correlation":ref,
            "aac_sha256":real.audio_hash(movie),"samples_per_channel":len(wav)}


def picture_excerpt(hd,a,b,video_only):
    worker.ff("-ss",f"{(a-1)/24:.9f}","-i",hd,"-map","0:v:0","-map_chapters","-1","-c:v","copy","-an","-frames:v",b-a+1,
              "-video_track_timescale",12288,video_only)


def review(name,a,b,work,hd,hd_yuv):
    first=a-1;length=b-a+1
    target=STAGE/"film"/name
    title="107층 작업대" if name==WORKER else "한 층이 자라는 과정"
    video_only=work/(name+".silent.mp4")
    picture_excerpt(hd,a,b,video_only)
    worker.ff("-i",video_only,"-i",mix.OUTPUT,"-map","0:v:0","-map","1:a:0",
              "-c:v","copy","-af",f"atrim=start_sample={first*mix.SPF}:end_sample={b*mix.SPF},asetpts=PTS-STARTPTS",
              "-c:a","aac","-b:a","256k","-ar",48000,"-map_metadata","-1",
              "-metadata","title=서울, 555미터 | "+title,"-metadata","comment="+rise.comment(hd),
              "-movie_timescale",48000,"-video_track_timescale",12288,"-movflags","+faststart",target)
    rise.video_format(target,(1920,1080),length);rise.audio_format(target,length)
    if worker.frame_digests(target)!=hd_yuv[first:b]:raise ValueError(f"Extract does not correspond to {name}")
    wav=mix.read_pcm(mix.OUTPUT)[first*mix.SPF:b*mix.SPF]
    decoded=rise.waveform(target)[:len(wav)]
    agreement=rise.channel_correlation(wav,decoded)
    if min(agreement)<.99 or rise.comment(target)!=rise.comment(hd):raise ValueError(f"Sound or metadata error in {name}")
    return {"file":name,"bytes":target.stat().st_size,"sha256":real.digest(target),"program":[a,b],
            "frames":length,"exact_hd_pictures":True,"reference_stereo_correlation":agreement}


def pickup_chapters(path):
    names={(a,b):name for a,b,name in REEL}
    return write_chapters(path,[(i*mix.INSERT_FRAMES,(i+1)*mix.INSERT_FRAMES,names[cut]) for i,cut in enumerate(PICKUPS)])


def release_studies(work,hd,hd_yuv):
    clips=[];reference=[]
    expected_pictures=[]
    audio=rise.waveform(hd)
    for i,(a,b) in enumerate(PICKUP_PROGRAM):
        video=work/f"material-{i}.mp4"
        picture_excerpt(hd,a,b,video)
        clips.append((video,b-a+1))
        reference.append(audio[(a-1)*mix.SPF:b*mix.SPF])
        expected_pictures.extend(hd_yuv[a-1:b])
    track=work/"material-stereo.wav"
    with wave.open(str(track),"wb") as file:
        file.setparams((2,2,mix.RATE,0,"NONE","not compressed"));file.writeframes(np.concatenate(reference).tobytes())
    target=STAGE/"film"/STUDIES
    worker.ff("-f","concat","-safe",0,"-auto_convert",0,"-i",worker.concat_file(work/"material.ffconcat",clips),
              "-i",track,"-f","ffmetadata","-i",pickup_chapters(work/"material.ffmetadata"),"-map","0:v:0","-map","1:a:0",
              "-map_chapters",2,"-c:v","copy","-c:a","aac","-b:a","320k","-ar",48000,"-video_track_timescale",12288,
              "-movie_timescale",48000,"-metadata","title=서울, 555미터 | 접합·강관·유리","-metadata","comment="+rise.comment(hd),
              "-movflags","+faststart",target)
    length=sum(n for _,n in clips)
    rise.video_format(target,(1920,1080),length);rise.audio_format(target,length)
    if worker.frame_digests(target)!=expected_pictures:raise ValueError("Material reel differs from the graded HD master")
    pcm=rise.waveform(target);samples=mix.INSERT_FRAMES*mix.SPF
    correlations=[rise.channel_correlation(sound,pcm[i*samples:(i+1)*samples]) for i,sound in enumerate(reference)]
    if min(min(pair) for pair in correlations)<.99 or rise.comment(target)!=rise.comment(hd):
        raise ValueError("Material reel differs from the HD soundtrack or metadata")
    return {"file":STUDIES,"bytes":target.stat().st_size,"sha256":real.digest(target),"program_ranges":PICKUP_PROGRAM,
            "frames":length,"exact_hd_pictures":True,"decoded_hd_stereo_correlations":correlations}


def stage(override=None):
    backup();request=rise.load_json(MANIFEST)
    raw=native_ranges(request,override); reference=native_pixels(raw)
    if len(mix.read_pcm(mix.OUTPUT))!=TOTAL*mix.SPF:raise ValueError("The packed audio is not the new edition")
    films=STAGE/"film";films.mkdir(parents=True,exist_ok=True)
    proof={"native_job":request["job_id"],"source_sha256":request["source_sha256"],"native_ranges":len(raw),
           "native_frames_with_visible_pictures":len(reference),"frames":TOTAL,"fps":24,
           "verified_render_profile":{k:request[k] for k in ("size","samples","min_samples","threshold","max_bounces","prefilter")},
           "mix_sha256":real.digest(mix.OUTPUT),"files":{},"excerpts":{}}
    if "updated_intervals" in request:proof["updated_intervals"]=request["updated_intervals"]
    if override:
        ranges=[request["ranges"][i] for i in override["indices"]]
        revised=sum(b-a+1 for a,b in ranges)
        proof["base_source_sha256"]=proof["source_sha256"]
        proof["source_sha256"]=override["source_sha256"]
        proof["refinement"]={"job_id":override["job_id"],"indices":override["indices"],"native_ranges":ranges,
                             "revised_frames":revised,"frames_from_base_render":len(reference)-revised,
                             "background_visibility_transitions":corrected_cut_motion(request,override,reference)}
    with tempfile.TemporaryDirectory(dir=STAGE) as folder:
        work=Path(folder);native_tails(work,raw)
        aac=work/"final.m4a"
        worker.ff("-i",mix.OUTPUT,"-map","0:a:0","-c:a","aac","-b:a","256k","-ar",48000,"-movie_timescale",48000,aac)
        for ed,name in real.VIDEO.items():
            print(f"Splicing and verifying {ed}.",flush=True)
            out=films/name; old=BACKUP/name
            size=(3840,2160) if ed=="4K" else (1920,1080)
            full_program(ed,work,aac,out)
            rise.video_format(out,size,TOTAL);rise.audio_format(out,TOTAL)
            if rise.comment(out)!=rise.comment(old):raise ValueError("Photograph attribution changed")
            yuv=worker.frame_digests(out)
            if len(yuv)!=TOTAL:raise ValueError("Decoded output length differs")
            proof["files"][ed]={"file":name,"frames":TOTAL,"bytes":out.stat().st_size,"sha256":real.digest(out),
                                "locked_opening":validate_opening(old,out,yuv),"source":validate_picture(out,reference),
                                "audio":full_sound(old,out),"supers":supers(out,size),"comment":rise.comment(out),
                                "navigation_chapters":check_chapters(out)}
            if ed=="1080p":
                for clip,(a,b) in EXCERPTS.items():proof["excerpts"][clip]=review(clip,a,b,work,out,yuv)
                proof["excerpts"][STUDIES]=release_studies(work,out,yuv)
                frame=PROGRAM_AT[POSTER_NATIVE_FRAME]
                poster=films/POSTER
                worker.ff("-ss",f"{(frame-1)/24:.9f}","-i",out,"-frames:v",1,"-map","0:v:0","-q:v",2,poster)
                with Image.open(poster) as still:
                    if still.size!=(1920,1080):raise ValueError("Incorrect film poster dimensions")
                proof["poster"]={"file":POSTER,"program_frame":frame,"sha256":real.digest(poster)}
    if len({v["audio"]["aac_sha256"] for v in proof["files"].values()})!=1:raise ValueError("Viewing masters have distinct sound")
    (STAGE/"verification.json").write_text(json.dumps(proof,indent=2,ensure_ascii=False)+"\n")
    print("Opening, native frames, titles, credits, masters and three excerpts verified.",flush=True)


def material_review(source):
    frames_per_cut=mix.INSERT_FRAMES
    clips=[]
    with tempfile.TemporaryDirectory(dir=source) as folder:
        work=Path(folder)
        for i,(a,b) in enumerate(PICKUPS):
            path=source/f"clip-{a:04d}-{b:04d}.mp4"
            if path.is_file():
                v=finish.stream(finish.probe(path),"video")
            else:
                for frame in range(a,b+1):
                    if not (source/f"plate-{frame:04d}.png").is_file():
                        raise ValueError(f"Missing pickup footage at native frame {frame}")
                path=work/f"plates-{a}-{b}.mkv"
                worker.ff("-framerate",24,"-start_number",a,"-i",source/"plate-%04d.png","-frames:v",frames_per_cut,
                          "-vf","scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p",
                          "-c:v","ffv1","-color_range","tv","-colorspace","bt709","-color_trc","bt709","-color_primaries","bt709",path)
                v=finish.stream(finish.probe(path),"video")
            size=(v["width"],v["height"])
            if i==0:dimensions=size
            if dimensions!=size or v["avg_frame_rate"]!="24/1":raise ValueError(f"Camera format differs at {path}")
            clips.append((path,frames_per_cut))
        decoded=[real.moving_gray(path) for path,_ in clips]
        for (a,_),pics in zip(PICKUPS,decoded,strict=True):
            if len(pics)!=frames_per_cut or np.min(pics.std(axis=(1,2)))<.55:
                raise ValueError(f"Empty or incomplete pickup starting at native frame {a}")
        master=mix.read_pcm(mix.OUTPUT)
        selected=[master[(PROGRAM_AT[a]-1)*mix.SPF:PROGRAM_AT[b]*mix.SPF].copy() for a,b in PICKUPS]
        # De-click only the edges of each excerpt. All three actions retain their master timing.
        for pcm in selected:
            ramp=np.linspace(0,1,round(mix.RATE*.008))[:,None]
            pcm[:len(ramp)]=np.rint(pcm[:len(ramp)]*ramp).astype("<i2")
            pcm[-len(ramp):]=np.rint(pcm[-len(ramp):]*ramp[::-1]).astype("<i2")
        sound=np.concatenate(selected); track=work/"pickup.wav"
        with wave.open(str(track),"wb") as audio:
            audio.setparams((2,2,mix.RATE,0,"NONE","not compressed"));audio.writeframes(sound.tobytes())
        metadata=pickup_chapters(work/"chapters.ffmetadata")
        candidate=work/"review.mp4"
        length=frames_per_cut*len(clips)
        inputs=[];graph=[]
        for i,(path,_) in enumerate(clips):
            inputs.extend(("-threads",2,"-i",path))
            graph.append(f"[{i}:v]settb=1/24,setpts=N,setsar=1[shot{i}]")
        joined="".join(f"[shot{i}]" for i in range(len(clips)))
        graph.append(f"{joined}concat=n={len(clips)}:v=1:a=0,{real.camera_filter(work,craft.KERNEL)}[video]")
        worker.ff(*inputs,"-i",track,"-f","ffmetadata","-i",metadata,
                  "-filter_complex_threads",3,"-filter_complex",";".join(graph),"-map","[video]","-map",f"{len(clips)}:a:0",
                  "-map_chapters",len(clips)+1,"-r",24,
                  "-c:v","libx264","-threads",6,"-preset","slow","-crf",16,"-pix_fmt","yuv420p",*finish.COLOR,
                  "-force_key_frames","0,6,12","-video_track_timescale",12288,"-movie_timescale",48000,
                  "-c:a","aac","-b:a","256k","-metadata","title=서울, 555미터 | 접합·강관·유리",
                  "-metadata","comment="+rise.comment(BACKUP/real.VIDEO["1080p"]),"-movflags","+faststart",candidate)
        rise.video_format(candidate,dimensions,length);rise.audio_format(candidate,length)
        pics=real.moving_gray(candidate)
        agreement=rise.channel_correlation(sound,rise.waveform(candidate)[:len(sound)])
        matches=[float(np.corrcoef(x.ravel(),y.ravel())[0,1]) for x,y in zip(np.concatenate(decoded),pics,strict=True)]
        if not np.all(np.isfinite(matches)) or min(matches)<.97 or min(agreement)<.99:
            raise ValueError(f"Material reel image/sound conform failed: {min(matches)}, {agreement}")
        output=source/STUDIES
        candidate.replace(output)
        result={"file":output.name,"frames":length,"size":dimensions,"fps":24,"native_ranges":PICKUPS,
                "program_ranges":[[PROGRAM_AT[a],PROGRAM_AT[b]] for a,b in PICKUPS],"stereo_agreement":agreement,
                "minimum_source_correlation":round(min(matches),6),"sha256":real.digest(output)}
        (source/"review.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")
        print(json.dumps(result,ensure_ascii=False),flush=True)


def publish(override=None):
    proof=rise.load_json(STAGE/"verification.json")
    if override and (proof["source_sha256"],proof.get("refinement",{}).get("job_id"))!=(
            override["source_sha256"],override["job_id"]):
        raise ValueError("The verified stage belongs to a different refinement")
    expected=release_files()
    choices=[(STAGE/"film"/v["file"],FILM/v["file"],v["sha256"])
             for v in (*proof["files"].values(),*proof["excerpts"].values(),proof["poster"])]
    choices.append((mix.OUTPUT,real.MIX,proof["mix_sha256"]))
    pending=[]
    for src,dst,sha in choices:
        if real.digest(src)!=sha:raise ValueError(f"Changed staged file {src}")
        current=real.digest(dst) if dst.exists() else None
        if current==sha:continue
        if current!=expected.get(dst.name):raise ValueError(f"Changed pre-publication file {dst}")
        pending.append((src,dst))
    with tempfile.TemporaryDirectory(dir=STAGE) as folder:
        moved=[]
        try:
            for src,target in pending:
                tmp=Path(folder)/target.name
                os.link(src,tmp);os.replace(tmp,target);moved.append(target)
        except BaseException:
            for target in reversed(moved):
                if target.name not in expected:
                    target.unlink();continue
                tmp=Path(folder)/target.name; os.link(BACKUP/target.name,tmp);os.replace(tmp,target)
            raise


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("backup","stage","publish","review"));parser.add_argument("--wait",action="store_true")
    parser.add_argument("--pickups",type=Path,default=PICKUP_DIR)
    parser.add_argument("--overrides",type=Path,help="Use the selected native ranges and packed scene of a refinement request")
    op=parser.parse_args()
    if op.overrides:STAGE=REFINED_STAGE
    if op.action=="backup":backup()
    elif op.action=="publish":publish(rise.load_json(op.overrides) if op.overrides else None)
    elif op.action=="review":
        if op.wait:
            while not all((op.pickups/f"timing-{i:03d}.json").is_file() for i in range(len(PICKUPS))):time.sleep(4)
        material_review(op.pickups)
    else:
        if op.wait:
            while not MANIFEST.is_file():time.sleep(4)
            n=len(rise.load_json(MANIFEST)["ranges"])
            while len(list(NATIVE.rglob("timing-*.json")))<n:time.sleep(4)
            if op.overrides:
                while not op.overrides.is_file():time.sleep(4)
                ids=rise.load_json(op.overrides)["indices"]
                while not all((REFINED_NATIVE/str(i)/f"timing-{i:03d}.json").is_file() for i in ids):time.sleep(4)
        stage(rise.load_json(op.overrides) if op.overrides else None)
