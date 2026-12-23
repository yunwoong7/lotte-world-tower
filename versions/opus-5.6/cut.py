"""편집. 컷의 차례와 길이를 정하고, 렌더를 나누고, 조각을 이어 한 편으로 묶는다.

    python cut.py plan [조각의 프레임 수]       run_script에 넘길 작업 목록 (JSON)
    python cut.py title                        끝 제목 → build/title.png
    python cut.py caption s05 [프레임]         그 컷의 자막 한 장만 본다 → build/cap_s05.png
    python cut.py shot s05 조각.mp4 …          조각들을 이어 자막·제목·그레인·페이드를 얹는다 → build/s05.mp4
    python cut.py film                         컷 열넷과 film/한 층씩.wav → film/의 4K와 1080p

자막은 한글 아래에 (영어)를 단다. 왼쪽은 날짜, 오른쪽은 그때의 공사나 층수다. 탑이 올라가는 컷은 렌더에 쓴 식으로 층수를 센다.
title과 caption에는 Pillow와 NumPy, shot과 film에는 ffmpeg(libx265)가 필요하다.
"""
import json, math, os, re, shutil, subprocess, sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent; BUILD, FILM = HERE / "build", HERE / "film"; FPS, TAIL = 24, 3.0
SHOTS = [                                                                                  # 이름, 파일, 시작(초), 프레임 수
    ("s01", "s01_sky", 0, 120), ("s02", "s02_mat", 5, 192), ("s03", "s03_ground", 13, 144), ("s04", "s04_pour", 19, 144), ("s05", "s05_crown", 25, 240),
    ("s06", "s06_beam", 35, 168), ("s07", "s07_bolt", 42, 144), ("s08", "s08_rest", 48, 168), ("s09", "s09_aframe", 55, 168), ("s10", "s10_sky", 62, 168),
    ("s11", "s11_top", 69, 144), ("s12", "s12_glass", 75, 192), ("s13", "s10_seam", 83, 120), ("s14", "s14_light", 88, 360)]
END = SHOTS[-1][2] + SHOTS[-1][3] / FPS                                                    # 그림이 끝나는 때. 소리는 TAIL초 더 울린다
SHOW = (10.6, 1.3)                                                                         # 제목이 뜨기 시작하는 때와 떠오르는 시간 (s14 안에서, 초)
CAPTIONS = dict(                                                                           # 뜨고 지는 때(컷 안에서, 초), 날짜, (영어), 사실, (영어). 셋째가 수면 그 층까지 연도와 층수를 센다. 근거는 README
    s01=[(1.0, 4.65, "2011년 봄", "Spring 2011", "2010년 11월 착공, 터파기", "Excavation. Construction began in November 2010")],
    s02=[(.5, 7.65, "2011년 6월", "June 2011", "기초 콘크리트 31,203m³ 타설", "Foundation concrete poured, 31,203 m³")],
    s03=[(.4, 3.2, "2011년 12월", "December 2011", "지상층 공사 시작", "Above-ground construction begins"), (3.4, 5.65, 22)],
    s04=[(.5, 5.65, "2013년", "2013", "34층 콘크리트 타설", "Concrete pour, 34th floor")],
    s05=[(3.4, 9.9, 71)],
    s06=[(.5, 6.65, "2014년 4월", "April 2014", "71층 도달, 높이 305m", "71st floor reached, 305 m")],
    s07=[(.5, 5.65, "2014년", "2014", "72층 아웃리거 철골 설치", "Outrigger steel, 72nd floor")],
    s08=[(.5, 6.65, "2014년", "2014", "76층 철골 공사", "Steel frame, 76th floor")],
    s09=[(.5, 6.65, "2015년", "2015", "107층 다이아그리드 철골 설치", "Diagrid steel, 107th floor")],
    s10=[(2.0, 6.65, "2015년", "2015", "3월 100층, 12월 123층", "100th floor in March, 123rd in December")],
    s11=[(.5, 5.65, "2016년 3월", "March 2016", "555m 도달, 철골 공사 완료", "Steel topped out at 555 m")],
    s12=[(.5, 7.65, "2016년 10월", "October 2016", "유리 외벽 완성", "Glass façade completed")],
    s13=[(.5, 4.65, "2017년 2월", "February 2017", "준공, 사용승인", "Completed and approved for use")],
    s14=[(.8, 7.0, "2017년 4월", "April 2017", "개장", "Opens to the public")]); SOFT = .6      # SOFT는 뜨고 지는 데 걸리는 시간(초)
RECORD = [(date(2011, 12, 23), 1), (date(2014, 1, 5), 57), (date(2014, 4, 30), 71), (date(2015, 3, 24), 100), (date(2015, 12, 22), 123)]   # 코어 윗면이 그 층에 와 있던 날 (57층은 사진에서 어림)
INK, DARK = (246, 240, 231), (10, 9, 13); BOX = (0, 1500, 3200, 660)                       # 글자와 그늘의 색, 자막 그림이 놓이는 자리 (4K 화소: x, y, 폭, 높이)
NAME = "한 층씩"; FONT = Path(os.environ.get("LWT_FONT", Path.home() / "Library/Fonts"))
NOTE = "지도 자료 © OpenStreetMap contributors (ODbL), 하늘·재질 사진 Poly Haven (CC0), 인체 기본형 Blender Studio (CC0). 자세한 출처와 추정한 부분은 README.md."
ENC = "keyint=48:min-keyint=1:open-gop=0:bframes=5:ref=4:aq-mode=3:aq-strength=0.9:psy-rd=1.6:psy-rdoq=1.0:rd=4:colorprim=bt709:transfer=bt709:colormatrix=bt709:range=limited:log-level=error"

assert all(math.isclose(a[2] + a[3] / FPS, b[2]) for a, b in zip(SHOTS, SHOTS[1:]))


HEAVY = dict(s02=.67, s05=.84, s07=.75, s11=.75, s12=.5)                                   # 한 프레임이 오래 걸리는 컷은 조각을 짧게 (1이 보통)


def plan(size=48):
    """긴 컷을 size 프레임 안팎의 조각으로 고르게 나눈다."""
    J = []
    for s, m, _, n in SHOTS:
        k = max(round(n / size / HEAVY.get(s, 1)), 1); e = [round(n * i / k) for i in range(k + 1)]; J += [dict(shot=m, range=[a + 1, b]) for a, b in zip(e, e[1:])]
    return J


def font(face, size):
    from PIL import ImageFont
    return ImageFont.truetype(str(FONT / f"Pretendard-{face}.otf"), size)


def title(path, w=3840, h=2160):
    """끝 제목. 글자 사이를 벌려 놓고, 뒤에 넓고 흐린 그늘을 둔다."""
    from PIL import Image, ImageDraw, ImageFilter
    im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im); x0, y0 = 2515, 776

    def line(text, face, size, track, x, y, v=255):
        f = font(face, size)
        for c in text: d.text((x, y), c, font=f, fill=v, anchor="ls"); x += (.55 if c == " " else 1) * f.getlength(c) + track * size * (c != " ")
    line("한 층씩", "Light", 158, .20, x0, y0); d.text((x0 + 6, y0 + 98), "(Floor by Floor)", font=font("Light", 66), fill=238, anchor="ls")
    line("롯데월드타워  2010 – 2017", "Regular", 45, .115, x0 + 5, y0 + 226); d.text((x0 + 6, y0 + 290), "(Lotte World Tower)", font=font("Regular", 42), fill=228, anchor="ls")
    sh = im.filter(ImageFilter.GaussianBlur(26)).point(lambda v: min(int(v * 1.1), 255)); a = Image.composite(Image.new("L", (w, h), 255), sh.point(lambda v: int(v * .55)), im)
    rgb = Image.composite(Image.new("RGB", (w, h), INK), Image.new("RGB", (w, h), (14, 12, 18)), im); rgb.putalpha(a); rgb.save(path)


def floor(key, f):
    """그 컷의 f번째 프레임에서 코어 윗면이 와 있는 층. 컷 파일의 prog 식을 그대로 읽는다."""
    m = next(s[1] for s in SHOTS if s[0] == key); e = re.search(r"^prog = (lambda (\w): .*)$", (HERE / "shots" / f"{m}.py").read_text(encoding="utf-8"), re.M); return int(eval(e[1])((f - 1) / FPS if e[2] == "t" else f))


def year(n):
    """코어가 n층에 닿은 해. 기록된 두 날짜 사이는 층수로 고르게 나눈다."""
    (d, a), (e, b) = next(p for p in zip(RECORD, RECORD[1:]) if n <= p[1][1]); return (d + (e - d) * ((n - a) / (b - a))).year


def words(key, c, f):
    """그 프레임에 적을 네 마디: 날짜, (영어), 사실, (영어)."""
    if len(c) > 3: return c[2:]
    n = min(floor(key, f), c[2]); return f"{year(n)}년", f"{year(n)}", f"{n}층", f"Floor {n}"


def caption(left, left_en, right, right_en):
    """자막 한 장(색, 0–1의 알파). 세로선에 두 단을 매단다. 뒤에는 글자를 따라 번진 그림자와, 화면 구석에서 글자까지 이어지는 옅은 그늘을 깐다."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    _, _, W, H = BOX; x, y = 800, 446; g = 42; m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m); T = dict(features=["tnum"]); A, B, C = font("SemiBold", 80), font("Medium", 80), font("Medium", 53)
    d.text((x - g, y), left, font=A, fill=255, anchor="rs", **T); d.text((x - g, y + 78), f"({left_en})", font=C, fill=226, anchor="rs", **T)
    d.text((x + g, y), right, font=B, fill=255, anchor="ls", **T); d.text((x + g, y + 78), f"({right_en})", font=C, fill=226, anchor="ls", **T); d.rectangle((x - 1, y - 64, x + 1, y + 92), fill=165)
    X, Y = np.meshgrid(np.arange(W), np.arange(H)); x1 = x + g + max(B.getlength(right, **T), C.getlength(f"({right_en})", **T)); q = np.clip(1 - np.hypot(np.maximum(X - x1 + 60, 0) / 520, np.maximum(y - 50 - Y, 0) / 390), 0, 1)
    wide = .42 * q * q * (3 - 2 * q); near = .62 * np.clip(np.asarray(m.filter(ImageFilter.GaussianBlur(6)), np.float32) / 170, 0, 1)
    t = np.asarray(m, np.float32) / 255; s = 1 - (1 - wide) * (1 - near); a = 1 - (1 - s) * (1 - t); c = (np.array(DARK, np.float32) * (s * (1 - t))[..., None] + np.array(INK, np.float32) * t[..., None]) / np.maximum(a, 1e-4)[..., None]
    return np.clip(c + .5, 0, 255).astype(np.uint8), a


def captions(key, frames):
    """그 컷의 자막을 프레임마다 한 장씩. 글과 짙기가 같으면 같은 그림을 가리킨다."""
    import numpy as np
    from PIL import Image
    q = BUILD / f"{key}_cap"; shutil.rmtree(q, ignore_errors=True); q.mkdir(parents=True); made = {}; last = None
    for f in frames:
        t = (f - 1) / FPS; c = next((c for c in CAPTIONS[key] if c[0] < t < c[1]), None); k = round(min((t - c[0]) / SOFT, (c[1] - t) / SOFT, 1), 4) if c else 0; w = c and words(key, c, f); p = q / f"{f:04d}.png"
        if (w, k) in made: os.link(made[w, k], p); continue
        if c and w != last: last = w; rgb, a = caption(*w)
        im = Image.fromarray(np.dstack([rgb, np.clip(255 * k * a + np.random.default_rng(3).random(a.shape), 0, 255).astype(np.uint8)])) if c else Image.new("RGBA", BOX[2:])
        im.save(p, compress_level=1); made[w, k] = p
    return q


def grain(path, w=4096, h=2304, sd=2.3, seed=7):
    """고운 필름 알갱이 한 장(10비트 휘도, 가운데 512). 프레임마다 다른 자리에서 잘라 쓴다."""
    import numpy as np
    r = np.random.default_rng(seed); n = r.standard_normal((h, w)).astype(np.float32); n = n + .55 * (np.roll(n, 1, 0) + np.roll(n, 1, 1)) + .3 * np.roll(n, (1, 1), (0, 1)); n /= n.std()
    with open(path, "wb") as f: f.write(np.clip(np.rint(512 + sd * n), 0, 1023).astype("<u2").tobytes()); f.write(np.full(w * h // 2, 512, "<u2").tobytes())


def ff(*a): subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *map(str, a)], check=True)


def shot(key, parts, crf=None):
    """한 컷의 조각들 → 최종 화질의 H.265 10비트. 조각은 이름 끝의 첫 프레임 번호(s05_crown_0041.mp4) 차례로 잇는다."""
    k, _, t0, n = next(s for s in SHOTS if s[0] == key); BUILD.mkdir(exist_ok=True); gr = BUILD / "grain.yuv"; parts = sorted((Path(p).resolve() for p in parts), key=lambda p: p.name); ls = BUILD / f"{key}.txt"
    if not gr.exists(): grain(gr)
    ls.write_text("".join(f"file '{p}'\n" for p in parts)); out = BUILD / f"{key}.mp4"
    A = ["-f", "concat", "-safe", 0, "-i", ls, "-f", "rawvideo", "-pix_fmt", "yuv420p10le", "-s", "4096x2304", "-r", FPS, "-stream_loop", -1, "-i", gr]
    V = f"[0:v]fps={FPS},format=yuv420p10le[p];[1:v]crop=3840:2160:x='2*floor(128*random(1))':y='2*floor(72*random(2))'[g];"
    rgb = "scale=out_color_matrix=bt709:out_range=tv,format=yuva444p10le"; s = "[p]"; i = 2
    if key in CAPTIONS:
        A += ["-framerate", FPS, "-i", captions(key, range(1, n + 1)) / "%04d.png"]; V += f"[{i}:v]{rgb}[c];{s}[c]overlay={BOX[0]}:{BOX[1]}:format=yuv420p10[p1];"; s = "[p1]"; i += 1
    if key == "s14":
        A += ["-loop", 1, "-r", FPS, "-i", BUILD / "title.png"]; V += f"[{i}:v]{rgb},fade=t=in:st={SHOW[0]}:d={SHOW[1]}:alpha=1[t];{s}[t]overlay=format=yuv420p10:shortest=1[p2];"; s = "[p2]"
    f = "fade=t=in:st=0:d=0.9," if key == "s01" else f"fade=t=out:st={n / FPS - 1.25}:d=1.2," if key == "s14" else ""
    V += f"{s}{f}format=yuv420p10le[q];[q][g]blend=c0_mode=grainmerge:c1_mode=normal:c2_mode=normal:shortest=1,setsar=1[v]"
    ff(*A, "-filter_complex", V, "-map", "[v]", "-frames:v", n, "-c:v", "libx265", "-preset", "medium", "-crf", crf or os.environ.get("LWT_CRF", 16), "-pix_fmt", "yuv420p10le", "-x265-params", ENC, "-tag:v", "hvc1", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv", out)
    r = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", str(out)], capture_output=True, text=True).stdout.strip().strip(",")
    assert int(r) == n, f"{key}: {r}프레임, {n}이어야 한다"; shutil.rmtree(BUILD / f"{key}_cap", ignore_errors=True); print(key, n, f"{out.stat().st_size / 1e6:.1f} MB  {out.stat().st_size * 8 / (n / FPS) / 1e6:.0f} Mbps")


def film():
    """컷들을 다시 압축하지 않고 잇고 소리를 붙인다. 1080p는 그 4K에서 줄여 만든다."""
    FILM.mkdir(exist_ok=True); tail = BUILD / "tail.mp4"; ls = BUILD / "film.txt"; hd4, hd = FILM / f"{NAME} - 4K.mp4", FILM / f"{NAME} - 1080p.mp4"
    ff("-f", "lavfi", "-i", f"color=black:s=3840x2160:r={FPS}:d={TAIL}", "-c:v", "libx265", "-preset", "medium", "-crf", 19, "-pix_fmt", "yuv420p10le", "-x265-params", ENC, "-tag:v", "hvc1", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv", tail)
    ls.write_text("".join(f"file '{BUILD / (k + '.mp4')}'\n" for k, *_ in SHOTS) + f"file '{tail}'\n")
    M = ["-metadata", f"title={NAME} (Floor by Floor) — 롯데월드타워", "-metadata", f"comment={NOTE}", "-movflags", "+faststart"]; S = ["-c:a", "aac", "-b:a", "320k", "-ar", "48000"]
    ff("-f", "concat", "-safe", 0, "-i", ls, "-i", FILM / f"{NAME}.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", *S, "-tag:v", "hvc1", *M, hd4)
    ff("-i", hd4, "-map", "0", "-vf", "scale=1920:1080:flags=lanczos+accurate_rnd,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", 17, "-profile:v", "high", "-g", 48, "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "copy", *M, hd)
    for p in (hd4, hd): print(p.name, f"{p.stat().st_size / 1e6:.0f} MB")


if __name__ == "__main__":
    c, *a = sys.argv[1:] or ["plan"]
    if c == "plan": print(json.dumps(plan(int(a[0]) if a else 48)))
    elif c == "title": BUILD.mkdir(exist_ok=True); title(BUILD / "title.png")
    elif c == "caption": t = CAPTIONS[a[0]][-1]; q = captions(a[0], [int(a[1]) if len(a) > 1 else round((t[0] + t[1]) / 2 * FPS)]); shutil.copy(next(q.glob("*.png")), BUILD / f"cap_{a[0]}.png"); shutil.rmtree(q)
    elif c == "shot": shot(a[0], a[1:])
    elif c == "film": film()
    else: sys.exit(__doc__)
