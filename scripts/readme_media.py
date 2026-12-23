"""Rebuild the comparison stills, moving preview and edit chart used by the README files."""
import argparse
import hashlib
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SCENES = json.loads((ROOT / "scripts/scenes.json").read_text(encoding="utf-8"))
OUT = ROOT / "docs/media/compare"
FPS = 24
FILMS = SCENES["films"]


def grab(movie, frame, size, count=1, step=1, crop=None):
    """Decode `count` frames as RGB, starting at a 1-based programme frame."""
    chain = [f"select='not(mod(n,{step}))'"] if step > 1 else []
    if crop:
        x, y, w, h = crop
        chain.append(f"crop={w}:{h}:{x}:{y}")
    chain.append(f"scale={size[0]}:{size[1]}:flags=lanczos+accurate_rnd,format=rgb24")
    args = ["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{max((frame - 1) / FPS - .005, 0):.4f}",
            "-i", str(movie), "-map", "0:v:0", "-an", "-vf", ",".join(chain), "-fps_mode", "passthrough",
            "-frames:v", str(count), "-f", "rawvideo", "-"]
    data = np.frombuffer(subprocess.run(args, check=True, stdout=subprocess.PIPE).stdout, np.uint8)
    if data.size != count * size[0] * size[1] * 3:
        raise ValueError(f"Movie ends too early: {movie}, frame {frame}")
    return data.reshape(count, size[1], size[0], 3)


def shot(film, frame):
    """First and last programme frame of the cut that holds `frame`."""
    starts = [c[0] for c in FILMS[film]["cuts"]] + [FILMS[film]["end"] + 1]
    return next((a, b - 1) for a, b in zip(starts, starts[1:]) if a <= frame < b)


def movie(film, titled=False):
    data = FILMS[film]
    return ROOT / (data.get("titled", data["file"]) if titled else data["file"])


def stills():
    jobs = [(f"{s['id']}-{film}.jpg", film, frame, None, s.get("titled", False))
            for s in SCENES["stages"] for film, frame in s["frames"].items()]
    jobs += [(f"{d['id']}-{d['film']}.jpg", d["film"], d["frame"], d.get("crop"), False) for d in SCENES["details"]]

    def save(job):
        name, film, frame, crop, titled = job
        source = movie(film, titled)
        Image.fromarray(grab(source, frame, (1280, 720), crop=crop)[0]).save(
            OUT / name, quality=87, optimize=True, progressive=True)
        return dict(file=name, film=str(source.relative_to(ROOT)), frame=frame,
                    seconds=round((frame - 1) / FPS, 3), crop_xywh=crop or [0, 0, 3840, 2160])

    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(save, jobs))
    used = sorted({r["film"] for r in rows})
    digests = {}
    for name in used:
        with (ROOT / name).open("rb") as handle:
            digests[name] = hashlib.file_digest(handle, "sha256").hexdigest()
    (OUT / "stills.json").write_text(json.dumps(
        {"frame_numbering": "1-based programme frames, 24 fps", "image_wh": [1280, 720], "masters_sha256": digests,
         "images": rows}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(rows)} stills, {sum((OUT / r['file']).stat().st_size for r in rows) / 1e6:.1f} MB")


def preview(seconds, quality, font):
    """One strip per stage: the three films side by side, 12 frames per second."""
    w, h, gap, bar, rate = 400, 225, 6, 36, 12
    n = round(seconds * rate)
    wide = 3 * w + 2 * gap
    face = ImageFont.truetype(str(font), 18)

    def clip(job):
        stage, film = job
        frame, (first, last) = stage["frames"][film], shot(film, stage["frames"][film])
        span = (n - 1) * 2 + 1
        start = min(max(frame - span // 2, first + 1), last - span)
        return grab(movie(film), max(start, first), (w, h), n, 2)

    jobs = [(s, film) for s in SCENES["stages"] for film in FILMS]
    with ThreadPoolExecutor(4) as pool:
        clips = list(pool.map(clip, jobs))
    label = Image.new("RGB", (wide, bar), "#191919")
    draw = ImageDraw.Draw(label)
    for i, data in enumerate(FILMS.values()):
        draw.text((i * (w + gap) + w / 2, bar / 2), data["label"], font=face, fill="#efefef", anchor="mm")
    label = np.asarray(label)
    with TemporaryDirectory() as temporary:
        k = 0
        for s in range(len(SCENES["stages"])):
            for t in range(n):
                sheet = np.full((h + bar, wide, 3), 25, np.uint8)
                for i in range(3):
                    sheet[:h, i * (w + gap):i * (w + gap) + w] = clips[s * 3 + i][t]
                sheet[h:] = label
                Image.fromarray(sheet).save(Path(temporary) / f"{k:04d}.png", compress_level=1)
                k += 1
        target = OUT / "preview.webp"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-framerate", str(rate), "-i",
                        f"{temporary}/%04d.png", "-c:v", "libwebp_anim", "-quality", str(quality),
                        "-compression_level", "6", "-loop", "0", str(target)], check=True)
    print(f"preview: {k} frames, {k / rate:.1f} s, {target.stat().st_size / 1e6:.2f} MB")


PHASES = {"ground": "#84b9f3", "frame": "#519ced", "facade": "#257de0", "complete": "#1b64be", "eve": "#0e3d7e",
          "archive": "#c2c2c2"}
PRETENDARD = Path.home() / "Library/Fonts/Pretendard-Regular.otf"
WORDS = {
    "en": dict(font="Pretendard", face=PRETENDARD, ground="Below ground", frame="Structure", facade="Façade", complete="Completed tower",
               eve="Eve of opening", archive="Archive photograph", length="{m}:{s:02d}", tail=" + 3 s of sound",
               cuts="{n} cuts", mean="{v:.1f} s per cut on average"),
    "ko": dict(font="Pretendard", face=PRETENDARD, ground="지하 공사", frame="골조", facade="유리 외장", complete="준공한 모습",
               eve="개장 전야", archive="기록 사진", length="{m}분 {s}초", tail=" + 소리 3초",
               cuts="{n}컷", mean="한 컷 평균 {v:.1f}초"),
    "ja": dict(font="Hiragino Sans", face="/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc", ground="地下工事", frame="躯体", facade="ガラス外装", complete="竣工後",
               eve="開業前夜", archive="記録写真", length="{m}分{s}秒", tail=" + 音だけの3秒",
               cuts="{n}カット", mean="1カット平均{v:.1f}秒"),
}


def lengths(film):
    data = FILMS[film]
    starts = [c[0] for c in data["cuts"]] + [data["end"] + 1]
    return [((a - 1) / FPS, (b - a) / FPS, phase) for (a, phase), b in zip(data["cuts"], starts[1:])]


def edit():
    """Every cut in the three films on one time axis, coloured by construction phase."""
    width, left, top, bar, pitch = 880, 20, 86, 28, 74
    scale = (width - 2 * left) / max(d["end"] / FPS for d in FILMS.values())
    base = top + pitch * 2 + bar + 16
    for lang, w in WORDS.items():
        face = ImageFont.truetype(str(w["face"]), 13)
        svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{base + 34}" '
               f'font-family="{w["font"]}, sans-serif" font-size="13" fill="#666666">',
               f'<rect width="{width}" height="{base + 34}" fill="#ffffff"/>']
        x = left
        for phase, colour in PHASES.items():
            svg.append(f'<rect x="{x}" y="16" width="12" height="12" rx="3" fill="{colour}"/>'
                       f'<text x="{x + 18}" y="26.5" fill="#191919">{w[phase]}</text>')
            x += 18 + 24 + face.getlength(w[phase])
        for s in range(0, 101, 20):
            at = left + s * scale
            rows = "".join(f"M{at:.1f} {top + i * pitch - 5}V{base if i == 2 else top + i * pitch + bar + 5}" for i in range(3))
            svg.append(f'<path d="{rows}" stroke="#e7e7e7"/>'
                       f'<text x="{at:.1f}" y="{base + 18}" font-size="12" text-anchor="{"start" if s == 0 else "middle"}">'
                       f'{s // 60}:{s % 60:02d}</text>')
        svg.append(f'<path d="M{left} {base}H{width - left}" stroke="#c2c2c2"/>')
        for i, (film, data) in enumerate(FILMS.items()):
            y, cuts, total = top + i * pitch, lengths(film), data["end"] / FPS
            note = " · ".join([w["length"].format(m=int(total) // 60, s=int(total) % 60) + (w["tail"] if "titled" in data else ""),
                               w["cuts"].format(n=len(cuts)), w["mean"].format(v=total / len(cuts) + 1e-6)])
            svg.append(f'<text x="{left}" y="{y - 11}"><tspan font-size="14" font-weight="600" fill="#191919">'
                       f'{data["label"]}</tspan><tspan dx="10">{note}</tspan></text>')
            for start, span, phase in cuts:
                svg.append(f'<rect x="{left + start * scale + 1:.2f}" y="{y}" width="{span * scale - 2:.2f}" '
                           f'height="{bar}" rx="3" fill="{PHASES[phase]}"/>')
        target = OUT / f"edit-{lang}.png"
        subprocess.run(["rsvg-convert", "--zoom", "2", "-o", str(target)], input="\n".join(svg + ["</svg>"]).encode(), check=True)
        print(target.name, target.stat().st_size)
    for film in FILMS:
        cuts, total = lengths(film), FILMS[film]["end"] / FPS
        print(film, len(cuts), f"{total:.2f}", " ".join(
            f"{p}={(s := sum(c[1] for c in cuts if c[2] == p)):.2f}s/{100 * s / total:.1f}%" for p in PHASES))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("what", nargs="*", metavar="stills | edit | preview", help="Parts to rebuild. All three when omitted")
    cli.add_argument("--seconds", type=float, default=1.25, help="Length of each stage in the preview")
    cli.add_argument("--quality", type=int, default=56)
    cli.add_argument("--font", type=Path, default=Path.home() / "Library/Fonts/Pretendard-SemiBold.otf")
    options = cli.parse_args()
    parts = ("stills", "edit", "preview")
    what = options.what or parts
    if set(what) - set(parts):
        cli.error(f"choose from {', '.join(parts)}")
    OUT.mkdir(parents=True, exist_ok=True)
    if "stills" in what:
        stills()
    if "edit" in what:
        edit()
    if "preview" in what:
        preview(options.seconds, options.quality, options.font)


if __name__ == "__main__":
    main()
