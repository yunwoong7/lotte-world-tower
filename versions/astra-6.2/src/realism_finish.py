"""Compare, stage and publish the photographic finish for Seoul, 555 metres.

python src/realism_finish.py compare build/realism-post-check
python src/realism_finish.py stage build/realism-staged --segments build/realism-main --inserts build/realism-inserts
python src/realism_finish.py publish build/realism-staged
"""
import argparse
import hashlib
import json
from math import pi, sin
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import finish
from render_film import CUTS
from src.edit import CODA_FILENAME, CODA_FRAMES, CODA_START, FPS, INSERTS, PROGRAM_FRAMES, SOURCE_FRAMES, program_frame

VIDEO = {"4K": "Seoul 555 - 4K.mp4", "1080p": "Seoul 555 - 1080p.mp4"}
MIX = ROOT / "Seoul 555 - Documentary.wav"
FFMPEG = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-xerror"]
BASELINE = ROOT / "film" / VIDEO["4K"]
SENTINEL = "Contains modified Copernicus Sentinel data 2017"
CREDIT_FRAME = CODA_START + 41



def closing_credits(w, h, photo_credit=None):
    plate = Image.new("RGBA", (round(w * .40), round(h * (.06 if photo_credit else .044))))
    draw = ImageDraw.Draw(plate)
    face = finish.font(round(h * .013), "date")
    stroke = max(1, round(h * .0009))
    rows = [(finish.CREDIT, .0019), (SENTINEL, .0202)]
    if photo_credit:
        rows.append((photo_credit,.0385))
    for text, y in rows:
        draw.text((plate.width - 3, round(h * y)), text, font=face, anchor="rt",
                  fill=(236, 235, 226, 236), stroke_width=stroke, stroke_fill=(19, 27, 36, 215))
    return plate


def read_luma(path, size, frame):
    w, h = size
    raw = subprocess.check_output([*FFMPEG, "-ss", f"{(frame - 1) / FPS:.9f}", "-threads", "2",
                                   "-i", str(path), "-frames:v", "1", "-pix_fmt", "gray",
                                   "-c:v", "rawvideo", "-f", "rawvideo", "-"])
    return np.frombuffer(raw, "uint8").reshape(h, w)


def closing_credit_check(path, size, frame=CREDIT_FRAME, photo_credit=None):
    # The HD is downsampled from the completed UHD master, including letter rasterization.
    w, h = size
    plate = closing_credits(3840, 2160, photo_credit)
    x, y = round(3840 * .561), round(2160 * .938)
    expected = Image.new("RGBA", (3840, 2160))
    expected.alpha_composite(plate, (x, y))
    expected = expected.resize((w, h), Image.Resampling.LANCZOS)
    rgb = np.asarray(expected)
    masks = (rgb[:,:,0] > 208) & (rgb[:,:,3] > 203)
    video = read_luma(path, size, frame)
    split = round( (y + 2160 * .0186) * h / 2160 )
    result = {}
    photo_split = round((y + 2160 * .0369) * h / 2160) if photo_credit else h
    rows = [("map",slice(0,split)),("satellite",slice(split,photo_split))]
    if photo_credit:
        rows.append(("panorama",slice(photo_split,h)))
    for name, band in rows:
        samples = video[band][masks[band]]
        if samples.size < 25 or samples.mean() < 128:
            raise ValueError(f"Unreadable {name} credit in frame {frame} of {path.name}")
        result[name] = round(float(samples.mean()),1)
    return result


def historical_title_check(path, size):
    w, h = size
    cards = [(program_frame((a + b) // 2), date, label, .865)
             for a, b, date, label in finish.LOWER_THIRDS]
    cards.append((CREDIT_FRAME, None, None, .794))
    result = []
    for frame, date, label, y in cards:
        plate = finish.typeset(3840, 2160, date, label)
        expected = Image.new("RGBA", (3840, 2160))
        expected.alpha_composite(plate, (round(3840 * .042), round(2160 * y)))
        bounds = expected.getbbox()
        expected = expected.resize(size, Image.Resampling.LANCZOS)
        left, top, right, bottom = bounds
        crop = (left * w // 3840, top * h // 2160, (right * w + 3839) // 3840, (bottom * h + 2159) // 2160)
        rgba = np.asarray(expected.crop(crop))
        left, top, right, bottom = crop
        video = read_luma(path, size, frame)[top:bottom, left:right]
        ink = video[(rgba[:, :, 0] > 208) & (rgba[:, :, 3] > 213)]
        edge = video[(rgba[:, :, 0] < 55) & (rgba[:, :, 3] > 145)]
        if min(ink.size, edge.size) < 25:
            raise ValueError(f"Insufficient title pixels at frame {frame} of {path}")
        glyph_luma, surrounding_luma = float(np.median(ink)), float(np.median(edge))
        if glyph_luma < 145 or glyph_luma - surrounding_luma < 38:
            raise ValueError(f"Unreadable title at frame {frame} of {path}")
        result.append({"frame": frame, "text": (f"{date} {label}" if date else "서울, 555미터 / 2017.04.03 롯데월드타워 정식 개장"),
                       "median_glyph_luma": round(glyph_luma, 1), "median_shadow_luma": round(surrounding_luma, 1)})
    return result


def smoothstep(a, b, x):
    t = min(1., max(0., (x - a) / (b - a)))
    return t * t * (3. - 2. * t)


def response(rgb):
    """SDR display response. A neutral input remains neutral throughout the scale."""
    peak = max(rgb)
    if peak == 0:
        return (.002,) * 3
    # Fixed shoulder only above 68% of the display signal. Leave useful midtone separation.
    shoulder = max(0., (peak - .68) / .32)
    toe = .002 * (1 - smoothstep(.012, .17, peak))
    gain = (peak - .029 * shoulder * shoulder - .009 * sin(pi * peak) ** 2) / peak
    r, g, b = [toe + c * gain for c in rgb]
    y = .2126 * r + .7152 * g + .0722 * b
    purity = smoothstep(.28, .91, 1 - min(rgb) / peak)
    retained = 1 - purity * (.020 + .080 * smoothstep(.53, .98, peak))
    return tuple(y + retained * (c - y) for c in (r, g, b))


def camera_filter(folder, optical_kernel=(1, 4, 54, 4, 1)):
    # IRIDAS cube order advances red fastest. This fixed response carries across every shot.
    path = folder / "camera-response.cube"
    size = 33
    with path.open("w") as out:
        out.write(f'LUT_3D_SIZE {size}\nDOMAIN_MIN 0 0 0\nDOMAIN_MAX 1 1 1\n')
        step = [i / (size - 1) for i in range(size)]
        for b in step:
            for g in step:
                for r in step:
                    out.write("%.7f %.7f %.7f\n" % response((r, g, b)))
    # Native UHD pixel footprint. Positive, normalized taps cannot produce sharpening halos.
    # Perform both spatial passes in linear light before returning to display-referred colour.
    if sum(optical_kernel) != 64 or optical_kernel != optical_kernel[::-1] or min(optical_kernel) < 0:
        raise ValueError("The optical kernel must be symmetric, nonnegative and sum to 64")
    kernel = "'" + " ".join(str(n) for n in optical_kernel) + "'"
    passes = []
    for direction in ("row", "column"):
        parameters = [f"{i}m={kernel}:{i}rdiv=0.015625:{i}mode={direction}" for i in range(3)]
        passes.append("convolution=" + ":".join(parameters))
    # Temporary files are under the system's plain, short ASCII temp path.
    lut = str(path.resolve()).replace("\\", "\\\\").replace("'", "'\\\\\\''").replace(":", "\\:")
    return ",".join((
        "zscale=min=709:tin=709:pin=709:rin=limited:t=linear:r=full,format=gbrp16le",
        *passes,
        "zscale=tin=linear:pin=709:rin=full:t=709:r=full,format=gbrp16le",
        f"lut3d=file='{lut}':interp=tetrahedral",
        "zscale=m=709:t=709:p=709:r=limited:dither=ordered,format=yuv420p",
    ))


def raw_media(clips, inserts, program):
    # Return the native file and its zero-based frame for any program frame.
    offset = 0
    for after, name, length in INSERTS:
        start = after + offset + 1
        if start <= program < start + length:
            return inserts / name, program - start
        if program >= start + length:
            offset += length
    if program >= CODA_START:
        return inserts / CODA_FILENAME, program - CODA_START
    f = program - offset
    start, _, path = next(item for item in clips if item[0] <= f <= item[1])
    return path, f - start


def moving_gray(path):
    blob = subprocess.check_output([*FFMPEG, "-threads", "4", "-i", str(path), "-map", "0:v:0",
                                   "-vf", "scale=160:90:flags=area", "-pix_fmt", "gray", "-an",
                                   "-c:v", "rawvideo", "-f", "rawvideo", "-"])
    return np.frombuffer(blob, "uint8").reshape(-1, 90, 160)


def shot_ranges():
    shots = [(program_frame(a), program_frame(b)) for a, b in CUTS if b <= SOURCE_FRAMES]
    for after, _, length in INSERTS:
        start = program_frame(after) + 1
        shots.append((start, start + length - 1))
    shots.append((CODA_START, CODA_START + CODA_FRAMES - 1))
    return sorted(shots)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def audio_hash(path):
    result = subprocess.check_output([*FFMPEG, "-i", str(path), "-map", "0:a:0",
                                      "-c:a", "copy", "-f", "hash", "-hash", "sha256", "-"])
    return result.decode().strip().partition("=")[2]


def verify(stage, clips, inserts, wav, photo_credit=None, photo_metadata=None):
    result = {"mix_sha256": digest(wav), "files": {}, "shots": []}
    expected_sound = audio_hash(BASELINE) if BASELINE.is_file() else None
    main = None
    for edition, name in VIDEO.items():
        path = stage / "film" / name
        size = (3840, 2160) if edition == "4K" else (1920, 1080)
        finish.verify_release(path, size)
        metadata = json.loads(subprocess.check_output(["ffprobe","-v","error","-show_entries","format_tags=comment",
                                                       "-of","json",str(path)]))
        comment = metadata["format"].get("tags", {}).get("comment", "")
        if SENTINEL not in comment or finish.CREDIT not in comment or (photo_metadata and photo_metadata not in comment):
            raise ValueError(f"Missing cartography or satellite attribution in {path.name}")
        credit_luma = closing_credit_check(path, size, photo_credit=photo_credit)
        audio = audio_hash(path)
        if expected_sound and audio != expected_sound:
            raise ValueError(f"Audio differs from the locked documentary release in {path}")
        expected_sound = audio
        frames = moving_gray(path)
        if len(frames) != PROGRAM_FRAMES or frames[-1].max() > 2 or frames[:-37].mean((1, 2)).min() < 3.5:
            raise ValueError(f"Unexpected black, missing or extra frames in {path}")
        result["files"][edition] = {"file": name, "size": size, "frames": len(frames), "fps": FPS,
                                    "seconds": len(frames) / FPS, "audio_aac_sha256": audio,
                                    "sha256": digest(path), "bytes": path.stat().st_size,
                                    "metadata_comment": comment, "closing_credit_frame": CREDIT_FRAME,
                                    "closing_credit_mean_luma": credit_luma,
                                    "historical_titles": historical_title_check(path, size)}
        if edition == "4K":
            main = frames
    board = Image.new("RGB", (200 * 5, 112 * 3))
    for i, (a, b) in enumerate(shot_ranges()):
        f = (a + b) // 2
        path, offset = raw_media(clips, inserts, f)
        original = moving_gray(path)[offset, :60].astype("float32")
        done = main[f - 1, :60].astype("float32")
        correlation = float(np.corrcoef(original.ravel(), done.ravel())[0, 1])
        motion = np.abs(np.diff(main[a-1:min(b, PROGRAM_FRAMES-37), :60].astype("int16"), axis=0))
        distinct = int(np.count_nonzero(np.any(motion, axis=(1, 2)))) + 1
        if not np.isfinite(correlation) or correlation < .90 or distinct <= 1:
            raise ValueError(f"Camera/source mismatch in shot {i+1}, frame {f}")
        result["shots"].append({"first": a, "last": b, "matched_frame": f,
                                "source_correlation": round(correlation, 4),
                                "distinct_frames_before_fade": distinct})
        pixels = subprocess.check_output([*FFMPEG, "-ss", f"{(f-1)/FPS:.9f}", "-threads", "2",
                                          "-i", str(stage/"film"/VIDEO["4K"]), "-frames:v", "1",
                                          "-vf", "scale=200:112:flags=lanczos", "-pix_fmt", "rgb24",
                                          "-f", "rawvideo", "-"])
        board.paste(Image.frombytes("RGB", (200,112), pixels), (i%5*200, i//5*112))
    board.save(stage / "camera-check.jpg", quality=93)
    (stage / "verification.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")


def stage_release(folder, main, inserts, wav, optical_kernel=(1, 4, 54, 4, 1), photo_credit=None, photo_metadata=None):
    folder = folder.resolve()
    if (folder / "film") == BASELINE.parent:
        raise ValueError("Use a working directory for the staged edition")
    clips, size = finish.list_clips(main)
    if size != (3840,2160):
        raise ValueError(f"Expected native UHD footage, received {size}")
    folder.mkdir(parents=True, exist_ok=True)
    # The original assembler holds its grade in a module setting. This process supplies a
    # local replacement while reusing its frame grid, title rendering, sound handling and encoder.
    previous = finish.GRADE, finish.map_credit, finish.METADATA
    with tempfile.TemporaryDirectory(prefix="seoul-optics-") as tmp:
        try:
            finish.GRADE = camera_filter(Path(tmp), optical_kernel)
            finish.map_credit = lambda w,h: closing_credits(w,h,photo_credit)
            comment = f"{finish.METADATA[-1]} {SENTINEL}."
            if photo_metadata:
                comment += " " + photo_metadata
            finish.METADATA = [*finish.METADATA[:-1], comment]
            finish.publish_pair(main, inserts, wav, folder/"film"/VIDEO["4K"], folder/"film"/VIDEO["1080p"])
        finally:
            finish.GRADE, finish.map_credit, finish.METADATA = previous
    verify(folder, clips, inserts, wav, photo_credit, photo_metadata)


def publish(folder):
    folder = folder.resolve()
    proof = json.loads((folder / "verification.json").read_text())
    films = ROOT / "film"
    for edition,name in VIDEO.items():
        path = folder/"film"/name
        if path.resolve() == (films/name).resolve() or digest(path) != proof["files"][edition]["sha256"]:
            raise ValueError(f"Staged file does not match the verified edition: {path}")
    # Replace the reviewed encodes by rename. Roll the first file back if its companion fails.
    with tempfile.TemporaryDirectory(dir=films) as previous:
        replaced = []
        try:
            for name in VIDEO.values():
                target = films/name
                if target.exists():
                    os.link(target, Path(previous)/name)
                os.replace(folder/"film"/name, target)
                replaced.append(name)
        except BaseException:
            for name in reversed(replaced):
                (films/name).replace(folder/"film"/name)
                backup = Path(previous)/name
                if backup.exists():
                    backup.replace(films/name)
            raise


# Each side is a native 960-pixel-wide crop. The baseline is the distributed 4K movie.
# Native frame choices avoid a camera cut inside any excerpt.
CASES = (
    ("철근", 150, .49, .52),
    ("콘크리트", program_frame(140), .49, .53),
    ("외장 유리", program_frame(720), .58, .42),
    ("불꽃", program_frame(1064), .52, .25),
)


def compare_metrics(video, dest, count):
    numbers = [i * count + count // 2 for i in range(len(CASES))]
    choose = "select=" + "+".join(f"eq(n\\,{n})" for n in numbers)
    data = subprocess.check_output([*FFMPEG, "-i", str(video), "-vf", choose, "-fps_mode", "vfr",
                                   "-an", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"])
    pairs = np.frombuffer(data, "uint8").reshape(len(CASES), 936, 1920, 3)
    weights = np.array((.2126, .7152, .0722))
    stats = []
    for (label, first, _, _), frame in zip(CASES, pairs, strict=True):
        old, new = np.hsplit(frame[:864] @ weights, 2)
        old_edge = np.abs(np.diff(old, axis=1))
        new_edge = np.abs(np.diff(new, axis=1))
        strong = old_edge > np.percentile(old_edge, 90)
        bright = old > np.percentile(old, 98)
        correlation = float(np.corrcoef(old.ravel(), new.ravel())[0,1])
        if not np.isfinite(correlation) or correlation < .95:
            raise ValueError(f"The baseline and the candidate show different footage in {label}")
        stats.append({"shot": label, "program_frame": first + count // 2,
                      "luma_mean_before": round(float(old.mean()), 2),
                      "luma_mean_after": round(float(new.mean()), 2),
                      "high_gradient_ratio": round(float(new_edge[strong].mean() / old_edge[strong].mean()), 4),
                      "top_two_percent_luma_change": round(float((new[bright] - old[bright]).mean()), 2),
                      "source_match": round(correlation, 4)})
    (dest / "comparison.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n")


def compare(dest, main, inserts, baseline):
    dest.mkdir(parents=True, exist_ok=True)
    clips, size = finish.list_clips(main)
    if size != (3840,2160):
        raise ValueError("The comparison crops require 4K source media")
    count = 36
    with tempfile.TemporaryDirectory(prefix="seoul-optics-") as tmp:
        tmp = Path(tmp)
        grade = camera_filter(tmp)
        parts = []
        for i,(label,f,cx,cy) in enumerate(CASES):
            source, off = raw_media(clips, inserts, f)
            args = [*FFMPEG, "-filter_complex_threads", "3", "-threads", "2", "-ss", f"{(f-1)/FPS:.9f}",
                    "-i", str(baseline)]
            # Normal render segments are shorter than the excerpt. Read every intersecting GOP.
            first_insert = program_frame(INSERTS[0][0]) + 1
            if first_insert <= f < first_insert + INSERTS[0][2]:
                args += ["-threads", "2", "-i", str(source)]
            else:
                offset = sum(n for pos, _, n in INSERTS if program_frame(pos) < f)
                raw = f - offset
                listing = tmp/f"native-{i}.ffconcat"
                off = finish.ffconcat(clips,raw,raw+count-1,listing)
                args += ["-threads", "2", "-f", "concat", "-safe", "0", "-i", str(listing)]
            banner = Image.new("RGB", (1920,72), (26,29,31))
            draw = ImageDraw.Draw(banner)
            for x, title in ((24,"기존 완성본"),(984,"후반 시험")):
                draw.text((x,36), f"{title}   ·   {label}", font=finish.font(31,"body"), fill=(242,239,231), anchor="lm")
            banner.save(tmp/"labels.png")
            args += ["-loop","1","-framerate","24","-i",str(tmp/"labels.png")]
            x = max(0,min(3840-960,round((3840*cx-480)/2)*2))
            y = max(0,min(2160-864,round((2160*cy-432)/2)*2))
            crop = f"crop=960:864:{x}:{y},setsar=1"
            graph = (f"[0:v]trim=end_frame={count},settb=1/{FPS},setpts=N,{crop}[a];"
                     f"[1:v]trim=start_frame={off}:end_frame={off+count},settb=1/{FPS},setpts=N,{grade},{crop}[b];"
                     "[a][b]hstack=inputs=2,pad=1920:936:0:0,format=yuv420p[ab];"
                     "[ab][2:v]overlay=0:864:shortest=1[v]")
            part = tmp/f"pair-{i}.mp4"
            subprocess.run(args+["-filter_complex",graph,"-map","[v]","-an","-frames:v",str(count),
                                 "-r",str(FPS),"-video_track_timescale","24000","-c:v","libx264","-crf","14","-preset","fast","-threads","4",
                                 "-pix_fmt","yuv420p",*finish.COLOR,str(part)],check=True)
            parts.append(part)
        listing = tmp/"edit.ffconcat"
        listing.write_text("ffconcat version 1.0\n" + "".join(f"file '{p}'\nduration {count/FPS:.9f}\n" for p in parts))
        target = dest/"camera-comparison.mp4"
        with tempfile.TemporaryDirectory(dir=dest) as work:
            staged = Path(work)/target.name
            subprocess.run([*FFMPEG,"-f","concat","-safe","0","-i",str(listing),"-c","copy","-movflags","+faststart",str(staged)],check=True)
            v = finish.stream(finish.probe(staged),"video")
            if int(v["nb_frames"]) != len(parts)*count:
                raise ValueError("Incomplete A/B comparison")
            compare_metrics(staged, tmp, count)
            staged.replace(target)
            (dest / "comparison.json").write_bytes((tmp / "comparison.json").read_bytes())
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    c = sub.add_parser("compare")
    c.add_argument("out", type=Path)
    c.add_argument("--baseline", type=Path, default=BASELINE)
    c.add_argument("--segments",type=Path,default=ROOT/"build"/"cinematic-main")
    c.add_argument("--inserts",type=Path,default=ROOT/"build"/"cinematic-inserts")
    s = sub.add_parser("stage")
    s.add_argument("out",type=Path)
    s.add_argument("--segments",type=Path,required=True)
    s.add_argument("--inserts",type=Path,required=True)
    s.add_argument("--audio",type=Path,default=MIX)
    sub.add_parser("publish").add_argument("out",type=Path)
    args = parser.parse_args()
    if args.action == "compare":
        print(compare(args.out, args.segments, args.inserts, args.baseline), flush=True)
    elif args.action == "stage":
        stage_release(args.out, args.segments, args.inserts, args.audio)
    else:
        publish(args.out)
