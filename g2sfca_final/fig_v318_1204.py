"""2026-12-04 v3.18: 17쪽 부록 그림을 둘로 나눔. 새 분석 없음.
(a) k=20 기준 지도(오른쪽), (b) k=10·15·25·30 2x2(왼쪽 아래, 크게). 방위표는 map_style 모양."""
import os
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import map_style as MS
import paper_figures_v5 as P

P.gu_poly = MS.clean_gu(P.gu_poly)
import fig5_gu_labels as F5

D = f"{P.NAS}/manuscript/figures_2026-12-04_v318"
os.makedirs(D, exist_ok=True)
r = F5.compute(); base = r[20]; C = F5.MW_COLOR

# (a) k=20 단독
fig = plt.figure(figsize=(9.4, 8.6))
big = fig.add_axes([0.0, 0.0, 1.0, 0.95])
P.fill(big, r[20], C); P.base_axes(big)
F5.label_gu(big, 15)
big.set_title("k = 20 (기준)", fontsize=20, color=P.INK, pad=2, loc="left")
y0, y1 = big.get_ylim(); big.set_ylim(y0 - (y1 - y0) * 0.07, y1)
F5.panel_scale_bar(big, x0_frac=0.66, y_frac=0.015)
MS.north_arrow(big, 0.98, 0.99, 0.09, scale=6.34 / 9.4, corner="ne")
h = [mpatches.Patch(facecolor=C[l], edgecolor="#bbb", label=l) for l in F5.LABELS]
fig.legend(handles=h, loc="lower left", frameon=False, fontsize=17, title="2021→2024", title_fontsize=17,
           bbox_to_anchor=(0.01, 0.01), ncol=2, alignment="left", columnspacing=1.2)
fig.savefig(f"{D}/부록_k20_기준.png", dpi=250, facecolor="white")
plt.close(fig)

# (b) k=10·15·25·30 2x2
fig, axes = plt.subplots(2, 2, figsize=(9, 6.6))
for ax, k in zip(axes.flat, [10, 15, 25, 30]):
    P.fill(ax, r[k], C); P.base_axes(ax)
    ax.set_title(f"k = {k}  (k=20과 일치 {(r[k] == base).mean() * 100:.0f}%)", fontsize=16, color=P.INK, pad=2)
fig.subplots_adjust(left=0.0, right=1.0, top=0.95, bottom=0.0, wspace=0.04, hspace=0.12)
fig.savefig(f"{D}/부록_k10_15_25_30_2x2.png", dpi=250, facecolor="white", bbox_inches="tight", pad_inches=0.03)
plt.close(fig)
P.pr("저장:", D)
