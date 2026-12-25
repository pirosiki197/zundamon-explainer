"""セリフの音声・字幕・立ち絵の口パクと、Manim のアニメーションを同期させる Scene。"""

import json
import os
import random
from contextlib import contextmanager
from pathlib import Path

import numpy as np
from manim import DL, DOWN, DR, RESAMPLING_ALGORITHMS, FadeOut, ImageMobject, Scene, Text, VGroup, config, logger
from PIL import Image

from bgm import write_bgm
from dialog import LINES_BY_ID, SPEAKERS

HERE = Path(__file__).parent
VOICE_DIR = HERE / "voice"
PORTRAIT_DIR = HERE / "portraits"
FONT = "Noto Sans CJK JP"
LINE_GAP = 0.25
BGM_DIR = Path(os.environ.get("EXPLAINER_VIDEO_BGM", "~/.local/share/explainer-video/bgm")).expanduser()

# 立ち絵は画面の左下・右下に、上半身だけを置く
PORTRAIT_SIDE = {"zunda": DL, "metan": DR}
PORTRAIT_CROP = {"zunda": 0.52, "metan": 0.5}  # 画像の上から何割を使うか
PORTRAIT_HEIGHT = 2.6
BLINK_SECONDS = 0.12

SUBTITLE_BOTTOM = -3.62
SUBTITLE_MAX_WIDTH = 7.4


def split_in_two(text):
    """句読点のうち、前後の長さが最も揃う位置で text を 2 つに分ける。句読点がなければ分けない。"""
    cuts = [k + 1 for k, ch in enumerate(text[:-1]) if ch in "、。？！"]
    if not cuts:
        return [text]
    k = min(cuts, key=lambda c: max(c, len(text) - c))
    return [text[:k], text[k:].lstrip()]


def blink_starts(seed, until, rng_min=2.5, rng_max=5.0):
    """まばたきを始める時刻（秒）の一覧。seed が同じなら毎回同じ。"""
    rng = random.Random(seed)
    t, starts = rng.uniform(0.5, rng_max), []
    while t < until:
        starts.append(t)
        t += rng.uniform(rng_min, rng_max)
    return starts


def load_portrait(key, mouth, eyes):
    """立ち絵の上半身を、描画する解像度での表示サイズに縮めた画素の配列。

    Manim は画像を毎フレーム表示サイズへ変形するので、元の大きさのままだと描画が 2 倍ほど遅くなる。
    """
    image = Image.open(PORTRAIT_DIR / f"{key}_{mouth}_{eyes}.png")
    image = image.crop((0, 0, image.width, int(image.height * PORTRAIT_CROP[key])))
    height = round(PORTRAIT_HEIGHT / config.frame_height * config.pixel_height)
    width = round(image.width * height / image.height)
    return np.array(image.resize((width, height), Image.Resampling.LANCZOS))


class Portrait(ImageMobject):
    """口と目の開閉を、clock() が返す動画上の時刻（秒）に合わせて切り替える立ち絵。"""

    def __init__(self, key, mouth_intervals, blink_times, clock):
        self.frames = {
            (mouth, eyes): load_portrait(key, mouth, eyes)
            for mouth in ("open", "closed")
            for eyes in ("open", "closed")
        }
        super().__init__(self.frames[("closed", "open")])
        # 画素は表示サイズに縮めてあり、拡大も縮小もしないので、補間の違いは見た目に出ず、最近傍が最も速い
        self.set_resampling_algorithm(RESAMPLING_ALGORITHMS["nearest"])
        self.mouth_intervals = mouth_intervals
        self.blink_times = blink_times
        self.clock = clock
        self.add_updater(self.tick)

    def state_at(self, t):
        mouth = "open" if any(s <= t < e for s, e in self.mouth_intervals) else "closed"
        eyes = "closed" if any(b <= t < b + BLINK_SECONDS for b in self.blink_times) else "open"
        return mouth, eyes

    def tick(self, mob, dt):
        # dt を足し上げると、play のたびに最初のフレームで dt が 0 になる分だけ、音声より遅れていく。
        # 引数に dt がない updater は wait の間に呼ばれないので、使わなくても受け取る
        self.pixel_array = self.frames[self.state_at(self.clock())]


class NarratedScene(Scene):
    """`with self.line(id):` の中で再生したアニメーションを、そのセリフの音声・字幕・口パクに重ねる Scene。

    voice/timeline.json（voice.py が書き出す）と portraits/（portraits.py が書き出す）が必要。
    口パクの区間は、line() が呼ばれた時刻を起点にして話者の立ち絵へ登録する。
    描画が終わると、各セリフの開始時刻（秒）を frames/<シーン名>_lines.json に書き出す。
    bgm に BGM_DIR の中のファイル名を入れると、動画の長さに合わせた BGM を voice/bgm.wav に書き出して重ねる。
    """

    bgm = "nc116360_【オリジナル曲】ほのぼのワルツ【リコーダー】.wav"

    def setup(self):
        self.timeline = json.loads((VOICE_DIR / "timeline.json").read_text())
        self.subtitle = None
        self.line_starts = {}
        self.portraits = {}
        for key, side in PORTRAIT_SIDE.items():
            # renderer.time は書き出したフレームの数から決まり、音声もこの時刻に置かれる
            portrait = Portrait(key, [], blink_starts(key, 3600), clock=lambda: self.renderer.time)
            portrait.height = PORTRAIT_HEIGHT
            portrait.to_corner(side, buff=0)
            self.portraits[key] = portrait
            self.add(portrait)
        self.add_credit()

    def add_credit(self):
        names = "、".join(f"VOICEVOX:{s['name']}" for s in SPEAKERS.values())
        credit = Text(names, font=FONT, font_size=14, color="#9ca3af")
        credit.to_edge(DOWN, buff=0.06)
        self.add(credit)

    def make_subtitle(self, line_id):
        """話者の色で縁取った字幕。SUBTITLE_MAX_WIDTH を超えるときは 2 行に折り返し、それでも超えるなら縮める。"""
        line = LINES_BY_ID[line_id]
        color = SPEAKERS[line.speaker]["color"]

        def body_line(text):
            body = Text(text, font=FONT, font_size=28)
            body.set_stroke(color, width=4, background=True)
            return body

        group = VGroup(body_line(line.subtitle))
        if group.width > SUBTITLE_MAX_WIDTH:
            group = VGroup(*[body_line(t) for t in split_in_two(line.subtitle)])
            group.arrange(DOWN, buff=0.12)
        if group.width > SUBTITLE_MAX_WIDTH:
            group.scale_to_fit_width(SUBTITLE_MAX_WIDTH)
        group.move_to([0, 0, 0])
        group.shift([0, SUBTITLE_BOTTOM - group.get_bottom()[1], 0])
        return group

    @contextmanager
    def line(self, line_id, gap=LINE_GAP):
        """セリフ line_id を流しながら、ブロック内のアニメーションを再生する。

        ブロックを抜けた時点で音声が残っていれば、その分（と gap 秒）待つ。
        アニメーションが音声より長いときは待たずに次へ進み、警告を出す。
        """
        entry = self.timeline[line_id]
        duration = entry["duration"]
        start = self.renderer.time
        self.line_starts[line_id] = start
        self.current_marks = [(line_id, start + t) for t in entry["marks"]]
        self.add_sound(str(VOICE_DIR / f"{line_id}.wav"))
        speaker = LINES_BY_ID[line_id].speaker
        self.portraits[speaker].mouth_intervals.extend(
            (start + s, start + e) for s, e in entry["mouth"]
        )
        new = self.make_subtitle(line_id)
        if self.subtitle is not None:
            self.remove(self.subtitle)
        self.add(new)
        self.subtitle = new
        yield
        elapsed = self.renderer.time - start
        if elapsed > duration + gap:
            logger.warning(f"line {line_id}: animations {elapsed:.2f}s > speech {duration:.2f}s")
        else:
            self.wait(duration + gap - elapsed)

    def wait_mark(self, k):
        """今のセリフの k 番目（1 から数える）の印を言い始めるまで待つ。既に過ぎていれば待たずに警告を出す。"""
        line_id, at = self.current_marks[k - 1]
        rest = at - self.renderer.time
        if rest > 1 / 60:
            self.wait(rest)
        elif rest < -0.3:
            logger.warning(f"line {line_id}: mark {k} passed {-rest:.2f}s ago")

    def tear_down(self):
        out = HERE / "frames" / f"{type(self).__name__}_lines.json"
        out.parent.mkdir(exist_ok=True)
        out.write_text(json.dumps(self.line_starts, indent=1))
        self.add_bgm()

    def add_bgm(self):
        if self.bgm is None or self.renderer.skip_animations:
            return
        source = BGM_DIR / self.bgm
        if not source.exists():
            logger.warning(f"BGM {source} not found; rendering without BGM")
            return
        end = self.renderer.time
        path = write_bgm(source, end, VOICE_DIR / "bgm.wav")
        self.add_sound(str(path), time_offset=-end)

    def clear_subtitle(self, run_time=0.3):
        if self.subtitle is not None:
            self.play(FadeOut(self.subtitle), run_time=run_time)
            self.subtitle = None
