from manim import *

from narration import NarratedScene


class Explainer(NarratedScene):
    def construct(self):
        with self.line("intro_z"):
            pass
        with self.line("intro_m"):
            self.play(FadeIn(Square()), run_time=1.0)
