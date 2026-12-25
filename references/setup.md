# 環境の確認

動画を作るには、次の 6 つが要り、BGM を付けるなら曲のファイルも要る。作業を始める前に全部を確かめ、足りないものがあれば、下の入れ方を示してユーザーに頼む。自分でインストールしたり、別の手段で回避したりしない。

| 必要なもの | 確かめ方 | 使う場所 |
| --- | --- | --- |
| uv | `uv --version` | Python 環境の管理 |
| pango と cairo の開発ライブラリ | `pkg-config --modversion pangocairo` | Manim が依存する manimpango のビルド |
| uv が管理する Python 3.13 | `uv python find --managed-python 3.13` | Manim の実行 |
| Noto Sans CJK のフォント | `fc-list \| grep "Noto Sans Mono CJK JP"` | 字幕、図の文字、コード |
| VOICEVOX エンジン | `curl -s http://127.0.0.1:50021/version` | 音声の合成 |
| 立ち絵の PSD | `ls ~/.local/share/explainer-video/assets/` | 立ち絵 |
| BGM の曲（任意） | `ls ~/.local/share/explainer-video/bgm/` | BGM |

ffmpeg のコマンドと LaTeX は要らない。Manim は PyAV に同梱された ffmpeg で動画を書き出し、文字は LaTeX を使わない `Text` で描く。

## 入れ方

### pango と cairo

manimpango は PyPI に Linux 向けのビルド済みパッケージがないので、手元でビルドする。Debian 系では apt で入れる。

```sh
sudo apt install libpango1.0-dev libcairo2-dev
```

nix で入れた pango に対してビルドすると、できたライブラリが実行時に `/nix/store` の中を参照し、`LD_LIBRARY_PATH` を設定しないと読み込めない。

### Python 3.13

```sh
uv python install 3.13
```

テンプレートの `pyproject.toml` は、uv が管理する Python だけを使うよう設定してある。Debian の `/usr/bin/python3` には `Python.h` がなく、manimpango をビルドできない。Python 3.14 では manimpango のビルドが通らないので、3.13 に固定している。

### Noto Sans CJK

Debian 系では apt で入れる。字幕と図は `Noto Sans CJK JP`、コードは `Noto Sans Mono CJK JP` で描く。どちらも同じパッケージに入っている。

```sh
sudo apt install fonts-noto-cjk
```

### VOICEVOX エンジン

公式の Docker イメージを使う。GPU がなければ CPU 版にする。

```sh
docker run -d --name voicevox -p 127.0.0.1:50021:50021 voicevox/voicevox_engine:cpu-latest
```

コンテナが止まっているだけなら `docker start voicevox` で起動する。起動直後はモデルの読み込みで数秒応答しない。

### 立ち絵

坂本アヒルさんの「ずんだもん立ち絵素材」と「四国めたん立ち絵素材」を pixiv からダウンロードしてもらう。ダウンロードにはログインが要り、素材の再配布もできないので、エージェントは取得しない。

zip を展開したままの形で `~/.local/share/explainer-video/assets/` に置く。`portraits.py` は、次のパスの PSD を読む。

- `ずんだもん立ち絵素材2.3/ずんだもん立ち絵素材2.3.psd`
- `四国めたん立ち絵素材2.1/四国めたん立ち絵素材2.1.psd`

zip のファイル名は CP932 で書かれているので、Debian の `unzip` では名前が化ける。Python の `zipfile` で、名前を CP932 として読み直して展開する。素材のバージョンが違うと、レイヤー名が変わって `portraits.py` が失敗することがある。そのときは `portraits.py` の `CHARACTERS` のレイヤー名を、PSD の実際の名前に合わせる。

素材の readme によると、動画での利用、改変、公式の規約に沿った商用利用ができ、クレジットの表記は任意である。PSD や書き出した立ち絵の PNG を、git リポジトリや公開する場所に置かない。

### BGM

BGM には、エクシエさんの「【オリジナル曲】ほのぼのワルツ【リコーダー】」を使う。ニコニ・コモンズの作品ページ（https://commons.nicovideo.jp/works/nc116360 ）からダウンロードしてもらう。ダウンロードにはニコニコのアカウントでのログインが要るので、エージェントは取得しない。

ダウンロードしたファイルを、名前を変えずに `~/.local/share/explainer-video/bgm/` に置く。`narration.py` の `NarratedScene.bgm` は、このディレクトリの `nc116360_【オリジナル曲】ほのぼのワルツ【リコーダー】.wav` を指している。ファイルがないと、描画ログに `BGM ... not found` と出て、BGM なしの動画になる。

作品ページの利用条件では、インターネット全般で使え、動画配信サイトでの収益化と営利利用は個人・法人とも認められ、権利表記は任意である。曲のファイルを、git リポジトリや公開する場所に置かない。

別の曲にするときは、ユーザーが利用条件を確かめた曲を同じディレクトリに置き、シーンのクラスで `bgm = "<ファイル名>"` とする。BGM を付けないときは `bgm = None` とする。`bgm.py` は曲を動画の長さに合わせ、短ければ前後の無音を削って繰り返す。音量は `bgm.py` の `LEVEL_DBFS` で決め、今の -38 dBFS は話している間の声より約 14 dB 小さい。
