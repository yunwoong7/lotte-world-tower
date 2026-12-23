"""Replace the documentary's three former growth cuts with a 32-second construction chapter.

python src/rise_audio.py
python src/rise_finish.py stage --wait
python src/rise_finish.py publish
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

import numpy as np
from PIL import Image

import craft_finish as craft
import rise_audio as sound
import worker_finish as worker

real = craft.real
finish = real.finish
ROOT = real.ROOT
BACKUP = sound.BACKUP
MANIFEST = ROOT/"build/rise-render-request.json"
NATIVE = ROOT/"build/rise-native"
STAGE = ROOT/"build/rise-staged"
PREV_PROOF = ROOT/"build/craft-staged/verification.json"
FILM = ROOT/"film"
VIEW = "Seoul 555 - Construction.mp4"
DELTA = sound.NEW_FRAMES - (sound.OLD_END-sound.PREFIX)
TOTAL = sound.PROGRAM
CHAPTER = [(1585,1668),(1669,1836),(1837,2004),(2005,2196),(2197,2352)]
# Native source frames, inclusive. At the return to a high view, the historical milestone
# is the same one already present in the preceding release.
TITLES = [(2259,2326,"2015.03.24","100층 도달")]


def load_json(path):
    return json.loads(path.read_text())


def comment(path):
    data=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_entries","format_tags=comment",
                                             "-of","json",str(path)]))
    return data["format"].get("tags",{}).get("comment","")


def backup():
    proof=load_json(PREV_PROOF)
    expected={real.MIX.name:proof["mix_sha256"], "Seoul 555.blend":proof["blend_sha256"]}
    expected.update({i["file"]:i["sha256"] for i in (*proof["files"].values(),proof["review"])})
    BACKUP.mkdir(exist_ok=True)
    for name,sha in expected.items():
        target=BACKUP/name
        if not target.exists():
            source=(FILM if name.endswith(".mp4") else ROOT)/name
            if real.digest(source)!=sha:
                raise ValueError(f"Incorrect locked source at {source}")
            os.link(source,target)
        if real.digest(target)!=sha:
            raise ValueError(f"Corrupt or overwritten backup at {target}")


def sources(request):
    paths=[]
    expected=sound.FIRST
    for i,(a,b) in enumerate(request["ranges"]):
        if a!=expected or b<a:
            raise ValueError(f"Missing or overlapping source before {a}")
        path=NATIVE/str(i)/f"clip-{a:04d}-{b:04d}.mp4"
        record=load_json(path.parent/f"timing-{i:03d}.json")
        s=record["frames"][0]
        if ((s["first"],s["last"],s["frames"])!=(a,b,b-a+1) or len(record["frames"])!=1
            or record["resolution"]!=[3840,2160]):
            raise ValueError(f"Incorrect render provenance for {path}")
        v=finish.stream(finish.probe(path),"video")
        if (v["width"],v["height"],v["avg_frame_rate"],int(v["nb_frames"]))!=(3840,2160,"24/1",b-a+1):
            raise ValueError(f"Incorrect native video format for {path}")
        paths.append((path,b-a+1))
        expected=b+1
    if expected!=sound.LAST+1 or set(NATIVE.rglob("clip-*.mp4"))!={p for p,_ in paths}:
        raise ValueError("Incomplete 768-frame native source")
    return paths


def encode_chapter(ranges, work):
    listing=worker.concat_file(work/"native.ffconcat",ranges)
    args=["-filter_complex_threads","3","-threads","2","-f","concat","-safe","0","-i",listing]
    graph=[f"[0:v]settb=1/24,setpts=N,setsar=1,{real.camera_filter(work,craft.KERNEL)}[base]"]
    prior="base"
    for i,(a,b,date,label) in enumerate(TITLES,1):
        img=work/f"historical-{i}.png"
        finish.typeset(3840,2160,date,label).save(img)
        count=b-a+1
        args.extend(["-threads","1","-loop","1","-framerate","24","-t",f"{count/24:.9f}","-i",img])
        graph.extend([f"[{i}:v]format=rgba,fade=t=in:s=0:n=7:alpha=1,fade=t=out:s={count-8}:n=7:alpha=1,"
                      f"scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuva420p,"
                      f"settb=1/24,setpts=PTS+{a-sound.FIRST}[type{i}]",
                      f"[{prior}][type{i}]overlay=x=161:y=1868:eof_action=pass:repeatlast=0[with{i}]"])
        prior=f"with{i}"
    graph.append(f"[{prior}]setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709[graded]")
    for size,src,out,scale,crf in (
            ("4K",None,work/"chapter-4K.mp4",None,16),
            ("1080p",work/"chapter-4K.mp4",work/"chapter-1080p.mp4",
             "scale=1920:1080:flags=lanczos,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709",19)):
        if size=="4K":
            read=[*args,"-filter_complex",";".join(graph),"-map","[graded]"]
        else:
            read=["-threads","4","-i",src,"-map","0:v:0","-vf",scale]
        worker.ff(*read,"-an","-r","24","-frames:v",sound.NEW_FRAMES,"-c:v","libx264","-threads","6",
                  "-preset","slow","-crf",crf,"-pix_fmt","yuv420p",*finish.COLOR,
                  "-video_track_timescale",worker.TIMESCALE,"-movflags","+faststart",out)
        print(f"Encoded {size} chapter.",flush=True)


def video_format(path,size,frames):
    streams=finish.probe(path)
    v=finish.stream(streams,"video")
    if ((v["width"],v["height"],int(v["nb_frames"]),v["avg_frame_rate"],v["pix_fmt"],v["codec_name"])!=
            (*size,frames,"24/1","yuv420p","h264") or abs(float(v["duration"])-frames/24)>.00001
            or any(v.get(f)!="bt709" for f in ("color_primaries","color_transfer","color_space"))
            or v.get("color_range")!="tv"):
        raise ValueError(f"Unexpected picture or duration at {path}")
    return streams


def audio_format(path, nframes):
    a=finish.stream(finish.probe(path),"audio")
    if (a["codec_name"],int(a["sample_rate"]),a["channels"],a["time_base"],int(a["duration_ts"]))!=(
            "aac",48000,2,"1/48000",nframes*sound.SPF):
        raise ValueError(f"Unexpected stereo audio length at {path}")


def conform(original,patch,aac,target,work):
    if worker.avc_configuration(original)!=worker.avc_configuration(patch):
        raise ValueError(f"Inserted AVC picture is not compatible with the locked release {original}")
    worker.ff("-i",original,"-map","0:v:0","-c:v","copy","-an","-f","segment","-segment_frames",
              f"{sound.PREFIX},{sound.OLD_END}","-segment_format","mp4","-reset_timestamps","1",
              "-segment_format_options",f"video_track_timescale={worker.TIMESCALE}",work/"locked-%d.mp4")
    pre,old,post=[work/f"locked-{n}.mp4" for n in range(3)]
    for path,n in ((pre,sound.PREFIX),(old,sound.OLD_END-sound.PREFIX),(post,1584-sound.OLD_END)):
        if int(finish.stream(finish.probe(path),"video")["nb_frames"])!=n:
            raise ValueError("The original does not have the required IDR boundaries")
    concat=worker.concat_file(work/"join.ffconcat",[(pre,sound.PREFIX),(patch,sound.NEW_FRAMES),(post,1584-sound.OLD_END)])
    # The locked picture is stream-copied on both sides. Audio is encoded once at
    # the new duration, avoiding partial AAC access units at the internal cuts.
    worker.ff("-f","concat","-safe","0","-auto_convert","0","-i",concat,"-i",aac,"-i",original,
              "-map","0:v:0","-map","1:a:0","-map_metadata","2","-c","copy","-video_track_timescale",
              worker.TIMESCALE,"-movie_timescale",48000,"-movflags","+faststart",target)


def verify_picture(old, new, part):
    a,b=sound.PREFIX,sound.OLD_END
    split=a+sound.NEW_FRAMES
    old_yuv,new_yuv,part_yuv=(worker.frame_digests(p) for p in (old,new,part))
    if len(new_yuv)!=TOTAL or new_yuv!=old_yuv[:a]+part_yuv+old_yuv[b:]:
        raise ValueError(f"Decoded-frame conform failed in {new.name}")
    original, output = worker.packet_digests(old),worker.packet_digests(new)
    offset=DELTA*(worker.TIMESCALE//24)
    for i,j,dt in ( (0,0,0),(b,split,offset) ):
        old_lock = original[:a] if i==0 else original[i:]
        new_lock = output[:a] if i==0 else output[j:]
        for x,y in zip(old_lock,new_lock,strict=True):
            if x["data_hash"]!=y["data_hash"] or x["dts"]+dt!=y["dts"] or x["pts"]+dt!=y["pts"]:
                raise ValueError(f"A locked compressed picture or timestamp changed in {new.name}")
    return {"locked_prefix_frames":a,"locked_suffix_frames":len(old_yuv)-b,"new_frames":len(part_yuv),
            "locked_packet_bytes_pts_dts_match":True,"decoded_new_chapter_sha256":hashlib.sha256(b"".join(part_yuv)).hexdigest(),
            "locked_prefix_yuv_sha256":hashlib.sha256(b"".join(old_yuv[:a])).hexdigest(),
            "locked_suffix_yuv_sha256":hashlib.sha256(b"".join(old_yuv[b:])).hexdigest()}


def validated_native(ranges):
    with ThreadPoolExecutor(max_workers=4) as pool:
        pictures=np.concatenate(list(pool.map(real.moving_gray,(p for p,_ in ranges))))
    if len(pictures)!=sound.NEW_FRAMES:
        raise ValueError("The decoded native set has gaps or duplicates")
    missing=[sound.FIRST+i for i,frame in enumerate(pictures)
             if frame.max()<3 or float(frame.std())<.5 or float(frame.mean())<3.]
    if missing:
        raise ValueError(f"Native render contains black or empty frames: {missing}")
    return pictures[:,:63].reshape(sound.NEW_FRAMES,-1)


def compare_sources(ref, patch):
    actual=real.moving_gray(patch)[:,:63].reshape(sound.NEW_FRAMES,-1)
    corr=np.array([np.corrcoef(a,b)[0,1] for a,b in zip(ref,actual,strict=True)])
    if not np.isfinite(corr).all() or np.min(corr)<.94:
        raise ValueError(f"Source mismatch in {patch.name} at native frame {sound.FIRST+int(corr.argmin())}")
    result=[]
    for a,b in CHAPTER:
        roi=actual[a-sound.FIRST:b-sound.FIRST+1]
        motion=int(np.any(roi[:-1]!=roi[1:],axis=1).sum())+1
        if motion<=1: raise ValueError(f"Entire shot static at {a}–{b}")
        result.append({"native":[a,b],"program":[a-sound.FIRST+sound.PREFIX+1,b-sound.FIRST+sound.PREFIX+1],
                       "moving_frames":motion,"min_source_correlation":round(float(corr[a-sound.FIRST:b-sound.FIRST+1].min()),5)})
    return result


def waveform(path):
    return np.frombuffer(worker.pcm(path),np.int16).reshape(-1,2)


def channel_correlation(a,b):
    return [round(float(np.corrcoef(a[:,i],b[:,i])[0,1]),8) for i in range(2)]


def verify_audio(previous,new,locked_wav):
    reference = sound.read_pcm(locked_wav)
    old_pcm=sound.read_pcm(BACKUP/sound.NAME)
    samples, s, before, after=TOTAL*sound.SPF,sound.PREFIX*sound.SPF,sound.OLD_END*sound.SPF,(sound.PREFIX+sound.NEW_FRAMES)*sound.SPF
    if len(reference)!=samples or not np.array_equal(reference[:s],old_pcm[:s]) or not np.array_equal(reference[after:],old_pcm[before:]):
        raise ValueError("Locked source PCM changed")
    old=waveform(previous)[:len(old_pcm)]
    fresh=waveform(new)[:samples]
    if len(fresh)!=samples:raise ValueError("Missing audio samples")
    prefix=channel_correlation(old[:s],fresh[:s])
    suffix=channel_correlation(old[before:],fresh[after:])
    all_audio=channel_correlation(reference,fresh)
    if min(prefix+suffix)<.997 or min(all_audio)<.995:
        raise ValueError(f"Audio timing or fidelity mismatch in {new}")
    return {"complete_reference_correlation_lr":all_audio,"locked_prefix_reference_pcm_exact":True,
            "locked_suffix_reference_pcm_exact":True,"locked_prefix_decoded_aac_correlation_lr":prefix,
            "locked_suffix_decoded_aac_correlation_lr":suffix,"locked_prefix_samples_per_channel":s,
            "locked_suffix_samples_per_channel":len(old_pcm)-before,"released_aac_sha256":real.audio_hash(new)}


def close_credits(old,new,size):
    current=real.CREDIT_FRAME+DELTA
    base=real.read_luma(old,size,real.CREDIT_FRAME)
    done=real.read_luma(new,size,current)
    if not np.array_equal(base,done): raise ValueError("Closing title or attribution pixels changed")
    values=real.closing_credit_check(new,size,current,craft.PHOTO_CREDIT)
    return {"program_frame":current,"all_locked_title_pixels_equal":True,"credit_luma":values}


def new_title_check(path,size):
    # Reconstruct the actual glyph masks at the final display resolution, so labels
    # cannot silently remain disabled, move out of frame or disappear on a pale tower.
    result=[]
    w,h=size
    for a,b,date,text in TITLES:
        f=(a+b)//2-sound.FIRST+1
        png=Image.new("RGBA",(3840,2160))
        png.alpha_composite(finish.typeset(3840,2160,date,text),(161,1868))
        rgba=np.asarray(png.resize((w,h),Image.Resampling.LANCZOS))
        frame=real.read_luma(path,size,f)
        ink=frame[(rgba[:,:,0]>208)&(rgba[:,:,3]>213)]
        edge=frame[(rgba[:,:,0]<55)&(rgba[:,:,3]>145)]
        if min(len(ink),len(edge))<25 or np.median(ink)-np.median(edge)<50:
            raise ValueError(f"Unreadable new construction caption at {date}")
        result.append({"program_frame":sound.PREFIX+f,"title":date+" "+text,"glyph_luma":float(np.median(ink)),
                       "shadow_luma":float(np.median(edge))})
    return result


def stage():
    backup()
    request=load_json(MANIFEST)
    ranges=sources(request)
    reference=validated_native(ranges)
    meta=load_json(PREV_PROOF)
    locked=sound.OUTPUT
    if len(sound.read_pcm(locked))!=TOTAL*sound.SPF:raise ValueError("Locked and packed WAV must exist before staging")
    dest=STAGE/"film";dest.mkdir(parents=True,exist_ok=True)
    report={"native_job":request["job_id"],"source_sha256":request["source_sha256"],
            "frames":TOTAL,"fps":24,"audio_samples_per_channel":TOTAL*sound.SPF,
            "audio_reference_sha256":real.digest(locked),"native_ranges":len(ranges),
            "verified_nonblack_native_frames":len(reference),"files":{}}
    if correction:=request.get("updated_intervals"):
        report["corrected_native_frames"]={"job":correction["job_id"],"ranges":correction["ranges"]}
    with tempfile.TemporaryDirectory(dir=STAGE) as temp:
        work=Path(temp); encode_chapter(ranges,work)
        audio=work/"program.m4a"
        worker.ff("-i",locked,"-map","0:a","-c:a","aac","-b:a","256k","-ar","48000",
                  "-movie_timescale",48000,"-movflags","+faststart",audio)
        for edition,name in real.VIDEO.items():
            old=BACKUP/name; out=dest/name
            size=(3840,2160) if edition=="4K" else (1920,1080)
            part=work/f"chapter-{edition}.mp4"; sub=work/edition;sub.mkdir()
            video_format(part,size,sound.NEW_FRAMES)
            print(f"Splicing and verifying {edition}.",flush=True)
            conform(old,part,audio,out,sub)
            video_format(out,size,TOTAL);audio_format(out,TOTAL)
            if comment(out)!=meta["files"][edition]["metadata_comment"]:
                raise ValueError(f"Released attribution changed at {name}")
            file_proof=verify_picture(old,out,part)
            file_proof.update({"native_chapter":compare_sources(reference,part),"audio":verify_audio(old,out,locked),
                               "closing":close_credits(old,out,size),"new_historical_labels":new_title_check(part,size),
                               "file":name,"bytes":out.stat().st_size,"sha256":real.digest(out),
                               "previous_sha256":meta["files"][edition]["sha256"]})
            report["files"][edition]=file_proof
        if len({v["audio"]["released_aac_sha256"] for v in report["files"].values()})!=1:
            raise ValueError("4K and 1080p audio tracks differ")
        view=dest/VIEW
        full_comment=comment(dest/real.VIDEO["1080p"])
        worker.ff("-i",work/"chapter-1080p.mp4","-i",locked,"-map","0:v:0","-map","1:a:0","-af",
                  f"atrim=start_sample={sound.PREFIX*sound.SPF}:end_sample={(sound.PREFIX+sound.NEW_FRAMES)*sound.SPF},asetpts=PTS-STARTPTS",
                  "-c:v","copy","-c:a","aac","-b:a","256k","-ar","48000","-metadata",
                  "title=서울, 555미터 | 타워의 한 층이 자라는 과정","-metadata","comment="+full_comment,
                  "-video_track_timescale",worker.TIMESCALE,"-movflags","+faststart",view)
        video_format(view,(1920,1080),sound.NEW_FRAMES);audio_format(view,sound.NEW_FRAMES)
        if worker.frame_digests(view)!=worker.frame_digests(work/"chapter-1080p.mp4") or comment(view)!=full_comment:
            raise ValueError("32-second extract picture or attribution differs")
        ref=sound.read_pcm(locked)[sound.PREFIX*sound.SPF:(sound.PREFIX+sound.NEW_FRAMES)*sound.SPF]
        audio_match=channel_correlation(waveform(view)[:len(ref)],ref)
        if min(audio_match)<.995:raise ValueError("32-second extract audio mismatch")
        report["chapter"]={"file":VIEW,"frames":sound.NEW_FRAMES,"program":[sound.PREFIX+1,sound.PREFIX+sound.NEW_FRAMES],
                           "bytes":view.stat().st_size,"sha256":real.digest(view),"pixel_identical_to_hd_chapter":True,
                           "stereo_reference_correlation":audio_match}
    standing=FILM/worker.REVIEW
    if real.digest(standing)!=meta["review"]["sha256"]:raise ValueError("Original 107F review changed")
    report["existing_107F"]={"file":standing.name,"sha256":real.digest(standing),"new_occurrence":[1137,1226]}
    (STAGE/"verification.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print("Full 2072-frame conform and construction review passed.",flush=True)


def publish():
    report=load_json(STAGE/"verification.json")
    files=[(STAGE/"film"/i["file"],FILM/i["file"],i["sha256"],i.get("previous_sha256"))
           for i in (*report["files"].values(),report["chapter"])]
    oldmix=load_json(PREV_PROOF)["mix_sha256"]
    files.append((sound.OUTPUT,ROOT/sound.NAME,report["audio_reference_sha256"],oldmix))
    for source,dest,sha,old in files:
        if real.digest(source)!=sha or (old and real.digest(dest)!=old):
            raise ValueError(f"Publication file changed at {source} or {dest}")
    # Keep the verified staging WAV for the original Blender packing manifest and a recoverable retry.
    with tempfile.TemporaryDirectory(dir=STAGE) as temp:
        moved=[]
        try:
            for source,target,_,_ in files:
                name=target.name; prior=Path(temp)/("prior-"+name); current=Path(temp)/("next-"+name)
                if target.exists():os.link(target,prior)
                os.link(source,current);os.replace(current,target);moved.append((target,prior))
        except BaseException:
            for target,prior in reversed(moved):
                if prior.exists():os.replace(prior,target)
                else:target.unlink()
            raise


if __name__=="__main__":
    opts=argparse.ArgumentParser(description=__doc__)
    opts.add_argument("action",choices=("backup","stage","publish"));opts.add_argument("--wait",action="store_true")
    o=opts.parse_args()
    if o.action=="backup": backup()
    elif o.action=="publish": publish()
    else:
        if o.wait:
            while not MANIFEST.is_file():time.sleep(4)
            n=len(load_json(MANIFEST)["ranges"])
            while len(list(NATIVE.rglob("timing-*.json")))<n:time.sleep(4)
        stage()
