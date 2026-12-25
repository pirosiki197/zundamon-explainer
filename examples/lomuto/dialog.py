"""クイックソートの分割（Lomuto 方式）を、四国めたん（解説役）とずんだもん（聞き役）の掛け合いで説明する台本。"""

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
    # 導入
    Line("intro_z", "zunda", "クイックソートって名前は知ってるけど、中で何してるのかさっぱりなのだ"),
    Line("intro_m", "metan", "中心にあるのは「分割」という操作よ。|今日はそこだけ見てみましょう"),
    # 配列とピボット
    Line("bars", "metan", "配列の値を、棒の高さで表すわね"),
    Line("pivot", "metan", "まず、|末尾の 4 を「ピボット」に選ぶの。比べるときの基準になる値よ"),
    Line("pivot_q", "zunda", "なんで最後の 4 なのだ？ |4 がえらいのだ？"),
    Line("pivot_a", "metan", "えらくはないわ。どれを選んでも分割はできるの。今回は末尾を選ぶ決まりにしただけ"),
    Line("line", "metan", "4 の高さに線を引くわ。|線より下なら 4 未満、|上なら 4 以上。|比べる相手は、この線だけよ"),
    # 帯とポインタ
    Line("bands", "metan", "やることは、左から順に、4 未満と 4 以上に振り分けていくこと"),
    Line("pointers", "metan", "j は次に調べる値、|i は次に 4 未満を置く場所を指すわ"),
    # 1 回目：4 以上
    Line("first_cmp", "metan", "5 は線より上。4 以上ね"),
    Line("first_large", "metan", "4 以上のときは何も動かさないで、|j を 1 つ進めるだけ"),
    Line("first_large_q", "zunda", "えっ、動かさなくていいのだ？"),
    Line("first_large_a", "metan", "ええ。4 以上の帯が伸びたでしょう？ 未確認の手前に並んでいれば、それで正しい場所なの"),
    # 2 回目：4 未満
    Line("second_cmp", "metan", "次の 2 は|線より下。4 未満ね"),
    Line("second_small", "metan", "4 未満のときは、i の位置の値と入れ替えるの"),
    Line("second_swap_z", "zunda", "5 が後ろに追いやられたのだ！ かわいそうなのだ"),
    Line("second_swap_m", "metan", "大丈夫。|5 は 4 以上のまま、場所が変わっただけよ"),
    Line("second_advance", "metan", "i と j を|進めると、|4 未満の帯が伸びて、|4 以上の帯は右にずれるわ"),
    # 繰り返し
    Line("repeat", "metan", "あとは同じ操作の繰り返し。|少し早送りするわね"),
    Line("invariant_z", "zunda", "帯が 3 つとも、ずっと同じ順番で並んでるのだ"),
    Line("invariant_m", "metan", "それがこのやり方の肝よ。どの時点でも、|4 未満、|4 以上、|未確認の順になっているの"),
    # ピボットを境目へ
    Line("end_scan", "metan", "j がピボットまで来たわ。未確認がなくなったわね"),
    Line("pivot_move_q", "zunda", "最後の 4 はどうするのだ？"),
    Line("pivot_move_a", "metan", "4 以上の帯の先頭と入れ替えるの"),
    Line("pivot_placed", "metan", "これで 4 は、|4 未満と|4 以上の|ちょうど境目に入ったわ"),
    # なぜ正しい位置か
    Line("why_q", "zunda", "でも、まだ全然並んでないのだ"),
    Line("why_left", "metan", "そうね。でも見て。|左はみんな線より下"),
    Line("why_right", "metan", "右はみんな線より上"),
    Line("why_sort", "metan", "だから、|左右の中をどう並べ替えても、4 の位置はもう変わらないの"),
    Line("why_z", "zunda", "本当なのだ！ 4 は一歩も動いてないのだ！"),
    Line("outro_m", "metan", "分割が終わると、ピボットは最終的な位置に収まる。実際のクイックソートは、|左右にも同じ分割を繰り返して全体を並べるのよ"),
    Line("outro_z", "zunda", "なるほどなのだ！"),
]

LINES_BY_ID = {line.id: line for line in LINES}
