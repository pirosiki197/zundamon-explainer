# zundamon-explainer

アルゴリズムや仕組みを、四国めたんとずんだもんの掛け合いで解説する動画（mp4）を作る、[Claude Code](https://code.claude.com/docs) の skill です。
Claude が台本と [Manim](https://www.manim.community/) のシーンを書き、[VOICEVOX](https://voicevox.hiroshiba.jp/) で音声を合成します。立ち絵の口パク、字幕、セリフに同期した図の動きは、テンプレートのコードが受け持ちます。

自分用に作ったものを公開しています。メンテナンスの予定はなく、issue や pull request には対応しません。自由に fork して使ってください。

## インストール

```sh
git clone https://github.com/pirosiki197/zundamon-explainer.git ~/.claude/skills/zundamon-explainer
```

動画を作るには、次のものも要ります。入れ方は [references/setup.md](references/setup.md) に書いてあります。

- uv と、uv が管理する Python 3.13
- pango と cairo の開発ライブラリ
- Noto Sans CJK のフォント
- VOICEVOX エンジン
- 坂本アヒルさんの、ずんだもんと四国めたんの立ち絵素材
- BGM の曲（任意）

立ち絵素材と BGM の曲は、このリポジトリに含まれていません。各自で配布ページからダウンロードしてください。
動作を確かめた環境は、WSL2 の Debian 系 Linux だけです。

## 使い方

Claude Code で、作りたい動画を伝えます。

> クイックソートの分割を、ずんだもんの解説動画にして

Claude は、題材と視聴者を確かめ、台本の了承を得てから、音声の合成と描画に進みます。動画は `~/explainer-videos/<題材>/` にできます。

台本とシーンの例は [examples/lomuto/](examples/lomuto/) にあります。Claude を使わずに例を描画するときは、環境を整えてから次のコマンドを実行します。

```sh
mkdir -p ~/explainer-videos
cp -r template ~/explainer-videos/lomuto
cp examples/lomuto/*.py ~/explainer-videos/lomuto/
cd ~/explainer-videos/lomuto
uv sync
uv run python portraits.py
uv run python voice.py
uv run manim -qm scene.py LomutoDialog
uv run python finalize.py media/videos/scene/720p30/LomutoDialog.mp4 lomuto.mp4
```

## 動画を公開するとき

作った動画には、音声とキャラクターのそれぞれの利用規約が適用されます。公開する前に確かめてください。

- [VOICEVOX の利用規約](https://voicevox.hiroshiba.jp/term/)
- [ずんだもん、四国めたんの音源利用規約](https://zunko.jp/con_ongen_kiyaku.html)
- [東北ずん子・ずんだもんプロジェクトのキャラクター利用ガイドライン](https://zunko.jp/guideline.html)

テンプレートは、`VOICEVOX:ずんだもん、VOICEVOX:四国めたん` のクレジットを画面の下に表示します。

## ライセンス

このリポジトリのコードと文書は [MIT License](LICENSE) で公開しています。立ち絵素材、BGM、合成した音声には適用されません。
