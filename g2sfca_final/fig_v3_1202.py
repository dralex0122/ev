"""
2026-12-02 개별미팅(녹음 261202) 피드백 반영 — 발표 v3용 그림. 새 분석 없음(week_낮_normal, Gi* k=20 양측 95% 기존 결과).

1. 연도별 접근성 1×4(Hot/Cold 없음) — "지도를 한눈에", 한 줄로 크게
2. 같은 1×4 위에 Hot/Cold 영역 채움(반투명) / 빗금 두 가지 — 슬라이드 넘기며 겹쳐 보여주기용, 연도별 Hot·Cold 비율
3. 흐름도 2번 썸네일: 5단계(낮음→높음) 범례
4. 결론: 지속 Cold 집계구 + 교수님이 예로 든 지역(성북 남서부·동작·압구정/청담) 표시
5. Palma 집단(상위 10%·하위 40%) 구별 분포 표 — 슬라이드 문구 근거

출력: NAS manuscript/figures_2026-12-02_v3/
"""
import os

import numpy as np
import pandas as pd
import geopandas as gpd
import mapclassify
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.patheffects as pe
from matplotlib.colors import BoundaryNorm, ListedColormap

import paper_figures_v5 as P
import rerun_gistar95 as G
from g2sfca_final_supply import D1_FP
from knn_transition_k10_30 import panel_scale_bar
import map_style as MS

OUT = f"{P.NAS}/manuscript/figures_2026-12-02_v3"
os.makedirs(OUT, exist_ok=True)
YEARS = [2021, 2022, 2023, 2024]
HOT, COLD = "#d73027", "#2166ac"
N_CLS = 6
KEY_GU = ["강서구", "양천구", "영등포구", "종로구", "중구", "서초구", "강남구", "송파구", "노원구", "도봉구"]

gdf = P.gdf
gu = MS.clean_gu(P.gu_poly)  # 구 사이 슬리버(얇은 틈) 제거
outline = MS.outer(gu)
scores = {y: P.score(y).reindex(P.codes).fillna(0).values * 1000 for y in YEARS}  # 낮 생활인구 1,000명당


def dissolve_by(values):
    d = gdf[["geometry"]].assign(v=values).dissolve(by="v")
    d["geometry"] = d.geometry.buffer(3).buffer(-3)
    return d


def access_classes():
    pooled = np.concatenate([scores[y] for y in YEARS])
    np.random.seed(0)
    bins = mapclassify.NaturalBreaks(pooled, k=N_CLS).bins
    edges = np.concatenate([[0], bins])
    cols = plt.cm.Greys(np.linspace(0.08, 0.9, N_CLS))
    return edges, cols


def base_map(ax, y, edges, cols):
    cls = np.clip(np.digitize(scores[y], edges[1:-1], right=True), 0, N_CLS - 1)
    d = dissolve_by(cls)
    for v, r in d.iterrows():
        gpd.GeoSeries([r.geometry], crs=gdf.crs).plot(ax=ax, color=cols[int(v)], linewidth=0)
    MS.frame(ax, gu, scale=0.74, zorder=3)


def legend_bar(fig, edges, cols, rect):
    cax = fig.add_axes(rect)
    cmap = ListedColormap(cols)
    pos = np.arange(N_CLS + 1)
    cax.imshow(np.arange(N_CLS)[None, :], cmap=cmap, aspect="auto", extent=(0, N_CLS, 0, 1))
    cax.set_yticks([])
    cax.set_xticks(pos, [f"{e:.2f}" if i < N_CLS else f"{e:.2f}" for i, e in enumerate(edges)], fontsize=11)
    cax.tick_params(length=3)
    cax.set_title("접근성 (낮 생활인구 1,000명당 급속 충전기)", fontsize=12, loc="left", pad=11)  # 12/4: 막대와 너무 붙어 띄움
    for s in cax.spines.values():
        s.set_linewidth(0.5)


def gu_labels(ax, fs=9):
    for name, r in gu.iterrows():
        if name in KEY_GU:
            p = r.geometry.representative_point()
            ax.text(p.x, p.y, name, fontsize=fs, ha="center", va="center", color=P.INK, fontweight="bold",
                    path_effects=[pe.withStroke(linewidth=2.2, foreground="white")], zorder=6)


def low_scale_bar(ax, x0_frac=0.04, y_frac=-0.05, seg_m=5000):
    """panel_scale_bar와 같은 모양(0·5·10 km)이지만 지도 범위 아래에 두므로 잘리지 않게 clip_on=False."""
    x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim()
    sx, sy, h = x0 + (x1 - x0) * x0_frac, y0 + (y1 - y0) * y_frac, (y1 - y0) * 0.012
    for i in range(2):
        ax.add_patch(mpatches.Rectangle((sx + i * seg_m, sy), seg_m, h, facecolor=P.INK if i == 0 else "white",
                                        edgecolor=P.INK, linewidth=0.8, clip_on=False))
    for i, lab in enumerate(["0", "5", "10 km"]):
        ax.text(sx + i * seg_m, sy + h * 1.6, lab, ha="center", va="bottom", fontsize=8, color=P.INK, clip_on=False)


def row_maps(mode):
    edges, cols = access_classes()
    fig, axes = plt.subplots(1, 4, figsize=(17, 5.2))
    for ax, y in zip(axes, YEARS):
        base_map(ax, y, edges, cols)
        title = f"{y}년"
        if mode != "plain":
            gi = P.gi_year(y)
            d = dissolve_by(gi)
            for cls, c, hatch in [("Hot Spot", HOT, "////"), ("Cold Spot", COLD, "\\\\\\\\")]:
                if cls not in d.index:
                    continue
                g = gpd.GeoSeries([d.loc[cls].geometry], crs=gdf.crs)
                if mode == "fill":
                    g.plot(ax=ax, color=c, alpha=0.55, linewidth=0)
                else:
                    g.plot(ax=ax, facecolor="none", edgecolor=c, hatch=hatch, linewidth=0)
                g.boundary.plot(ax=ax, color=c, linewidth=1.1)
            MS.frame(ax, gu, scale=0.74, zorder=7)
            hp, cp = (gi == "Hot Spot").mean() * 100, (gi == "Cold Spot").mean() * 100
            ax.text(0.5, -0.085, f"Hot {hp:.0f}%   Cold {cp:.0f}%", transform=ax.transAxes, ha="center", va="top",
                    fontsize=16, color="black")  # 12/4: 검정·크게
            gu_labels(ax, 8.5)
        ax.set_title(title, fontsize=20, fontweight="bold", color=P.INK, pad=2)
    low_scale_bar(axes[0])  # 12/4: 지도와 띄우려고 지도 범위 아래로 내림
    MS.north_arrow(axes[0], 0.98, 0.98, 0.10, scale=0.74, corner="ne")
    if mode == "plain":
        legend_bar(fig, edges, cols, [0.30, 0.07, 0.40, 0.045])
        fig.subplots_adjust(left=0.005, right=0.995, top=0.93, bottom=0.2, wspace=0.02)
    else:
        h = [mpatches.Patch(facecolor=HOT, alpha=0.55 if mode == "fill" else 1, label="Hot Spot (p < 0.05)"),
             mpatches.Patch(facecolor=COLD, alpha=0.55 if mode == "fill" else 1, label="Cold Spot (p < 0.05)")]
        if mode == "hatch":
            h = [mpatches.Patch(facecolor="white", edgecolor=HOT, hatch="////", label="Hot Spot (p < 0.05)"),
                 mpatches.Patch(facecolor="white", edgecolor=COLD, hatch="\\\\\\\\", label="Cold Spot (p < 0.05)")]
        fig.legend(handles=h, loc="lower center", ncol=2, frameon=False, fontsize=14, bbox_to_anchor=(0.5, 0.03))  # 12/4: 조금 위로
        fig.subplots_adjust(left=0.005, right=0.995, top=0.93, bottom=0.2, wspace=0.02)  # plain과 같은 여백(6→7쪽 지도 위치 고정)
    fp = f"{OUT}/접근성_1x4_{mode}.png"
    fig.savefig(fp, dpi=220, facecolor="white")
    plt.close(fig)
    P.pr("저장", fp, "경계(1,000명당)", np.round(edges, 3).tolist())


def thumb_5class():
    s = scores[2024]
    q = pd.qcut(pd.Series(s).rank(method="first"), 5, labels=False).values
    cols = plt.cm.Greys(np.linspace(0.1, 0.85, 5))
    fig, ax = plt.subplots(figsize=(3, 2.95))
    d = dissolve_by(q)
    for v, r in d.iterrows():
        gpd.GeoSeries([r.geometry], crs=gdf.crs).plot(ax=ax, color=cols[int(v)], linewidth=0)
    gu.boundary.plot(ax=ax, color="#9a9a9a", linewidth=0.25)
    ax.set_axis_off()
    h = [mpatches.Patch(facecolor=c, edgecolor="#999", linewidth=0.3) for c in cols]
    leg = fig.legend(handles=h, labels=["낮음", "", "", "", "높음"], loc="lower center", ncol=5, frameon=False,
                     fontsize=9, handlelength=1.3, handletextpad=0.3, columnspacing=0.4, bbox_to_anchor=(0.5, 0.0))
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0.12)
    fig.savefig(f"{OUT}/_thumb_t2_5class.png", dpi=220, transparent=True, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)


def persistent_cold():
    c21, c24 = P.gi_year(2021), P.gi_year(2024)
    both = (c21 == "Cold Spot") & (c24 == "Cold Spot")
    fig, ax = plt.subplots(figsize=(6.2, 5.0))
    gu.plot(ax=ax, color="#f4f4f4", linewidth=0)
    d = gdf[both].dissolve().buffer(5).buffer(-5)
    d.plot(ax=ax, color="#9ecae1", linewidth=0)
    MS.frame(ax, gu, scale=0.77, zorder=3)
    gname = gdf["TOT_REG_CD"].str[:5].map(G.R.GU_MAP)
    areas = {"성북구 남서부\n(삼선·돈암·정릉)": ("성북구", ["삼선동", "돈암2동", "정릉2동", "정릉3동", "정릉4동", "성북동"]),
             "동작구\n(상도·사당)": ("동작구", ["상도1동", "상도2동", "상도3동", "상도4동", "사당1동", "사당2동", "사당3동",
                                            "사당4동", "사당5동"]),
             "강남구\n(압구정·청담)": ("강남구", ["압구정동", "청담동"])}
    x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim(); w = x1 - x0
    lab_x = x1 + w * 0.05
    ys = {"성북구 남서부\n(삼선·돈암·정릉)": None, "강남구\n(압구정·청담)": None, "동작구\n(상도·사당)": None}
    for label, (g, dongs) in areas.items():
        m = (gname == g) & gdf["ADM_NM"].isin(dongs) & both
        geom = gdf[m].union_all().buffer(5).buffer(-5)
        gpd.GeoSeries([geom], crs=gdf.crs).plot(ax=ax, color="#2166ac", linewidth=0)
        p = geom.representative_point()
        ys[label] = (geom.bounds[2], p.y)
    order = sorted(ys, key=lambda k: -ys[k][1])
    ty = np.linspace(y1 - (y1 - y0) * 0.22, y0 + (y1 - y0) * 0.22, len(order))
    for label, t in zip(order, ty):
        sx, sy = ys[label]
        ax.annotate(label, xy=(sx, sy), xytext=(lab_x, t), fontsize=11, fontweight="bold", color=P.INK,
                    ha="left", va="center", linespacing=1.25,
                    arrowprops=dict(arrowstyle="-", color="#555", lw=0.8, shrinkA=2, shrinkB=1))
    ax.set_xlim(x0 - w * 0.02, x1 + w * 0.45)
    ax.set_axis_off()
    h = [mpatches.Patch(facecolor="#9ecae1", label="지속 Cold Spot (2021·2024)"),
         mpatches.Patch(facecolor="#2166ac", label="검토 예시 지역")]
    ax.legend(handles=h, loc="lower right", frameon=False, fontsize=10, bbox_to_anchor=(1.03, -0.02))
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
    MS.north_arrow(ax, 0.99, 0.99, 0.08, scale=0.77, corner="ne")
    fig.savefig(f"{OUT}/결론_지속Cold_검토지역.png", dpi=300, transparent=True, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)


def palma_by_gu():
    d1 = pd.read_csv(D1_FP, dtype={"집계구코드": str})
    gname = gdf["TOT_REG_CD"].str[:5].map(G.R.GU_MAP).values
    rows = []
    for y in (2021, 2024):
        w = d1[d1.year == y].set_index("집계구코드")["낮_avg"].astype(float).reindex(P.codes).fillna(0).values
        s = scores[y]
        o = np.argsort(s); q = np.empty(len(s)); q[o] = np.cumsum(w[o]) / w.sum()
        grp = np.where(q <= 0.4, "하위40", np.where(q > 0.9, "상위10", "중위50"))
        t = pd.crosstab(gname, grp)
        t.columns = [f"{c}_{y}" for c in t.columns]
        rows.append(t)
    t = pd.concat(rows, axis=1).fillna(0).astype(int)
    t.to_csv(f"{OUT}/Palma집단_구별_집계구수.csv", encoding="utf-8-sig")
    P.pr(t.sort_values("상위10_2024", ascending=False)[["상위10_2021", "상위10_2024", "하위40_2021", "하위40_2024"]]
         .head(12).to_string())


if __name__ == "__main__":
    for m in ("plain", "fill", "hatch"):
        row_maps(m)
    thumb_5class()
    persistent_cold()
    palma_by_gu()
    P.pr("저장:", OUT)
