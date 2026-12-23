# 롯데월드타워 건설 영상 세 편 비교

[![Release v1.0](badges/release.svg)](https://github.com/yunwoong7/lotte-world-tower/releases/tag/v1.0) ![Made with Astra 6.2, Astra 6.3 and Opus 5.6](badges/models.svg) ![Blender 5.2 LTS](badges/blender.svg) [![License: MIT / CC BY-SA 4.0](badges/license.svg)](#출처와-라이선스)

[English](../README.md) · **한국어** · [日本語](README.ja.md)

서울 잠실에 있는 123층, 높이 555m 롯데월드타워의 건설 과정을 담은 영상이 세 편 있습니다. 세 편 모두 땅을 파 놓은 현장에서 시작해 2017년 4월 개장 전날 저녁에 끝납니다. 모두 Blender로 만들고 Cycles로 렌더링했으며, 버전 이름은 영상을 만든 AI 모델에서 따왔습니다(Astra 6.2, Astra 6.3, Claude Opus 5.6).

같은 공정 열한 가지를 골라 세 영상을 나란히 놓고, 타워의 형상과 도시, 사람과 장비, 유리, 빛, 소리, 렌더링 조건을 비교했습니다.

![세 영상을 나란히 놓은 화면. 굴착, 기초, 거푸집, 철골, 유리, 개장 전야 순서로 나옵니다](media/compare/preview.webp)

*같은 공정 열한 가지를 나란히 놓은 14초 미리보기입니다. 소리는 없습니다.*

## 한눈에 보기

| | Astra 6.2 | Astra 6.3 | Opus 5.6 |
| --- | --- | --- | --- |
| 제목 | 서울, 555미터 | 서울, 555미터 · 잠실 2010–2017 | 한 층씩 (Floor by Floor) |
| 영상 다운로드 | [4K](https://github.com/yunwoong7/lotte-world-tower/releases/download/v1.0/lotte-world-tower-astra-6.2-4k.mp4), 383MB · [1080p](https://github.com/yunwoong7/lotte-world-tower/releases/download/v1.0/lotte-world-tower-astra-6.2-1080p.mp4), 74MB | [4K](https://github.com/yunwoong7/lotte-world-tower/releases/download/v1.0/lotte-world-tower-astra-6.3-4k.mp4), 464MB · [1080p](https://github.com/yunwoong7/lotte-world-tower/releases/download/v1.0/lotte-world-tower-astra-6.3-1080p.mp4), 147MB | [4K](https://github.com/yunwoong7/lotte-world-tower/releases/download/v1.0/lotte-world-tower-opus-5.6-4k.mp4), 475MB · [1080p](https://github.com/yunwoong7/lotte-world-tower/releases/download/v1.0/lotte-world-tower-opus-5.6-1080p.mp4), 144MB · [자막 없는 4K](https://github.com/yunwoong7/lotte-world-tower/releases/download/v1.0/lotte-world-tower-opus-5.6-4k-no-captions.mp4), 488MB |
| 길이 | 1분 52초 | 1분 31초 | 1분 46초 (마지막 3초는 소리만) |
| 컷 | 26개, 평균 4.3초 | 20개, 평균 4.6초 | 14개, 평균 7.4초 |
| 중심 내용 | 기계와 접합부, 재료 클로즈업 | 전체 공정을 차례로, 빠르게 | 호수 건너편 고정 시점과 작업자 장면을 번갈아 |
| 고정 카메라 장면 | 8초 | 29초 | 33초 |
| 서울 | 현장 주변은 지도로 만든 건물 4,326동, 먼 곳은 사진 8장 | 먼 곳은 같은 사진 중 4장, 가까운 동네는 가상 | 지도로 만든 건물 47,957동, 전부 3D |
| 사람 | 클로즈업 두 장면, 얼굴과 손가락까지 제작 | 단순한 형태, 주로 뒷모습 | 클로즈업 여섯 장면, 옷은 천 시뮬레이션 |
| 자막 | 한글과 영어 14개 | 날짜 11개, 마지막 제목은 한글과 영어 | 한글 + (영어) 15개와 마지막 제목 |
| 소리 | 전부 합성음, −23.7 LUFS | 퍼블릭 도메인 녹음과 합성음, −22.5 LUFS | 전부 합성음, −15.0 LUFS |
| 작업 시간 | 약 8시간 | 약 8시간 | 약 8시간 |
| Blender 원본 | [Blender 파일](https://github.com/yunwoong7/lotte-world-tower/releases/download/v1.0/lotte-world-tower-astra-6.2.blend), 230MB | [Blender 파일](https://github.com/yunwoong7/lotte-world-tower/releases/download/v1.0/lotte-world-tower-astra-6.3.blend), 99MB | 없음 (컷마다 코드로 장면 생성) |
| 제작 노트 | [Astra 6.2](../versions/astra-6.2/README.md) | [Astra 6.3](../versions/astra-6.3/README.md) | [Opus 5.6](../versions/opus-5.6/README.md) |

부재가 맞물리는 모습을 보려면 Astra 6.2, 공사 순서를 따라가려면 Astra 6.3, 도시와 계절, 일하는 사람을 보려면 Opus 5.6을 추천합니다.

## 공정별로 나란히 보기

이름 옆의 숫자는 해당 영상의 재생 시각입니다. 프레임 번호는 [scenes.json](../scripts/scenes.json)에 있습니다.

### 1. 굴착

| Astra 6.2 · 0:03.9 | Astra 6.3 · 0:06.2 | Opus 5.6 · 0:04.5 |
| --- | --- | --- |
| [![Astra 6.2, 굴착](media/compare/excavation-astra-6.2.jpg)](media/compare/excavation-astra-6.2.jpg) | [![Astra 6.3, 굴착](media/compare/excavation-astra-6.3.jpg)](media/compare/excavation-astra-6.3.jpg) | [![Opus 5.6, 굴착](media/compare/excavation-opus-5.6.jpg)](media/compare/excavation-opus-5.6.jpg) |
| 위에서 내려다본 굴착 현장입니다. 4초 동안 바닥이 흙에서 철근으로 바뀌고, 크롤러 크레인이 자재를 내립니다. | 굴착기가 흙을 퍼 올리고, 옆에서 두 사람이 신호를 보냅니다. 땅 파는 모습을 가까이서 보여 주는 영상은 이것뿐입니다. | 카메라에서 620m 떨어진 호수 건너편에 갈색 구덩이가 보입니다. 땅 파는 모습을 가까이서 보여 주는 장면은 없습니다. |

### 2. 매트 기초 타설

| Astra 6.2 · 0:14.6 | Astra 6.3 · 0:16.2 | Opus 5.6 · 0:12.0 |
| --- | --- | --- |
| [![Astra 6.2, 매트 기초 타설](media/compare/foundation-astra-6.2.jpg)](media/compare/foundation-astra-6.2.jpg) | [![Astra 6.3, 매트 기초 타설](media/compare/foundation-astra-6.3.jpg)](media/compare/foundation-astra-6.3.jpg) | [![Opus 5.6, 매트 기초 타설](media/compare/foundation-opus-5.6.jpg)](media/compare/foundation-opus-5.6.jpg) |
| 펌프 호스 끝을 가까이서 보여 줍니다. 이형철근 사이로 콘크리트가 쌓입니다. | 같은 작업을 조금 위에서 보여 줍니다. 콘크리트에 진동기를 꽂고 있습니다. | 한 변이 72m인 매트 기초 전체를 밤 장면으로 보여 줍니다. 코어 벽 철근 주변에서 펌프카와 레미콘, 작업자들이 일합니다. |

### 3. 코어 거푸집

| Astra 6.2 · 0:24.4 | Astra 6.3 · 0:30.4 | Opus 5.6 · 0:22.5 |
| --- | --- | --- |
| [![Astra 6.2, 코어 거푸집](media/compare/formwork-astra-6.2.jpg)](media/compare/formwork-astra-6.2.jpg) | [![Astra 6.3, 코어 거푸집](media/compare/formwork-astra-6.3.jpg)](media/compare/formwork-astra-6.3.jpg) | [![Opus 5.6, 코어 거푸집](media/compare/formwork-opus-5.6.jpg)](media/compare/formwork-opus-5.6.jpg) |
| 19층입니다. 유압 실린더가 작업대를 밀어 올려 벽의 이음선을 지나갑니다. 거푸집을 올리는 장치를 가까이서 보여 주는 영상은 이것뿐입니다. | 노란 거푸집이 한 덩어리로 올라갑니다. 아래쪽 콘크리트는 무늬 때문에 돌벽처럼 보입니다. | 34층입니다. 작업자들이 벽 위에서 호스를 잡고, 진동기를 쓰고, 철근을 묶습니다. 거푸집을 올리는 장치는 가까이서 나오지 않습니다. |

### 4. 바닥 철골보

| Astra 6.2 · 0:27.5 | Astra 6.3 · 0:33.6 | Opus 5.6 · 0:38.6 |
| --- | --- | --- |
| [![Astra 6.2, 바닥 철골보](media/compare/beam-astra-6.2.jpg)](media/compare/beam-astra-6.2.jpg) | [![Astra 6.3, 바닥 철골보](media/compare/beam-astra-6.3.jpg)](media/compare/beam-astra-6.3.jpg) | [![Opus 5.6, 바닥 철골보](media/compare/beam-opus-5.6.jpg)](media/compare/beam-opus-5.6.jpg) |
| 35층입니다. 보 하나가 코어와 메가기둥의 받침 위에 놓입니다. 사람은 나오지 않습니다. | 기둥 옆으로 내려오는 보를 보며 두 사람이 신호를 보냅니다. 바닥에는 데크 없이 철근망만 있습니다. | 70층입니다. 유도 로프가 달린 보를 두 사람이 손을 뻗어 받습니다. |

### 5. 작업하는 사람

| Astra 6.2 · 1:04.9 | Astra 6.3 · 0:36.9 | Opus 5.6 · 0:45.5 |
| --- | --- | --- |
| [![Astra 6.2, 작업하는 사람](media/compare/crew-astra-6.2.jpg)](media/compare/crew-astra-6.2.jpg) | [![Astra 6.3, 작업하는 사람](media/compare/crew-astra-6.3.jpg)](media/compare/crew-astra-6.3.jpg) | [![Opus 5.6, 작업하는 사람](media/compare/crew-opus-5.6.jpg)](media/compare/crew-opus-5.6.jpg) |
| 107층입니다. 한 사람이 강판을 누르고 볼트를 돌립니다. 얼굴과 손가락까지 만들었습니다. 왼쪽 배경에 사진을 이어 붙인 자국이 보입니다. | 바로 위 장면에서 보가 조금 더 내려온 순간입니다. 사람은 대부분 뒷모습이거나 멀리 있고, 몸은 단순한 도형으로 만들었습니다. | 해가 진 뒤의 72층입니다. 한 사람은 아웃리거 볼트를 조이고, 다른 사람은 벨트트러스를 용접합니다. 얼굴은 그늘져 잘 보이지 않습니다. |

### 6. 도시 위로 솟은 코어

| Astra 6.2 · 0:56.0 | Astra 6.3 · 0:57.2 | Opus 5.6 · 0:33.4 |
| --- | --- | --- |
| [![Astra 6.2, 도시 위로 솟은 코어](media/compare/core-astra-6.2.jpg)](media/compare/core-astra-6.2.jpg) | [![Astra 6.3, 도시 위로 솟은 코어](media/compare/core-astra-6.3.jpg)](media/compare/core-astra-6.3.jpg) | [![Opus 5.6, 도시 위로 솟은 코어](media/compare/core-opus-5.6.jpg)](media/compare/core-opus-5.6.jpg) |
| 100층입니다. 콘크리트 코어만 솟아 있고, 그 아래는 공사 중인 층입니다. 도시는 타워 전망대에서 찍은 사진입니다. | 100층입니다. 거푸집 윗면과 크레인이 더 자세합니다. 도시는 마찬가지로 전망대에서 찍은 사진입니다. | 66층입니다. 아래에 보이는 건물은 모두 지도 자료로 만든 3D 모델입니다. 대부분 옅은 회색이라 단조롭습니다. |

### 7. 고정 카메라로 본 100층

| Astra 6.2 · 0:53.8 | Astra 6.3 · 0:54.0 | Opus 5.6 · 1:04.7 |
| --- | --- | --- |
| [![Astra 6.2, 고정 카메라로 본 100층](media/compare/floor-100-astra-6.2.jpg)](media/compare/floor-100-astra-6.2.jpg) | [![Astra 6.3, 고정 카메라로 본 100층](media/compare/floor-100-astra-6.3.jpg)](media/compare/floor-100-astra-6.3.jpg) | [![Opus 5.6, 고정 카메라로 본 100층](media/compare/floor-100-opus-5.6.jpg)](media/compare/floor-100-opus-5.6.jpg) |
| 8초 동안 카메라를 고정하고 35층 작업 바닥부터 100층 코어까지 보여 줍니다. 이때 바닥은 87층, 유리는 78층까지 올라와 있습니다. | 바닥은 93층, 유리는 81층까지 올라와 있습니다. 강과 다리는 사진이고, 앞쪽 아파트와 나무는 가상입니다. | 바닥은 91층, 유리는 83층까지 올라와 있습니다. 땅에는 눈이 쌓여 있습니다. 카메라 위치는 첫 컷, 마지막 컷과 같습니다. |

### 8. 꼭대기 철골

| Astra 6.2 · 1:19.0 | Astra 6.3 · 1:09.6 | Opus 5.6 · 1:12.0 |
| --- | --- | --- |
| [![Astra 6.2, 꼭대기 철골](media/compare/crown-astra-6.2.jpg)](media/compare/crown-astra-6.2.jpg) | [![Astra 6.3, 꼭대기 철골](media/compare/crown-astra-6.3.jpg)](media/compare/crown-astra-6.3.jpg) | [![Opus 5.6, 꼭대기 철골](media/compare/crown-opus-5.6.jpg)](media/compare/crown-opus-5.6.jpg) |
| 용접한 강관 접합부에서 시작해 격자 전체가 보일 때까지 카메라가 물러납니다. | 붉은색 바닥 철골을 흰색 대각재가 두르고 있습니다. 둘로 갈라진 꼭대기의 곡선도 보입니다. | 꼭대기의 랜턴 위에서 호수까지 수직으로 내려다봅니다. 높이는 잘 느껴지지만 격자 구조는 알아보기 어렵습니다. |

### 9. 유리 설치

| Astra 6.2 · 1:25.6 | Astra 6.3 · 0:45.6 | Opus 5.6 · 1:18.6 |
| --- | --- | --- |
| [![Astra 6.2, 유리 설치](media/compare/glazing-astra-6.2.jpg)](media/compare/glazing-astra-6.2.jpg) | [![Astra 6.3, 유리 설치](media/compare/glazing-astra-6.3.jpg)](media/compare/glazing-astra-6.3.jpg) | [![Opus 5.6, 유리 설치](media/compare/glazing-opus-5.6.jpg)](media/compare/glazing-opus-5.6.jpg) |
| 테두리를 두른 유리 유닛이 옆 유닛 사이로 내려옵니다. 다음 컷에서는 실내에서 이 유리 너머를 내다봅니다. | 실내에서 본 장면입니다. 두 사람이 흡착기로 유리를 끼웁니다. 유리를 끼운 자리에서는 바깥 도시가 더 푸르게 보입니다. | 62층을 밖에서 본 장면입니다. 유리에 구름과 건물이 비치고, 그 뒤로 작업자들이 보입니다. |

### 10. 완공된 타워

| Astra 6.2 · 1:33.5 | Astra 6.3 · 1:24.6 | Opus 5.6 · 1:30.2 |
| --- | --- | --- |
| [![Astra 6.2, 완공된 타워](media/compare/completion-astra-6.2.jpg)](media/compare/completion-astra-6.2.jpg) | [![Astra 6.3, 완공된 타워](media/compare/completion-astra-6.3.jpg)](media/compare/completion-astra-6.3.jpg) | [![Opus 5.6, 완공된 타워](media/compare/completion-opus-5.6.jpg)](media/compare/completion-opus-5.6.jpg) |
| 호숫가 산책로에서 올려다본 모습입니다. 난간 앞에 두 사람이 서 있습니다. | 공중의 고정 카메라로 돌아옵니다. 공사장이 있던 자리가 정원으로 바뀌었습니다. | 고정 카메라로 본 해 질 녘입니다. 마지막 컷이 시작되고 2초 뒤의 화면입니다. 바로 앞 컷에서는 외벽의 이음선을 따라 위를 올려다봅니다. |

### 11. 개장 전야

| Astra 6.2 · 1:46.0 | Astra 6.3 · 1:28.2 | Opus 5.6 · 1:41.6 |
| --- | --- | --- |
| [![Astra 6.2, 개장 전야](media/compare/opening-eve-astra-6.2.jpg)](media/compare/opening-eve-astra-6.2.jpg) | [![Astra 6.3, 개장 전야](media/compare/opening-eve-astra-6.3.jpg)](media/compare/opening-eve-astra-6.3.jpg) | [![Opus 5.6, 개장 전야](media/compare/opening-eve-opus-5.6.jpg)](media/compare/opening-eve-opus-5.6.jpg) |
| 타워를 따라 금빛 불꽃이 터집니다. 도시의 나머지 부분은 매우 어둡습니다. | 마지막 제목 뒤로 불꽃이 띄엄띄엄 터집니다. 창문은 밝고, 호숫가 건물은 모양이 단순합니다. | 밤이 아니라 해 질 녘입니다. 외벽 이음선에 불이 켜지고, 여러 높이에서 불꽃이 터집니다. |

## 한 영상에만 있는 장면

**Astra 6.2**

- 0:04 · 기초 철근을 묶은 결속선 클로즈업
- 0:33 · 보 끝의 볼트를 조이는 작업자. 전신에서 볼트의 나사산까지 카메라가 다가감
- 0:39 · 트러스 데크 설치와 콘크리트 타설
- 1:07 · 강관 안쪽과 용접 부위
- 1:27 · 실내에서 본 유리 유닛의 고정 철물

**Astra 6.3**

- 0:04 · 땅을 파는 굴착기 클로즈업
- 0:09 · 현장으로 들어오는 레미콘
- 0:21, 0:58 · 2011년 10월 19일과 2015년 10월 9일에 찍은 실제 현장 사진

**Opus 5.6**

- 0:05 · 밤에 본 기초 타설 현장 전체
- 0:42 · 코어와 메가기둥을 잇는 굵은 경사재(아웃리거)의 볼트 조임
- 0:48 · 구름바다 위, 보에 걸터앉아 커피를 마시는 작업자들
- 0:55 · 107층의 A자 모양 다이아그리드 철골 설치
- 1:02 · 같은 자리에서 본 가을, 겨울, 봄
- 1:23 · 아래에서 올려다본 외벽의 이음선

## 공정별 화면 시간

블록 하나가 컷 하나이고, 색이 진할수록 나중 공정입니다.

![세 영상의 편집 구성. 컷마다 공정에 따라 색이 다릅니다](media/compare/edit-ko.png)

| | Astra 6.2 | Astra 6.3 | Opus 5.6 |
| --- | ---: | ---: | ---: |
| 지하 공사 | 15.3초 · 14% | 21.0초 · 23% | 13.0초 · 13% |
| 골조 | 67.8초 · 60% | 39.0초 · 43% | 62.0초 · 60% |
| 유리 외장 | 10.2초 · 9% | 14.0초 · 15% | 8.0초 · 8% |
| 완공된 모습 | 4.6초 · 4% | 5.0초 · 5% | 5.0초 · 5% |
| 개장 전야 | 14.5초 · 13% | 6.0초 · 7% | 15.0초 · 15% |
| 기록 사진 | – | 6.0초 · 7% | – |

Astra 6.2와 Opus 5.6은 모두 화면 시간의 60%를 골조 공사에 썼습니다. 다만 6.2는 17컷, 5.6은 9컷으로 보여 줍니다. Astra 6.3은 지하 공사와 유리 외장의 비중이 세 영상 중 가장 큽니다. 골조와 유리를 번갈아 보여 주는 영상도 6.3뿐입니다. 실제 현장에서도 위에서 코어가 올라가는 동안 아래에서는 유리를 끼웠습니다.

## 세부 비교

### 타워의 형상

마주 보는 두 면 사이의 폭을 높이별로 비교했습니다. 단위는 m입니다.

| 높이 | 구조 도면 (Opus 5.6은 이 값을 그대로 사용) | Astra 6.2 | Astra 6.3 |
| ---: | ---: | ---: | ---: |
| 0m | 71.7 | 71.6 | 76.0 |
| 100m | 71.7 | 71.5 | 70.3 |
| 200m | 68.8 | 69.9 | 63.0 |
| 300m | 60.8 | 60.3 | 54.0 |
| 400m | 44.9 | 44.4 | 43.5 |
| 430m | 39.4 | 39.1 | 40.0 |

도면은 [구조설계사 발표 자료 21쪽][p21]에 실린 입면도입니다. Astra 6.2는 이 도면 대신 건축설계사가 공개한 입면도에서 폭을 읽었는데, 430m까지 도면과의 차이가 1.2m를 넘지 않습니다. Astra 6.3은 수식으로 폭을 정했습니다. 맨 아래는 4m 넓고 높이 270m에서는 7m 좁아서, 고정 카메라 장면에서 타워가 더 가늘어 보입니다. 평면도는 높이 392m까지만 있어서, Opus 5.6은 그 위쪽의 대각선 폭과 이음선의 틈을 2016년 현장 사진에서 쟀습니다.

### 코어, 바닥, 유리

실제 공사에서는 콘크리트 코어가 먼저 올라가고 철골과 바닥, 유리가 차례로 뒤따랐습니다. 코어가 100층일 때 바닥과 유리가 몇 층까지 올라와 있는지 비교했습니다.

| | Astra 6.2 | Astra 6.3 | Opus 5.6 |
| --- | ---: | ---: | ---: |
| 바닥 | 87 | 93 | 91 |
| 유리 | 78 | 81 | 83 |

Astra 6.2의 제작 노트에 인용된 [2015년 3월 23일 현장 취재 기사](https://japanese.joins.com/JArticle/198102)에 따르면, 그날 88층부터 100층까지는 코어 벽만 올라와 있었습니다. 이 기록과 맞는 것은 6.2이고, 바닥은 6.3이 6층, 5.6이 4층 더 높습니다. Opus 5.6은 자막과 모델도 서로 다릅니다. 자막을 계산할 때는 그날의 철골을 87층으로 보았지만, 모델의 철골은 93층까지 올라가 있습니다.

메가기둥 여덟 개와 벨트트러스 층을 두르는 대각재는 세 영상에 모두 있습니다. 코어와 메가기둥을 잇는 아웃리거는 Opus 5.6에만 있습니다.

### 서울

- **Astra 6.2**는 현장 주변 거리를 OpenStreetMap 자료로 만들고, 지면 색은 개장일인 2017년 4월 3일의 위성 영상에서 가져왔습니다. 높은 곳에서 보이는 도시는 2018년과 2019년에 타워 전망대에서 찍은 사진 8장입니다. 실제 사진이라 세밀하지만 빛은 촬영 시각에 고정되어 있고, 1:04.9에는 사진 두 장을 이은 자국이 보입니다.
- **Astra 6.3**은 같은 사진 중 4장을 썼습니다. 사진 앞에 놓인 아파트와 둥근 나무는 지도와 관계없이 배치했습니다. 강과 다리는 실제 모습이지만 타워 아래 거리는 실제와 다릅니다.
- **Opus 5.6**은 도시 전체를 3D 모델로 만들었습니다. 건물 47,957동과 도로, 강, 호수, 산이 들어 있습니다. 도시 사진을 쓰지 않아서 새벽이나 눈 오는 날, 바로 위에서 내려다보는 장면에도 같은 모델을 씁니다. 다만 높이를 추정한 건물이 많고, 지도에 없는 낮은 집은 임의로 채웠으며, 외벽은 대부분 실제와 다릅니다. 도시가 실제보다 희고 단조로워 보입니다.

### 사람과 장비

- **Astra 6.2**는 장비를 가장 자세하게 만들었습니다. 유압 장치와 보 받침, 임팩트 렌치, 트러스 데크, 강관 용접에서 부재가 맞닿는 부분까지 보입니다. 작업자를 가까이서 보여 주는 장면은 35층과 107층 두 곳뿐입니다.
- **Astra 6.3**은 땅 파는 모습을 가까이서 보여 주는 유일한 영상이고, 레미콘이 들어오는 장면에도 한 컷을 씁니다. 장비와 사람은 단순한 도형으로 만들어서 가까이서 보면 티가 납니다.
- **Opus 5.6**은 열네 컷 중 여섯 컷에서 작업자를 가까이서 보여 줍니다. 콘크리트 타설, 보 받기, 볼트 조임과 용접, 휴식, 다이아그리드 설치, 유리 설치 장면입니다. 옷과 안전그네, 구명줄이 몸을 따라 움직입니다. 공구와 기계는 6.2보다 덜 자세하고, 접합부를 가까이서 보여 주는 컷은 없습니다.

### 유리

- **Astra 6.2**는 테두리를 두른 유리 유닛을 외벽에 내려 끼우는 모습을 밖에서 보여 줍니다. 다음 컷은 안쪽 고정 철물에서 시작해 유리 너머로 잠실이 보일 때까지 물러납니다.
- **Astra 6.3**은 두 사람이 흡착기로 유리를 끼우는 모습을 실내에서 보여 줍니다. 유리를 끼운 자리에서 도시가 더 푸르게 보여 차이를 알아보기 쉽습니다. 하늘에 아파트가 희미하게 떠 있는 것처럼 비치는 점은 아쉽습니다.
- **Opus 5.6**은 마지막 유리를 끼우는 모습을 밖에서 보여 줍니다. 8mm 유리 두 장 사이에 16mm 공기층을 두고 반사 코팅을 넣었습니다. 유리에 비친 구름과 건물, 그 뒤의 작업자가 함께 보입니다.

### 빛과 계절

- **Astra 6.2**는 1:38까지 부드러운 낮 빛을 유지하다가 밤으로 넘어갑니다. 밤 장면은 매우 어둡습니다.
- **Astra 6.3**은 고정 카메라 장면에서 여러 날이 지나가는 것처럼 햇빛이 움직입니다. 배경의 도시는 늦은 오후에 찍은 사진이라 함께 변하지 않습니다. 밤 장면은 마지막 6초뿐입니다.
- **Opus 5.6**에는 새벽과 낮, 저녁, 밤이 있고 눈과 벚꽃, 구름바다도 나옵니다. 타워와 도시의 빛이 함께 바뀝니다. 대신 시간을 많이 압축해서, 코어가 낮 두 번과 밤 한 번 사이에 64개 층을 올라갑니다.

### 자막과 소리

- **자막.** Astra 6.2는 날짜와 장소, 작업 내용을 적었습니다. Astra 6.3은 날짜만 있어서 어떤 작업인지는 나오지 않습니다. Opus 5.6은 날짜와 함께 도달한 층수나 주요 일정을 적었습니다. 정확한 날짜 기록이 없는 장면에는 연도만 적었고, 이 연도는 날짜 기록이 있는 층 사이를 고르게 나누어 계산했습니다.
- **소리.** 세 영상 모두 잠실 현장에서 녹음한 소리는 없습니다. Astra 6.2와 Opus 5.6은 모두 합성음이고, Astra 6.3에는 퍼블릭 도메인 공사장 녹음이 섞여 있습니다. Opus 5.6은 다른 두 영상보다 8dB 정도 크므로, 비교해서 볼 때는 음량을 낮추는 것이 좋습니다.

## 설계 도면과 비교

구조설계사 발표 자료에서 도면 세 가지를 골라, 각 영상에서 가장 비슷한 화면과 나란히 놓았습니다.

### 코어와 기둥 사이의 바닥보

| 설계 도면 · 14쪽 | Astra 6.2 · 0:28.1 |
| --- | --- |
| [![업무층 평면도. 1 메가기둥, 2 철골보, 3 코어 벽](media/drawings/office-plan.png)][p14] | [![Astra 6.2, 바닥보](media/astra-6.2/geometry/office-framing-0676.jpg)](media/astra-6.2/geometry/office-framing-0676.jpg) |
| **Astra 6.3 · 0:28.4** | **Opus 5.6 · 0:26.5** |
| [![Astra 6.3, 바닥보](media/compare/plan-beams-astra-6.3.jpg)](media/compare/plan-beams-astra-6.3.jpg) | [![Opus 5.6, 바닥보](media/compare/plan-beams-opus-5.6.jpg)](media/compare/plan-beams-opus-5.6.jpg) |

평면도를 보면 보(2)는 코어 벽(3)에서 가장자리까지 곧게 뻗고, 모서리에서만 비스듬히 놓입니다. Astra 6.2는 35층에서 코어와 메가기둥(1) 사이에 이런 보를 하나 놓습니다. 다만 타워 전체 모델에서는 보가 중심에서 부챗살 모양으로 퍼집니다. Astra 6.3은 모든 층에 보 32개를 중심에서 바깥으로 펼쳤습니다. Opus 5.6은 76층까지 평면도를 따랐습니다. 설계에서 74층부터 101층까지는 [보가 둘레에만 있는 플랫 슬래브][p18]인데, 세 영상 모두 이 점은 반영하지 않았습니다.

### 타설 전 데크

| 설계 도면 · 14쪽 | Astra 6.2 · 0:40.2 |
| --- | --- |
| [![업무층 데크 단면도. 1 슬래브 두께 130mm, 2 트러스](media/drawings/office-deck.png)][p14] | [![Astra 6.2, 타설 전 데크](media/astra-6.2/geometry/truss-deck-detail-0965.jpg)](media/astra-6.2/geometry/truss-deck-detail-0965.jpg) |
| **Astra 6.3 · 0:35.4** | **Opus 5.6 · 0:36.0** |
| [![Astra 6.3, 타설 전 데크](media/compare/deck-astra-6.3.jpg)](media/compare/deck-astra-6.3.jpg) | [![Opus 5.6, 타설 전 데크](media/compare/deck-opus-5.6.jpg)](media/compare/deck-opus-5.6.jpg) |

단면도에 그려진 것은 트러스 데크입니다. 평평한 강판 위에 철근으로 만든 작은 삼각 트러스(2)가 있고, 콘크리트를 부으면 두께(1)가 130mm가 됩니다. Astra 6.2는 이 모양 그대로 만들었습니다. Astra 6.3에는 철근망만 있고 데크가 없습니다. Opus 5.6은 70층에 골이 있는 강판과 스터드를 깔았는데, 이 층도 설계에서는 [트러스 데크][p16]입니다.

### 꼭대기를 감싸는 대각재

| 설계 도면 · 32쪽 | Astra 6.2 · 1:20.5 |
| --- | --- |
| [![랜턴 골조의 아래쪽. 1 대각 기둥, 2 바닥 가장자리 철골](media/drawings/lantern-diagrid.png)][p32] | [![Astra 6.2, 꼭대기 대각재](media/astra-6.2/geometry/crown-context-1934.jpg)](media/astra-6.2/geometry/crown-diagrid-1934.jpg) |
| **Astra 6.3 · 1:09.8** | **Opus 5.6 · 1:14.0** |
| [![Astra 6.3, 꼭대기 대각재](media/compare/lantern-astra-6.3.jpg)](media/compare/lantern-astra-6.3.jpg) | [![Opus 5.6, 꼭대기 대각재](media/compare/lantern-opus-5.6.jpg)](media/compare/lantern-opus-5.6.jpg) |

엇갈린 대각 기둥(1)이 바닥 가장자리의 철골(2)과 만나는 구조입니다. Astra 6.2에서는 어두운색 철골로 만든 두 부재가 모두 뚜렷하게 보입니다. Astra 6.3은 색으로 구분했습니다. 아래쪽은 붉은색 바닥을 흰색 대각재가 두르고, 위쪽은 모두 흰색입니다. Opus 5.6은 작업자가 서 있는 꼭대기 전체를 위에서 내려다보는데, 부재가 많이 겹쳐서 대각재를 하나하나 구분하기 어렵습니다.

도면을 누르면 원문 PDF의 해당 쪽이 열립니다. 6.2 그림의 노란 테두리는 그림을 눌렀을 때 확대되는 부분입니다.

도면: 김종호(창민우구조컨설탄트), 「롯데월드타워 구조설계」, MIDAS SQUARE 24. © MIDAS IT Co., Ltd. 일부를 작게 잘라 번호를 붙였습니다. [14쪽][p14] · [32쪽][p32] · [자른 위치](media/drawings/source.json)

## 렌더링 조건

| | Astra 6.2 | Astra 6.3 | Opus 5.6 |
| --- | --- | --- | --- |
| Cycles로 렌더링한 프레임 | 2,696 | 2,040 (나머지 144프레임은 사진 두 장으로 제작) | 2,472 |
| 픽셀당 최대 샘플 수 | 384 (첫 15초는 320) | 256 (클로즈업 세 컷은 384) | 160 |
| 노이즈 임계값 | 0.012 (첫 15초는 0.016) | 0.012 (클로즈업 세 컷은 0.0095) | 0.015 |
| 빛의 최대 반사 횟수 | 10 | 12 (클로즈업 세 컷은 16) | 컷에 따라 6–16 |
| 모션 블러 | 일부 컷 | 네 컷 | 모든 컷, 셔터 1/48초 |
| 렌더링 시간 (장비 합계) | 76.9시간, 프레임당 103초 | 56.0시간, 프레임당 99초 | 43.1시간, 프레임당 63초 |
| GPU | L4, A10G, L40S (대부분 L4) | L4, L40S, A10G (대부분 L4) | A10G, L4, L40S (대부분 A10G) |
| 4K 파일 | H.264 8비트, 27.0Mbps, 383MB | H.264 8비트, 40.5Mbps, 464MB | HEVC 10비트, 35.5Mbps, 475MB |
| 1080p 파일 | H.264, 74MB | H.264, 147MB | H.264, 144MB |
| MP4 챕터 | 15개 | 20개 | 없음 |
| Blender 파일 | 오브젝트 4,650개, 면 288만 개 | 오브젝트 16,506개, 면 513만 개 | 없음 |
| Python 코드 | 67개, 995KB | 14개, 203KB | 50개, 592KB |
| 출발점 | 이전에 만든 버전을 여러 차례 수정 | 장면은 새로 만들고 조사 기록, 사진, 표면 스캔, 인체 자료는 6.2와 공유 | 모델과 코드를 새로 만들고 도면, 조사 기록, 현장 사진은 참고만 함 |

세 영상 모두 AWS GPU에서 3840 × 2160으로 렌더링했고, AgX와 Open Image Denoise를 썼습니다. 시간은 완성본에 들어간 프레임만 더한 값이고, 시험 렌더링은 뺐습니다. 여러 GPU에서 동시에 렌더링했기 때문에 실제로 걸린 시간은 이보다 훨씬 짧습니다. 6.2는 렌더링을 열 차례 했고, 나중에 교체한 프레임까지 더하면 [10,558프레임에 214.1시간](../versions/astra-6.2/build/render-times.csv)입니다. GPU와 샘플 수, 장면이 모두 다르므로 이 시간만으로 어느 영상이 더 빨리 렌더링되는지 비교할 수는 없습니다.

## 잘된 점과 아쉬운 점

| | 잘된 점 | 아쉬운 점 |
| --- | --- | --- |
| **Astra 6.2** | <ul><li>유압 장치부터 강관 속 용접까지, 부재가 닿고 맞물리는 모습이 잘 보입니다.</li><li>타워의 윤곽, 코어와 바닥의 층수 차이가 기록에 가장 가깝습니다.</li><li>조사 기록, 사진 출처, 배포 파일의 해시까지 기록이 가장 잘 남아 있습니다.</li></ul> | <ul><li>주변에 사람이 없는데 기계만 움직이는 장면이 많습니다.</li><li>1:04.9에 배경을 이은 자국이 보이고, 밤 장면이 매우 어둡습니다.</li><li>길이에 비해 컷이 26개로 많습니다. 가장 짧은 컷은 0.9초입니다.</li></ul> |
| **Astra 6.3** | <ul><li>굴착과 레미콘, 실제 현장 사진 두 장이 있어 공사 순서를 따라가기 쉽습니다.</li><li>외장이 채워지는 과정이 고정 카메라에서 잘 보이고, 유리를 끼울 때의 색 변화도 가까이서 볼 수 있습니다.</li></ul> | <ul><li>사람과 장비가 단순하고, 코어 벽이 돌처럼 보입니다.</li><li>가까운 동네가 가상이고, 타워 폭이 최대 7m 좁으며, 바닥보가 평면도와 다릅니다.</li><li>자막에 날짜만 있어서 무엇을 짓는 장면인지 알 수 없습니다.</li></ul> |
| **Opus 5.6** | <ul><li>도시 전체가 3D 모델이라 같은 자리에서 날씨와 계절, 시간을 바꿀 수 있습니다.</li><li>작업자가 나오는 시간이 다른 두 영상보다 깁니다.</li></ul> | <ul><li>기계와 접합부를 가까이서 보여 주는 장면이 없고, 굴착은 멀리서만 보입니다.</li><li>도시가 희고 단조롭습니다.</li><li>70층의 데크와 74층부터의 보가 도면과 다릅니다. 코어가 100층일 때 바닥이 기록보다 높이 올라와 있습니다.</li><li>Blender 파일이 없고 MP4에 챕터도 없습니다. 4K 파일은 HEVC라 재생되지 않는 브라우저가 있습니다.</li></ul> |

## 참고할 점

- 세 영상은 서로 다른 지시로 만들었기 때문에 모델의 성능을 비교하는 벤치마크는 아닙니다. 6.2의 첫 프롬프트와 지금의 6.3에 준 지시는 기록이 남아 있지 않습니다. Opus 5.6에는 시간의 흐름에 따라 사람들이 일하는 모습을 실제 같은 유리와 실제 서울 배경으로 보여 주고, 다른 버전의 결과물은 재사용하지 말라고 지시했습니다.
- 세 영상은 2026년 12월 20일부터 23일까지 나흘 동안 만들었습니다. Astra 6.2를 먼저 만들었고, 나머지 두 영상은 22일에 작업 시간이 겹칩니다. 두 영상 모두 6.2를 만들 때 모은 조사 기록을 참고할 수 있었습니다.
- 세 영상 모두 치수나 정확한 시공 순서를 확인하는 자료로는 쓸 수 없습니다. 작업자의 위치와 부재를 옮기는 경로, 불꽃이 터지는 순서는 연출한 것입니다.

## 실제 공사와 영상 속 시각

| 날짜 | 공사 기록 | Astra 6.2 | Astra 6.3 | Opus 5.6 |
| --- | --- | ---: | ---: | ---: |
| 2010년 11월 11일 | 123층 건축허가, 착공 | 0:00 | 0:00 | 0:01 |
| 2011년 6월 4–5일 | 매트 기초. 콘크리트 31,203m³를 32시간 동안 타설 | 0:11 | 0:13 | 0:05 |
| 2011년 12월 23일 | 지상층 공사 시작 | – | 0:24 | 0:13 |
| 2014년 4월 30일 | 71층, 305m 도달 | 0:50 | 0:41 | 0:35 |
| 2015년 3월 24일 | 코어 100층 도달 | 0:57 | 0:51 | 1:04 |
| 2015년 12월 22일 | 123층 도달 | – | 1:03 | 1:04 |
| 2016년 3월 16일 | 마지막 철골 설치, 555m 도달 | 1:20 | 1:06 | 1:09 |
| 2016년 10월 | 유리 외벽 완성 | – | – | 1:15 |
| 2016년 12월 | 건물 공사 완료 | 1:33 | 1:20 | – |
| 2017년 2월 9일 | 사용승인 | – | – | 1:23 |
| 2017년 4월 2일 | 개장 전야 불꽃 | 1:38 | 1:25 | 1:36 |
| 2017년 4월 3일 | 개장 | 1:48 | 1:25 | 1:28 |

줄표(–)는 해당 영상에서 따로 다루지 않은 일정입니다. 날짜는 시공사와 구조설계사의 발표 자료를 따랐고, 서울시와 건축설계사의 자료로 확인했습니다. [연표와 출처](../versions/astra-6.2/research/timeline.md) · [5.6 자막의 근거](../versions/opus-5.6/README.md#자막과-근거)

## 폴더와 실행 방법

| 폴더 | 내용 |
| --- | --- |
| [versions/astra-6.2/](../versions/astra-6.2/) | 본편과 발췌본, 자료를 모두 내장한 Blender 장면, 코드, 에셋, 조사 기록, 제작 기록 |
| [versions/astra-6.3/](../versions/astra-6.3/) | 본편, Blender 장면, 코드, [출처](../versions/astra-6.3/CREDITS.md), 브라우저로 여는 [6.2와의 비교 페이지](../versions/astra-6.3/compare.html) |
| [versions/opus-5.6/](../versions/opus-5.6/) | 자막 있는 본편과 자막 없는 본편, 컷별 코드, 도면에서 잰 값, 에셋 |
| [docs/](README.md) | 폴더 구조, 장면 목록, 제작 과정 안내 (한국어, 일본어) |
| [scripts/](../scripts/) | 비교 이미지를 만드는 [도구](../scripts/readme_media.py)와 [장면 목록](../scripts/scenes.json), 릴리스 파일을 받고 6.2 파일을 검증하는 도구, 6.2 편집본을 Blender에서 내보내는 도구 |

본편 영상 일곱 개와 Blender 파일 두 개는 용량이 커서 git 대신 [v1.0 릴리스](https://github.com/yunwoong7/lotte-world-tower/releases/tag/v1.0)에 첨부했습니다. 아래 첫 번째 명령을 실행하면 아홉 개 파일이 모두 제자리에 저장됩니다. 비교 페이지와 6.2 제작 노트의 영상 링크는 파일을 받은 뒤에 열립니다.

Blender 5.2, Python 3.11 이상, FFmpeg가 필요합니다. 명령은 모두 저장소의 최상위 폴더에서 실행합니다.

```sh
# 릴리스에서 영상과 Blender 파일 받기 (2.5GB, GitHub CLI 로그인 필요)
python3 scripts/versions.py download

# Astra 6.2: 배포 파일을 검증하고, 장면을 별도 파일로 조립
python3 scripts/versions.py verify
(cd versions/astra-6.2 && SEOUL_BLEND='build/local-source/Seoul 555.blend' \
  blender -b --factory-startup --python-exit-code 1 -P build.py)

# Astra 6.3: 세트 18개와 편집본 만들기. Jamsil.blend를 덮어쓰므로 복사본에서 실행
cp -R versions/astra-6.3 /tmp/astra-6.3
bash /tmp/astra-6.3/build.sh

# Opus 5.6: 하늘 이미지(300MB)를 받고, 유리 설치 컷 한 프레임을 /tmp/lwt-look에 렌더링
python3 versions/opus-5.6/survey/fetch_scans.py
(cd versions/opus-5.6 && blender -b --factory-startup -P stage.py -- \
  '{"shot":"s12_glass","frames":[100],"res":[1920,1080],"spp":64}')

# 비교 이미지, 차트, 미리보기 다시 만들기 (NumPy, Pillow, librsvg도 필요)
python3 scripts/readme_media.py
```

전체 렌더링은 AWS에서 했습니다. 설정과 순서는 각 버전의 제작 노트에 있습니다.

## 출처와 라이선스

코드와 문서, 영상 「한 층씩」은 [MIT 라이선스](../LICENSE)로 공개합니다. 아래 항목은 다른 사람의 자료이거나 그 자료가 포함된 것이므로 각각의 조건을 따릅니다.

- **구조와 날짜.** 김종호(창민우구조컨설탄트), 이병구(롯데건설), [MIDAS SQUARE 24](https://resource.midasuser.com/event/midassquare-24/sessionid2) · [KPF](https://www.kpf.com/project/lotte-world-tower) · [서울시](https://world.seoul.go.kr/celebratory-fireworks-lotte-world-tower/) · [Doka](https://www.doka.com/en/news/press/Lotte_World_Tower)
- **도면.** 비교를 위해 세 부분을 작게 잘라 싣고, 원문의 해당 쪽을 링크했습니다. © MIDAS IT Co., Ltd., 창민우구조컨설탄트. 공개 라이선스는 확인되지 않았습니다.
- **6.2와 6.3의 도시 사진.** Christophe95, Tristan Surtel, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). 사진을 자르고 투영하고 색을 보정했습니다. 두 영상과 Blender 파일, 발췌본, 여기서 뽑은 정지 화면과 미리보기도 같은 라이선스로 공개합니다. [6.2 사진 출처](../versions/astra-6.2/research/photography.md) · [6.3 출처](../versions/astra-6.3/CREDITS.md)
- **6.3 본편의 현장 사진.** [Mattun0211](https://commons.wikimedia.org/wiki/File:Lotte_World_Prem_Twr_construction.jpg), CC BY-SA 3.0 · [cloud.shepherd](https://commons.wikimedia.org/wiki/File:Lotte_World_Tower_(22074455581).jpg), CC BY 2.0
- **6.3 본편의 공사장 녹음.** Dsw4, [Construction.ogg](https://commons.wikimedia.org/wiki/File:Construction.ogg), 퍼블릭 도메인
- **지도.** © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0. 6.2와 5.6에 맞게 가공한 지도 자료에도 같은 조건이 적용됩니다. 지형 자료는 [Mapzen Terrain Tiles](https://registry.opendata.aws/terrain-tiles/)입니다. 6.2에는 가공한 Copernicus Sentinel 2017년 자료도 들어 있습니다.
- **표면, 하늘, 인체.** [Poly Haven](https://polyhaven.com/license), MakeHuman Community HM08, Blender Studio Human Base Meshes. 모두 CC0이며, 사용한 항목은 각 버전의 제작 노트에 있습니다.

[p14]: https://2495902.fs1.hubspotusercontent-na1.net/hubfs/2495902/MIDAS%20SQUARE%2024%20%EA%B8%B0%EC%88%A0%EC%84%B8%EC%85%98/%EA%B1%B4%EC%B6%95/%EA%B1%B4%EC%B6%95_%EB%A1%AF%EB%8D%B0%EC%9B%94%EB%93%9C%ED%83%80%EC%9B%8C%20%EA%B5%AC%EC%A1%B0%EC%84%A4%EA%B3%84_%EA%B9%80%EC%A2%85%ED%98%B8%20%ED%9A%8C%EC%9E%A5_24.pdf#page=14
[p16]: https://2495902.fs1.hubspotusercontent-na1.net/hubfs/2495902/MIDAS%20SQUARE%2024%20%EA%B8%B0%EC%88%A0%EC%84%B8%EC%85%98/%EA%B1%B4%EC%B6%95/%EA%B1%B4%EC%B6%95_%EB%A1%AF%EB%8D%B0%EC%9B%94%EB%93%9C%ED%83%80%EC%9B%8C%20%EA%B5%AC%EC%A1%B0%EC%84%A4%EA%B3%84_%EA%B9%80%EC%A2%85%ED%98%B8%20%ED%9A%8C%EC%9E%A5_24.pdf#page=16
[p18]: https://2495902.fs1.hubspotusercontent-na1.net/hubfs/2495902/MIDAS%20SQUARE%2024%20%EA%B8%B0%EC%88%A0%EC%84%B8%EC%85%98/%EA%B1%B4%EC%B6%95/%EA%B1%B4%EC%B6%95_%EB%A1%AF%EB%8D%B0%EC%9B%94%EB%93%9C%ED%83%80%EC%9B%8C%20%EA%B5%AC%EC%A1%B0%EC%84%A4%EA%B3%84_%EA%B9%80%EC%A2%85%ED%98%B8%20%ED%9A%8C%EC%9E%A5_24.pdf#page=18
[p21]: https://2495902.fs1.hubspotusercontent-na1.net/hubfs/2495902/MIDAS%20SQUARE%2024%20%EA%B8%B0%EC%88%A0%EC%84%B8%EC%85%98/%EA%B1%B4%EC%B6%95/%EA%B1%B4%EC%B6%95_%EB%A1%AF%EB%8D%B0%EC%9B%94%EB%93%9C%ED%83%80%EC%9B%8C%20%EA%B5%AC%EC%A1%B0%EC%84%A4%EA%B3%84_%EA%B9%80%EC%A2%85%ED%98%B8%20%ED%9A%8C%EC%9E%A5_24.pdf#page=21
[p32]: https://2495902.fs1.hubspotusercontent-na1.net/hubfs/2495902/MIDAS%20SQUARE%2024%20%EA%B8%B0%EC%88%A0%EC%84%B8%EC%85%98/%EA%B1%B4%EC%B6%95/%EA%B1%B4%EC%B6%95_%EB%A1%AF%EB%8D%B0%EC%9B%94%EB%93%9C%ED%83%80%EC%9B%8C%20%EA%B5%AC%EC%A1%B0%EC%84%A4%EA%B3%84_%EA%B9%80%EC%A2%85%ED%98%B8%20%ED%9A%8C%EC%9E%A5_24.pdf#page=32
