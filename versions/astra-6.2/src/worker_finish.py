"""Conform the 107th-floor camera pickup against the locked Seoul documentary.

python src/worker_finish.py stage
python src/worker_finish.py publish
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

import numpy as np
from PIL import Image, ImageDraw

import realism_finish as real

finish = real.finish
ROOT = real.ROOT
NATIVE_FIRST, NATIVE_LAST = 481, 570
FIRST = real.program_frame(NATIVE_FIRST)
LAST = real.program_frame(NATIVE_LAST)
COUNT = LAST - FIRST + 1
START_SECONDS = (FIRST - 1) / real.FPS
SHOT_SECONDS = COUNT / real.FPS
REVIEW = "Seoul 555 - 107F.mp4"
FILM = ROOT / "film"
STAGE = ROOT / "build/worker-staged"
LOCK = ROOT / "build/realism-staged/verification.json"
TIMESCALE = 12288


def ff(*args):
    subprocess.run([*real.FFMPEG, "-y", *map(str, args)], check=True)


def concat_file(path, clips):
    entries = ["ffconcat version 1.0"]
    for movie, frame_count in clips:
        escaped = movie.resolve().as_posix().replace("'", "'\\''")
        entries.extend([f"file '{escaped}'", f"duration {frame_count / real.FPS:.9f}"])
    path.write_text("\n".join(entries) + "\n")
    return path


def camera_sources(folder, manifest, rehearsal=False):
    request = json.loads(manifest.read_text())
    expected = sorted((a, b) for a, b in request["ranges"] if NATIVE_FIRST <= a <= b <= NATIVE_LAST)
    if not expected or expected[0][0] != NATIVE_FIRST or expected[-1][1] != NATIVE_LAST:
        raise ValueError("The request does not include the entire camera shot")
    if any(prev + 1 != following for (_, prev), (following, _) in zip(expected, expected[1:])):
        raise ValueError("Gap or overlap in camera pickup")
    targets = {f"clip-{a:04d}-{b:04d}.mp4": (a,b) for a,b in expected}
    sources = sorted(path for path in folder.rglob("clip-*.mp4") if path.name in targets)
    if len(sources) != len(expected) or {p.name for p in sources} != set(targets):
        raise ValueError("Missing or duplicated native camera segments")
    sources.sort(key=lambda path: targets[path.name][0])
    for path in sources:
        a, b = targets[path.name]
        v = finish.stream(finish.probe(path), "video")
        if (v["width"],v["height"],v["avg_frame_rate"],int(v["nb_frames"])) != (3840,2160,"24/1",b-a+1):
            raise ValueError(f"Invalid source format or duration in {path}")
        if not rehearsal:
            timings = list(path.parent.glob("timing-*.json"))
            if len(timings) != 1:
                raise ValueError(f"Missing completed timing record for {path}")
            record = json.loads(timings[0].read_text())
            if not any((i["first"],i["last"],i["frames"]) == (a,b,b-a+1) for i in record["frames"]):
                raise ValueError(f"Render timing does not match native picture in {path}")
    return [(path, targets[path.name][1] - targets[path.name][0] + 1) for path in sources]


def encode_pickup(sources, work):
    source = concat_file(work/"native.ffconcat", sources)
    master = work/"107-uhd.mp4"
    ff("-filter_complex_threads","3","-threads","2","-f","concat","-safe","0","-i",source,
       "-filter_complex",f"[0:v]settb=1/24,setpts=N,setsar=1,{real.camera_filter(work)},"
                         "setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709[v]",
       "-map","[v]","-an","-r","24","-frames:v",COUNT,"-c:v","libx264","-threads","6","-preset","slow",
       "-crf","16","-pix_fmt","yuv420p",*finish.COLOR,"-video_track_timescale",TIMESCALE,master)
    web = work/"107-hd.mp4"
    ff("-threads","4","-i",master,"-map","0:v","-an","-vf",
       "scale=1920:1080:flags=lanczos,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709",
       "-frames:v",COUNT,"-c:v","libx264","-threads","6","-preset","slow","-crf","19","-pix_fmt","yuv420p",
       *finish.COLOR,"-video_track_timescale",TIMESCALE,web)
    return master, web


def avc_configuration(path):
    command = ["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=extradata",
               "-show_data","-of","json",str(path)]
    return json.loads(subprocess.check_output(command))["streams"][0]["extradata"]


def conform(original, pickup, out, work):
    if avc_configuration(original) != avc_configuration(pickup):
        raise ValueError(f"AVC configuration differs between inserted picture and {original}")
    ff("-i",original,"-map","0:v:0","-c:v","copy","-an","-f","segment","-segment_frames",
       f"{FIRST - 1},{LAST}","-segment_format","mp4","-reset_timestamps","1",
       "-segment_format_options",f"video_track_timescale={TIMESCALE}",work/"locked-%d.mp4")
    prefix, old, suffix = (work / f"locked-{i}.mp4" for i in range(3))
    for path, n in ((prefix,FIRST-1),(old,COUNT),(suffix,real.PROGRAM_FRAMES-LAST),(pickup,COUNT)):
        v = finish.stream(finish.probe(path), "video")
        if int(v["nb_frames"]) != n or v["avg_frame_rate"] != "24/1":
            raise ValueError(f"Non-keyframe or incorrect segment boundary in {path}")
    listing = concat_file(work/"splice.ffconcat",[(prefix,FIRST-1),(pickup,COUNT),(suffix,real.PROGRAM_FRAMES-LAST)])
    ff("-f","concat","-safe","0","-auto_convert","0","-i",listing,"-i",original,"-map","0:v:0","-map","1:a:0",
       "-map_metadata","1","-c","copy","-video_track_timescale",TIMESCALE,"-movflags","+faststart",out)


def frame_digests(path):
    raw = subprocess.check_output([*real.FFMPEG,"-threads","4","-i",str(path),"-map","0:v:0","-an",
                                   "-f","framemd5","-hash","md5","-"])
    return [row.rsplit(b",",1)[1].strip() for row in raw.splitlines() if row and not row.startswith(b"#")]


def packet_digests(path):
    args = ["ffprobe","-v","error","-select_streams","v:0","-show_packets","-show_entries",
            "packet=pts,dts,data_hash","-show_data_hash","sha256","-of","json",str(path)]
    return sorted(json.loads(subprocess.check_output(args))["packets"], key=lambda p:p["pts"])


def record_unchanged(old, new, patch):
    result = {}
    for label, reader in (("decoded_yuv420p",frame_digests),("compressed_packets_with_pts_dts",packet_digests)):
        before, after = reader(old), reader(new)
        if len(before) != real.PROGRAM_FRAMES or len(after) != len(before):
            raise ValueError(f"Frame count differs in {new}")
        same = before[:FIRST-1] + before[LAST:]
        if same != after[:FIRST-1] + after[LAST:]:
            raise ValueError(f"Picture outside the pickup changed in {new}: {label}")
        if label == "decoded_yuv420p":
            picture = reader(patch)
            if after[FIRST-1:LAST] != picture:
                raise ValueError(f"Decoded pickup differs from the replacement in {new}")
            result["replaced_picture_sha256"] = hashlib.sha256(b"".join(picture)).hexdigest()
            result["matching_original_frames_outside_pickup"] = len(same)
            result["different_decoded_frames_inside_pickup"] = sum(a!=b for a,b in zip(before[FIRST-1:LAST],picture,strict=True))
            combined = b"".join(same)
        else:
            combined = json.dumps(same,sort_keys=True).encode()
        result[label+"_unchanged_sha256"] = hashlib.sha256(combined).hexdigest()
    return result


def gray_reference(parts):
    return np.concatenate([real.moving_gray(p) for p,_ in parts]).astype(np.float32).reshape(COUNT,-1)


def compare_native(sources, reference, picture, out, rehearsal):
    native = gray_reference(sources)
    old = gray_reference(reference)
    native_differences = np.any(native != old,axis=1)
    if not rehearsal and not native_differences.all():
        raise ValueError("The new camera contains frames copied from the earlier native shot")
    final = real.moving_gray(picture).astype(np.float32).reshape(COUNT,-1)
    native -= native.mean(axis=1,keepdims=True)
    final -= final.mean(axis=1,keepdims=True)
    similarity = (native * final).sum(axis=1) / (np.linalg.norm(native,axis=1)*np.linalg.norm(final,axis=1))
    if not np.isfinite(similarity).all() or similarity.min() < .97:
        raise ValueError("Pickup frames do not correspond to the 90 native frames")
    board = Image.new("RGB",(3*400,3*250),(19,24,28))
    draw = ImageDraw.Draw(board)
    for i, f in enumerate((0,11,22,33,44,55,66,77,89)):
        raw = subprocess.check_output([*real.FFMPEG,"-ss",f"{f/24:.9f}","-threads","2","-i",str(picture),
                                       "-frames:v","1","-vf","scale=400:225:flags=lanczos","-pix_fmt","rgb24",
                                       "-f","rawvideo","-"])
        x,y = (i%3)*400,(i//3)*250
        board.paste(Image.frombytes("RGB",(400,225),raw),(x,y))
        draw.text((x+8,y+231),f"{NATIVE_FIRST+f}   /   {f/24:.2f} s",font=finish.font(12,"date"),fill="white")
    board.save(out,quality=93)
    return {"checked":COUNT,"native_frames_different_from_locked_camera":int(native_differences.sum()),
            "minimum_luma_correlation":round(float(similarity.min()),5)}


def pcm(path, source=False):
    cmd = [*real.FFMPEG,"-i",str(path),"-map","0:a:0"]
    if source:
        cmd += ["-af",f"atrim=start_sample={round(START_SECONDS*48000)}:"
                      f"end_sample={round((START_SECONDS+SHOT_SECONDS)*48000)}"]
    return subprocess.check_output(cmd+["-c:a","pcm_s16le","-f","s16le","-"])


def review_clip(video, out, photo_metadata=None):
    comment = f"comment=Architectural reconstruction. {finish.CREDIT}, ODbL. {real.SENTINEL}."
    if photo_metadata:
        comment += " " + photo_metadata
    ff("-i",video,"-i",real.MIX,"-map","0:v:0","-map","1:a:0","-af",
       f"atrim=start_sample={int(START_SECONDS*48000)}:end_sample={int((START_SECONDS+SHOT_SECONDS)*48000)},asetpts=PTS-STARTPTS",
       "-c:v","copy","-c:a","aac","-b:a","256k","-ar","48000","-map_metadata","-1","-metadata",
       "title=서울, 555미터 | 107층 작업대","-metadata",
       comment,
       "-video_track_timescale",TIMESCALE,"-movflags","+faststart",out)
    tracks = finish.probe(out)
    v,a = finish.stream(tracks,"video"),finish.stream(tracks,"audio")
    if ((v["width"],v["height"],int(v["nb_frames"]),v["avg_frame_rate"],float(v["duration"])) !=
        (1920,1080,COUNT,"24/1",SHOT_SECONDS) or (a["channels"],int(a["sample_rate"]),float(a["duration"])) !=
        (2,48000,SHOT_SECONDS) or frame_digests(out) != frame_digests(video)):
        raise ValueError("Invalid review clip")
    ref = np.frombuffer(pcm(real.MIX,True),np.int16).reshape(-1,2).astype(np.float32)
    # AAC decoding may expose the tail of the last fixed-size access unit.
    audio = np.frombuffer(pcm(out),np.int16).reshape(-1,2)[:len(ref)].astype(np.float32)
    if audio.shape!=ref.shape:
        raise ValueError("Review audio duration differs from selected sounds")
    corr = [float(np.corrcoef(ref[:,ch],audio[:,ch])[0,1]) for ch in range(2)]
    if min(corr)<.95:
        raise ValueError("Review sound is not synchronized to the selected scene")
    return {"frames":COUNT,"seconds":SHOT_SECONDS,"size":[1920,1080],"audio_reference_start_s":START_SECONDS,
            "audio_reference_samples_per_channel":len(ref),"audio_channel_correlations":corr}


def stage(folder, old_folder, sources, rehearsal=False):
    folder.mkdir(exist_ok=True,parents=True)
    films=folder/"film"
    films.mkdir(exist_ok=True)
    lock = json.loads(LOCK.read_text())["files"]
    report={"rehearsal":rehearsal,"source_frames":[NATIVE_FIRST,NATIVE_LAST],"program_frames":[FIRST,LAST],
            "native_files":[p.relative_to(ROOT).as_posix() for p,_ in sources],"files":{}}
    reference = camera_sources(ROOT/"build/realism-main",ROOT/"build/realism-render-request.json",True)
    with tempfile.TemporaryDirectory(dir=folder) as work:
        work=Path(work)
        uhd, web = encode_pickup(sources,work)
        report["native_check"]=compare_native(sources,reference,uhd,folder/"pickup-frames.jpg",rehearsal)
        for (edition,name), patch, size in zip(real.VIDEO.items(), (uhd,web), ((3840,2160),(1920,1080)),strict=True):
            old, new = old_folder/name, films/name
            if real.digest(old) != lock[edition]["sha256"]:
                raise ValueError(f"Expected the locked photographic master at {old}")
            parts = work/edition
            parts.mkdir()
            conform(old,patch,new,parts)
            finish.verify_release(new,size)
            match = record_unchanged(old,new,patch)
            if not rehearsal and match["different_decoded_frames_inside_pickup"] != COUNT:
                raise ValueError(f"Only {match['different_decoded_frames_inside_pickup']} replaced in {edition}")
            if (audio := real.audio_hash(new)) != lock[edition]["audio_aac_sha256"]:
                raise ValueError(f"Audio changed in {new}")
            tags=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_entries","format_tags=comment",
                                                     "-of","json",str(new)]))["format"]["tags"]
            if tags.get("comment") != lock[edition]["metadata_comment"]:
                raise ValueError(f"Attribution changed in {new}")
            match.update({"sha256":real.digest(new),"old_sha256":lock[edition]["sha256"],"audio_aac_sha256":audio,
                          "bytes":new.stat().st_size,"file":name})
            report["files"][edition]=match
        review=films/REVIEW
        report["review"]=review_clip(web,review)
        report["review"].update({"file":REVIEW,"bytes":review.stat().st_size,"sha256":real.digest(review)})
    (folder/"verification.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")


def publish(folder):
    data=json.loads((folder/"verification.json").read_text())
    if data["rehearsal"]:
        raise ValueError("Rehearsal files cannot be published")
    releases=list(data["files"].values())+[data["review"]]
    for item in releases:
        name=item["file"]
        if real.digest(folder/"film"/name)!=item["sha256"]:
            raise ValueError(f"Staged file differs from the verified version: {name}")
        if "old_sha256" in item and real.digest(FILM/name)!=item["old_sha256"]:
            raise ValueError(f"Existing release changed during conform: {name}")
    with tempfile.TemporaryDirectory(dir=FILM) as backup:
        committed=[]
        try:
            for item in releases:
                name=item["file"]
                if (FILM/name).is_file():
                    os.link(FILM/name,Path(backup)/name)
                os.replace(folder/"film"/name,FILM/name)
                committed.append(name)
        except BaseException:
            for name in reversed(committed):
                os.replace(FILM/name,folder/"film"/name)
                prior=Path(backup)/name
                if prior.exists():
                    os.replace(prior,FILM/name)
            raise


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("stage","publish"))
    cli.add_argument("--folder",type=Path,default=STAGE)
    cli.add_argument("--manifest",type=Path,default=ROOT/"build/worker-render-request.json")
    cli.add_argument("--sources",type=Path,default=ROOT/"build/worker-native")
    cli.add_argument("--rehearsal",action="store_true")
    cli.add_argument("--wait",action="store_true",help="Wait for all completed native pickup records")
    args=cli.parse_args()
    if args.action=="stage":
        if args.wait:
            while not args.manifest.exists():
                time.sleep(3)
            spans=json.loads(args.manifest.read_text())["ranges"]
            while len(list(args.sources.rglob("timing-*.json"))) < len(spans):
                time.sleep(3)
            print("All requested render timings have arrived. Starting the local picture conform.",flush=True)
        stage(args.folder,FILM,camera_sources(args.sources.resolve(),args.manifest,args.rehearsal),args.rehearsal)
    else:
        publish(args.folder)
