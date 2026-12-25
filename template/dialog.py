"""台本。四国めたん（解説役）とずんだもん（聞き役）のセリフを、話す順に並べる。"""

from dataclasses import dataclass

SPEAKERS = {
    "zunda": {"name": "ずんだもん", "style_id": 3, "color": "#7bc47f"},
    "metan": {"name": "四国めたん", "style_id": 2, "color": "#e88bb0"},
}


# セリフの中で動きを合わせたい位置に置く印。字幕と音声からは取り除く。
# voice.py が印を言う時刻を計算し、scene では self.wait_mark(k) で k 番目の印まで待つ
MARK = "|"


@dataclass(frozen=True)
class Line:
    """1 つのセリフ。text は字幕に出す文で、yomi は voice.py の READINGS で直らない読みだけを書く。

    yomi を書くときは、text と同じ位置に印を置く。
    """

    id: str
    speaker: str
    text: str
    yomi: str | None = None

    @property
    def speech_text(self) -> str:
        return self.yomi or self.text

    @property
    def subtitle(self) -> str:
        return self.text.replace(MARK, "")


LINES = [
    Line("intro_z", "zunda", "〇〇って名前は知ってるけど、中で何してるのかさっぱりなのだ"),
    Line("intro_m", "metan", "今日は〇〇だけ見てみましょう"),
]

LINES_BY_ID = {line.id: line for line in LINES}
