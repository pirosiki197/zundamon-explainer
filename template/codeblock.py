"""インデントとシンタックスハイライトを保ってコードを描き、行と語を指せるようにする Mobject。"""

import re
import textwrap

from manim import Code, Dot, Paragraph, Rectangle, VectorizedPoint, VGroup

MONO = "Noto Sans Mono CJK JP"
STYLE = "monokai"
BAND_COLOR = "#facc15"
WORD = "[A-Za-z0-9_]"


class CodeBlock(Code):
    """source を、インデントとシンタックスハイライトを保って描いたコード。

    source は textwrap.dedent し、先頭と末尾の空行を除いてから描く。
    行番号は付けない。付けるときは add_line_numbers=True を渡す。ほかの引数は Code にそのまま渡す。
    `code_lines[k]` は k 行目（0 から数える）の文字の部品で、空白と空行は部品を持たない。
    """

    def __init__(self, source, language, font_size=20, **kwargs):
        source = textwrap.dedent(source).strip("\n")
        paragraph_config = {"font": MONO, "font_size": font_size, **kwargs.pop("paragraph_config", {})}
        kwargs.setdefault("formatter_style", STYLE)
        kwargs.setdefault("add_line_numbers", False)
        super().__init__(code_string=source, language=language, paragraph_config=paragraph_config, **kwargs)
        self.source_lines = source.expandtabs(kwargs.get("tab_width", 4)).split("\n")
        self.row_marks = self.measure_rows({**Code.default_paragraph_config, **paragraph_config})
        self.add(self.row_marks)

    def measure_rows(self, paragraph_config):
        """各行の上下の中央の高さに置いた点。最後の点は、最終行の次の行の位置にある。

        文字の形は行ごとに高さが違い、空行には文字がないので、行の位置は文字から求められない。
        各行の末尾に高さの揃った "pA" を足した同じ設定の Paragraph を描き、その "pA" の中央を行の中央とする。
        """
        ruler = Paragraph(*[line + " pA" for line in self.source_lines], "pA", **paragraph_config)
        ruler_lines = [VGroup(*[c for c in line if not isinstance(c, Dot)]) for line in ruler]
        k = next(k for k, line in enumerate(self.code_lines) if len(line) > 0)
        ruler.shift(self.code_lines[k][0].get_center() - ruler_lines[k][0].get_center())
        x = self.background.get_center()[0]
        return VGroup(*[VectorizedPoint([x, VGroup(*line[-2:]).get_center()[1], 0]) for line in ruler_lines])

    def row_y(self, k):
        return self.row_marks[k].get_center()[1]

    def band(self, first, last=None, color=BAND_COLOR, opacity=0.22):
        """first 行目から last 行目まで（両端を含み、0 から数える）を覆う半透明の帯。シーンには追加しない。

        帯は文字の手前に重なるので、opacity を上げると文字が読みにくくなる。
        """
        last = first if last is None else last
        pitch = self.row_y(0) - self.row_y(1)
        top, bottom = self.row_y(first) + pitch / 2, self.row_y(last) - pitch / 2
        band = Rectangle(width=self.background.width - 0.1, height=top - bottom, stroke_width=0)
        band.set_fill(color, opacity)
        band.move_to([self.background.get_center()[0], (top + bottom) / 2, 0])
        return band

    def span(self, k, text, nth=1):
        """k 行目で nth 番目に現れる text の文字の部品。

        text が英数字で始まる・終わるときは、その前・後に英数字が続く箇所を数えない。
        例えば "i" は "if" の中の i に一致しない。見つからなければ ValueError を出す。
        """
        line = self.source_lines[k]
        pattern = re.escape(text)
        if re.match(WORD, text):
            pattern = f"(?<!{WORD})" + pattern
        if re.search(f"{WORD}$", text):
            pattern += f"(?!{WORD})"
        found = [m.start() for m in re.finditer(pattern, line)]
        if len(found) < nth:
            raise ValueError(f"{text!r} #{nth} not found in line {k}: {line!r}")
        start = found[nth - 1]
        glyphs = self.code_lines[k]
        if len(glyphs) != sum(not c.isspace() for c in line):
            raise ValueError(f"line {k} has {len(glyphs)} glyphs for {line!r}; cannot map columns")
        # code_lines は空白を部品に持たないので、桁を、それより前にある空白以外の文字の数に直す
        first = sum(not c.isspace() for c in line[:start])
        count = sum(not c.isspace() for c in text)
        return VGroup(*glyphs[first : first + count])
