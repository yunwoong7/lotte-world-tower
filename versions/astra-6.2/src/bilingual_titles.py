"""Print artwork for the Korean–English release of Seoul, 555 Metres.

Coordinates are display pixels measured from the upper left of the UHD frame.
Frame ranges are one-based, inclusive and refer to the 2,504-frame programme.
"""
from dataclasses import dataclass
from functools import lru_cache
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont


TITLE_KO = "서울, 555미터"
TITLE_EN = "Seoul, 555 Metres"

CHAPTER_TITLES = {
    "잠실 굴착": "Excavation in Jamsil",
    "기초 철근 결속": "Tying the foundation rebar",
    "매트 기초 타설": "Pouring the mat foundation",
    "코어와 35층 철골보": "The core and the 35th-floor girder",
    "35층 거치 접합": "Bolting the seated girder on the 35th floor",
    "바닥판과 100층": "The floor slab and the 100th floor",
    "107층 작업과 상부 부재 안착": "Work on the 107th floor and setting the upper steel",
    "열린 강관과 상부 접합부": "An open steel tube and its upper connection",
    "절단면에서 크라운으로": "From the cut end to the crown",
    "철골 최고점과 외장 인양": "Topping out and lifting the façade panels",
    "유리 유닛의 안쪽": "The interior face of a glass panel",
    "준공과 개장 전야": "Completion and the eve of opening",
    "서호의 잔광": "Afterglow on the West Lake",
}


@dataclass(frozen=True)
class Caption:
    first: int
    last: int
    date: str
    ko: str
    en: str


CAPTIONS = (
    Caption(16, 91, "2010.11.11", "잠실, 롯데월드타워 건축허가",
            "Jamsil · Building permit issued for Lotte World Tower"),
    Caption(287, 345, "2011.06.04–05", "기초 콘크리트 타설", "Pouring the concrete foundation"),
    Caption(797, 874, "", "35층 철골보 볼트 체결", "Bolting the 35th-floor girder"),
    Caption(1187, 1254, "2015.03.24", "100층 도달", "The tower reaches its 100th floor"),
    Caption(1286, 1364, "", "107층 작업 발판", "On the 107th-floor work platform"),
    Caption(1437, 1514, "", "강관 안쪽의 용접부", "The weld inside a steel tube"),
    Caption(1748, 1799, "2016.03.16", "마지막 철골, 555m", "Final steelwork at 555 m"),
    Caption(1911, 1988, "", "유리 외장 패널의 안쪽", "A glass façade panel from the inside"),
    Caption(2061, 2122, "2016.12", "롯데월드타워 완공", "Lotte World Tower completed"),
    Caption(2165, 2228, "2017.04.02", "석촌호수, 개장 전야", "Seokchon Lake on the eve of opening"),
)

OPENING_DATE = "2017.04.03"
OPENING_KO = "롯데월드타워 정식 개장"
OPENING_EN = "Lotte World Tower officially opens"

# Keep the original on-screen English attributions and spelling in full.
CREDITS = (
    ("map", "지도 자료 © OpenStreetMap 기여자", "Map data © OpenStreetMap contributors"),
    ("satellite", "2017년 코페르니쿠스 센티널 자료를 수정해 사용",
     "Contains modified Copernicus Sentinel data 2017"),
    ("photo", "서울 실경 사진 © Christophe95, Tristan Surtel · CC BY-SA 4.0",
     "Seoul views © Christophe95, Tristan Surtel · CC BY-SA 4.0"),
)

INK = (246, 244, 239, 255)
PAPER = (239, 237, 229, 255)
DATE = (239, 220, 191, 255)
LEFT = 192
RIGHT = 3840 - LEFT


@lru_cache
def _font(role, size):
    # Match the Korean faces in the original master. Local overrides can supply
    # licensed equivalent faces on other finishing workstations.
    fonts = Path("/System/Library/Fonts")
    noto = Path("/usr/share/fonts/opentype/noto")
    if role == "ko_title":
        override = "SEOUL_FONT_TITLE"
        choices = [(fonts / "Supplemental/AppleMyungjo.ttf", 0), (noto / "NotoSerifCJK-Regular.ttc", 1)]
    elif role == "en_title":
        override = "SEOUL_FONT_TITLE_EN"
        choices = [(fonts / "Supplemental/STIXTwoText.ttf", 0),
                   (Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"), 0),
                   (noto / "NotoSerifCJK-Regular.ttc", 1)]
    elif role == "latin":
        override = "SEOUL_FONT_EN"
        choices = [(fonts / "HelveticaNeue.ttc", 0),
                   (Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"), 0),
                   (noto / "NotoSansCJK-Regular.ttc", 0)]
    else:
        override = "SEOUL_FONT_KO"
        choices = [(fonts / "AppleSDGothicNeo.ttc", 2), (noto / "NotoSansCJK-Medium.ttc", 1),
                   (noto / "NotoSansCJK-Regular.ttc", 1)]
    if custom := os.environ.get(override):
        choices.insert(0, (Path(custom), 0))
    for path, index in choices:
        if path.is_file():
            return ImageFont.truetype(str(path), size, index=index)
    raise RuntimeError(f"Set {override} to the path of an installed font")


@dataclass(frozen=True)
class Line:
    key: str
    text: str
    x: int
    top: int
    size: int
    color: tuple = INK
    role: str = "body"
    anchor: str = "lt"


def _letterpress(lines):
    """Rasterize only the title area, leaving the surrounding film transparent."""
    boxes = {}
    for line in lines:
        font = _font(line.role, line.size)
        missing = bytes(font.getmask(chr(0x10FFFF)))
        for char in set(line.text) - {" "}:
            if bytes(font.getmask(char)) == missing:
                raise ValueError(f"{font.getname()} has no glyph for {char!r} in {line.text!r}")
        l, t, r, b = font.getbbox(line.text, anchor=line.anchor)
        boxes[line.key] = (line.x + l, line.top + t, line.x + r, line.top + b)
    # Even dimensions and offsets preserve placement when chroma is subsampled.
    padding = 32
    left = (min(box[0] for box in boxes.values()) - padding) // 2 * 2
    top = (min(box[1] for box in boxes.values()) - padding) // 2 * 2
    right = (max(box[2] for box in boxes.values()) + padding + 1) // 2 * 2
    bottom = (max(box[3] for box in boxes.values()) + padding + 1) // 2 * 2
    if not (0 <= left < right <= 3840 and 0 <= top < bottom <= 2160):
        raise ValueError("Title lettering extends beyond the UHD frame")
    type_layer = Image.new("RGBA", (right - left, bottom - top))
    draw = ImageDraw.Draw(type_layer)
    for line in lines:
        draw.text((line.x - left, line.top - top), line.text, font=_font(line.role, line.size),
                  anchor=line.anchor, fill=line.color)

    alpha = type_layer.getchannel("A")
    outline = alpha.filter(ImageFilter.MaxFilter(7))
    diffuse = outline.filter(ImageFilter.GaussianBlur(5)).point(lambda n: min(220, round(n * 1.5)))
    close = outline.filter(ImageFilter.GaussianBlur(1.8)).point(lambda n: round(n * .78))
    result = Image.new("RGBA", type_layer.size)
    for mask, dy in ((diffuse, 3), (close, 1)):
        shadow = Image.new("RGBA", type_layer.size, (12, 16, 19))
        shadow.putalpha(mask)
        result.alpha_composite(shadow, (0, dy))
    result.alpha_composite(type_layer)
    regions = {key: (x1 - left, y1 - top, x2 - left, y2 - top)
               for key, (x1, y1, x2, y2) in boxes.items()}
    return left, top, result, regions


def _caption_lines(caption):
    x = LEFT
    lines = []
    if caption.date:
        lines.append(Line("date", caption.date, LEFT, 1837, 46, DATE))
        x += 326
    lines.extend((Line("ko", caption.ko, x, 1816, 64),
                  Line("en", caption.en, x, 1904, 51, PAPER, "latin")))
    return lines


def _closing_lines():
    return [
        Line("title_ko", TITLE_KO, LEFT, 1570, 111, role="ko_title"),
        Line("title_en", TITLE_EN, LEFT, 1702, 88, PAPER, "en_title"),
        Line("date", OPENING_DATE, LEFT, 1869, 45, DATE),
        Line("opening_ko", OPENING_KO, LEFT + 266, 1856, 52),
        Line("opening_en", OPENING_EN, LEFT + 266, 1928, 45, PAPER, "latin"),
    ]


def _credit_lines():
    lines = []
    for index, (name, ko, en) in enumerate(CREDITS):
        top = 1650 + index * 126
        lines.append(Line(name + "_ko", ko, RIGHT, top, 43, INK, anchor="rt"))
        lines.append(Line(name + "_en", en, RIGHT, top + 55, 40, PAPER, "latin", "rt"))
    return lines


@lru_cache
def _artwork():
    cues = [(c.first, c.last, 7, 7, _caption_lines(c)) for c in CAPTIONS]
    cues += [(2337, 2504, 12, 0, _credit_lines()), (2414, 2504, 12, 0, _closing_lines())]
    plates = []
    regions = {}
    for first, last, fade_in, fade_out, lines in cues:
        x, y, image, boxes = _letterpress(lines)
        label = " / ".join(line.text for line in lines)
        plates.append((first, last, fade_in, fade_out, x, y, label, image))
        regions[label] = boxes
    return plates, regions


def picture_plates():
    """Return (first, last, fade-in, fade-out, left, top, label, cropped RGBA image) per cue."""
    return _artwork()[0]


def text_regions():
    """Return artwork-local (left, top, right, bottom) glyph bounds keyed by label and line."""
    return _artwork()[1]
