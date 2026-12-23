"""Finish the full native craft revision and its two viewing editions.

python src/craft_finish.py stage --wait
python src/craft_finish.py publish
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

import realism_finish as real
import worker_finish as worker
from prepare_cinema import prepare

ROOT = real.ROOT
BUILD = ROOT / "build"
BACKUP = BUILD / "worker-previous-release"
NATIVE = BUILD / "craft-native"
MANIFEST = BUILD / "craft-render-request.json"
STAGE = BUILD / "craft-staged"
FILM = ROOT / "film"
KERNEL = (1, 2, 58, 2, 1)
PHOTO_CREDIT = "Seoul views © Christophe95, Tristan Surtel · CC BY-SA 4.0"
PHOTO_METADATA = ("Seoul views by Christophe95 (2018), cropped, projected and colour-adjusted, CC BY-SA 4.0 "
                  "https://creativecommons.org/licenses/by-sa/4.0/ ; sources: "
                  "https://commons.wikimedia.org/wiki/Category:Views_from_Lotte_World_Tower. "
                  "Southward view from Lotte World Tower by Tristan Surtel (2019), lower portion cropped, "
                  "projected toward southwest Jamsil and colour-adjusted, CC BY-SA 4.0 "
                  "https://creativecommons.org/licenses/by-sa/4.0/ ; source: "
                  "https://commons.wikimedia.org/wiki/File:Southward_view_from_Lotte_World_Tower.jpg")


def locked_files():
    prior = json.loads((BUILD / "worker-staged/verification.json").read_text())
    blender = json.loads((BUILD / "worker-render-request.json").read_text())
    expect = {"Seoul 555.blend":blender["source_sha256"]}
    expect.update({x["file"]:x["sha256"] for x in (*prior["files"].values(),prior["review"])})
    return expect


def backup():
    BACKUP.mkdir(exist_ok=True)
    for name, sha in locked_files().items():
        path = BACKUP / name
        if not path.exists():
            published = (ROOT if name.endswith(".blend") else FILM) / name
            if real.digest(published) != sha:
                raise ValueError(f"The locked release differs at {published}")
            os.link(published,path)
        if real.digest(path) != sha:
            raise ValueError(f"Incorrect backup at {path}")


def wait_sources():
    while not MANIFEST.is_file():
        time.sleep(4)
    count = len(json.loads(MANIFEST.read_text())["ranges"])
    while len(list(NATIVE.rglob("timing-*.json"))) < count:
        time.sleep(4)
    print(f"All {count} native render reports arrived.",flush=True)


def native_files(request):
    expected = [tuple(x) for x in request["ranges"]]
    paths = {}
    next_frame = 1
    for index,(first,last) in enumerate(expected):
        if first != next_frame or last < first:
            raise ValueError(f"Requested range {first}–{last} is not contiguous")
        name = f"clip-{first:04d}-{last:04d}.mp4"
        movie = NATIVE / str(index) / name
        timing = json.loads((movie.parent / f"timing-{index:03d}.json").read_text())
        if len(timing["frames"]) != 1 or timing["resolution"] != [3840,2160]:
            raise ValueError(f"Incorrect native resolution or frame record in {movie}")
        span = timing["frames"][0]
        if (span["first"],span["last"],span["frames"]) != (first,last,last-first+1):
            raise ValueError(f"Timing does not correspond to {movie}")
        paths[(first,last)] = movie
        next_frame = last + 1
    if next_frame != real.PROGRAM_FRAMES+1:
        raise ValueError("Manifest does not cover all 1,584 original Blender frames")
    if set(NATIVE.rglob("clip-*.mp4")) != set(paths.values()):
        raise ValueError("Unexpected or missing native files")
    return paths


def source_order(frame):
    if frame <= real.SOURCE_FRAMES:
        return real.program_frame(frame)
    first = real.SOURCE_FRAMES+1
    for after, _, length in real.INSERTS:
        if frame < first+length:
            return real.program_frame(after)+1+frame-first
        first += length
    return real.CODA_START + frame-first


def verify_all_sources(native, files):
    # All on-screen type lives in the bottom quarter. Frame correspondence uses the
    # observed luminance in the image above it and remains insensitive to overall fade.
    original = np.empty((real.PROGRAM_FRAMES,60,160),dtype=np.uint8)
    for (first,last),path in native.items():
        frames = real.moving_gray(path)[:,:60]
        if len(frames) != last-first+1:
            raise ValueError(f"Incorrect native frame count in {path}")
        program = [source_order(f)-1 for f in range(first,last+1)]
        original[program] = frames
    # Native ordering and decoded presentation order must both be one-to-one.
    if sorted(source_order(f) for f in range(1,1+real.PROGRAM_FRAMES)) != list(range(1,1+real.PROGRAM_FRAMES)):
        raise ValueError("The edit does not preserve every native source frame")
    result = {}
    for edition, path in files.items():
        final = real.moving_gray(path)[:,:60]
        if len(final) != len(original):
            raise ValueError(f"Frame count changed in {path.name}")
        correlations = []
        errors = []
        # The last 36 frames fade to video black after the titles and credit.
        for i,(ref,done) in enumerate(zip(original,final,strict=True)):
            factor = min(1.,max(0.,(len(final)-1-i)/36))
            a = ref.ravel().astype(np.float32)*factor
            b = done.ravel().astype(np.float32)
            errors.append(float(np.mean(np.abs(a-b))))
            if i < len(final)-6 and np.std(a) > 1.:
                correlations.append((i+1,float(np.corrcoef(a,b)[0,1])))
        min_f,min_r = min(correlations,key=lambda x:x[1])
        if not np.isfinite(min_r) or min_r < .91 or max(errors)>9. or final[-1].max()>2:
            raise ValueError(f"Frame correspondence failed in {edition} at {min_f}: r={min_r}, max MAE={max(errors)}")
        result[edition] = {"frames":len(final),"native_frames_checked_in_edit_order":len(errors),
                           "minimum_nonblack_correlation":round(min_r,5),"minimum_correlation_program_frame":min_f,
                           "maximum_luma_error_including_final_fade":round(max(errors),4)}
    return result


def review_from_web(master, target):
    # With independent pictures on both cut boundaries, the 90 displayed frames
    # can be copied directly, independent of references to adjacent shots.
    keyframes=subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-skip_frame","nokey",
                                      "-show_frames","-show_entries","frame=pts_time","-of","json",str(master)])
    keys={round(float(f["pts_time"])*real.FPS) for f in json.loads(keyframes)["frames"] if "pts_time" in f}
    with tempfile.TemporaryDirectory(dir=target.parent) as work:
        video=Path(work)/"picture.mp4"
        if {worker.FIRST-1,worker.LAST} <= keys:
            worker.ff("-ss",worker.START_SECONDS,"-i",master,"-map","0:v:0","-an","-c:v","copy","-frames:v",worker.COUNT,
                      "-video_track_timescale",worker.TIMESCALE,video)
        else:
            # A changed source can cause x264 scene-cut detection to choose another
            # keyframe. In that case encode just the review extract from the HD master.
            worker.ff("-i",master,"-map","0:v:0","-an","-vf",
                      f"trim=start_frame={worker.FIRST-1}:end_frame={worker.LAST},setpts=PTS-STARTPTS",
                      "-c:v","libx264","-preset","fast","-crf","0","-threads","4",
                      *real.finish.COLOR,"-frames:v",worker.COUNT,"-video_track_timescale",worker.TIMESCALE,video)
        proof=worker.review_clip(video,target,PHOTO_METADATA)
    # Confirm exact correspondence to the HD master, including display frame order.
    ref=subprocess.check_output([*real.FFMPEG,"-threads","4","-i",str(master),"-map","0:v:0","-an",
                                 "-vf",f"trim=start_frame={worker.FIRST-1}:end_frame={worker.LAST}",
                                 "-f","framemd5","-hash","md5","-"])
    hashes=[line.rsplit(b",",1)[1].strip() for line in ref.splitlines() if line and not line.startswith(b"#")]
    if worker.frame_digests(target) != hashes:
        raise ValueError("Review picture does not match the final 90 HD program frames")
    tags=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_entries","format_tags=comment",
                                             "-of","json",str(target)]))["format"]["tags"]
    if PHOTO_METADATA not in tags.get("comment",""):
        raise ValueError("Missing Seoul photo attribution in the review clip")
    proof["metadata_comment"]=tags["comment"]
    proof["matches_hd_program_frames"]=[worker.FIRST,worker.LAST]
    proof["decoded_frame_sequence_sha256"]=hashlib.sha256(b"".join(hashes)).hexdigest()
    proof.update({"file":target.name,"bytes":target.stat().st_size,"sha256":real.digest(target)})
    return proof


def stage():
    backup()
    request=json.loads(MANIFEST.read_text())
    native=native_files(request)
    STAGE.mkdir(parents=True,exist_ok=True)
    main, inserts = STAGE/"main",STAGE/"inserts"
    prepare(NATIVE,main,inserts)
    real.stage_release(STAGE,main,inserts,real.MIX,optical_kernel=KERNEL,photo_credit=PHOTO_CREDIT,photo_metadata=PHOTO_METADATA)
    proof_path=STAGE/"verification.json"
    proof=json.loads(proof_path.read_text())
    films = {key:STAGE/"film"/name for key,name in real.VIDEO.items()}
    proof["native_render_job"]=request["job_id"]
    proof["blend_sha256"]=request["source_sha256"]
    proof["native_ranges"]=len(native)
    proof["optical_kernel"]=KERNEL
    proof["source_conform"]=verify_all_sources(native,films)
    proof["review"]=review_from_web(films["1080p"],STAGE/"film"/worker.REVIEW)
    for item in proof["files"].values():
        item["old_sha256"]=locked_files()[item["file"]]
    proof["review"]["old_sha256"]=locked_files()[worker.REVIEW]
    proof_path.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+"\n")
    print("Full picture, attribution, sound and 107F review passed.",flush=True)


def publish():
    proof=json.loads((STAGE/"verification.json").read_text())
    if not proof.get("source_conform") or not proof.get("review"):
        raise ValueError("Completed source and extract proof required")
    names=[*proof["files"].values(),proof["review"]]
    for item in names:
        name=item["file"]
        if real.digest(STAGE/"film"/name)!=item["sha256"] or real.digest(FILM/name)!=item["old_sha256"]:
            raise ValueError(f"Changed publication file {name}")
    moved=[]
    try:
        for item in names:
            name=item["file"]
            os.replace(STAGE/"film"/name,FILM/name)
            moved.append(name)
    except BaseException:
        for name in reversed(moved):
            os.replace(FILM/name,STAGE/"film"/name)
            os.link(BACKUP/name,FILM/name)
        raise


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("backup","stage","publish"))
    parser.add_argument("--wait",action="store_true")
    options=parser.parse_args()
    if options.action=="backup":
        backup()
    elif options.action=="stage":
        if options.wait:
            wait_sources()
        stage()
    else:
        publish()
