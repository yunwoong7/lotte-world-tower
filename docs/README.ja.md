# ロッテワールドタワー建設短編・三作の比較

[![Release v1.0](badges/release.svg)](https://github.com/yunwoong7/lotte-world-tower/releases/tag/v1.0) ![Made with Astra 6.2, Astra 6.3 and Opus 5.6](badges/models.svg) ![Blender 5.2 LTS](badges/blender.svg) [![License: MIT / CC BY-SA 4.0](badges/license.svg)](#出典とライセンス)

[English](../README.md) · [한국어](README.ko.md) · **日本語**

ソウル・蚕室（チャムシル）に建つ地上123階、高さ555mのロッテワールドタワー。その建設を描いた短編が三本あります。どれも地面を掘り下げた現場から始まり、2017年4月の開業前夜で終わります。三作ともBlenderで作り、Cyclesでレンダリングしました。版の名前は、制作したAIモデルの名前です（Astra 6.2、Astra 6.3、Claude Opus 5.6）。

同じ工程を11か所選んで三作の画面を並べ、タワーの形、街、人と機械、ガラス、光、音、レンダリングの条件を比べました。

![三作を横に並べた映像。掘削、基礎、型枠、鉄骨、ガラス、開業前夜の順に進む](media/compare/preview.webp)

*三作の同じ工程、11か所。14秒、音声なし。*

## 一覧

| | Astra 6.2 | Astra 6.3 | Opus 5.6 |
| --- | --- | --- | --- |
| タイトル | ソウル、555メートル | ソウル、555メートル · 蚕室 2010–2017 | 一階ずつ（한 층씩 / Floor by Floor） |
| 映像のダウンロード | [4K](https://github.com/yunwoong7/lotte-world-tower/releases/download/v1.0/lotte-world-tower-astra-6.2-4k.mp4)、383MB · [1080p](https://github.com/yunwoong7/lotte-world-tower/releases/download/v1.0/lotte-world-tower-astra-6.2-1080p.mp4)、74MB | [4K](https://github.com/yunwoong7/lotte-world-tower/releases/download/v1.0/lotte-world-tower-astra-6.3-4k.mp4)、464MB · [1080p](https://github.com/yunwoong7/lotte-world-tower/releases/download/v1.0/lotte-world-tower-astra-6.3-1080p.mp4)、147MB | [4K](https://github.com/yunwoong7/lotte-world-tower/releases/download/v1.0/lotte-world-tower-opus-5.6-4k.mp4)、475MB · [1080p](https://github.com/yunwoong7/lotte-world-tower/releases/download/v1.0/lotte-world-tower-opus-5.6-1080p.mp4)、144MB · [字幕なしの4K](https://github.com/yunwoong7/lotte-world-tower/releases/download/v1.0/lotte-world-tower-opus-5.6-4k-no-captions.mp4)、488MB |
| 長さ | 1分52秒 | 1分31秒 | 1分46秒（最後の3秒は音だけ） |
| カット | 26、平均4.3秒 | 20、平均4.6秒 | 14、平均7.4秒 |
| 中心 | 間近で見る機械、接合部、素材 | すべての工程を順に、速いテンポで | 湖の対岸の固定視点と、働く人たちを交互に |
| 固定カメラ | 8秒 | 29秒 | 33秒 |
| ソウル | 現場周辺は地図の建物4,326棟、遠景は写真8枚 | 遠景は同じ写真のうち4枚、手前の町は架空 | 地図の建物47,957棟、すべて3D |
| 人 | 近い場面は二つ。顔と指まで制作 | 単純な形で、主に後ろ姿 | 近い場面は六つ。服は布のシミュレーション |
| 字幕 | 韓国語と英語で14 | 日付11、終わりのタイトルは韓国語と英語 | 韓国語 +（英語）で15、終わりのタイトル |
| 音 | すべて合成、−23.7 LUFS | パブリックドメインの録音と合成、−22.5 LUFS | すべて合成、−15.0 LUFS |
| 作業時間 | 約8時間 | 約8時間 | 約8時間 |
| 編集できるシーン | [Blenderファイル](https://github.com/yunwoong7/lotte-world-tower/releases/download/v1.0/lotte-world-tower-astra-6.2.blend)、230MB | [Blenderファイル](https://github.com/yunwoong7/lotte-world-tower/releases/download/v1.0/lotte-world-tower-astra-6.3.blend)、99MB | なし。カットごとにコードで一から組み立てる |
| 制作ノート（韓国語） | [Astra 6.2](../versions/astra-6.2/README.md) | [Astra 6.3](../versions/astra-6.3/README.md) | [Opus 5.6](../versions/opus-5.6/README.md) |

部材がどうかみ合うかを見るなら、まずAstra 6.2です。工事の順番はAstra 6.3がいちばんわかりやすくなっています。街や季節、働く人を見たいときはOpus 5.6をどうぞ。

## 同じ工程、三作の画面

名前の横の数字は、その映画の中の時刻です。フレーム番号は[scenes.json](../scripts/scenes.json)にあります。

### 1. 掘削

| Astra 6.2 · 0:03.9 | Astra 6.3 · 0:06.2 | Opus 5.6 · 0:04.5 |
| --- | --- | --- |
| [![Astra 6.2、掘削](media/compare/excavation-astra-6.2.jpg)](media/compare/excavation-astra-6.2.jpg) | [![Astra 6.3、掘削](media/compare/excavation-astra-6.3.jpg)](media/compare/excavation-astra-6.3.jpg) | [![Opus 5.6、掘削](media/compare/excavation-opus-5.6.jpg)](media/compare/excavation-opus-5.6.jpg) |
| 上から見た掘削現場。4秒の間に底が土から鉄筋へ変わり、クローラークレーンが部材を下ろします。 | ショベルが土をすくい、二人の作業員が横で合図を送ります。土を掘る様子を近くで見せるのはこの版だけです。 | カメラから620m離れた、湖の向こうの茶色い掘削穴です。掘る様子に寄った場面はありません。 |

### 2. マット基礎の打設

| Astra 6.2 · 0:14.6 | Astra 6.3 · 0:16.2 | Opus 5.6 · 0:12.0 |
| --- | --- | --- |
| [![Astra 6.2、マット基礎の打設](media/compare/foundation-astra-6.2.jpg)](media/compare/foundation-astra-6.2.jpg) | [![Astra 6.3、マット基礎の打設](media/compare/foundation-astra-6.3.jpg)](media/compare/foundation-astra-6.3.jpg) | [![Opus 5.6、マット基礎の打設](media/compare/foundation-opus-5.6.jpg)](media/compare/foundation-opus-5.6.jpg) |
| ポンプホースの先端に寄った場面。異形鉄筋の間にコンクリートがたまっていきます。 | 同じ瞬間を少し上から。コンクリートにバイブレーターを差し込んでいます。 | 一辺72mのマット全体を夜に見渡します。コア壁の鉄筋の周りで、ポンプ車とミキサー車、作業員が動きます。 |

### 3. コアの型枠

| Astra 6.2 · 0:24.4 | Astra 6.3 · 0:30.4 | Opus 5.6 · 0:22.5 |
| --- | --- | --- |
| [![Astra 6.2、コアの型枠](media/compare/formwork-astra-6.2.jpg)](media/compare/formwork-astra-6.2.jpg) | [![Astra 6.3、コアの型枠](media/compare/formwork-astra-6.3.jpg)](media/compare/formwork-astra-6.3.jpg) | [![Opus 5.6、コアの型枠](media/compare/formwork-opus-5.6.jpg)](media/compare/formwork-opus-5.6.jpg) |
| 19階。油圧シリンダーが作業床を押し上げ、壁の打継ぎ目を越えます。上昇装置を間近で見せるのはこの版だけです。 | 黄色い型枠が一つの塊として上がります。下のコンクリートは模様のせいで石積みのように見えます。 | 34階。壁の上でホースを支え、バイブレーターをかけ、鉄筋を結束します。上昇装置に寄った場面はありません。 |

### 4. 床の鉄骨梁

| Astra 6.2 · 0:27.5 | Astra 6.3 · 0:33.6 | Opus 5.6 · 0:38.6 |
| --- | --- | --- |
| [![Astra 6.2、床の鉄骨梁](media/compare/beam-astra-6.2.jpg)](media/compare/beam-astra-6.2.jpg) | [![Astra 6.3、床の鉄骨梁](media/compare/beam-astra-6.3.jpg)](media/compare/beam-astra-6.3.jpg) | [![Opus 5.6、床の鉄骨梁](media/compare/beam-opus-5.6.jpg)](media/compare/beam-opus-5.6.jpg) |
| 35階。一本の梁がコアとメガ柱の受け金物に下ります。人は写りません。 | 柱の横へ下りてくる梁に、二人が合図を送ります。床はデッキがなく鉄筋の網だけです。 | 70階。介錯ロープを付けた梁を、二人が手を伸ばして受けます。 |

### 5. 働く人

| Astra 6.2 · 1:04.9 | Astra 6.3 · 0:36.9 | Opus 5.6 · 0:45.5 |
| --- | --- | --- |
| [![Astra 6.2、働く人](media/compare/crew-astra-6.2.jpg)](media/compare/crew-astra-6.2.jpg) | [![Astra 6.3、働く人](media/compare/crew-astra-6.3.jpg)](media/compare/crew-astra-6.3.jpg) | [![Opus 5.6、働く人](media/compare/crew-opus-5.6.jpg)](media/compare/crew-opus-5.6.jpg) |
| 107階。一人が鋼板を押さえ、ボルトを回します。顔と指まで作り込んであります。左の背景に写真の継ぎ目が見えます。 | 上の梁がもう少し下りた場面です。人はたいてい後ろ姿か遠景で、体は単純な形でできています。 | 72階、日没後。一人がアウトリガーのボルトを締め、一人がベルトトラスを溶接します。顔は陰に隠れています。 |

### 6. 街の上に伸びるコア

| Astra 6.2 · 0:56.0 | Astra 6.3 · 0:57.2 | Opus 5.6 · 0:33.4 |
| --- | --- | --- |
| [![Astra 6.2、街の上に伸びるコア](media/compare/core-astra-6.2.jpg)](media/compare/core-astra-6.2.jpg) | [![Astra 6.3、街の上に伸びるコア](media/compare/core-astra-6.3.jpg)](media/compare/core-astra-6.3.jpg) | [![Opus 5.6、街の上に伸びるコア](media/compare/core-opus-5.6.jpg)](media/compare/core-opus-5.6.jpg) |
| 100階。コンクリートのコアだけがそびえ、その下は工事中の階です。街はタワーの展望台から撮った写真です。 | 100階。型枠の上面とクレーンがより細かく作られています。街はやはり展望台からの写真です。 | 66階。下に見える建物はすべて地図データから立てた3Dモデルです。ほとんどが薄い灰色で、単調に見えます。 |

### 7. 固定カメラで見る100階

| Astra 6.2 · 0:53.8 | Astra 6.3 · 0:54.0 | Opus 5.6 · 1:04.7 |
| --- | --- | --- |
| [![Astra 6.2、固定カメラで見る100階](media/compare/floor-100-astra-6.2.jpg)](media/compare/floor-100-astra-6.2.jpg) | [![Astra 6.3、固定カメラで見る100階](media/compare/floor-100-astra-6.3.jpg)](media/compare/floor-100-astra-6.3.jpg) | [![Opus 5.6、固定カメラで見る100階](media/compare/floor-100-opus-5.6.jpg)](media/compare/floor-100-opus-5.6.jpg) |
| カメラを8秒間固定し、35階の作業床から100階のコアまでを見せます。このとき床は87階、ガラスは78階です。 | 床93階、ガラス81階。川と橋は写真で、手前の団地と木は実在しない配置です。 | 床91階、ガラス83階。地面には雪が積もっています。カメラの位置は最初と最後のカットと同じです。 |

### 8. 頂部の鉄骨

| Astra 6.2 · 1:19.0 | Astra 6.3 · 1:09.6 | Opus 5.6 · 1:12.0 |
| --- | --- | --- |
| [![Astra 6.2、頂部の鉄骨](media/compare/crown-astra-6.2.jpg)](media/compare/crown-astra-6.2.jpg) | [![Astra 6.3、頂部の鉄骨](media/compare/crown-astra-6.3.jpg)](media/compare/crown-astra-6.3.jpg) | [![Opus 5.6、頂部の鉄骨](media/compare/crown-opus-5.6.jpg)](media/compare/crown-opus-5.6.jpg) |
| 溶接した鋼管の接合部から始まり、格子全体が見えるところまで下がります。 | 赤い床鉄骨に白い斜材を巻いています。二つに分かれた頂部の曲線も見えます。 | ランタンの上から湖までまっすぐ見下ろします。高さは伝わりますが、格子の組み方は読み取りにくくなっています。 |

### 9. ガラスの取り付け

| Astra 6.2 · 1:25.6 | Astra 6.3 · 0:45.6 | Opus 5.6 · 1:18.6 |
| --- | --- | --- |
| [![Astra 6.2、ガラスの取り付け](media/compare/glazing-astra-6.2.jpg)](media/compare/glazing-astra-6.2.jpg) | [![Astra 6.3、ガラスの取り付け](media/compare/glazing-astra-6.3.jpg)](media/compare/glazing-astra-6.3.jpg) | [![Opus 5.6、ガラスの取り付け](media/compare/glazing-opus-5.6.jpg)](media/compare/glazing-opus-5.6.jpg) |
| 枠付きのガラスユニットが隣のユニットの間に下りてきます。次のカットでは室内からこのガラス越しに外を見ます。 | 室内から見た場面。二人が吸盤でガラスをはめ込み、ガラスの入った部分では街が青みを帯びて見えます。 | 62階を外から見ます。ガラスに雲と建物が映り、その奥に作業員が立っています。 |

### 10. 竣工したタワー

| Astra 6.2 · 1:33.5 | Astra 6.3 · 1:24.6 | Opus 5.6 · 1:30.2 |
| --- | --- | --- |
| [![Astra 6.2、竣工したタワー](media/compare/completion-astra-6.2.jpg)](media/compare/completion-astra-6.2.jpg) | [![Astra 6.3、竣工したタワー](media/compare/completion-astra-6.3.jpg)](media/compare/completion-astra-6.3.jpg) | [![Opus 5.6、竣工したタワー](media/compare/completion-opus-5.6.jpg)](media/compare/completion-opus-5.6.jpg) |
| 湖畔の遊歩道から見上げます。手すりの前に二人が立っています。 | 上空の固定カメラに戻ります。工事現場は庭園に変わっています。 | 固定カメラで見た夕暮れ。最後のカットが始まって2秒後です。その前のカットでは、外壁の継ぎ目に沿って見上げます。 |

### 11. 開業前夜

| Astra 6.2 · 1:46.0 | Astra 6.3 · 1:28.2 | Opus 5.6 · 1:41.6 |
| --- | --- | --- |
| [![Astra 6.2、開業前夜](media/compare/opening-eve-astra-6.2.jpg)](media/compare/opening-eve-astra-6.2.jpg) | [![Astra 6.3、開業前夜](media/compare/opening-eve-astra-6.3.jpg)](media/compare/opening-eve-astra-6.3.jpg) | [![Opus 5.6、開業前夜](media/compare/opening-eve-opus-5.6.jpg)](media/compare/opening-eve-opus-5.6.jpg) |
| タワーに沿って金色の花火が上がります。街のほかの部分はとても暗く写っています。 | 終わりのタイトルの後ろで花火が一つずつ開きます。窓は明るく、湖畔の建物は単純な形です。 | 夜ではなく夕暮れです。外壁の継ぎ目に明かりがつき、いくつもの高さから花火が上がります。 |

## 一作にしかない場面

**Astra 6.2**

- 0:04 · 基礎鉄筋の結束線を間近で見る
- 0:33 · 梁の端のボルトを締める。作業員の全身から、ボルトのねじ山まで近づく
- 0:39 · トラスデッキを据え、その上にコンクリートを打つ
- 1:07 · 鋼管の内側と溶接部
- 1:27 · 室内から見たガラスユニットの固定金具

**Astra 6.3**

- 0:04 · 地面を掘るショベルを間近で見る
- 0:09 · ミキサー車が現場に入ってくる
- 0:21、0:58 · 2011年10月19日と2015年10月9日に撮影された実際の現場写真

**Opus 5.6**

- 0:05 · 夜に進む基礎打設の全景
- 0:42 · コアとメガ柱をつなぐ太い斜材、アウトリガーのボルトを締める
- 0:48 · 雲海の上で、梁に腰かけてコーヒーを飲む
- 0:55 · 107階にA字形のダイアグリッド枠を据える
- 1:02 · 一か所から見る秋、冬、春
- 1:23 · 外壁の継ぎ目を見上げる

## 時間の使い方

一つのブロックが1カットです。色が濃いほど後の工程です。

![三作の編集構成。カットごとに工程で色を分けている](media/compare/edit-ja.png)

| | Astra 6.2 | Astra 6.3 | Opus 5.6 |
| --- | ---: | ---: | ---: |
| 地下工事 | 15.3秒 · 14% | 21.0秒 · 23% | 13.0秒 · 13% |
| 躯体 | 67.8秒 · 60% | 39.0秒 · 43% | 62.0秒 · 60% |
| ガラス外装 | 10.2秒 · 9% | 14.0秒 · 15% | 8.0秒 · 8% |
| 竣工後 | 4.6秒 · 4% | 5.0秒 · 5% | 5.0秒 · 5% |
| 開業前夜 | 14.5秒 · 13% | 6.0秒 · 7% | 15.0秒 · 15% |
| 記録写真 | – | 6.0秒 · 7% | – |

Astra 6.2とOpus 5.6は、どちらも画面の時間の60%を躯体に使っています。ただし6.2は17カットに分け、5.6は9カットで見せます。Astra 6.3は、地下工事と外装の割合が三作の中で最も大きい版です。躯体とガラスを行き来しながら見せるのも6.3だけです。実際の現場でも、コアが伸びている間に下の階ではガラスの取り付けが進んでいました。

## 何が違うか

### タワーの形

向かい合う二つの面の間の幅です。単位はm。

| 高さ | 構造図（Opus 5.6はこのまま使用） | Astra 6.2 | Astra 6.3 |
| ---: | ---: | ---: | ---: |
| 0m | 71.7 | 71.6 | 76.0 |
| 100m | 71.7 | 71.5 | 70.3 |
| 200m | 68.8 | 69.9 | 63.0 |
| 300m | 60.8 | 60.3 | 54.0 |
| 400m | 44.9 | 44.4 | 43.5 |
| 430m | 39.4 | 39.1 | 40.0 |

図面は[構造設計者の発表資料21ページ][p21]にある立面図です。Astra 6.2はこの図を使わず、建築設計者が公開した立面図から幅を読み取りました。それでも430mまでは図面との差が1.2mを超えず、二つの資料が互いを裏付けています。Astra 6.3は数式で幅を決めました。足元は4m広く、高さ270mでは7m狭いため、固定カメラでは細く見えます。平面図があるのは高さ392mまでです。Opus 5.6はそれより上の対角方向の幅と継ぎ目のすき間を、2016年の現場写真から測りました。

### コア、床、ガラス

コンクリートのコアが先に上がり、鉄骨と床、ガラスが順に続きました。コアが100階に達したとき、ほかの部分が何階まで来ているかを比べます。

| | Astra 6.2 | Astra 6.3 | Opus 5.6 |
| --- | ---: | ---: | ---: |
| 床 | 87 | 93 | 91 |
| ガラス | 78 | 81 | 83 |

Astra 6.2の制作ノートには、[2015年3月23日に現場を訪れた記者](https://japanese.joins.com/JArticle/198102)の記録があります。その日、88階から100階まではコア壁だけが立っていました。この記録に従えば6.2が正しく、床は6.3で6階、5.6で4階高すぎます。Opus 5.6は字幕とモデルも食い違っています。字幕の計算ではその日の鉄骨を87階としたのに、モデルの鉄骨は93階まで上がっています。

8本のメガ柱と、ベルトトラス階の外周の斜材は三作すべてにあります。コアとメガ柱をつなぐアウトリガーまで作ったのはOpus 5.6だけです。

### ソウル

- **Astra 6.2**は、現場周辺の街路をOpenStreetMapから作り、地面の色は開業日の2017年4月3日に撮影された衛星画像から取っています。高い場所から見る街は、2018年と2019年にタワーの展望台から撮影された写真8枚です。実際の風景なので細部は豊かですが、光は撮影した時刻のまま変わらず、1:04.9には写真2枚の継ぎ目が見えます。
- **Astra 6.3**は、同じ写真のうち4枚を使いました。写真の手前にある団地と丸い木は、地図とは関係なく置かれています。川と橋は実際の風景ですが、タワーの足元の町並みは違います。
- **Opus 5.6**は、街全体をモデルで作りました。建物の輪郭47,957棟分と、道路、川、湖、山が入っています。街の写真を使っていないので、夜明けでも、雪の日でも、真上から見下ろしても同じモデルで描けます。高さを推定した建物が多く、地図にない低い家は補って置き、外壁もほとんどは実物と異なります。街は実際より白く単調に見えます。

### 人と機械

- **Astra 6.2**は機械を最も細かく作っています。油圧の上昇装置、梁の受け金物、インパクトレンチ、トラスデッキ、鋼管の溶接で、部材が触れ合うところまで見えます。作業員を近くで見る場面は35階と107階の二つだけです。
- **Astra 6.3**は、土を掘る様子を近くで見せる唯一の版で、ミキサー車が入ってくる場面にも1カットを丸ごと使います。機械と人は単純な形でできていて、近い場面ではそれが目立ちます。
- **Opus 5.6**は、14カットのうち6カットで作業員のそばに寄ります。コンクリートを打ち、梁を受け、ボルトを締めて溶接し、休憩し、ダイアグリッドの枠を据え、ガラスをはめます。服と安全帯、命綱が体に合わせて動きます。工具と機械は6.2ほど作り込まれておらず、接合部に寄ったカットはありません。

### ガラス

- **Astra 6.2**は、枠付きのガラスユニットを外壁に下ろしてはめる様子を外から見せます。次のカットは内側の固定金具から始まり、ガラス越しに蚕室の街が見えるところまで下がります。
- **Astra 6.3**は、二人が吸盤でガラスをはめる様子を室内から見ます。ガラスの入った部分では街が青みを帯び、違いがよくわかります。空の部分に団地の反射がうっすら浮いて見えるのは欠点です。
- **Opus 5.6**は、最後の一枚を外から見ます。8mmのガラス2枚の間に16mmの空気層を置き、反射コーティングを加えました。ガラスに雲と建物が映り、その奥の作業員も同時に見えます。

### 光と季節

- **Astra 6.2**は1:38まで柔らかい昼の光を保ち、そこから夜に切り替わります。夜の場面はとても暗くなっています。
- **Astra 6.3**の固定カメラの場面では、何日も過ぎていくようにモデルの上を日差しが動きます。背後の街は夕方近くに撮った写真なので、一緒には変わりません。夜は最後の6秒だけです。
- **Opus 5.6**には夜明け、昼、夕方、夜があり、雪、桜、雲海も出てきます。タワーと街の光が一緒に変わります。その代わり時間は縮めてあり、画面の中ではコアが二度の昼と一度の夜の間に64階分伸びます。

### 字幕と音

- **字幕。** Astra 6.2は日付、場所、作業の内容を書きます。Astra 6.3は日付だけで、何の作業かは説明しません。Opus 5.6は日付とともに、到達した階や出来事を書きます。日付の記録がない場面は年だけで、その年は記録のある日付の間を割って計算しました。
- **音。** 蚕室の現場で録音した音は、三作のどれにもありません。Astra 6.2とOpus 5.6はすべて合成です。Astra 6.3にはパブリックドメインの工事現場の録音が混ざっています。Opus 5.6はほかの二作より8dBほど大きいので、見比べるときは音量を下げてください。

## 設計図との照合

構造設計者の発表資料から図面を三つ選び、三作でいちばん近い画面と並べました。

### コアと柱の間の床梁

| 設計図 · 14ページ | Astra 6.2 · 0:28.1 |
| --- | --- |
| [![オフィス階の平面図。1 メガ柱、2 鉄骨梁、3 コア壁](media/drawings/office-plan.png)][p14] | [![Astra 6.2、床梁](media/astra-6.2/geometry/office-framing-0676.jpg)](media/astra-6.2/geometry/office-framing-0676.jpg) |
| **Astra 6.3 · 0:28.4** | **Opus 5.6 · 0:26.5** |
| [![Astra 6.3、床梁](media/compare/plan-beams-astra-6.3.jpg)](media/compare/plan-beams-astra-6.3.jpg) | [![Opus 5.6、床梁](media/compare/plan-beams-opus-5.6.jpg)](media/compare/plan-beams-opus-5.6.jpg) |

平面図では、梁（2）がコア壁（3）から外周までまっすぐ伸び、角の部分だけ斜めになります。Astra 6.2は35階で、コアとメガ柱（1）の間にこうした梁を一本据えます。ただし、タワー全体のモデルでは梁が中心から放射状に広がります。Astra 6.3は、どの階も32本の梁が中心から外へ広がります。Opus 5.6は76階まで平面図どおりです。設計では74階から101階までが[外周だけに梁があるフラットスラブ][p18]ですが、三作とも反映していません。

### 打設前のデッキ

| 設計図 · 14ページ | Astra 6.2 · 0:40.2 |
| --- | --- |
| [![オフィス階デッキの断面図。1 スラブ厚130mm、2 トラス](media/drawings/office-deck.png)][p14] | [![Astra 6.2、打設前のデッキ](media/astra-6.2/geometry/truss-deck-detail-0965.jpg)](media/astra-6.2/geometry/truss-deck-detail-0965.jpg) |
| **Astra 6.3 · 0:35.4** | **Opus 5.6 · 0:36.0** |
| [![Astra 6.3、打設前のデッキ](media/compare/deck-astra-6.3.jpg)](media/compare/deck-astra-6.3.jpg) | [![Opus 5.6、打設前のデッキ](media/compare/deck-opus-5.6.jpg)](media/compare/deck-opus-5.6.jpg) |

断面図にあるのはトラスデッキです。平らな鋼板の上に、鉄筋でできた小さな三角形のトラス（2）が載り、コンクリートを打つと厚さ（1）が130mmになります。Astra 6.2はこの形をそのまま作りました。Astra 6.3にあるのは鉄筋の網だけで、デッキがありません。Opus 5.6は70階に波形の鋼板とスタッドを敷きましたが、この階も設計では[トラスデッキ][p16]です。

### 頂部を囲む斜材

| 設計図 · 32ページ | Astra 6.2 · 1:20.5 |
| --- | --- |
| [![ランタン骨組みの下部。1 斜めの柱、2 床外周の鉄骨](media/drawings/lantern-diagrid.png)][p32] | [![Astra 6.2、頂部の斜材](media/astra-6.2/geometry/crown-context-1934.jpg)](media/astra-6.2/geometry/crown-diagrid-1934.jpg) |
| **Astra 6.3 · 1:09.8** | **Opus 5.6 · 1:14.0** |
| [![Astra 6.3、頂部の斜材](media/compare/lantern-astra-6.3.jpg)](media/compare/lantern-astra-6.3.jpg) | [![Opus 5.6、頂部の斜材](media/compare/lantern-opus-5.6.jpg)](media/compare/lantern-opus-5.6.jpg) |

交差する斜めの柱（1）が、床の外周の鉄骨（2）と出会います。Astra 6.2では暗い色の鉄骨で両方がはっきり見えます。Astra 6.3は色で分けています。下の部分は赤い床に白い斜材を巻き、上の部分はすべて白です。Opus 5.6は人が乗った頂部全体を上から見下ろしますが、部材が重なりすぎて斜材を一本ずつ追うのは難しくなっています。

図面を選ぶと、元のPDFの該当ページが開きます。6.2の画像の黄色い枠は、画像を開いたときに大きく表示される範囲です。

図面：Jong-Ho Kim、Chang Minwoo Structural Consultants、*Structural Design of Lotte World Tower*、MIDAS SQUARE 24。© MIDAS IT Co., Ltd. 一部を小さく切り抜き、番号を付けました。[14ページ][p14] · [32ページ][p32] · [切り抜き位置](media/drawings/source.json)

## レンダリングの条件

| | Astra 6.2 | Astra 6.3 | Opus 5.6 |
| --- | --- | --- | --- |
| Cyclesで描いたフレーム | 2,696 | 2,040、ほかに写真2枚から作った144 | 2,472 |
| 1画素あたりの最大サンプル | 384（最初の15秒は320） | 256（近い3カットは384） | 160 |
| ノイズのしきい値 | 0.012（最初の15秒は0.016） | 0.012（近い3カットは0.0095） | 0.015 |
| 光の最大反射回数 | 10 | 12（近い3カットは16） | カットにより6–16 |
| モーションブラー | 一部のカット | 4カット | すべてのカット、シャッター1/48秒 |
| レンダリング時間（全マシンの合計） | 76.9時間、1フレーム103秒 | 56.0時間、1フレーム99秒 | 43.1時間、1フレーム63秒 |
| GPU | L4、A10G、L40S（大半がL4） | L4、L40S、A10G（大半がL4） | A10G、L4、L40S（大半がA10G） |
| 4Kファイル | H.264 8ビット、27.0Mbps、383MB | H.264 8ビット、40.5Mbps、464MB | HEVC 10ビット、35.5Mbps、475MB |
| 1080pファイル | H.264、74MB | H.264、147MB | H.264、144MB |
| MP4のチャプター | 15 | 20 | なし |
| Blenderファイル | オブジェクト4,650、面288万 | オブジェクト16,506、面513万 | なし |
| Pythonコード | 67ファイル、995KB | 14ファイル、203KB | 50ファイル、592KB |
| 出発点 | 自分の前の版を何度も直したもの | 場面は新規制作。調査記録、写真、表面スキャン、人体データは6.2と共有 | モデルもコードも新規制作。図面、調査記録、現場写真は参考にしただけ |

三作ともAWSのGPUで3840 × 2160でレンダリングし、AgXとOpen Image Denoiseを使いました。時間は完成版に入ったフレームだけの合計で、試しのレンダリングは含みません。多くのGPUで同時にレンダリングしたので、実際にかかった時間はこれよりずっと短くなっています。6.2は10回に分けてレンダリングしており、後で差し替えたフレームも足すと[10,558フレームで214.1時間](../versions/astra-6.2/build/render-times.csv)です。GPUもサンプル数も場面も違うので、この時間からどの映画のレンダリングが速いかはわかりません。

## 良い点と足りない点

| | 良い点 | 足りない点 |
| --- | --- | --- |
| **Astra 6.2** | <ul><li>油圧の上昇装置から鋼管の中の溶接まで、部材が触れてかみ合う様子がよく見える。</li><li>タワーの輪郭と、コアと床の階数の差が記録に最も近い。</li><li>調査記録、画像の出典、配布ファイルのハッシュまで、記録が最もよく残っている。</li></ul> | <ul><li>そばに人がいないまま機械だけが動く場面が多い。</li><li>1:04.9で背景に継ぎ目が見え、夜の場面はとても暗い。</li><li>長さのわりにカットが26と多い。最も短いカットは0.9秒。</li></ul> |
| **Astra 6.3** | <ul><li>掘削とミキサー車、実際の現場写真2枚があり、工事の順番がわかりやすい。</li><li>外装が埋まっていく過程が固定カメラではっきりわかり、ガラスが入るときの色の変化も近くで見える。</li></ul> | <ul><li>人と機械が単純で、コア壁が石のように見える。</li><li>手前の町は架空で、タワーの幅は最大7m狭く、床梁が平面図と違う。</li><li>字幕は日付だけで、何を作っているのかが出てこない。</li></ul> |
| **Opus 5.6** | <ul><li>街全体がモデルなので、同じ場所で天気、季節、時刻を変えられる。</li><li>働く人が映る時間がほかの二作より長い。</li></ul> | <ul><li>機械や接合部に寄った場面がなく、掘削は遠くからしか見えない。</li><li>街が白く単調に見える。</li><li>70階のデッキと74階から上の梁が図面と違う。コアが100階のとき、床が高く上がりすぎている。</li><li>開けるBlenderファイルがなく、MP4にチャプターもない。4KファイルはHEVCなので、再生できないブラウザーがある。</li></ul> |

## 補足

- 三作は同じ指示で作ったものではありません。モデルの性能を競うベンチマークにはなりません。6.2の最初のプロンプトと、今の6.3への指示は記録が残っていません。Opus 5.6への指示は、時間とともに人々が働く姿を本物のガラスと本物のソウルで見せること、ほかの版のものを再利用しないことでした。
- 三作は2026年12月20日から23日までの4日間に作られました。最初がAstra 6.2です。残りの二作は22日に作業時間が重なっていて、どちらも6.2のときに集めた調査記録を見ることができました。
- 三作とも、寸法や正確な施工順序を確かめる資料には使えません。人の立つ位置、部材を運ぶ経路、花火の順番は演出です。

## 実際の工事と映画の中の位置

| 日付 | 出来事 | Astra 6.2 | Astra 6.3 | Opus 5.6 |
| --- | --- | ---: | ---: | ---: |
| 2010年11月11日 | 123階の建築許可、着工 | 0:00 | 0:00 | 0:01 |
| 2011年6月4–5日 | マット基礎。コンクリート31,203m³を32時間で打設 | 0:11 | 0:13 | 0:05 |
| 2011年12月23日 | 地上階の工事開始 | – | 0:24 | 0:13 |
| 2014年4月30日 | 71階、305m | 0:50 | 0:41 | 0:35 |
| 2015年3月24日 | コアが100階に到達 | 0:57 | 0:51 | 1:04 |
| 2015年12月22日 | 123階に到達 | – | 1:03 | 1:04 |
| 2016年3月16日 | 最後の鉄骨を設置、555mに到達 | 1:20 | 1:06 | 1:09 |
| 2016年10月 | ガラス外壁が完成 | – | – | 1:15 |
| 2016年12月 | 建物の工事が完了 | 1:33 | 1:20 | – |
| 2017年2月9日 | 使用承認 | – | – | 1:23 |
| 2017年4月2日 | 開業前夜の花火 | 1:38 | 1:25 | 1:36 |
| 2017年4月3日 | 開業 | 1:48 | 1:25 | 1:28 |

横線（–）は、その映画が特に取り上げていない出来事です。日付は施工者と構造設計者の発表に従い、ソウル市と建築設計者の資料で確かめました。[年表と出典（韓国語）](../versions/astra-6.2/research/timeline.md) · [5.6の字幕の根拠（韓国語）](../versions/opus-5.6/README.md#자막과-근거)

## ファイルと作り直し方

| フォルダー | 内容 |
| --- | --- |
| [versions/astra-6.2/](../versions/astra-6.2/) | 本編と抜粋、素材を内蔵したBlenderシーン、コード、素材、調査記録、制作記録 |
| [versions/astra-6.3/](../versions/astra-6.3/) | 本編、Blenderシーン、コード、[出典](../versions/astra-6.3/CREDITS.md)、ブラウザーで開く[6.2との比較ページ](../versions/astra-6.3/compare.html) |
| [versions/opus-5.6/](../versions/opus-5.6/) | 字幕ありとなしの本編、カットごとのコード、図面から測った値、素材 |
| [docs/](README.md) | フォルダー、場面、制作工程の案内（韓国語・日本語） |
| [scripts/](../scripts/) | このページの画像を作る[ツール](../scripts/readme_media.py)と[場面表](../scripts/scenes.json)、リリースのファイルを取得し、6.2のファイルが変わっていないかを確かめるツール、Blenderから6.2の編集版を書き出すツール |

本編の映像7本とBlenderファイル2点は、容量が大きいためgitには入れず、[v1.0リリース](https://github.com/yunwoong7/lotte-world-tower/releases/tag/v1.0)に添付しています。下の最初のコマンドで、9点すべてを上のフォルダーに保存できます。比較ページと、6.2の制作ノートにある映像へのリンクは、保存した後に開けます。

Blender 5.2、Python 3.11以降、FFmpegが必要です。コマンドはすべて最上位フォルダーで実行します。

```sh
# リリースから映像とBlenderファイルをダウンロードする（2.5GB、ログイン済みのGitHub CLIが必要）
python3 scripts/versions.py download

# Astra 6.2：配布ファイルを確かめ、シーンを別に一つ作る
python3 scripts/versions.py verify
(cd versions/astra-6.2 && SEOUL_BLEND='build/local-source/Seoul 555.blend' \
  blender -b --factory-startup --python-exit-code 1 -P build.py)

# Astra 6.3：18のセットと編集版を作る。Jamsil.blendを上書きするので、コピーで実行する
cp -R versions/astra-6.3 /tmp/astra-6.3
bash /tmp/astra-6.3/build.sh

# Opus 5.6：空の画像（300MB）をダウンロードし、ガラス取り付けカットの1フレームを/tmp/lwt-lookに描く
python3 versions/opus-5.6/survey/fetch_scans.py
(cd versions/opus-5.6 && blender -b --factory-startup -P stage.py -- \
  '{"shot":"s12_glass","frames":[100],"res":[1920,1080],"spp":64}')

# このページの画像、図、プレビューを作り直す（NumPy、Pillow、librsvgも必要）
python3 scripts/readme_media.py
```

全編のレンダリングはAWSで行いました。設定と手順は各版の制作ノートにあります。

## 出典とライセンス

コードと文章、映画『一階ずつ』は[MITライセンス](../LICENSE)で公開します。以下は、ほかの人の素材か、その素材を含むもので、それぞれの条件に従います。

- **構造と日付。** Jong-Ho Kim（Chang Minwoo Structural Consultants）、이병구（ロッテ建設）、[MIDAS SQUARE 24](https://resource.midasuser.com/event/midassquare-24/sessionid2) · [KPF](https://www.kpf.com/project/lotte-world-tower) · [ソウル市](https://world.seoul.go.kr/celebratory-fireworks-lotte-world-tower/) · [Doka](https://www.doka.com/en/news/press/Lotte_World_Tower)
- **図面。** 比較のために3か所を小さく切り抜き、元のページへリンクしました。© MIDAS IT Co., Ltd.、Chang Minwoo Structural Consultants。公開ライセンスは見つかりませんでした。
- **6.2と6.3の街の写真。** Christophe95、Tristan Surtel、[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。切り抜き、投影、色調整をしています。二つの映画とBlenderファイル、抜粋、そこから取った静止画とプレビューも同じライセンスで提供します。[6.2の写真の出典（韓国語）](../versions/astra-6.2/research/photography.md) · [6.3の出典（韓国語）](../versions/astra-6.3/CREDITS.md)
- **6.3本編の現場写真。** [Mattun0211](https://commons.wikimedia.org/wiki/File:Lotte_World_Prem_Twr_construction.jpg)、CC BY-SA 3.0 · [cloud.shepherd](https://commons.wikimedia.org/wiki/File:Lotte_World_Tower_(22074455581).jpg)、CC BY 2.0
- **6.3本編の工事現場の録音。** Dsw4、[Construction.ogg](https://commons.wikimedia.org/wiki/File:Construction.ogg)、パブリックドメイン
- **地図。** © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)、ODbL 1.0。6.2と5.6のために加工した地図データも同じ条件に従います。地形は[Mapzen Terrain Tiles](https://registry.opendata.aws/terrain-tiles/)。6.2には加工した2017年のCopernicus Sentinelデータも含まれます。
- **表面、空、人体。** [Poly Haven](https://polyhaven.com/license)、MakeHuman Community HM08、Blender Studio Human Base Meshes。すべてCC0で、使った項目は各版のノートにあります。

[p14]: https://2495902.fs1.hubspotusercontent-na1.net/hubfs/2495902/MIDAS%20SQUARE%2024%20%EA%B8%B0%EC%88%A0%EC%84%B8%EC%85%98/%EA%B1%B4%EC%B6%95/%EA%B1%B4%EC%B6%95_%EB%A1%AF%EB%8D%B0%EC%9B%94%EB%93%9C%ED%83%80%EC%9B%8C%20%EA%B5%AC%EC%A1%B0%EC%84%A4%EA%B3%84_%EA%B9%80%EC%A2%85%ED%98%B8%20%ED%9A%8C%EC%9E%A5_24.pdf#page=14
[p16]: https://2495902.fs1.hubspotusercontent-na1.net/hubfs/2495902/MIDAS%20SQUARE%2024%20%EA%B8%B0%EC%88%A0%EC%84%B8%EC%85%98/%EA%B1%B4%EC%B6%95/%EA%B1%B4%EC%B6%95_%EB%A1%AF%EB%8D%B0%EC%9B%94%EB%93%9C%ED%83%80%EC%9B%8C%20%EA%B5%AC%EC%A1%B0%EC%84%A4%EA%B3%84_%EA%B9%80%EC%A2%85%ED%98%B8%20%ED%9A%8C%EC%9E%A5_24.pdf#page=16
[p18]: https://2495902.fs1.hubspotusercontent-na1.net/hubfs/2495902/MIDAS%20SQUARE%2024%20%EA%B8%B0%EC%88%A0%EC%84%B8%EC%85%98/%EA%B1%B4%EC%B6%95/%EA%B1%B4%EC%B6%95_%EB%A1%AF%EB%8D%B0%EC%9B%94%EB%93%9C%ED%83%80%EC%9B%8C%20%EA%B5%AC%EC%A1%B0%EC%84%A4%EA%B3%84_%EA%B9%80%EC%A2%85%ED%98%B8%20%ED%9A%8C%EC%9E%A5_24.pdf#page=18
[p21]: https://2495902.fs1.hubspotusercontent-na1.net/hubfs/2495902/MIDAS%20SQUARE%2024%20%EA%B8%B0%EC%88%A0%EC%84%B8%EC%85%98/%EA%B1%B4%EC%B6%95/%EA%B1%B4%EC%B6%95_%EB%A1%AF%EB%8D%B0%EC%9B%94%EB%93%9C%ED%83%80%EC%9B%8C%20%EA%B5%AC%EC%A1%B0%EC%84%A4%EA%B3%84_%EA%B9%80%EC%A2%85%ED%98%B8%20%ED%9A%8C%EC%9E%A5_24.pdf#page=21
[p32]: https://2495902.fs1.hubspotusercontent-na1.net/hubfs/2495902/MIDAS%20SQUARE%2024%20%EA%B8%B0%EC%88%A0%EC%84%B8%EC%85%98/%EA%B1%B4%EC%B6%95/%EA%B1%B4%EC%B6%95_%EB%A1%AF%EB%8D%B0%EC%9B%94%EB%93%9C%ED%83%80%EC%9B%8C%20%EA%B5%AC%EC%A1%B0%EC%84%A4%EA%B3%84_%EA%B9%80%EC%A2%85%ED%98%B8%20%ED%9A%8C%EC%9E%A5_24.pdf#page=32
