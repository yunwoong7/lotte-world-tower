# フォルダー構成とファイルの探し方

[日本語ガイド](../README.ja.md) · [한국어](../ko/project-layout.md) · [制作と確認](production.md)

作品を見るときは各版の `film/`、作り方を見るときは各版の `README.md`（韓国語）、比較に使ったフレームを見るときは `scripts/scenes.json` を開く。三作はフォルダーが別々で、コードを共有していない。6.2と6.3は調査資料、ソウルの写真、表面スキャンを共有している。

```text
lotte-world-tower/
├── README.md                   三作の比較（英語）
├── docs/                       比較の韓国語版・日本語版、フォルダーと制作の案内
│   └── media/                  比較画像と図、設計図の切り抜き
├── versions/
│   ├── astra-6.2/              ソウル、555メートル
│   ├── astra-6.3/              ソウル、555メートル · 蚕室 2010–2017
│   └── opus-5.6/               一階ずつ（한 층씩）
└── scripts/
    ├── scenes.json             三作で比較したフレーム
    ├── readme_media.py         ガイドの画像を作るツール
    ├── render_edit.py          Blenderからの6.2編集版の書き出し
    └── versions.py             リリースのファイルの取得、6.2のファイルが変わっていないかの確認
```

本編の映像と `.blend` は容量が大きいためgitには入れず、[v1.0リリース](https://github.com/yunwoong7/lotte-world-tower/releases/tag/v1.0)に置いた。`python3 scripts/versions.py download` を実行すると、各フォルダーに保存される。

各版の仕様とレンダー記録は `edition.json` に記載している。 [6.2](../../versions/astra-6.2/edition.json) · [6.3](../../versions/astra-6.3/edition.json) · [5.6](../../versions/opus-5.6/edition.json)

## Astra 6.2のフォルダー

| パス | 内容と用途 |
| --- | --- |
| `film/` | 4K・1080p本編、躯体工事46秒、接合・鋼管・ガラスの抜粋18秒、107階の作業3.75秒、開業前夜のスチルがある。 [映像ファイル](../../versions/astra-6.2/film/) |
| `Seoul 555.blend` | カメラ、足場、材質を扱う3Dシーンと、撮影カットの編集順と字幕・音声を扱うシーケンサーのシーンを収録した6.2の原本。 [編集用Blenderファイル](https://github.com/yunwoong7/lotte-world-tower/releases/download/v1.0/lotte-world-tower-astra-6.2.blend) |
| `Seoul 555 - Documentary.wav` | 現行本編の48kHzステレオミックス。`Seoul 555.wav` は以前の編集尺に合わせた音源。 [本編のWAV](<../../versions/astra-6.2/Seoul 555 - Documentary.wav>) |
| `build.py` · `render.py` | `build.py` はソース、アセット、WAVを読み込んで二つのシーンを組み立てる。`render.py` は指定した撮影フレームをCyclesの静止画か動画として出力する。 [組み立て](../../versions/astra-6.2/build.py) · [撮影](../../versions/astra-6.2/render.py) |
| `src/` | タワー・現場・都市の生成、工程別アニメーション、カメラ、音声、字幕、映像合成のコード。下表から担当する場面を探せる。 [ソース一覧](../../versions/astra-6.2/src/) |
| `assets/` | 地図、実景写真、表面スキャン、光源、人体データ、字幕PNG。`ascent_titles/film.json` が本編用の字幕全14件を指定する。 [アセット一覧](../../versions/astra-6.2/assets/) · [本編字幕](../../versions/astra-6.2/assets/ascent_titles/film.json) |
| `research/` | 設計・施工チームの発表、工事写真、地図・画像の出典、再構成の範囲、比較PDF。6.2の画面を裏付ける資料をたどれる。 [調査資料](../../versions/astra-6.2/research/) |
| `build/` | 工程ごとの検証記録、修正前後の比較映像、レンダー時間の表。上の `build.py` で新しく作るシーンもここに置く。 [完成版のファイル記録](../../versions/astra-6.2/build/closing-delivery-check.json) |
| `prepare_cinema.py` · `render_film.py` · `finish.py` | 初期版のカットの準備、レンダー、合成に使用したスクリプト。`prepare_cinema.py` と `finish.py` は、入力にした映像を削除したため今は実行できない。現行本編の15チャプターは `src/ascent_edit.py` で定義している。 [現行の編集順](../../versions/astra-6.2/src/ascent_edit.py) |

## Astra 6.3のフォルダー

| パス | 内容と用途 |
| --- | --- |
| `film/` | 4K・1080p本編、48kHzのWAV、工事の12カットを並べた一覧画像。 [映像ファイル](../../versions/astra-6.3/film/) |
| `Jamsil.blend` | 18のセットと編集タイムライン全体。 [編集用Blenderファイル](https://github.com/yunwoong7/lotte-world-tower/releases/download/v1.0/lotte-world-tower-astra-6.3.blend) |
| `site.py` · `edit.py` · `build.sh` | `site.py` がすべてのセットを作り、`edit.py` が編集用のファイルにまとめる。`build.sh` は二つを順に実行する。 [セット](../../versions/astra-6.3/site.py) · [編集](../../versions/astra-6.3/edit.py) |
| `programme.py` · `sound.py` · `typography.py` | 区間と日付、音声、日付の文字画像。 [区間](../../versions/astra-6.3/programme.py) · [音声](../../versions/astra-6.3/sound.py) |
| `finish.py` · `verify.py` | レンダーした素材を完成版にまとめて検査する。 [仕上げ](../../versions/astra-6.3/finish.py) |
| `plates/` · `archive/` · `work/` | シーンが読み込むソウルの写真と表面、記録写真、録音、日付の画像と作業記録 |

## Opus 5.6のフォルダー

[制作ノートのファイル表（韓国語）](../../versions/opus-5.6/README.md#파일)にある。Blenderファイルはなく、カットごとに `shots/` のコードがシーンを組み立てる。

## 6.2の変更したい場面からコードを探す

リンク先は完成した6.2のコード。配布版をそのまま残すには、フォルダーをコピーして変更する。

| 対象 | モデル・カメラ・データ |
| --- | --- |
| タワーの輪郭、コア、各階の床、工事敷地 | [躯体と外皮](../../versions/astra-6.2/src/tower.py) · [掘削と現場機材](../../versions/astra-6.2/src/site_works.py) · [撮影と照明](../../versions/astra-6.2/src/photography.py) |
| 16階の養生ネット、19階の自昇式型枠 | [スラブ上の支持金具と支柱](../../versions/astra-6.2/src/perimeter_support.py) · [油圧機構と昇降動作](../../versions/astra-6.2/src/rise_core.py) · [固定カメラと隣の足場](../../versions/astra-6.2/src/ascending_core.py) |
| 35階の梁、トラスと打設、100階までの成長 | [梁と受け金物](../../versions/astra-6.2/src/rise_beam.py) · [作業員とボルト](../../versions/astra-6.2/src/edition_structure.py) · [トラスとカメラ](../../versions/astra-6.2/src/ascending_deck.py) · [工程ごとの高さ](../../versions/astra-6.2/src/ascending_growth.py) |
| 107階での作業、鋼管、ガラスの内側 | [作業員と足場](../../versions/astra-6.2/src/worker_shot.py) · [鋼管の接合と照明](../../versions/astra-6.2/src/edition_crown.py) · [外装ユニットと室内視点](../../versions/astra-6.2/src/edition_envelope.py) |
| 蚕室の背景、石村湖、開業前夜 | [地形と地図](../../versions/astra-6.2/src/jamsil.py) · [高層階からの実景投影](../../versions/astra-6.2/src/observatory_views.py) · [花火と湖面](../../versions/astra-6.2/src/realism_evening.py) |
| 編集、字幕のタイミング、現場音 | [撮影番号と本編番号の変換](../../versions/astra-6.2/src/ascent_edit.py) · [Blenderシーケンサー](../../versions/astra-6.2/src/ascent_sequence.py) · [字幕と成長カットの音声](../../versions/astra-6.2/src/ascent_assets.py) |

## `build/` の検証記録を読む

6.2内の `bilingual`、`edition`、`ascent`、`perimeter`、`closing` は一つの作品を仕上げた制作段階を表す。段階ごとの検証記録だけを残し、以前の版、中間の原本、完成版に入らなかったレンダー素材は削除した。完成版に入ったレンダー素材427本は `*-native/` にあり、リポジトリには入れていない。

| 確認する内容 | 記録 |
| --- | --- |
| 35階から100階までの躯体の高さ、19・35階の追加撮影 | [各段階の高さ](../../versions/astra-6.2/build/ascent-growth/states.json) · [追加撮影708フレームの検証](../../versions/astra-6.2/build/ascent-inspection/reviewed.json) |
| 作業床に取り付けた養生ネットと手すり | [2,088個の支持金具と床の接触](../../versions/astra-6.2/build/perimeter-review/support-check.json) · [本編に組み込んだ756フレーム](../../versions/astra-6.2/build/perimeter-staged/verification.json) |
| レンダー素材1,084本のフレーム、所要時間、GPU | [render-times.csv](../../versions/astra-6.2/build/render-times.csv) |
| 最終版の題名、暗転、解像度、音声 | [Blenderに収録した字幕の検証](../../versions/astra-6.2/build/closing-source/verification.json) · [4K・1080pの検証](../../versions/astra-6.2/build/closing-staged/verification.json) · [各ファイルのSHA-256](../../versions/astra-6.2/build/closing-delivery-check.json) |
