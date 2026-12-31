"""2026-12-05 v4.1: 5쪽 흐름도 3·4번 썸네일을 슬라이드 표시 크기(3.0 x 2.05 in)로 다시 그림.
범례·축 글씨 검정 12pt(전에는 큰 그림을 줄여 넣어 약 8pt 회색). 자료·내용은 fig_v317_1204.py와 같음. 새 분석 없음."""
import os, sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D
import map_style as MS
import paper_figures_v5 as P

P.gu_poly = MS.clean_gu(P.gu_poly)
from fig5_gu_labels import MW_COLOR
from inequality_gini_palma import OUT_FP

plt.rcParams["font.family"] = ["NanumGothic", "Nanum Gothic"]
D = sys.argv[1] if len(sys.argv) > 1 else f"{P.NAS}/manuscript/figures_2026-12-05_v41"
os.makedirs(D, exist_ok=True)
W, H, FS, INK = 3.0, 2.05, 12, "#000000"

# 3번: Hot 전이 지도 + 범례(아래 한 줄)
tr = np.array([P.transition(a, b) for a, b in zip(P.gi_year(2021), P.gi_year(2024))])
ks = ("Hot 유지", "신규 Hot", "Hot 이탈")
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0.2, 1, 0.8])
P.fill(ax, tr, MW_COLOR)
MS.frame(ax, P.gu_poly, scale=1.0)
fig.legend(handles=[mpatches.Patch(facecolor=MW_COLOR[k]) for k in ks], labels=list(ks), loc="lower center",
           ncol=3, frameon=False, fontsize=FS, handlelength=0.8, handletextpad=0.3, columnspacing=0.6,
           bbox_to_anchor=(0.5, -0.03), labelcolor=INK)
fig.savefig(f"{D}/_thumb_t3_hot_v41.png", dpi=300, transparent=True)
plt.close(fig)

# 4번: 지니·Palma(실선=생활인구 가중, 점선=집계구 단위)
df = pd.read_csv(OUT_FP); yrs = sorted(df.year.unique())
fig, axes = plt.subplots(1, 2, figsize=(W, H))
for ax, col, lab in [(axes[0], "gini", "지니계수"), (axes[1], "palma", "Palma 비")]:
    vals = []
    for w, ls, mk in [("낮인구", "-", "o"), ("집계구", "--", "s")]:
        v = df[df.weight == w].sort_values("year")[col].values; vals += list(v)
        ax.plot(yrs, v, color=INK, ls=ls, lw=1.4, marker=mk, ms=3.5, mfc="white", mew=1.0)
    pad = (max(vals) - min(vals)) * 0.3
    ax.set_ylim(min(vals) - pad, max(vals) + pad); ax.set_xlim(yrs[0] - 0.4, yrs[-1] + 0.4)
    ax.set_title(lab, loc="left", fontsize=FS, color=INK, pad=3)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(INK)
    ax.set_yticks([]); ax.set_xticks([yrs[0], yrs[-1]])
    ax.tick_params(labelsize=11, length=2, colors=INK)
hl = [Line2D([], [], color=INK, lw=1.4, marker="o", ms=3.5, mfc="white"),
      Line2D([], [], color=INK, lw=1.4, ls="--", marker="s", ms=3.5, mfc="white")]
fig.legend(hl, ["생활인구 가중", "집계구 단위"], loc="lower center", ncol=2, frameon=False, fontsize=FS,
           handlelength=1.8, handletextpad=0.3, columnspacing=0.8, bbox_to_anchor=(0.5, -0.03), labelcolor=INK)
fig.subplots_adjust(left=0.03, right=0.97, top=0.88, bottom=0.3, wspace=0.25)
fig.savefig(f"{D}/_thumb_t4_ineq_v41.png", dpi=300, transparent=True)
plt.close(fig)
print("저장:", D)
