# 三作の比較方法

[日本語ガイド](../README.ja.md) · [한국어](../ko/comparison.md)

比較の結果は[日本語ガイド](../README.ja.md)にまとめてある。ここでは、比較に使ったフレームの探し方、ガイドの画像の作り直し方、必要なフレームの抜き出し方を説明する。

| 見たいもの | 開く場所 |
| --- | --- |
| 三作の同じ工程11か所とフレーム番号 | [scenes.json](../../scripts/scenes.json) · [画像ごとの元の映像と時刻](../media/compare/stills.json) |
| 6.3と6.2をブラウザーで同時に再生 | [compare.html](../../versions/astra-6.3/compare.html) |
| 6.2のチャプターとフレーム番号 | [6.2のショット別編集表](shot-guide.md) |
| 構造設計図と三作 | [図面との照合](../README.ja.md#設計図との照合) |

フレームはすべて**上映版の先頭を1とした番号**で書く。三作とも24fpsなので、`(フレーム − 1) / 24` が再生時刻（秒）になる。

## ガイドの画像を作り直す

`scenes.json` には、版ごとの元の映像、カットの開始フレームと工程、比較するフレームが入っている。フレームを変えてプロジェクトの最上位フォルダーで実行すると、`docs/media/compare/` の画像が作り直される。

```sh
python3 scripts/readme_media.py stills    # 静止画39枚
python3 scripts/readme_media.py edit      # 3言語のカット長の図
python3 scripts/readme_media.py preview   # 三作を並べた動くプレビュー
```

本編の映像がなければ、先に `python3 scripts/versions.py download` でダウンロードする。Python 3.11以降とFFmpeg、NumPy、Pillowが必要になる。図の書き出しには `rsvg-convert` を使い、文字はPretendardとmacOSのヒラギノで描く。ガイドに書いた時刻と説明は別に直す。

## フレームを1枚抜き出す

FFmpegはフレームを0から数えるため、番号から1を引いて指定する。次のコマンドは6.2の676番を抜き出す。

```sh
ffmpeg -i 'versions/astra-6.2/film/Seoul 555 - 4K.mp4' -vf 'select=eq(n\,675)' -frames:v 1 /tmp/seoul-0676.png
```

## 次の版を作るときに残すもの

- 実際に使った指示の全文と、一緒に渡したファイル。6.2の最初のプロンプトと今の6.3への指示は残っておらず、比較できなかった。
- 出発点にしたファイル、再利用したもの、新しく作ったもの。
- レンダリングに使った機材と設定、フレームごとの時間。複数のマシンの時間を足した値か、開始から終了まで待った時間かも区別する。
- 画面で見た違いと判断。動きと音は、前後のカットも含めて通常速度で再生して確かめる。
