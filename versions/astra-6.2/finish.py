"""Assemble the 24 fps Seoul film and optionally make a 1080p viewing copy."""
import argparse
from functools import lru_cache
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from src.edit import CODA_FILENAME, CODA_FRAMES, CODA_START, FPS, INSERTS, PROGRAM_FRAMES, SOURCE_FRAMES, program_frame


ROOT = Path(__file__).resolve().parent
FRAMES = PROGRAM_FRAMES
SECONDS = FRAMES // FPS
CREDIT = "Map data © OpenStreetMap contributors"
# Native frame numbers. The construction unfolds for long stretches without a caption.
LOWER_THIRDS = (
    (16, 91, "2010.11.11", "잠실, 롯데월드타워 건축허가"),
    (119, 177, "2011.06.04–05", "기초 콘크리트 타설"),
    (430, 479, "2015.03.24", "100층 도달"),
    (636, 687, "2016.03.16", "마지막 철골, 555m"),
    (805, 866, "2016.12", "롯데월드타워 완공"),
    (909, 972, "2017.04.02", "석촌호수, 개장 전야"),
)
GRADE = (
    "scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=gbrp16le,"
    "curves=interp=pchip:master='0/0.003 0.12/0.111 0.34/0.325 0.55/0.555 "
    "0.76/0.773 0.94/0.942 1/0.996',"
    "scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p"
)
COLOR = [
    "-color_primaries", "bt709", "-color_trc", "bt709",
    "-colorspace", "bt709", "-color_range", "tv",
    "-x264-params", "colorprim=bt709:transfer=bt709:colormatrix=bt709",
]
METADATA = [
    "-metadata", "title=서울, 555미터 | 롯데월드타워",
    "-metadata", f"comment=Architectural reconstruction and digital fireworks. {CREDIT}, ODbL.",
]


@lru_cache
def font(size, face):
    if face == "title":
        choices = [
            ("/System/Library/Fonts/Supplemental/AppleMyungjo.ttf", 0),
            ("/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc", 1),
            ("/System/Library/Fonts/AppleSDGothicNeo.ttc", 0),
            ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 1),
        ]
    else:
        choices = [
            ("/System/Library/Fonts/AppleSDGothicNeo.ttc", 2 if face == "body" else 0),
            ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 1),
        ]
    variable = "SEOUL_FONT_TITLE" if face == "title" else "SEOUL_FONT_KO"
    if override := os.environ.get(variable):
        choices.insert(0, (override, 0))
    for name, index in choices:
        if Path(name).is_file():
            return ImageFont.truetype(name, size, index=index)
    raise RuntimeError(f"Set {variable} to a local font file")


def typeset(w, h, date=None, label=None):
    closing = date is None
    plate = Image.new("RGBA", (round(w * .50), round(h * (.115 if closing else .067))))
    draw = ImageDraw.Draw(plate)
    ink = (245, 243, 236, 252)
    quiet = (236, 231, 220, 242)
    x = round(w * .008)
    if closing:
        draw.text((x, round(h * .010)), "서울, 555미터", font=font(round(h * .047), "title"), anchor="lt", fill=ink)
        draw.text((x, round(h * .073)), "2017.04.03   롯데월드타워 정식 개장",
                  font=font(round(h * .0215), "body"), anchor="lt", fill=quiet)
    else:
        baseline = round(h * .045)
        day = font(round(h * .023), "date")
        draw.text((x, baseline), date, font=day, anchor="ls", fill=quiet)
        text_x = round(x + draw.textlength(date, font=day) + w * .010)
        draw.text((text_x, baseline), label, font=font(round(h * .028), "body"), anchor="ls", fill=ink)
    # The shadow follows the glyphs. The scene remains visible all around the text.
    alpha = plate.getchannel("A")
    shadow = Image.new("RGBA", plate.size, (7, 12, 16, 0))
    spread = alpha.filter(ImageFilter.MaxFilter(max(3, int(h * .0014) * 2 + 1)))
    shadow.putalpha(spread.filter(ImageFilter.GaussianBlur(h * .0021)).point(lambda n: min(233, round(n * 1.36))))
    result = Image.new("RGBA", plate.size)
    result.alpha_composite(shadow, (0, round(h * .0012)))
    return Image.alpha_composite(result, plate)


def map_credit(w, h):
    badge = Image.new("RGBA", (round(w * .40), round(h * .044)))
    draw = ImageDraw.Draw(badge)
    draw.text((badge.width - 3, 4), CREDIT, font=font(round(h * .013), "date"), anchor="rt",
              fill=(236, 235, 226, 236), stroke_width=max(1, round(h * .0009)), stroke_fill=(19, 27, 36, 215))
    return badge


def probe(path):
    output = subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)])
    return json.loads(output)["streams"]


def stream(streams, kind):
    return next(s for s in streams if s["codec_type"] == kind)


def require_mix(audio):
    if (audio["channels"] != 2 or int(audio["sample_rate"]) != 48000
            or abs(float(audio["duration"]) - SECONDS) > .0001):
        raise ValueError(f"The release needs {SECONDS} seconds of stereo, 48 kHz sound")


def verify_release(path, size):
    tracks = probe(path)
    v, a = stream(tracks, "video"), stream(tracks, "audio")
    if ((v["width"], v["height"]) != size or int(v["nb_frames"]) != FRAMES
            or v["avg_frame_rate"] != "24/1" or abs(float(v["duration"]) - SECONDS) > .0001
            or v["codec_name"] != "h264" or v["pix_fmt"] != "yuv420p"
            or any(v.get(field) != "bt709" for field in ("color_primaries", "color_transfer", "color_space"))
            or v.get("color_range") != "tv"):
        raise ValueError(f"Unexpected picture format in {path}")
    if a["codec_name"] != "aac":
        raise ValueError(f"Expected AAC sound in {path}")
    require_mix(a)


def list_clips(folder):
    clips = []
    expected = 1
    size = None
    for path in sorted(folder.rglob("clip-*.mp4"), key=lambda f: f.name):
        first, last = map(int, path.stem.split("-")[1:])
        v = stream(probe(path), "video")
        wh = (v["width"], v["height"])
        if (first != expected or v["r_frame_rate"] != "24/1" or v["avg_frame_rate"] != "24/1"
                or int(v["nb_frames"]) != last - first + 1 or (size and wh != size)):
            raise ValueError(f"Unexpected segment {path}, expected frame {expected}")
        size, expected = wh, last + 1
        clips.append((first, last, path.resolve()))
    if expected != SOURCE_FRAMES + 1:
        raise ValueError(f"Incomplete source, next expected frame is {expected}")
    return clips, size


def ffconcat(clips, first, last, dest):
    # A clip can cross an edit point. The decoder prerolls it and trim uses exact
    # frame numbers, which also works for an already joined 48-second source.
    included = [(a, b, p) for a, b, p in clips if a <= last and first <= b]
    rows = ["ffconcat version 1.0"]
    for a, b, path in included:
        escaped = str(path).replace("'", "'\\''")
        rows.extend([f"file '{escaped}'", f"duration {(b - a + 1) / FPS:.9f}"])
    dest.write_text("\n".join(rows) + "\n")
    return first - included[0][0]


def add_plate(args, graph, img, number, start, end, fade_in, fade_out, x, y):
    length = end - start + 1
    args.extend(["-threads", "1", "-loop", "1", "-framerate", str(FPS), "-t", f"{length / FPS:.9f}",
                 "-i", str(img)])
    # Six camera reels and the mixed audio precede the overlaid type.
    caption = f"[{number + 6}:v]format=rgba"
    if fade_in:
        caption += f",fade=t=in:s=0:n={fade_in}:alpha=1"
    if fade_out:
        caption += f",fade=t=out:s={max(0, length - 1 - fade_out)}:n={fade_out}:alpha=1"
    graph.append(caption + ",scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuva420p"
                 + f",settb=1/{FPS},setpts=PTS+{start - 1}[plate{number}]")
    graph.append(f"[v{number - 1}][plate{number}]overlay=x={x}:y={y}:eof_action=pass:repeatlast=0[v{number}]")


def run(folder, dst, wav, inserts):
    clips, size = list_clips(folder)
    require_mix(stream(probe(wav), "audio"))
    w, h = size
    dst = dst.resolve()
    dst.parent.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    with tempfile.TemporaryDirectory(dir=dst.parent) as temp:
        temp = Path(temp)
        args = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-xerror", "-filter_complex_threads", "3"]
        graph = []
        first = 1
        cut_ends = [item[0] for item in INSERTS] + [SOURCE_FRAMES]
        for i, last in enumerate(cut_ends):
            listing = temp / f"cut-{i}.ffconcat"
            skip = ffconcat(clips, first, last, listing)
            length = last - first + 1
            args.extend(["-threads", "2", "-f", "concat", "-safe", "0", "-i", str(listing)])
            n = i * 2
            graph.append(f"[{n}:v]trim=start_frame={skip}:end_frame={skip + length},"
                         f"settb=1/{FPS},setpts=N,setsar=1,{GRADE}[s{n}]")
            if i < len(INSERTS):
                _, filename, next_length = INSERTS[i]
            else:
                filename, next_length = CODA_FILENAME, CODA_FRAMES
            path = inserts / filename
            v = stream(probe(path), "video")
            if ((v["width"], v["height"]) != size or int(v["nb_frames"]) != next_length
                    or v["avg_frame_rate"] != "24/1"):
                raise ValueError(f"{filename} needs {next_length} frames at 24 fps, {w}×{h}")
            args.extend(["-threads", "2", "-i", str(path)])
            graph.append(f"[{n+1}:v]settb=1/{FPS},setpts=N,setsar=1,{GRADE}[s{n+1}]")
            first = last + 1
        args.extend(["-i", str(wav)])
        graph.append(f"[s0][s1][s2][s3][s4][s5]concat=n=6:v=1:a=0,settb=1/{FPS},setpts=N[v0]")

        for num, (a, b, date, label) in enumerate(LOWER_THIRDS, 1):
            img = temp / f"date-{num}.png"
            typeset(w, h, date, label).save(img)
            add_plate(args, graph, img, num, program_frame(a), program_frame(b), 7, 7,
                      round(w * .042), round(h * .865))

        num += 1
        title = temp / "title.png"
        typeset(w, h).save(title)
        add_plate(args, graph, title, num, CODA_START + 5, FRAMES, 12, 0,
                  round(w * .042), round(h * .794))
        num += 1
        badge = temp / "credit.png"
        map_credit(w, h).save(badge)
        add_plate(args, graph, badge, num, CODA_START + 18, FRAMES, 10, 0,
                  round(w * .561), round(h * .938))
        graph.append(f"[v{num}]fade=t=out:s={FRAMES - 37}:n=36,"
                     "setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709[vout]")

        staged = temp / "release.mp4"
        args.extend(["-filter_complex", ";".join(graph), "-map", "[vout]", "-map", "6:a:0",
                     "-t", str(SECONDS), "-r", str(FPS), "-c:v", "libx264", "-threads", "6",
                     "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", *COLOR, "-c:a", "aac",
                     "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", *METADATA, str(staged)])
        subprocess.run(args, check=True)
        verify_release(staged, size)
        staged.replace(dst)
    print(json.dumps({"file": dst.name, "frames": FRAMES, "seconds": SECONDS, "size": size,
                      "bytes": dst.stat().st_size, "encode_seconds": round(time.perf_counter() - started, 2)},
                     ensure_ascii=False), flush=True)


def web_edition(master, dst):
    verify_release(master, (3840, 2160))
    dst = dst.resolve()
    if master.resolve() == dst:
        raise ValueError("The web edition needs a separate output path")
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as temp:
        staged = Path(temp) / "1080p.mp4"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-xerror", "-i", str(master),
                        "-map", "0:v:0", "-map", "0:a:0", "-vf", "scale=1920:1080:flags=lanczos,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p",
                        "-threads", "6", *COLOR, "-c:a", "copy", "-movflags", "+faststart", *METADATA,
                        str(staged)], check=True)
        verify_release(staged, (1920, 1080))
        staged.replace(dst)
    print(json.dumps({"file": dst.name, "size": [1920, 1080], "frames": FRAMES, "seconds": SECONDS,
                      "bytes": dst.stat().st_size}, ensure_ascii=False), flush=True)


def publish_pair(segments, inserts, wav, master, web):
    # Both editions are staged on the destination volume, fully decoded, then replaced.
    # Previous regular files remain available throughout encoding and validation.
    master, web = master.resolve(), web.resolve()
    if master == web:
        raise ValueError("Choose distinct master and web filenames")
    master.parent.mkdir(parents=True, exist_ok=True)
    web.parent.mkdir(parents=True, exist_ok=True)
    with (tempfile.TemporaryDirectory(dir=master.parent) as work,
          tempfile.TemporaryDirectory(dir=web.parent) as web_work):
        work = Path(work)
        staged_master, staged_web = work / master.name, Path(web_work) / web.name
        run(segments, staged_master, wav, inserts)
        web_edition(staged_master, staged_web)
        for staged in (staged_master, staged_web):
            subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-threads", "4", "-i", str(staged),
                            "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-"], check=True)
        prior_master = work / "previous-4K.mp4"
        if master.is_file():
            os.link(master, prior_master)
        staged_master.replace(master)
        try:
            staged_web.replace(web)
        except BaseException:
            if prior_master.is_file():
                prior_master.replace(master)
            else:
                master.unlink()
            raise
    print(f"Published {master.name} and {web.name}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("segments", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--audio", type=Path, default=ROOT / "Seoul 555 - Documentary.wav")
    parser.add_argument("--inserts", type=Path, default=ROOT / "build" / "cinematic-inserts")
    parser.add_argument("--web-1080p", type=Path)
    options = parser.parse_args()
    if options.web_1080p:
        publish_pair(options.segments, options.inserts, options.audio, options.output, options.web_1080p)
    else:
        run(options.segments, options.output, options.audio, options.inserts)
