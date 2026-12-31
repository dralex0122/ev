"""2026-12-05 v4.7: 발표 지도 글씨를 모두 검정 Bold로(교수님: 회색·가는 글씨 싫어함).
import만 하면 Figure.savefig가 저장 직전에 그림 안 모든 글자(제목·범례·축척·구 이름·눈금)를 검정·Bold로 바꿈.
지도 내용·배치는 그대로."""
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.text import Text

plt.rcParams["font.weight"] = "bold"
_orig = Figure.savefig


def _savefig(self, *a, **k):
    for t in self.findobj(Text):
        if t.get_text().strip():
            t.set_color("#000000")
            t.set_fontweight("bold")
    return _orig(self, *a, **k)


Figure.savefig = _savefig
