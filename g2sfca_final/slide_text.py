"""2026-12-06 v4.8: 발표 지도 글씨를 슬라이드에 들어간 크기 기준으로 키우고 검정 Bold로(12/2·12/4 교수님: 작은 회색 글씨 싫어함).
import 후 DISP·REPL을 채우면 Figure.savefig가 저장 직전에
  (1) 무채색(회색) 글씨 → 검정, 모든 글씨 Bold
  (2) DISP[파일명] = (슬라이드 표시 폭 in, 최소 pt, 구 이름 최소 pt)이면 슬라이드에서 최소 pt 이상이 되게 글씨 키움
  (3) DISP 파일은 bbox_inches='tight'로 저장(키운 글씨 잘림 방지)
  (4) REPL의 (찾을 문자열, 바꿀 문자열)로 글자 내용 바꿈(정규식)
지도 내용은 그대로."""
import os
import re
import matplotlib.pyplot as plt
import matplotlib.colors as mc
from matplotlib.figure import Figure
from matplotlib.text import Text

plt.rcParams["font.weight"] = "bold"
DISP = {}
BOLD = True  # False면 굵기는 원래 스크립트 설정 그대로(v4.14: 크기만 키움)
REPL = []
DROP = {}   # 파일명: {숨길 글자}
NUDGE = {}  # 파일명: {글자: (dx, dy) 지도 좌표 m}
_orig = Figure.savefig


def _fix(fig, fname):
    w, mn, mg = DISP.get(os.path.basename(str(fname)), (None, 0, 0))
    sc = w / fig.get_size_inches()[0] if w else None
    base = os.path.basename(str(fname))
    for t in fig.findobj(Text):
        s = t.get_text()
        if not s.strip():
            continue
        if s in DROP.get(base, ()):
            t.set_visible(False)
            continue
        if s in NUDGE.get(base, {}):
            x, y = t.get_position()
            dx, dy = NUDGE[base][s]
            t.set_position((x + dx, y + dy))
        for a, b in REPL:
            s2 = re.sub(a, b, s)
            if s2 != s:
                t.set_text(s2)
                s = s2
        r, g, b_, _ = mc.to_rgba(t.get_color())
        if max(r, g, b_) - min(r, g, b_) < 0.12 and (r + g + b_) / 3 < 0.9:
            t.set_color("#000000")
        if BOLD:
            t.set_fontweight("bold")
        if sc:
            if re.fullmatch(r"\S{1,4}구", s.strip()):
                m = mg
            elif re.fullmatch(r"\d{1,2}( km)?", s.strip()):  # 축척 숫자는 지도 제목과 겹치지 않게 10pt
                m = min(mn, 10)
            else:
                m = mn
            if t.get_fontsize() * sc < m:
                t.set_fontsize(m / sc)


def _savefig(self, fname, *a, **k):
    _fix(self, fname)
    if os.path.basename(str(fname)) in DISP and k.get("bbox_inches") is None:
        k["bbox_inches"], k["pad_inches"] = "tight", 0.04  # 키운 제목·범례가 잘리지 않게
    return _orig(self, fname, *a, **k)


Figure.savefig = _savefig
