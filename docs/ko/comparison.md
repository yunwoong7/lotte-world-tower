# 세 영상 비교 방법

[한국어 안내](../README.ko.md) · [日本語](../ja/comparison.md)

비교 결과는 [한국어 안내](../README.ko.md)에 있습니다. 여기서는 비교에 쓴 프레임을 찾고, 비교 이미지를 다시 만들고, 원하는 프레임을 뽑는 방법을 설명합니다.

| 찾는 내용 | 파일 |
| --- | --- |
| 같은 공정 열한 가지와 프레임 번호 | [scenes.json](../../scripts/scenes.json) · [이미지별 원본 영상과 시각](../media/compare/stills.json) |
| 6.3과 6.2를 브라우저에서 함께 재생 | [compare.html](../../versions/astra-6.3/compare.html) |
| 6.2의 챕터와 프레임 번호 | [6.2 장면별 편집표](shot-guide.md) |
| 구조설계 도면과 세 영상 | [설계 도면과 비교](../README.ko.md#설계-도면과-비교) |

프레임 번호는 모두 **완성 영상의 첫 프레임을 1로 센 값**입니다. 세 영상 모두 24fps이므로 `(프레임 − 1) / 24`가 재생 시각(초)입니다.

## 비교 이미지 다시 만들기

`scenes.json`에는 영상마다 원본 파일, 컷이 시작하는 프레임과 공정, 비교할 프레임이 들어 있습니다. 프레임 번호를 바꾼 뒤 저장소의 최상위 폴더에서 아래 명령을 실행하면 `docs/media/compare/`의 이미지가 새로 만들어집니다.

```sh
python3 scripts/readme_media.py stills    # 정지 화면 39장
python3 scripts/readme_media.py edit      # 컷 길이 차트 (세 언어)
python3 scripts/readme_media.py preview   # 나란히 움직이는 미리보기
```

본편 영상이 없으면 먼저 `python3 scripts/versions.py download`로 받습니다. Python 3.11 이상과 FFmpeg, NumPy, Pillow가 필요합니다. 차트에는 `rsvg-convert`를 쓰고, 글꼴은 Pretendard와 macOS의 히라기노를 씁니다. README에 적은 시각과 설명은 자동으로 바뀌지 않으므로 직접 고쳐야 합니다.

## 프레임 한 장 뽑기

FFmpeg는 프레임을 0부터 세므로 번호에서 1을 뺀 값을 넣습니다. 아래 명령은 6.2의 676번 프레임을 뽑습니다.

```sh
ffmpeg -i 'versions/astra-6.2/film/Seoul 555 - 4K.mp4' -vf 'select=eq(n\,675)' -frames:v 1 /tmp/seoul-0676.png
```

## 다음 버전을 만들 때 남길 기록

- 실제로 사용한 지시 전문과 함께 전달한 파일. 6.2의 첫 프롬프트와 지금의 6.3에 준 지시는 남아 있지 않아 비교하지 못했습니다.
- 출발점이 된 파일, 재사용한 것, 새로 만든 것.
- 렌더링 장비와 설정, 프레임마다 걸린 시간. 여러 장비의 시간을 더한 값인지, 시작부터 끝까지 걸린 시간인지도 구분합니다.
- 화면에서 확인한 차이. 움직임과 소리는 앞뒤 컷까지 원래 속도로 재생해 확인합니다.
