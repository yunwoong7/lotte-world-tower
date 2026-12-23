# 制作と確認

[日本語ガイド](../README.ja.md) · [한국어](../ko/production.md) · [フォルダーとソース](project-layout.md) · [6.2のチャプター表](shot-guide.md)

1・3・4節はAstra 6.2を基準にした作業の手順で、2節と5節は三作を合わせて扱う。6.3と5.6の詳しい工程は各版の制作ノート（韓国語）にある。 [6.3](../../versions/astra-6.3/README.md) · [5.6](../../versions/opus-5.6/README.md)

## 1. 変更する場面と資料を選ぶ

まず一つの場面を選び、画面のどこを変えるか決める。35階の床なら、資料にある鉄骨梁とトラスデッキの関係を読み、撮影フレーム2005–2196で鋼板・鉄筋・コンクリートの動きと照合する。下表は6.2で参照した記録と、画面化する過程で決めた部分を示す。

| 主題 | 記録で確かめられること | 映像制作で決めたこと |
| --- | --- | --- |
| 工程の年表 | 建築許可、基礎打設、100階コア到達、最終の使用承認、正式開業の各日付。 [年表と原典](../../versions/astra-6.2/research/timeline.md) | 数年にわたる工事を112秒に収めた編集順。現行の時刻は[チャプター表](shot-guide.md)で引ける。 |
| コアと作業床 | Dokaの自昇装置と基準階の打設高4.5メートル、構造設計者が記録したトラスデッキ、2015年3月の工事写真。 [コアの資料](../../versions/astra-6.2/research/rise-core.md) · [現場写真との比較PDF](<../../versions/astra-6.2/research/상승 공정 현장사진 비교.pdf>) | シリンダーのストロークとロックの手順、ネットと支持金具の寸法、成長の中間段階での床とガラスの高さ。 |
| 外装と高層部の作業 | 平面形の変化、メガ柱とコア、上部の格子架構、ユニット式外装。 [構造・断面・外装](../../versions/astra-6.2/research/tower.md) | 作業員の姿勢、鋼管の内部に入るカメラ、外装ユニットを接写したときに見える金物。 [107階の作業映像](<../../versions/astra-6.2/film/Seoul 555 - 107F.mp4>) |
| 蚕室と西湖 | 地図に基づく道路・建物・水域、方位別の眺望写真、2017年4月2日の花火の記録。 [地図](../../versions/astra-6.2/research/jamsil.md) · [実景・材質](../../versions/astra-6.2/research/photography.md) · [開業前夜](../../versions/astra-6.2/research/finale.md) | 2018～2019年の展望写真の投影、工事現場付近の車両と樹木、西湖からのカメラ位置と花火のタイミング。 |

既存の調査ノートには66秒版など、以前の編集時刻も残っている。文献の記述には出典を、6.2版の画面について書く際には本編フレームを添える。地図・写真の作者や加工の内容は調査ノートとアセットの資料に記録している。 [方位別の写真一覧](../../versions/astra-6.2/assets/location_views/sources.json) · [道路・地表の材質](../../versions/astra-6.2/assets/edition_surroundings/SOURCES.md) · [外装の材質](../../versions/astra-6.2/assets/edition_envelope/SOURCES.md)

## 2. シーンを組み立てる

コマンドはすべてプロジェクトの最上位フォルダーで実行する。3D制作環境はBlender 5.2、版の検証にはPython 3.11以降、映像の編集・検査には `ffmpeg` と `ffprobe` を使う。6.2の仕上げ処理にはNumPyとPillowも必要になる。映像や保存済みの `.blend` を開くコマンドは、先に `python3 scripts/versions.py download` でリリースのファイルをダウンロードしてから実行する。

**Astra 6.2。** 配布ファイルが変わっていないことを確かめ、配布したBlenderファイルを上書きしないよう別の名前で組み立てる。出力先は `versions/astra-6.2/build/local-source/Seoul 555.blend`。 [build.py](../../versions/astra-6.2/build.py)

```sh
python3 scripts/versions.py verify
(cd versions/astra-6.2 && SEOUL_BLEND='build/local-source/Seoul 555.blend' \
  blender -b --factory-startup --python-exit-code 1 -P build.py)
```

**Astra 6.3。** 18のセットを一つずつ作り、編集用のファイルにまとめる。`Jamsil.blend` を上書きするので、コピーで実行する。 [build.sh](../../versions/astra-6.3/build.sh) · [セットを作るsite.py](../../versions/astra-6.3/site.py)

```sh
cp -R versions/astra-6.3 /tmp/astra-6.3
bash /tmp/astra-6.3/build.sh
```

**Opus 5.6。** 保存されたBlenderファイルはない。カットごとにコードがシーンを一から組み立て、そのままレンダーする。リポジトリに入れていない空の画像（300MB）を先にダウンロードする。次の例はガラス取り付けカットの1フレームを `/tmp/lwt-look` に書き出す。 [stage.py](../../versions/opus-5.6/stage.py) · [カットごとのコード](../../versions/opus-5.6/shots/)

```sh
python3 versions/opus-5.6/survey/fetch_scans.py
(cd versions/opus-5.6 && blender -b --factory-startup -P stage.py -- \
  '{"shot":"s12_glass","frames":[100],"res":[1920,1080],"spp":64}')
```

## 3. 6.2の撮影フレームと編集後のカットを確認する

**形状と接触**は3Dシーンで確認できる。次の例は撮影1630番を640×360でレンダーする。`/tmp/seoul-review` に `plate-1630.png` と、カメラ・デバイス・解像度を記録した `timing-000.json` ができる。サンプル数を低く設定し、位置関係を素早く確認する。組み立て直したシーンを見るときは `"blend":"versions/astra-6.2/build/local-source/Seoul 555.blend"` を加える。

```sh
SEOUL_RENDER='{"output":"/tmp/seoul-review","stills":[1630],"size":[640,360],"samples":8,"min_samples":2}' \
  blender -b --factory-startup --python-exit-code 1 -P versions/astra-6.2/render.py
```

**字幕と音声のタイミング**は編集後の本編で確かめる。本編413–415を書き出すと、16階の養生ネットを直した414番と前後の各1フレームを見られる。Apple M3 Proで3フレームに5分ほどかかった。範囲指定と `--preview` を省くと、編集シーン全体を既定の解像度で書き出す。この出力にはBlenderシーケンサーの編集が反映される。配布版には、その後のカラーグレーディングとエンコードも施している。 [シーケンサーの書き出しツール](../../scripts/render_edit.py)

```sh
blender -b 'versions/astra-6.2/Seoul 555.blend' --python-exit-code 1 -P scripts/render_edit.py -- \
  --output /tmp/seoul-preview.mp4 --first 413 --last 415 --preview
```

`src/closing_finish.py` は、養生ネットを修正した版をもとに、エンディングの167フレームを再合成したコードである。前の段階の映像とレンダー素材、レンダー記録を読み、先行する2,529の映像パケットと音声を照合した。入力だった前の段階の映像を削除したため、このコードとほかの `src/*_finish.py` は今は実行できない。合成の手順を示す記録として残している。 [6.2のエンディング合成](../../versions/astra-6.2/src/closing_finish.py) · [検証結果](../../versions/astra-6.2/build/closing-staged/verification.json)

6.3と5.6の完成版は、分割してレンダーした素材に色調整、字幕、音声を加えてまとめたもの。6.3は[finish.py](../../versions/astra-6.3/finish.py)が216本を、5.6は[cut.py](../../versions/opus-5.6/cut.py)が62本をまとめた。両版の素材は残っていない。6.2の素材427本は `build/*-native/` に置き、リポジトリには入れていない。

### 6.2のレンダー時間

2回の4K追加撮影にはBlender 5.2.4 LTSのCyclesとOptiXを使った。両工程とも3840×2160、適応サンプリング32–384、ノイズしきい値0.012、最大バウンス数10である。表の**撮影時間**は[レンダー時間の表](../../versions/astra-6.2/build/render-times.csv)の `render_seconds` の合計。これを行ごとのフレーム数で割った値が1フレーム当たりの平均になる。**ワーカー実行時間**はシーンの読み込みや設定などを含む `wall_seconds` の合計である。この表には6.2の4Kレンダー10回がすべてあり、`frames_in_film` は完成版に入ったフレーム数を示す。複数GPUでの並列処理なので、利用者が待った実時間は投入から完了までの時刻で別に測る。

| 追加撮影 | フレーム数 / ジョブ数 | GPUごとのフレーム数 | 撮影時間の合計 / 1フレーム平均 | ワーカー実行時間の合計 |
| --- | ---: | --- | ---: | ---: |
| 型枠・デッキ・成長の遠景 | 708 / 103 | L4 582、L40S 84、A10G 42 | 18.28時間 / 93.0秒 | 18.33時間 |
| 床端の養生設備 | 756 / 189 | L4 524、L40S 232 | 27.75時間 / 132.1秒 | 27.84時間 |

ほかの版と速度を比べるには、同じ場面・サンプル数・解像度・GPUで測り直す必要がある。この表の二つの撮影も、場面とGPUの配分が異なる。完成版に入った全フレームの合計は[三作のレンダリングの条件](../README.ja.md#レンダリングの条件)にある。 [成長カットのレンダー設定](../../versions/astra-6.2/build/ascent-render-request.json) · [養生設備のレンダー設定](../../versions/astra-6.2/build/perimeter-render-request.json)

## 4. 6.2の字幕と音声の編集箇所

- `assets/ascent_titles/film.json` の各項目はPNG、開始・終了フレーム、フェード、4K基準の配置、チェックサムを指定する。`manifest.json` は画面に出典を表示していた中間版の一覧。本編2606で題名と開業日が出て、2660から画面全体を暗転させる。 [現行の字幕一覧](../../versions/astra-6.2/assets/ascent_titles/film.json) · [シーケンサーへの配置](../../versions/astra-6.2/src/ascent_sequence.py)
- `src/bilingual_titles.py` は韓国語と英語の文言、書体、サイズを定義する。`src/ascent_assets.py` は以前の版のPNGを引き継ぎ、35階のトラスや作業床、71階到達などの新しい字幕を配置する。文言を変える際はPNGと一覧のチェックサムをそろえて更新し、編集シーンを組み直す。 [文言と組版](../../versions/astra-6.2/src/bilingual_titles.py) · [成長カットの字幕生成](../../versions/astra-6.2/src/ascent_assets.py)
- 本編のWAVは48kHz・2チャンネル。24fpsでは、映像の1フレームが各チャンネルの2,000サンプルに当たる。6.2では本編1124の直後に192フレーム分（8秒）の現場音を挿入した。`src/ascent_assets.py` から音声を再生成するには前の版のミックスが必要だが、そのファイルは残っていない。尺を変更するときはWAVのほか、チャプター、字幕、抜粋の範囲にも同じ本編番号を使う。 [配布用WAV](<../../versions/astra-6.2/Seoul 555 - Documentary.wav>) · [編集順と範囲](../../versions/astra-6.2/src/ascent_edit.py)

6.3の区間と日付は[programme.py](../../versions/astra-6.3/programme.py)、音声は[sound.py](../../versions/astra-6.3/sound.py)にある。5.6の字幕の文言は[cut.py](../../versions/opus-5.6/cut.py)の `CAPTIONS`、音声は[score.py](../../versions/opus-5.6/score.py)にある。

## 5. 完成ファイルの検証

6.2はH.264/BT.709、24fps、4K 3840×2160とHD 1920×1080、AACステレオ48kHz、15章構成。次の例は最上位フォルダーから6.2を読み取る。パスを6.3や5.6のファイルに変えると、同じ項目を比べられる。5.6は4KだけがHEVC 10ビットで、二つのファイルのどちらにもチャプターがない。

```sh
ffprobe -v error -of json \
  -show_entries 'stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels,nb_frames:chapter=start_time,end_time' \
  'versions/astra-6.2/film/Seoul 555 - 1080p.mp4'
```

映像では、支持金具と床の接触、トラスの上弦筋と下弦筋、コア・作業床・ガラスの高さを前後のフレームまで確認する。エンディングでは韓国語・英語の題名と開業日が読めるか、右下の出典表示が消えているか、最後まで暗転するかを見る。ほかの版と比べるときは、二つの映画の本編番号を別々に記し、ファイルの場所と判断材料を残す。 [三作の比較方法](comparison.md) · [6.2の配布時の検証](../../versions/astra-6.2/build/closing-delivery-check.json)
