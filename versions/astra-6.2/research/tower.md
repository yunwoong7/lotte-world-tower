# 롯데월드타워의 입면과 상부 외장

KPF는 123층, 555m 높이의 타워에서 위층으로 갈수록 용도가 바뀌고 바닥 면적이 줄어든다고 설명한다. 도자기의 곡선을 참고한 외피에 세로로 길게 이어지는 이음선을 두었다. 모델은 공개 입면과 사진에 맞춰 높이별 외곽 폭을 정하고 그 사이의 곡률과 이음선 깊이를 보간했다. [KPF 설계 설명과 입면](https://www.kpf.com/project/lotte-world-tower)

LERA가 설명한 주요 구조는 철근콘크리트 코어벽과 여덟 개의 메가기둥, 아웃리거, 벨트 트러스다. 김종호의 발표 PDF 14~19쪽에는 업무·오피스텔·호텔 층의 평면이, 32~33쪽에는 상부 강관 격자와 접합 사진이 실려 있다. 이 자료를 용도별 평면 변화와 유리 너머로 보이는 대각재의 근거로 삼았다. [LERA 구조설계 설명](https://www.lera.com/lotte-world-tower) · [김종호, 구조설계 발표 PDF](https://2495902.fs1.hubspotusercontent-na1.net/hubfs/2495902/MIDAS%20SQUARE%2024%20%EA%B8%B0%EC%88%A0%EC%84%B8%EC%85%98/%EA%B1%B4%EC%B6%95/%EA%B1%B4%EC%B6%95_%EB%A1%AF%EB%8D%B0%EC%9B%94%EB%93%9C%ED%83%80%EC%9B%8C%20%EA%B5%AC%EC%A1%B0%EC%84%A4%EA%B3%84_%EA%B9%80%EC%A2%85%ED%98%B8%20%ED%9A%8C%EC%9E%A5_24.pdf#page=32)

## 한 접합부에서 크라운 전체까지

구조설계 발표 32쪽은 107층 부근부터 건물 가장자리를 감아 올라가는 대각 격자를 그린다. 바로 다음 33쪽에서는 잘린 원형 강관과 여러 방향에서 모인 강관의 접합부를 가까이서 볼 수 있다. 시공사 발표 10쪽의 인양 사진은 107~123층 사이, 약 434.6~514.25 m에서 이 부재를 세우는 작업이다. 21쪽은 격자가 그 위의 최상부 랜턴까지 이어진다고 명시한다. 123층 상량식의 상량보와 최정상 랜턴은 서로 다른 높이에 놓인 부재다. [김종호, 32~33쪽][diagrid] · [이병구, 10쪽][erection] · [시공 범위, 21쪽][lantern]

확장 상영본의 **47.33~51.08초**에는 107층 높이의 가설 발판을 모델링해 렌치에 끼운 소켓을 볼트 머리에 맞물리게 했다. 작업자가 몸을 숙여 한 손으로 강판을 짚고 다른 손으로 렌치를 돌리는 모습이 보인다. 어깨·팔꿈치·손목과 발판에 놓인 안전화까지 같은 인체의 동작으로 연결했다. 이 지점을 고른 근거는 시공사 발표가 107층을 상부 격자가 시작되는 약 434.6 m로 표시한 데 있다. 작업대, 손의 동작, 옷과 체결 순서는 영화의 연출이다. [시공사 10쪽][erection] · [볼트와 소켓](../src/realism_construction.py) · [작업자의 골격과 동작](../src/worker_body.py) · [작업대 촬영](../src/worker_shot.py)

강관 접합부를 보여준 다음, **53.50~60.50초**에는 절단면 가까이에서 출발해 탑 상부 바깥까지 카메라가 한 번에 빠져나온다. 강관 입구의 맨금속과 프라이머 경계가 작아질수록 여러 대각재가 만나는 위치가 드러난다. 공개 자료는 접합 방향과 격자 형상을 확인하는 데 썼고, 절단면의 마모와 부재 가까이를 지나는 카메라 경로는 연출했다. [김종호, 32~33쪽][diagrid] · [강관 단면과 이동 카메라](../src/cinematic_details.py) · [상부 철골 모델](../src/tower.py)

## 외장 패널

이병구의 시공 발표 PDF 20쪽은 골조와 커튼월의 진척층을 따로 기록한다. 28쪽은 타워 외장을 유닛·스틱 혼용으로 표시하며 타워용 유닛 20,950개를 집계한다. 같은 도표의 지붕선은 498.8m이고 그 위 랜턴의 외장 4,560m²는 스틱 방식이다. [이병구, MIDAS SQUARE 24 발표](https://resource.midasuser.com/event/midassquare-24/sessionid2) · [시공 발표 PDF 28쪽](https://2495902.fs1.hubspotusercontent-na1.net/hubfs/2495902/MIDAS%20SQUARE%2024%20%EA%B8%B0%EC%88%A0%EC%84%B8%EC%85%98/%EA%B1%B4%EC%B6%95/%EA%B1%B4%EC%B6%95_%EB%A1%AF%EB%8D%B0%EC%9B%94%EB%93%9C%ED%83%80%EC%9B%8C%EB%A1%9C%20%EB%B3%B4%EB%8A%94%20%EC%B4%88%EA%B3%A0%EC%B8%B5%EA%B5%AC%EC%A1%B0%EC%8B%9C%EA%B3%B5%EA%B8%B0%EC%88%A0_%EC%9D%B4%EB%B3%91%EA%B5%AC%20%EC%83%81%EB%AC%B4_24.pdf#page=28)

확장 상영본의 63.08~67.25초(3D 원본 691~790프레임)는 남서쪽 외벽의 바닥 기준 494.94~498.43m 구간을 보여준다. 먼저 시공한 이웃 패널 사이로 복층유리·알루미늄 프레임이 한 몸으로 내려오고, 패널이 자리를 잡으면 인양구가 위로 빠진다. 공개 도표에는 이 구간의 실제 패널 분할도나 인양 기록이 없다. 이 장면의 위치, 유리 구성, 프레임 단면, 철물과 동작은 외장 방식이 보이도록 재구성했다. [장면 모델](../src/panel.py)

[diagrid]: https://2495902.fs1.hubspotusercontent-na1.net/hubfs/2495902/MIDAS%20SQUARE%2024%20%EA%B8%B0%EC%88%A0%EC%84%B8%EC%85%98/%EA%B1%B4%EC%B6%95/%EA%B1%B4%EC%B6%95_%EB%A1%AF%EB%8D%B0%EC%9B%94%EB%93%9C%ED%83%80%EC%9B%8C%20%EA%B5%AC%EC%A1%B0%EC%84%A4%EA%B3%84_%EA%B9%80%EC%A2%85%ED%98%B8%20%ED%9A%8C%EC%9E%A5_24.pdf#page=32
[erection]: https://2495902.fs1.hubspotusercontent-na1.net/hubfs/2495902/MIDAS%20SQUARE%2024%20%EA%B8%B0%EC%88%A0%EC%84%B8%EC%85%98/%EA%B1%B4%EC%B6%95/%EA%B1%B4%EC%B6%95_%EB%A1%AF%EB%8D%B0%EC%9B%94%EB%93%9C%ED%83%80%EC%9B%8C%EB%A1%9C%20%EB%B3%B4%EB%8A%94%20%EC%B4%88%EA%B3%A0%EC%B8%B5%EA%B5%AC%EC%A1%B0%EC%8B%9C%EA%B3%B5%EA%B8%B0%EC%88%A0_%EC%9D%B4%EB%B3%91%EA%B5%AC%20%EC%83%81%EB%AC%B4_24.pdf#page=10
[lantern]: https://2495902.fs1.hubspotusercontent-na1.net/hubfs/2495902/MIDAS%20SQUARE%2024%20%EA%B8%B0%EC%88%A0%EC%84%B8%EC%85%98/%EA%B1%B4%EC%B6%95/%EA%B1%B4%EC%B6%95_%EB%A1%AF%EB%8D%B0%EC%9B%94%EB%93%9C%ED%83%80%EC%9B%8C%EB%A1%9C%20%EB%B3%B4%EB%8A%94%20%EC%B4%88%EA%B3%A0%EC%B8%B5%EA%B5%AC%EC%A1%B0%EC%8B%9C%EA%B3%B5%EA%B8%B0%EC%88%A0_%EC%9D%B4%EB%B3%91%EA%B5%AC%20%EC%83%81%EB%AC%B4_24.pdf#page=21
