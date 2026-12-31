"""
2026-12-02: 발표 6쪽 흐름도 썸네일 3·4번 교체용.
- t4(Hot Spot 전이): 그림 6과 같은 노트북 팔레트(fig5_gu_labels.MW_COLOR)
- 불평등: 생활인구 가중(실선)·집계구 단위(점선) 두 선(그림 7과 같은 값, inequality_gini_palma.csv)
새 분석 없음. 출력: NAS manuscript/figures_2026-12-02_flow_thumbs/
"""
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

import paper_figures_v5 as P
from fig5_gu_labels import MW_COLOR
from inequality_gini_palma import OUT_FP

OUT = f"{P.NAS}/manuscript/figures_2026-12-02_flow_thumbs"
os.makedirs(OUT, exist_ok=True)

tr = np.array([P.transition(a, b) for a, b in zip(P.gi_year(2021), P.gi_year(2024))])
fig, ax = plt.subplots(figsize=(3, 2.6))
P.fill(ax, tr, MW_COLOR)
P.gu_poly.boundary.plot(ax=ax, color="#9a9a9a", linewidth=0.25)
ax.set_axis_off()
fig.savefig(f"{OUT}/_thumb_t4_mw.png", dpi=220, transparent=True, bbox_inches="tight", pad_inches=0.02)
plt.close(fig)

df = pd.read_csv(OUT_FP)
yrs = sorted(df.year.unique())
# 2026-12-02: 그림 7(fig6_gini_palma_both.py)과 같은 배치(좌 지니·우 Palma)·색·y축 여백(범위의 35%)으로
# 맞춰, 칸마다 자동 축이라 두 그래프가 똑같아 보이던 문제 수정
fig, axes = plt.subplots(1, 2, figsize=(3.3, 2.0))
for ax, col, lab in [(axes[0], "gini", "지니계수"), (axes[1], "palma", "Palma 비")]:
    vals = []
    for w, ls, mk, c in [("낮인구", "-", "o", "#2b2b2b"), ("집계구", "--", "s", "#8a8a8a")]:
        v = df[df.weight == w].sort_values("year")[col].values
        vals += list(v)
        ax.plot(yrs, v, color=c, ls=ls, lw=1.4, marker=mk, ms=3, mfc="white", mew=1.0)
    pad = (max(vals) - min(vals)) * 0.35
    ax.set_ylim(min(vals) - pad, max(vals) + pad)
    ax.set_xlim(yrs[0] - 0.5, yrs[-1] + 0.5)
    ax.set_title(lab, loc="left", fontsize=8, color="#2b2b2b", pad=2)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_yticks([]); ax.set_xticks([yrs[0], yrs[-1]]); ax.tick_params(labelsize=6.5, length=2)
fig.tight_layout(w_pad=0.6)
fig.savefig(f"{OUT}/_thumb_ineq_both.png", dpi=220, transparent=True, bbox_inches="tight", pad_inches=0.02)
print("saved", OUT)

# 2026-12-02 교수님 피드백: 흐름도 2번(접근성)·3번(전이) 지도에 간단한 범례 추가
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap

s24 = P.score(2024).reindex(P.codes).fillna(0).values
r = pd.Series(s24).rank(pct=True).values
fig, ax = plt.subplots(figsize=(3, 2.95))
P.gdf.plot(ax=ax, color=plt.cm.Greys(0.08 + 0.8 * r), edgecolor=plt.cm.Greys(0.08 + 0.8 * r), linewidth=0.1)
P.gu_poly.boundary.plot(ax=ax, color="#9a9a9a", linewidth=0.25)
ax.set_axis_off()
cax = fig.add_axes([0.22, 0.06, 0.56, 0.035])
cm = LinearSegmentedColormap.from_list("g", plt.cm.Greys(np.linspace(0.08, 0.88, 64)))
cax.imshow(np.linspace(0, 1, 64)[None, :], aspect="auto", cmap=cm)
cax.set_xticks([]); cax.set_yticks([])
for s_ in cax.spines.values(): s_.set_linewidth(0.4)
fig.text(0.20, 0.075, "낮음", ha="right", va="center", fontsize=8.5)
fig.text(0.80, 0.075, "높음", ha="left", va="center", fontsize=8.5)
fig.text(0.5, 0.125, "접근성 (2024년)", ha="center", va="bottom", fontsize=8.5)
fig.subplots_adjust(left=0, right=1, top=1, bottom=0.17)
fig.savefig(f"{OUT}/_thumb_t2_legend.png", dpi=220, transparent=True, bbox_inches="tight", pad_inches=0.02)
plt.close(fig)

fig, ax = plt.subplots(figsize=(3, 2.95))
P.fill(ax, tr, MW_COLOR)
P.gu_poly.boundary.plot(ax=ax, color="#9a9a9a", linewidth=0.25)
ax.set_axis_off()
h = [mpatches.Patch(facecolor=MW_COLOR[k], label=k) for k in ("Hot 유지", "신규 Hot", "Hot 이탈")]
fig.legend(handles=h, loc="lower center", ncol=3, frameon=False, fontsize=8, handlelength=1.0,
           handletextpad=0.35, columnspacing=0.8, bbox_to_anchor=(0.5, 0.0))
fig.subplots_adjust(left=0, right=1, top=1, bottom=0.13)
fig.savefig(f"{OUT}/_thumb_t4_mw_legend.png", dpi=220, transparent=True, bbox_inches="tight", pad_inches=0.02)
plt.close(fig)
print("saved legends")
