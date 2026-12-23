# 제작과 확인

[한국어 안내](../README.ko.md) · [日本語](../ja/production.md) · [폴더와 소스](project-layout.md) · [6.2 장면별 편집표](shot-guide.md)

1·3·4절은 Astra 6.2를 기준으로 설명하고, 2절과 5절은 세 버전을 함께 다룹니다. 6.3과 5.6의 자세한 과정은 각 버전의 제작 노트에 있습니다. [6.3](../../versions/astra-6.3/README.md) · [5.6](../../versions/opus-5.6/README.md)

## 1. 바꿀 장면과 근거 고르기

먼저 어느 장면의 무엇을 바꿀지 정합니다. 예를 들어 35층 바닥을 고친다면, 자료에서 철골보와 트러스 데크의 관계를 확인하고 Blender 프레임 2005–2196에서 강판과 철근, 콘크리트의 움직임을 대조합니다. 아래 표에는 6.2를 만들 때 쓴 자료와, 자료에 없어 직접 정한 부분을 함께 정리했습니다.

| 주제 | 자료에서 확인할 내용 | 영상에서 직접 정한 부분 |
| --- | --- | --- |
| 공정 연표 | 건축허가, 기초 타설, 100층 코어 도달, 최종 사용승인, 정식 개장 날짜. [연표와 원문 출처](../../versions/astra-6.2/research/timeline.md) | 여러 해에 걸친 공사를 112초로 편집한 순서. 현재 재생 시각은 [장면별 편집표](shot-guide.md)에 있습니다. |
| 코어와 바닥 | Doka 자료의 상승 장치와 기준층 4.5m 타설 높이, 구조설계팀이 기록한 트러스 데크, 2015년 3월 공사 사진. [코어 자료](../../versions/astra-6.2/research/rise-core.md) · [현장 사진 비교 PDF](<../../versions/astra-6.2/research/상승 공정 현장사진 비교.pdf>) | 실린더의 스트로크와 잠금 순서, 보호망과 받침의 치수, 타워가 올라가는 중간 단계의 작업층과 유리 높이. |
| 외장과 상부 작업 | 평면 변화, 메가기둥과 코어, 상부 격자, 유닛식 외장 자료. [구조·단면·외장](../../versions/astra-6.2/research/tower.md) | 작업자 자세, 강관 안으로 들어가는 카메라, 외장 유닛 가까이에서 보이는 철물. [107층 작업 영상](<../../versions/astra-6.2/film/Seoul 555 - 107F.mp4>) |
| 잠실과 서호 | 지도에서 얻은 도로·건물·수면, 방위별 실제 사진, 2017년 4월 2일 불꽃 행사 사진. [지도](../../versions/astra-6.2/research/jamsil.md) · [실제 사진과 재질](../../versions/astra-6.2/research/photography.md) · [개장 전야](../../versions/astra-6.2/research/finale.md) | 2018–2019년 전망 사진의 투영, 공사장 주변의 차량과 나무, 서호 카메라 위치와 불꽃 타이밍. |

기존 조사 노트에는 66초 버전 등 이전 편집본의 재생 시각도 남아 있습니다. 자료를 인용할 때는 출처를, 6.2 화면의 위치를 적을 때는 완성본 프레임을 함께 적습니다. 지도와 사진의 원저작자, 가공 내용은 조사 노트와 에셋 출처 파일에서 확인할 수 있습니다. [방위별 사진 목록](../../versions/astra-6.2/assets/location_views/sources.json) · [주변 도로·지표 재질](../../versions/astra-6.2/assets/edition_surroundings/SOURCES.md) · [외장 재질](../../versions/astra-6.2/assets/edition_envelope/SOURCES.md)

## 2. 장면 조립하기

명령은 모두 저장소의 최상위 폴더에서 실행합니다. 3D 작업에는 Blender 5.2, 파일 검증에는 Python 3.11 이상, 영상 검사와 편집에는 `ffmpeg`와 `ffprobe`를 씁니다. 6.2의 후반 합성 코드에는 NumPy와 Pillow도 필요합니다. 영상이나 저장된 `.blend`를 여는 명령은 먼저 `python3 scripts/versions.py download`로 릴리스 파일을 받은 뒤 실행합니다.

**Astra 6.2.** 배포 파일이 그대로인지 확인한 뒤, 배포한 Blender 파일을 덮어쓰지 않도록 다른 이름으로 조립합니다. 결과 파일은 `versions/astra-6.2/build/local-source/Seoul 555.blend`입니다. [build.py](../../versions/astra-6.2/build.py)

```sh
python3 scripts/versions.py verify
(cd versions/astra-6.2 && SEOUL_BLEND='build/local-source/Seoul 555.blend' \
  blender -b --factory-startup --python-exit-code 1 -P build.py)
```

**Astra 6.3.** 세트 18개를 하나씩 만든 뒤 편집 파일 하나로 묶습니다. `Jamsil.blend`를 덮어쓰므로 복사본에서 실행합니다. [build.sh](../../versions/astra-6.3/build.sh) · [세트를 만드는 site.py](../../versions/astra-6.3/site.py)

```sh
cp -R versions/astra-6.3 /tmp/astra-6.3
bash /tmp/astra-6.3/build.sh
```

**Opus 5.6.** 저장된 Blender 파일이 없습니다. 컷마다 코드가 장면을 처음부터 만들어 바로 렌더링합니다. 저장소에 없는 하늘 이미지(300MB)를 먼저 받습니다. 아래 명령은 유리 설치 컷 한 프레임을 `/tmp/lwt-look`에 만듭니다. [stage.py](../../versions/opus-5.6/stage.py) · [컷별 코드](../../versions/opus-5.6/shots/)

```sh
python3 versions/opus-5.6/survey/fetch_scans.py
(cd versions/opus-5.6 && blender -b --factory-startup -P stage.py -- \
  '{"shot":"s12_glass","frames":[100],"res":[1920,1080],"spp":64}')
```

## 3. 6.2의 프레임과 편집 구간 확인하기

**형상과 접촉**은 3D 장면에서 확인합니다. 아래 명령은 Blender 1630번 프레임을 640×360으로 렌더링합니다. `/tmp/seoul-review`에 `plate-1630.png`와, 사용한 카메라·장치·해상도를 적은 `timing-000.json`이 생깁니다. 위치와 동작을 빠르게 확인하는 용도라 샘플 수를 낮게 잡았습니다. 새로 조립한 장면을 보려면 `"blend":"versions/astra-6.2/build/local-source/Seoul 555.blend"`를 추가합니다.

```sh
SEOUL_RENDER='{"output":"/tmp/seoul-review","stills":[1630],"size":[640,360],"samples":8,"min_samples":2}' \
  blender -b --factory-startup --python-exit-code 1 -P versions/astra-6.2/render.py
```

**자막과 음향의 타이밍**은 완성본 순서로 확인합니다. 완성본 413–415를 출력하면 16층 보호망을 고친 414번과 앞뒤 한 프레임이 나옵니다. Apple M3 Pro에서 세 프레임에 5분 정도 걸렸습니다. 구간 옵션과 `--preview`를 빼면 전체 편집 장면을 기본 해상도로 내보냅니다. 이 출력은 Blender 시퀀서의 편집 결과이고, 배포본은 그 뒤에 색 보정과 인코딩을 더 거쳤습니다. [시퀀서 출력 도구](../../scripts/render_edit.py)

```sh
blender -b 'versions/astra-6.2/Seoul 555.blend' --python-exit-code 1 -P scripts/render_edit.py -- \
  --output /tmp/seoul-preview.mp4 --first 413 --last 415 --preview
```

`src/closing_finish.py`는 보호망 수정본에서 엔딩 167프레임을 다시 합성할 때 쓴 코드입니다. 이전 단계의 영상과 렌더 조각, 촬영 기록을 읽어 앞부분의 영상 패킷 2,529개와 음향을 대조했습니다. 입력으로 쓰던 이전 단계 영상을 지웠기 때문에 이 코드와 다른 `src/*_finish.py`는 지금 실행되지 않으며, 합성 방법을 보여 주는 기록으로 남겼습니다. [6.2 엔딩 합성 코드](../../versions/astra-6.2/src/closing_finish.py) · [실행 결과](../../versions/astra-6.2/build/closing-staged/verification.json)

6.3과 5.6의 완성본은 렌더 조각에 색과 자막, 소리를 입혀 묶은 것입니다. 6.3은 [finish.py](../../versions/astra-6.3/finish.py)로 216조각을, 5.6은 [cut.py](../../versions/opus-5.6/cut.py)로 62조각을 묶었습니다. 두 버전의 렌더 조각은 남아 있지 않습니다. 6.2의 조각 427개는 `build/*-native/`에 있고 저장소에는 올리지 않았습니다.

### 6.2 렌더링 시간 기록

두 차례의 4K 수정 렌더링은 Blender 5.2.4 LTS의 Cycles와 OptiX로 진행했습니다. 공통 설정은 3840×2160, 적응형 샘플 32–384, 노이즈 임계값 0.012, 최대 반사 10회입니다. 아래 **렌더링 시간**은 [렌더링 시간표](../../versions/astra-6.2/build/render-times.csv)의 `render_seconds` 합계이고, 프레임당 평균은 이 값을 해당 행의 프레임 수로 나눈 것입니다. **작업 실행 시간**은 장면 로딩과 설정까지 포함한 `wall_seconds` 합계입니다. 시간표 파일에는 6.2의 4K 렌더링 열 차례가 모두 들어 있고, `frames_in_film`은 완성본에 들어간 프레임 수입니다. 여러 GPU가 동시에 작업했으므로 실제로 기다린 시간은 제출 시각과 완료 시각으로 따로 재야 합니다.

| 렌더링 대상 | 프레임 / 작업 조각 | 장치별 프레임 | 렌더링 시간 합계 / 프레임당 평균 | 작업 실행 시간 합계 |
| --- | ---: | --- | ---: | ---: |
| 거푸집·데크·성장 전경 | 708 / 103 | L4 582, L40S 84, A10G 42 | 18.28시간 / 93.0초 | 18.33시간 |
| 바닥 가장자리 보호 설비 | 756 / 189 | L4 524, L40S 232 | 27.75시간 / 132.1초 | 27.84시간 |

다른 버전과 속도를 비교하려면 같은 장면과 샘플 수, 해상도, 장치에서 다시 측정해야 합니다. 위의 두 렌더링도 장면과 GPU 구성이 서로 다릅니다. 완성본에 들어간 전체 프레임의 합계는 [세 영상의 렌더링 조건](../README.ko.md#렌더링-조건)에 있습니다. [성장 장면 렌더링 요청](../../versions/astra-6.2/build/ascent-render-request.json) · [보호 설비 렌더링 요청](../../versions/astra-6.2/build/perimeter-render-request.json)

## 4. 6.2의 자막과 음향 수정 위치

- `assets/ascent_titles/film.json`에는 자막마다 출력 PNG, 시작·끝 프레임, 페이드, 4K 기준 좌표와 체크섬이 있습니다. `manifest.json`은 화면 출처를 포함했던 중간 버전의 목록입니다. 엔딩은 완성본 2606에서 제목과 개장일을 표시하고, 2660부터 전체 화면이 어두워집니다. [현재 목록](../../versions/astra-6.2/assets/ascent_titles/film.json) · [시퀀서 배치](../../versions/astra-6.2/src/ascent_sequence.py)
- `src/bilingual_titles.py`는 두 언어의 문구와 글꼴, 크기를 정의합니다. `src/ascent_assets.py`는 이전 버전의 PNG를 이어받고 35층 트러스, 35층 작업면, 71층 등의 새 자막을 배치합니다. 문구를 바꿀 때는 PNG와 목록의 체크섬을 함께 갱신하고 편집 장면을 다시 조립합니다. [문구와 글꼴](../../versions/astra-6.2/src/bilingual_titles.py) · [상승 장면 자막 생성](../../versions/astra-6.2/src/ascent_assets.py)
- 현재 WAV는 48kHz, 2채널입니다. 24fps에서 영상 한 프레임은 채널당 2,000샘플입니다. 6.2는 완성본 1124 뒤에 192프레임(8초)의 현장음을 넣었습니다. `src/ascent_assets.py`로 음향을 다시 만들려면 직전 버전의 믹스가 필요한데, 그 파일은 남아 있지 않습니다. 컷 길이를 바꾸면 WAV와 챕터, 자막, 발췌 구간도 같은 프레임 기준으로 다시 맞춥니다. [배포 WAV](<../../versions/astra-6.2/Seoul 555 - Documentary.wav>) · [편집 순서와 구간](../../versions/astra-6.2/src/ascent_edit.py)

6.3의 구간과 날짜는 [programme.py](../../versions/astra-6.3/programme.py), 소리는 [sound.py](../../versions/astra-6.3/sound.py)에 있습니다. 5.6의 자막 문구는 [cut.py](../../versions/opus-5.6/cut.py)의 `CAPTIONS`, 소리는 [score.py](../../versions/opus-5.6/score.py)에 있습니다.

## 5. 완성 파일 확인하기

6.2의 기준은 H.264/BT.709, 24fps, 4K 3840×2160과 HD 1920×1080, AAC 스테레오 48kHz, 챕터 15개입니다. 아래 명령은 6.2 파일을 읽습니다. 경로를 6.3이나 5.6 파일로 바꾸면 같은 항목을 비교할 수 있습니다. 5.6은 4K만 HEVC 10비트이고, 4K와 1080p 모두 챕터가 없습니다.

```sh
ffprobe -v error -of json \
  -show_entries 'stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels,nb_frames:chapter=start_time,end_time' \
  'versions/astra-6.2/film/Seoul 555 - 1080p.mp4'
```

영상에서는 받침과 바닥의 접촉, 트러스의 상·하현재, 코어·작업층·유리의 높이를 해당 프레임의 앞뒤까지 확인합니다. 엔딩에서는 한글·영어 제목과 개장일이 잘 읽히는지, 오른쪽 출처 자막이 없는지, 마지막에 화면이 어두워지는지 점검합니다. 다른 버전과 비교할 때는 두 영상의 프레임을 따로 적고 파일 경로와 판단 근거를 남깁니다. [세 영상 비교 방법](comparison.md) · [6.2 배포 검수](../../versions/astra-6.2/build/closing-delivery-check.json)
