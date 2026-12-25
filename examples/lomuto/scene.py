from manim import *

from narration import NarratedScene

FONT = "Noto Sans CJK JP"

VALUES = [5, 2, 8, 1, 9, 3, 6, 4]
PIVOT = VALUES[-1]
HI = len(VALUES) - 1

C_UNKNOWN = "#6b7280"
C_SMALL = "#4a90e2"
C_LARGE = "#e2574c"
C_PIVOT = "#f5c542"

# 字幕（y < -2.75）に重ならないよう、図は y > -2.55 に収める
SPACING = 1.0
X0 = -SPACING * HI / 2
BASE_Y = -0.2
UNIT = 0.38
BAR_W = 0.8
BAND_Y = -1.0
BAND_H = 0.36
J_PTR_Y = -1.42
I_PTR_Y = -2.05
DIM = 0.22
LINE_Y = BASE_Y + PIVOT * UNIT
SWAP_ARC = PI * 0.6


def jp(s, size=28, color=WHITE):
    return Text(s, font=FONT, font_size=size, color=color)


def slot_x(k):
    return X0 + k * SPACING


def slot_left(k):
    return slot_x(k) - SPACING / 2


def make_element(v, k):
    rect = Rectangle(width=BAR_W, height=v * UNIT, stroke_width=0)
    rect.set_fill(C_UNKNOWN, opacity=1)
    rect.move_to([slot_x(k), BASE_Y + v * UNIT / 2, 0])
    label = jp(str(v), 26)
    label.move_to([slot_x(k), BASE_Y - 0.3, 0])
    el = VGroup(rect, label)
    el.value = v
    return el


def make_band(start_vt, end_vt, color, text, shift_vt=None):
    """Return (rectangle, label) that track the half-open slot range [start, end)."""

    def bounds():
        s = start_vt.get_value()
        e = end_vt.get_value()
        if shift_vt is not None:
            s += shift_vt.get_value()
            e += shift_vt.get_value()
        return s, e

    def build():
        s, e = bounds()
        w = max((e - s) * SPACING - 0.08, 0.001)
        r = Rectangle(width=w, height=BAND_H, stroke_color=color, stroke_width=2)
        r.set_fill(color, opacity=0.35)
        if w < 0.02:
            r.set_opacity(0)
        r.move_to([slot_left(s) + 0.04 + w / 2, BAND_Y, 0])
        return r

    rect = always_redraw(build)
    label = jp(text, 20)

    def place(m):
        s, e = bounds()
        w = (e - s) * SPACING
        m.move_to([slot_left(s) + w / 2, BAND_Y, 0])
        m.set_opacity(float(np.clip((w - 0.7) / 0.4, 0, 1)))

    label.add_updater(place)
    place(label)
    return rect, label


def make_pointer(name, y, vt):
    tri = Triangle(color=WHITE, fill_opacity=1, stroke_width=0).scale(0.13)
    tri.move_to([0, y, 0])
    label = jp(name, 24)
    label.next_to(tri, DOWN, buff=0.06)
    ptr = VGroup(tri, label)
    ptr.add_updater(lambda m: m.set_x(slot_x(vt.get_value())))
    ptr.set_x(slot_x(vt.get_value()))
    return ptr


class LomutoDialog(NarratedScene):
    def focus(self, keep):
        return [
            el.animate.set_opacity(1 if el in keep else DIM) for el in self.arr
        ]

    def swap_anims(self, a, b):
        """Animations that exchange the elements in slots a < b along arcs."""
        d = (b - a) * SPACING
        return [
            self.arr[a].animate(path_arc=SWAP_ARC).shift(RIGHT * d),
            self.arr[b].animate(path_arc=SWAP_ARC).shift(LEFT * d),
        ]

    def commit_swap(self, a, b):
        self.arr[a], self.arr[b] = self.arr[b], self.arr[a]

    def compare(self, j, s):
        """Focus slot j, draw the gap between its top and the pivot line, then colour it."""
        el = self.arr[j]
        small = el.value < PIVOT
        role = C_SMALL if small else C_LARGE
        gap_x = slot_x(j) + BAR_W / 2 + 0.15
        gap = Line(
            [gap_x, LINE_Y, 0], [gap_x, BASE_Y + el.value * UNIT, 0],
            color=role, stroke_width=7,
        )
        self.play(*self.focus([el]), run_time=0.4 * s)
        self.play(Create(gap), run_time=0.6 * s)
        return gap, role

    def classify(self, j, gap, role, s):
        self.play(
            self.arr[j][0].animate.set_fill(role), FadeOut(gap), run_time=0.5 * s
        )

    def fast_step(self, j, s):
        """Run one whole loop iteration for slot j at speed factor s."""
        gap, role = self.compare(j, s)
        self.classify(j, gap, role, s)
        if role == C_LARGE:
            self.play(self.j_vt.animate.set_value(j + 1), run_time=0.7 * s)
        else:
            i = int(round(self.i_vt.get_value()))
            self.play(*self.focus([self.arr[i], self.arr[j]]), run_time=0.3 * s)
            self.play(*self.swap_anims(i, j), run_time=1.1 * s)
            self.commit_swap(i, j)
            self.play(
                self.i_vt.animate.set_value(i + 1),
                self.j_vt.animate.set_value(j + 1),
                run_time=0.7 * s,
            )
        self.play(*self.focus(self.arr), run_time=0.3 * s)

    def construct(self):
        # --- 導入 ---
        title = jp("クイックソートの「分割」", 56)
        with self.line("intro_z"):
            self.play(FadeIn(title, shift=UP * 0.2), run_time=0.8)
        with self.line("intro_m"):
            small_title = jp("クイックソートの分割（Lomuto 方式）", 22, GREY_B)
            small_title.to_corner(UL, buff=0.3)
            self.wait_mark(1)
            self.play(Transform(title, small_title), run_time=1.0)

        # --- 配列とピボット ---
        self.arr = [make_element(v, k) for k, v in enumerate(VALUES)]
        with self.line("bars"):
            self.play(
                LaggedStart(
                    *[GrowFromEdge(el[0], DOWN) for el in self.arr], lag_ratio=0.08
                ),
                LaggedStart(*[FadeIn(el[1]) for el in self.arr], lag_ratio=0.08),
                run_time=1.6,
            )
            for el in self.arr:
                self.remove(*el.submobjects)
            self.add(*self.arr)

        pivot_el = self.arr[HI]
        with self.line("pivot"):
            self.wait_mark(1)
            self.play(pivot_el[0].animate.set_fill(C_PIVOT), run_time=0.6)
            self.play(Indicate(pivot_el, color=C_PIVOT, scale_factor=1.1), run_time=1.0)
        with self.line("pivot_q"):
            self.wait_mark(1)
            self.play(Wiggle(pivot_el), run_time=1.0)
        with self.line("pivot_a"):
            pass

        pivot_line = DashedLine(
            [slot_x(HI) + BAR_W / 2, LINE_Y, 0],
            [slot_x(0) - SPACING / 2, LINE_Y, 0],
            color=C_PIVOT, stroke_width=3, dash_length=0.12,
        )
        # 比較線は動く棒より常に手前に描く
        pivot_line.set_z_index(5)
        pivot_line_label = jp("ピボット 4", 20, C_PIVOT).next_to(
            [slot_x(HI) + SPACING / 2, LINE_Y, 0], RIGHT, buff=0.15
        )
        width = HI * SPACING + SPACING
        below = Rectangle(width=width, height=PIVOT * UNIT, stroke_width=0)
        below.set_fill(C_SMALL, opacity=0.18)
        below.move_to([X0 + HI * SPACING / 2, BASE_Y + PIVOT * UNIT / 2, 0])
        above_h = 9 * UNIT - PIVOT * UNIT + 0.1
        above = Rectangle(width=width, height=above_h, stroke_width=0)
        above.set_fill(C_LARGE, opacity=0.18)
        above.move_to([X0 + HI * SPACING / 2, LINE_Y + above_h / 2, 0])
        with self.line("line"):
            self.play(Create(pivot_line), FadeIn(pivot_line_label), run_time=1.2)
            self.wait_mark(1)
            self.add(below)
            self.bring_to_back(below)
            self.play(FadeIn(below), run_time=0.5)
            self.wait_mark(2)
            self.add(above)
            self.bring_to_back(above)
            self.play(FadeIn(above), run_time=0.5)
            self.wait_mark(3)
            self.play(FadeOut(below), FadeOut(above), run_time=0.6)
            self.play(
                ShowPassingFlash(
                    pivot_line.copy().set_stroke(C_PIVOT, width=8), time_width=0.5
                ),
                run_time=1.2,
            )

        # --- 帯とポインタ ---
        self.i_vt = ValueTracker(0)
        self.j_vt = ValueTracker(0)
        zero = ValueTracker(0)
        hi_vt = ValueTracker(HI)
        shift_vt = ValueTracker(0)
        small_rect, small_label = make_band(zero, self.i_vt, C_SMALL, "< 4")
        large_rect, large_label = make_band(
            self.i_vt, self.j_vt, C_LARGE, "≥ 4", shift_vt
        )
        unk_rect, unk_label = make_band(self.j_vt, hi_vt, C_UNKNOWN, "未確認")
        j_ptr = make_pointer("j", J_PTR_Y, self.j_vt)
        i_ptr = make_pointer("i", I_PTR_Y, self.i_vt)

        with self.line("bands"):
            self.add(small_rect, large_rect, small_label, large_label)
            self.play(FadeIn(unk_rect), FadeIn(unk_label), run_time=0.8)
            # 帯は棒の下に描く
            self.bring_to_front(*self.arr)
        with self.line("pointers"):
            self.play(FadeIn(j_ptr, shift=UP * 0.2), run_time=0.6)
            self.wait_mark(1)
            self.play(FadeIn(i_ptr, shift=UP * 0.2), run_time=0.6)

        # --- 1 回目：4 以上 ---
        with self.line("first_cmp"):
            gap, role = self.compare(0, 1.0)
        with self.line("first_large"):
            self.classify(0, gap, role, 1.0)
            self.wait_mark(1)
            self.play(self.j_vt.animate.set_value(1), run_time=0.9)
        with self.line("first_large_q"):
            pass
        with self.line("first_large_a"):
            self.play(
                Indicate(large_rect, color=C_LARGE, scale_factor=1.15), run_time=1.0
            )
            self.wait(2.0)
            self.play(*self.focus(self.arr), run_time=0.4)

        # --- 2 回目：4 未満 ---
        with self.line("second_cmp"):
            self.wait_mark(1)
            gap, role = self.compare(1, 1.0)
        with self.line("second_small"):
            self.classify(1, gap, role, 0.8)
            self.play(*self.focus([self.arr[0], self.arr[1]]), run_time=0.3)
            self.play(*self.swap_anims(0, 1), run_time=1.3)
            self.commit_swap(0, 1)
        five = self.arr[1]
        with self.line("second_swap_z"):
            self.play(Wiggle(five), run_time=1.0)
        with self.line("second_swap_m"):
            self.wait_mark(1)
            # 帯はまだ i, j を進める前の位置にあるので、5 だけを示す
            self.play(Indicate(five, color=C_LARGE, scale_factor=1.08), run_time=1.2)
        with self.line("second_advance"):
            self.wait_mark(1)
            self.play(
                self.i_vt.animate.set_value(1),
                self.j_vt.animate.set_value(2),
                run_time=1.0,
            )
            self.wait_mark(2)
            self.play(
                Indicate(small_rect, color=C_SMALL, scale_factor=1.15), run_time=0.9
            )
            self.wait_mark(3)
            self.play(
                Indicate(large_rect, color=C_LARGE, scale_factor=1.15), run_time=0.9
            )
            self.play(*self.focus(self.arr), run_time=0.4)

        # --- 繰り返し（早送り） ---
        ff = jp("▶▶ 早送り", 22, GREY_B).to_corner(UR, buff=0.3)
        with self.line("repeat"):
            self.wait_mark(1)
            self.play(FadeIn(ff), run_time=0.2)
            self.fast_step(2, 0.55)
        with self.line("invariant_z"):
            self.fast_step(3, 0.45)
            self.fast_step(4, 0.4)
        with self.line("invariant_m"):
            self.fast_step(5, 0.4)
            for k, (band, color) in enumerate(
                [(small_rect, C_SMALL), (large_rect, C_LARGE), (unk_rect, C_UNKNOWN)], 1
            ):
                self.wait_mark(k)
                self.play(Indicate(band, color=color, scale_factor=1.15), run_time=0.6)
            self.fast_step(6, 0.4)
            self.play(FadeOut(ff), run_time=0.2)

        # --- ピボットを境目へ ---
        with self.line("end_scan"):
            self.play(Indicate(j_ptr, scale_factor=1.4), run_time=0.8)
            self.play(FadeOut(j_ptr), run_time=0.5)
            unk_label.clear_updaters()
            self.remove(unk_rect, unk_label)
        i = int(round(self.i_vt.get_value()))
        partner = self.arr[i]
        with self.line("pivot_move_q"):
            self.play(*self.focus([pivot_el]), run_time=0.4)
            self.play(Indicate(pivot_el, color=C_PIVOT, scale_factor=1.1), run_time=1.0)
        with self.line("pivot_move_a"):
            self.play(*self.focus([pivot_el, partner]), run_time=0.3)
            self.play(
                *self.swap_anims(i, HI),
                shift_vt.animate.set_value(1),
                run_time=1.8,
            )
            self.commit_swap(i, HI)
        with self.line("pivot_placed"):
            self.play(*self.focus(self.arr), run_time=0.4)
            self.wait_mark(1)
            self.play(
                Indicate(small_rect, color=C_SMALL, scale_factor=1.15), run_time=0.7
            )
            self.wait_mark(2)
            self.play(
                Indicate(large_rect, color=C_LARGE, scale_factor=1.15), run_time=0.7
            )
            self.wait_mark(3)
            self.play(
                Indicate(pivot_el, color=C_PIVOT, scale_factor=1.1), run_time=1.0
            )

        # --- なぜ正しい位置か ---
        left = self.arr[:i]
        right = self.arr[i + 1:]
        with self.line("why_q"):
            pass
        with self.line("why_left"):
            self.wait_mark(1)
            self.play(*self.focus(left + [pivot_el]), run_time=0.4)
            self.play(
                Indicate(small_rect, color=C_SMALL, scale_factor=1.15), run_time=0.9
            )
        with self.line("why_right"):
            self.play(*self.focus(right + [pivot_el]), run_time=0.4)
            self.play(
                Indicate(large_rect, color=C_LARGE, scale_factor=1.15), run_time=0.9
            )
        with self.line("why_sort"):
            self.play(*self.focus(self.arr), FadeOut(i_ptr), run_time=0.4)
            self.wait_mark(1)
            for round_ in self._sort_swaps():
                anims = []
                for a, b in round_:
                    anims += self.swap_anims(a, b)
                self.play(*anims, run_time=1.2)
                for a, b in round_:
                    self.commit_swap(a, b)
        with self.line("why_z"):
            self.play(
                Indicate(pivot_el, color=C_PIVOT, scale_factor=1.1), run_time=1.0
            )
        with self.line("outro_m"):
            self.wait_mark(1)
            self.play(
                Indicate(small_rect, color=C_SMALL, scale_factor=1.15),
                Indicate(large_rect, color=C_LARGE, scale_factor=1.15),
                run_time=1.2,
            )
        with self.line("outro_z"):
            pass
        self.wait(0.6)
        self.clear_subtitle()
        self.wait(0.5)

    def _sort_swaps(self):
        """Return rounds of (a, b) slot swaps, a < b, that sort each side of the pivot."""
        work = [el.value for el in self.arr]
        p = work.index(PIVOT)
        rounds = []
        while True:
            round_ = []
            for lo, hi in ((0, p), (p + 1, len(work))):
                target = sorted(work[lo:hi])
                for k in range(lo, hi):
                    if work[k] != target[k - lo]:
                        src = work.index(target[k - lo], k)
                        round_.append((k, src))
                        work[k], work[src] = work[src], work[k]
                        break
            if not round_:
                return rounds
            rounds.append(round_)
