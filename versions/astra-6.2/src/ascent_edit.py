"""Native film order and source labels for the climbing, floor and tower edition."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / 'build'
ART = ROOT / 'assets/ascent_titles/manifest.json'
MIX = BUILD / 'ascent-source/Seoul 555 - Documentary.wav'
ORIGINAL = BUILD / 'ascent-previous-release'
CUT = 1124
INSERT = 192
FRAMES = 2696
NATIVE_END = 2976
# Inclusive native frames followed by the corresponding navigable chapter.
REEL = (
    (1,102,'잠실 굴착'), (1153,1320,'기초 철근 결속'), (103,200,'매트 기초 타설'),
    (1585,2004,'코어와 35층 철골보'), (2353,2496,'35층 거치 접합'),
    (2005,2196,'35층 트러스 데크와 타설'), (2785,2976,'35층에서 100층 코어까지'),
    (2197,2352,'100층 코어와 작업층'), (481,628,'107층 작업과 상부 부재 안착'),
    (2497,2640,'열린 강관과 상부 접합부'), (1321,1488,'절단면에서 크라운으로'),
    (629,790,'철골 최고점과 외장 인양'), (2641,2784,'유리 유닛의 안쪽'),
    (791,1152,'준공과 개장 전야'), (1489,1584,'서호의 잔광'),
)
NEW_CHAPTERS = {
    '35층 트러스 데크와 타설':'Truss deck and concrete on the 35th floor',
    '35층에서 100층 코어까지':'From the 35th floor to the 100th-floor core',
    '100층 코어와 작업층':'The 100th-floor core and the work deck',
}
PROGRAM = [frame for first,last,_ in REEL for frame in range(first,last+1)]
AT = {frame:index for index,frame in enumerate(PROGRAM,1)}
assert len(AT) == len(PROGRAM) == FRAMES and AT[2785] == CUT+1
SHOTS = ((1669,1836),(2005,2074),(2075,2196),(2785,2976),(2197,2256),(2257,2352))
CHAPTER_CLIP = (369,1472)
