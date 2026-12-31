"""2026-12-04 v3.17: (1) 13쪽 감사 슬라이드 = 7쪽 접근성+Hot/Cold 지도를 2x2로(구 이름 없음, map_style 방위표)
(2) 5쪽 흐름도 썸네일: 범례 글씨 키우고 1번(공급·수요)·4번(불평등 두 선)에도 범례 추가. 새 분석 없음."""
import os
import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D
import map_style as MS
import paper_figures_v5 as P

P.gu_poly = MS.clean_gu(P.gu_poly)
import fig_v3_1202 as V
from fig5_gu_labels import MW_COLOR
from inequality_gini_palma import OUT_FP

D = f"{P.NAS}/manuscript/figures_2026-12-04_v317"
os.makedirs(D, exist_ok=True)
V.N_CLS = 5
LFS = 11  # 썸네일 범례 글씨(슬라이드에서 약 8pt)

# ---------- (1) 13쪽 2x2 ----------
SC = 6.55 / 10  # 슬라이드 표시 폭 / 그림 폭
edges, cols = V.access_classes()
fig, axes = plt.subplots(2, 2, figsize=(10, 10.2))
for ax, y in zip(axes.flat, V.YEARS):
    V.base_map(ax, y, edges, cols)
    gi = P.gi_year(y)
    d = V.dissolve_by(gi)
    for cls, c in [("Hot Spot", V.HOT), ("Cold Spot", V.COLD)]:
        if cls in d.index:
            g = gpd.GeoSeries([d.loc[cls].geometry], crs=V.gdf.crs)
            g.plot(ax=ax, color=c, alpha=0.55, linewidth=0)
            g.boundary.plot(ax=ax, color=c, linewidth=1.1 * 0.74 / SC)
    MS.frame(ax, V.gu, scale=SC, zorder=7)
    hp, cp = (gi == "Hot Spot").mean() * 100, (gi == "Cold Spot").mean() * 100
    ax.text(0.5, -0.04, f"Hot {hp:.0f}%   Cold {cp:.0f}%", transform=ax.transAxes, ha="center", va="top",
            fontsize=14, color="black")
    ax.set_title(f"{y}년", fontsize=18, fontweight="bold", color=P.INK, pad=2)
V.low_scale_bar(axes[1, 0], x0_frac=0.0, y_frac=0.02)
MS.north_arrow(axes[0, 1], 0.98, 0.98, 0.13, scale=SC, corner="ne")
h = [mpatches.Patch(facecolor=V.HOT, alpha=0.55, label="Hot Spot (p < 0.05)"),
     mpatches.Patch(facecolor=V.COLD, alpha=0.55, label="Cold Spot (p < 0.05)")]
fig.legend(handles=h, loc="lower center", ncol=2, frameon=False, fontsize=14, bbox_to_anchor=(0.5, 0.0))
fig.subplots_adjust(left=0.005, right=0.995, top=0.965, bottom=0.1, wspace=0.03, hspace=0.2)
fig.savefig(f"{D}/감사_접근성HotCold_2x2.png", dpi=220, facecolor="white")
plt.close(fig)


import sys
if "--only13" in sys.argv:
    P.pr("저장:", D); sys.exit()
# ---------- (2) 5쪽 썸네일 ----------
def map_thumb(fp, draw, handles=None, labels=None, extra=None):
    fig, ax = plt.subplots(figsize=(3, 2.95))
    draw(ax)
    P.gu_poly.boundary.plot(ax=ax, color="#9a9a9a", linewidth=0.25)
    ax.set_axis_off()
    if handles:
        fig.legend(handles=handles, labels=labels, loc="lower center", ncol=len(handles), frameon=False, fontsize=LFS,
                   handlelength=1.0, handletextpad=0.35, columnspacing=0.7, bbox_to_anchor=(0.5, 0.0))
    if extra:
        extra(fig)
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0.16)
    fig.savefig(fp, dpi=220, transparent=True, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)


# 1번: 낮 생활인구 밀도(회색) + 급속 충전소(빨간 점) — paper_figures_v5.thumbnails t1과 같은 자료
d1 = pd.read_csv(P.D1_FP, dtype={"집계구코드": str})
pop = d1[d1.year == 2024].set_index("집계구코드")["낮_avg"].astype(float).reindex(P.codes).fillna(0).values
dens = pop / (P.gdf.geometry.area.values / 1e6)
apt = pd.read_csv(P.APT_FP, dtype={"station_id": str}); apt_set = set(apt[apt.is_apt_v3]["station_id"])
cand = pd.read_csv(P.CAND_FP, dtype={"station_id": str}); excl = set(cand[cand.final_label == "제외"].station_id)
st = P.load_stations(2024)
st = st[~st.station_id.isin(apt_set) & st.is_open & (st.UseLimitation != "Y") & ~st.station_id.isin(excl)]
stg = gpd.GeoDataFrame(st, geometry=gpd.points_from_xy(st.lng, st.lat), crs=4326).to_crs(5179)
qd = plt.cm.Greys(0.08 + 0.8 * pd.Series(dens).rank(pct=True).values)
map_thumb(f"{D}/_thumb_t1_legend.png",
          lambda ax: (P.gdf.plot(ax=ax, color=qd, edgecolor=qd, linewidth=0.1),
                      stg.plot(ax=ax, color="#c0392b", markersize=1.2, linewidth=0)),
          [Line2D([], [], marker="o", ls="", color="#c0392b", ms=5), mpatches.Patch(facecolor="#6e6e6e")],
          ["급속 충전소", "생활인구 밀도"])

# 2번: 접근성 5분위(기존 thumb_5class와 같음)
s = V.scores[2024]
q5 = pd.qcut(pd.Series(s).rank(method="first"), 5, labels=False).values
c5 = plt.cm.Greys(np.linspace(0.1, 0.85, 5))
def draw2(ax):
    dd = V.dissolve_by(q5)
    for v, r in dd.iterrows():
        gpd.GeoSeries([r.geometry], crs=V.gdf.crs).plot(ax=ax, color=c5[int(v)], linewidth=0)
map_thumb(f"{D}/_thumb_t2_5class_legend.png", draw2,
          [mpatches.Patch(facecolor=c, edgecolor="#999", linewidth=0.3) for c in c5], ["낮음", "", "", "", "높음"])

# 3번: Hot 전이
tr = np.array([P.transition(a, b) for a, b in zip(P.gi_year(2021), P.gi_year(2024))])
ks = ("Hot 유지", "신규 Hot", "Hot 이탈")
map_thumb(f"{D}/_thumb_t4_mw_legend.png", lambda ax: P.fill(ax, tr, MW_COLOR),
          [mpatches.Patch(facecolor=MW_COLOR[k]) for k in ks], list(ks))

# 4번: 지니·Palma(실선=생활인구 가중, 점선=집계구 단위) + 범례
df = pd.read_csv(OUT_FP); yrs = sorted(df.year.unique())
fig, axes = plt.subplots(1, 2, figsize=(3.3, 2.25))
for ax, col, lab in [(axes[0], "gini", "지니계수"), (axes[1], "palma", "Palma 비")]:
    vals = []
    for w, ls, mk, c in [("낮인구", "-", "o", "#2b2b2b"), ("집계구", "--", "s", "#8a8a8a")]:
        v = df[df.weight == w].sort_values("year")[col].values; vals += list(v)
        ax.plot(yrs, v, color=c, ls=ls, lw=1.4, marker=mk, ms=3, mfc="white", mew=1.0)
    pad = (max(vals) - min(vals)) * 0.35
    ax.set_ylim(min(vals) - pad, max(vals) + pad); ax.set_xlim(yrs[0] - 0.5, yrs[-1] + 0.5)
    ax.set_title(lab, loc="left", fontsize=LFS, color="#2b2b2b", pad=2)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_yticks([]); ax.set_xticks([yrs[0], yrs[-1]]); ax.tick_params(labelsize=9.5, length=2)
hl = [Line2D([], [], color="#2b2b2b", lw=1.4, marker="o", ms=3, mfc="white"),
      Line2D([], [], color="#8a8a8a", lw=1.4, ls="--", marker="s", ms=3, mfc="white")]
fig.legend(hl, ["생활인구 가중", "집계구 단위"], loc="lower center", ncol=2, frameon=False, fontsize=LFS - 1,
           handlelength=1.8, handletextpad=0.35, columnspacing=0.8, bbox_to_anchor=(0.5, 0.0))
fig.tight_layout(w_pad=0.6, rect=(0, 0.13, 1, 1))
fig.savefig(f"{D}/_thumb_ineq_both_legend.png", dpi=220, transparent=True, bbox_inches="tight", pad_inches=0.02)
plt.close(fig)
P.pr("저장:", D)
