# Manim でつまずく点

Manim Community Edition（`from manim import *`）の API だけを使う。3Blue1Brown 本人の ManimGL（`manimlib`）は API が違い、混ぜると存在しない関数やメソッドを呼ぶ。

## 文字

- LaTeX は入れていないので、`MathTex`・`Tex`・`DecimalNumber`・`Integer`・`Variable`・`Matrix`・座標軸の数値ラベルを使わない。これらは内部で LaTeX を呼び、描画が失敗する。数字も `Text` で描く。
- 日本語は `Text(..., font="Noto Sans CJK JP")` で描く。
- 文字を切り替えるときは、古い文字の `FadeOut` を終えてから新しい文字を `FadeIn` する。同時に再生すると、半透明の 2 つの文が重なって読めない瞬間ができる。
- 文字どうしを `Transform` で変形させない。字形が崩れて見える。

## コード

コードは、テンプレートの `codeblock.py` にある `CodeBlock` で描く。`CodeBlock` は Manim の `Code` に等幅のフォントと配色を渡し、Pygments でシンタックスハイライトを付ける。`band(first, last)` は行を覆う帯を、`span(k, text)` は k 行目の語の文字を返す。行は 0 から数える。

```python
code = CodeBlock("""
    for (let j = lo; j < hi; j++) {
      if (a[j] < pivot) {
        swap(a, i, j);
      }
    }
""", "javascript")
code.scale_to_fit_width(6).to_edge(LEFT)
self.play(FadeIn(code))
band = code.band(1)
self.play(FadeIn(band), Create(SurroundingRectangle(code.span(1, "pivot"), buff=0.04)))
```

- コードの行を 1 行ずつ `Text` にして並べない。`Text` は空白を幅のある部品として持たないので、`arrange(DOWN, aligned_edge=LEFT)` で左に揃えると行頭の空白が消え、インデントがなくなる。
- 行の中の語は `span` で取り出し、`code.code_lines[k][4:9]` のように番号で切らない。`code_lines[k]` は空白を部品に持たないので、行頭に空白がある行では、番号が桁とずれて別の文字を指す。
- 帯や囲みの位置を、文字の部品の形から計算しない。文字の高さは字ごとに違い、空行は部品を持たないので、行の位置がずれる。`band` は、行の位置を `CodeBlock` が測った値から決める。
- `band` と `span` の囲みは `CodeBlock` に含まれない別の物なので、コードだけを動かすと元の位置に残る。コードを動かすときは、帯と囲みも `VGroup` にまとめて一緒に動かす。
- 自分で描いた枠の中にコードを置くときは、`CodeBlock(..., background_config={"fill_opacity": 0, "stroke_width": 0})` で `CodeBlock` の背景を消す。背景を消しても `band` は使えるが、帯の幅は外の枠ではなく、消した背景の幅になる。
- 図の領域に収まらないときは、縮める前に、セリフで触れない行を `...` に置き換えて減らす。縮めすぎると、720p で文字が潰れて読めない。

## 重なりの順序

- 動かした物は、Manim が前面に描き直す。動く物の手前に常に見せたい線（基準線など）には `set_z_index` を付ける。
- 帯のように背景にしたい物は、追加した後で `self.bring_to_front(...)` を使い、前に出したい物を前面に戻す。

## 時刻と updater

- `self.renderer.time` は、`play` や `wait` が終わったときにまとめて進む。`play` の途中のフレームでは、その `play` が始まった時刻のままになる。フレームごとの時刻が要るなら、updater が受け取る `dt` を足し合わせる。
- updater の引数に `dt` がないと、Manim はそれを時刻に依存しない updater とみなす。その状態で `self.wait()` だけを呼ぶと、静止画として描画が省かれ、updater が動かない。時刻で見た目を変える updater には、使わなくても `dt` を引数に取らせる。
- 値に連動して形が変わる物（伸び縮みする帯など）は、`ValueTracker` と `always_redraw` で作り、`ValueTracker` の値を `animate` で動かす。

## 動き

- 入れ替えは `obj.animate(path_arc=...)` で弧を描かせる。2 つの物を逆向きの弧で動かすと、すれ違う様子が見える。
- 弧の下側を通る物は、下に並ぶ帯やポインタの行に一瞬重なる。弧の大きさを抑えるか、上下の物との間隔を空ける。

## 描画の速さ

- 作業中は `-ql`（480p、15fps）で描画し、仕上げは `-qm`（720p、30fps）で書き出す。動画は大きな画面で見ることを想定しないので、720p で字幕も図も読める。動きはゆっくりで、口パクも母音ごとの開け閉めなので、30fps で足りる。`-qh` は 1080p・60fps で、描く画素の総数が `-qm` の 4.5 倍になる。
- 1 枚だけ確かめたいときは `-s` で最後のフレームを PNG に書き出す。
- テンプレートの `manim.cfg` でキャッシュを切ってある。キャッシュから取ったアニメーションでは `renderer.time` がフレーム数でなく長さで進むので、描き直すたびに音声・口パク・印の時刻が映像より先にずれる。
- 2 分強の動画は、`-qm` でおよそ 1 分半かかる。Manim は 1 つのシーンのフレームを 1 コアで順に描くので、コアを増やしても速くならない。
- 画像（`ImageMobject`）は、描画する解像度での表示サイズに縮めてから渡し、補間を `RESAMPLING_ALGORITHMS["nearest"]` にする。Manim は画像を毎フレーム表示サイズへ変形するので、大きな画像をバイキュービックで変形させると、立ち絵 2 枚だけで描画時間の 3 割を占める。`narration.py` の立ち絵はこの形で作ってある。
