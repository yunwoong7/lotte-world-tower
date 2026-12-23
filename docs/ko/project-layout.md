# 폴더 구조와 파일 찾기

[한국어 안내](../README.ko.md) · [日本語](../ja/project-layout.md) · [제작과 확인](production.md)

영상을 보려면 각 버전의 `film/`, 제작 과정을 보려면 각 버전의 `README.md`, 비교에 쓴 프레임을 보려면 `scripts/scenes.json`을 엽니다. 세 버전은 폴더가 따로 있고 코드를 공유하지 않습니다. 6.2와 6.3은 조사 자료와 서울 사진, 표면 스캔을 함께 씁니다.

```text
lotte-world-tower/
├── README.md                   세 영상 비교 (영어)
├── docs/                       비교 문서의 한국어·일본어판, 폴더와 제작 안내
│   └── media/                  비교 이미지와 차트, 도면 캡처
├── versions/
│   ├── astra-6.2/              서울, 555미터
│   ├── astra-6.3/              서울, 555미터 · 잠실 2010–2017
│   └── opus-5.6/               한 층씩
└── scripts/
    ├── scenes.json             비교에 쓴 프레임 목록
    ├── readme_media.py         비교 이미지를 만드는 도구
    ├── render_edit.py          6.2 편집본을 Blender에서 내보내는 도구
    └── versions.py             릴리스 파일 받기, 6.2 파일 검증
```

본편 영상과 `.blend`는 용량이 커서 git 대신 [v1.0 릴리스](https://github.com/yunwoong7/lotte-world-tower/releases/tag/v1.0)에 있습니다. `python3 scripts/versions.py download`를 실행하면 각 폴더에 저장됩니다.

각 버전의 규격과 렌더링 기록은 `edition.json`에 있습니다. [6.2](../../versions/astra-6.2/edition.json) · [6.3](../../versions/astra-6.3/edition.json) · [5.6](../../versions/opus-5.6/edition.json)

## Astra 6.2 폴더

| 경로 | 내용 |
| --- | --- |
| `film/` | 4K·1080p 본편, 골조 공정 46초, 접합·강관·유리 18초, 107층 3.75초, 개장 전야 스틸이 있습니다. [영상 파일](../../versions/astra-6.2/film/) |
| `Seoul 555.blend` | 카메라·작업대·재질을 다루는 3D 장면과, 촬영 순서·자막·음향을 다루는 시퀀서 장면이 함께 들어 있는 6.2 원본입니다. [편집 가능한 원본](https://github.com/yunwoong7/lotte-world-tower/releases/download/v1.0/lotte-world-tower-astra-6.2.blend) |
| `Seoul 555 - Documentary.wav` | 현재 본편의 48kHz 스테레오 믹스입니다. `Seoul 555.wav`는 이전 편집본의 음원입니다. [본편 WAV](<../../versions/astra-6.2/Seoul 555 - Documentary.wav>) |
| `build.py` · `render.py` | `build.py`는 소스와 에셋, WAV로 두 장면을 조립합니다. `render.py`는 선택한 프레임을 Cycles로 렌더링해 이미지나 영상으로 출력합니다. [조립](../../versions/astra-6.2/build.py) · [렌더링](../../versions/astra-6.2/render.py) |
| `src/` | 건물·현장·도시 생성, 공정별 애니메이션, 카메라, 음향, 자막과 영상 합성 코드입니다. 장면별로 볼 파일은 아래 표에 있습니다. [소스 목록](../../versions/astra-6.2/src/) |
| `assets/` | 지도, 실제 사진, 표면 스캔, 광원, 인체 데이터와 자막 PNG입니다. 완성본에 쓴 자막 14개는 `ascent_titles/film.json`에 있습니다. [에셋 목록](../../versions/astra-6.2/assets/) · [완성본 자막](../../versions/astra-6.2/assets/ascent_titles/film.json) |
| `research/` | 설계팀 설명, 시공사 발표, 현장 사진, 지도·이미지 출처, 재구성 범위와 비교 PDF입니다. 6.2 화면의 근거를 확인할 수 있습니다. [조사 자료](../../versions/astra-6.2/research/) |
| `build/` | 제작 단계별 검수 기록, 수정 전후 비교 영상, 렌더링 시간표입니다. `build.py`로 새로 만든 장면도 여기에 저장됩니다. [최종 배포 명세](../../versions/astra-6.2/build/closing-delivery-check.json) |
| `prepare_cinema.py` · `render_film.py` · `finish.py` | 초기 편집본의 촬영 구간 준비, 렌더링, 합성에 쓴 코드입니다. `prepare_cinema.py`와 `finish.py`는 입력으로 쓰던 영상을 지워 지금은 실행되지 않습니다. 현재 15개 챕터의 순서는 `src/ascent_edit.py`에 있습니다. [현재 편집 순서](../../versions/astra-6.2/src/ascent_edit.py) |

## Astra 6.3 폴더

| 경로 | 내용 |
| --- | --- |
| `film/` | 4K·1080p 본편, 48kHz WAV, 공사 장면 열두 컷을 모은 이미지입니다. [영상 파일](../../versions/astra-6.3/film/) |
| `Jamsil.blend` | 세트 18개와 전체 편집 타임라인이 들어 있습니다. [편집 가능한 원본](https://github.com/yunwoong7/lotte-world-tower/releases/download/v1.0/lotte-world-tower-astra-6.3.blend) |
| `site.py` · `edit.py` · `build.sh` | `site.py`가 모든 세트를 만들고 `edit.py`가 편집 파일로 묶습니다. `build.sh`는 둘을 차례로 실행합니다. [세트](../../versions/astra-6.3/site.py) · [편집](../../versions/astra-6.3/edit.py) |
| `programme.py` · `sound.py` · `typography.py` | 구간과 날짜, 소리, 날짜 그래픽을 만드는 코드입니다. [구간](../../versions/astra-6.3/programme.py) · [소리](../../versions/astra-6.3/sound.py) |
| `finish.py` · `verify.py` | 렌더 조각을 완성본으로 묶고 검사합니다. [완성](../../versions/astra-6.3/finish.py) |
| `plates/` · `archive/` · `work/` | 장면에서 쓰는 서울 사진과 표면, 기록 사진, 녹음, 날짜 이미지와 작업 기록입니다. |

## Opus 5.6 폴더

[제작 노트의 파일 표](../../versions/opus-5.6/README.md#파일)에 정리했습니다. Blender 파일은 없고, `shots/`의 코드가 컷마다 장면을 만듭니다.

## 6.2에서 바꿀 장면 찾기

아래 링크는 배포된 6.2의 코드입니다. 배포본을 그대로 두려면 폴더를 복사해서 고칩니다.

| 대상 | 모델·카메라·데이터 |
| --- | --- |
| 타워 윤곽, 코어, 층별 바닥, 공사 부지 | [골조와 외피](../../versions/astra-6.2/src/tower.py) · [굴착·현장 장비](../../versions/astra-6.2/src/site_works.py) · [촬영과 조명](../../versions/astra-6.2/src/photography.py) |
| 16층 보호망, 19층 상승식 거푸집 | [슬래브 위 받침과 지주](../../versions/astra-6.2/src/perimeter_support.py) · [유압 장치와 기본 동작](../../versions/astra-6.2/src/rise_core.py) · [고정 카메라와 옆 발판](../../versions/astra-6.2/src/ascending_core.py) |
| 35층 보 인양, 트러스와 타설, 100층까지의 상승 | [보·받침](../../versions/astra-6.2/src/rise_beam.py) · [작업자와 볼트](../../versions/astra-6.2/src/edition_structure.py) · [트러스와 카메라](../../versions/astra-6.2/src/ascending_deck.py) · [단계별 높이](../../versions/astra-6.2/src/ascending_growth.py) |
| 107층 작업, 강관, 유리 안쪽 | [작업자·발판](../../versions/astra-6.2/src/worker_shot.py) · [강관 접합과 조명](../../versions/astra-6.2/src/edition_crown.py) · [유리 유닛과 실내 시점](../../versions/astra-6.2/src/edition_envelope.py) |
| 잠실 배경, 석촌호수, 개장 전야 | [지형과 지도](../../versions/astra-6.2/src/jamsil.py) · [고층 전망 사진 투영](../../versions/astra-6.2/src/observatory_views.py) · [불꽃과 수면](../../versions/astra-6.2/src/realism_evening.py) |
| 편집, 자막 타이밍, 현장음 | [Blender·완성본 프레임 변환](../../versions/astra-6.2/src/ascent_edit.py) · [Blender 시퀀서](../../versions/astra-6.2/src/ascent_sequence.py) · [자막과 상승 구간의 음향](../../versions/astra-6.2/src/ascent_assets.py) |

## `build/`의 기록 찾기

6.2의 `bilingual`, `edition`, `ascent`, `perimeter`, `closing`은 한 버전을 만드는 동안의 작업 단계입니다. 단계별 검수 기록만 남기고 이전 버전과 중간 원본, 완성본에 들어가지 않은 렌더 조각은 지웠습니다. 완성본에 들어간 렌더 조각 427개는 `*-native/`에 있으며 저장소에는 올리지 않았습니다.

| 찾는 내용 | 기록 |
| --- | --- |
| 35층–100층 타워 높이와 19층·35층 추가 촬영 | [단계별 높이 값](../../versions/astra-6.2/build/ascent-growth/states.json) · [708프레임 촬영 검수](../../versions/astra-6.2/build/ascent-inspection/reviewed.json) |
| 작업 바닥에 붙인 보호망과 난간 | [받침 2,088개의 바닥 접촉](../../versions/astra-6.2/build/perimeter-review/support-check.json) · [본편에 넣은 756프레임](../../versions/astra-6.2/build/perimeter-staged/verification.json) |
| 렌더 조각 1,084개의 프레임, 걸린 시간, GPU | [render-times.csv](../../versions/astra-6.2/build/render-times.csv) |
| 최종본의 제목, 암전, 해상도, 오디오 | [패킹한 원본의 자막 검수](../../versions/astra-6.2/build/closing-source/verification.json) · [4K·1080p 인코딩 검수](../../versions/astra-6.2/build/closing-staged/verification.json) · [파일별 SHA-256](../../versions/astra-6.2/build/closing-delivery-check.json) |
