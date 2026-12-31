"""
2026-12-04: 발표 v3.5 지도 중 교수님이 "수정해 보라"고 하신 지도(연구지역 p4, 접근성 p6·p7, Hot 전이 p8, Palma 집단 p10)를
각각 3안으로 다시 그리고, 방위표·축척 배치 3가지를 비교한다. 새 분석 없음 — 기존 결과(week_낮_normal, Gi* k=20 양측 95%,
낮인구 가중 Palma 집단)를 다시 그리기만 함.

방위표·축척 배치(how):
  ne      — v3.4·v3.5 방식: 방위표 오른쪽 위, 축척 왼쪽 아래(따로 떨어짐)
  nw      — 서울 북서쪽 빈 공간(도시 경계 밖 가장 큰 여백)에 방위표를 축척 막대 가운데 위에 세워 한 묶음
  nw_row  — 같은 자리에 방위표 | 축척 막대를 가로로 한 줄
3안 그림은 모두 nw(추천)로 그림.

출력: NAS manuscript/figures_2026-12-04_지도3안/
"""
import os

import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.patheffects as pe
from matplotlib.lines import Line2D
from matplotlib.colors import ListedColormap
from shapely.geometry import box

import fig_v3_1202 as V
import paper_figures_v5 as P
import map_style as MS
from fig5_gu_labels import MW_COLOR
from knn_transition_k10_30 import LABELS, panel_scale_bar
from fig_feedback_1202 import groups, pop, GROUPS, G_COLOR
from figure2_candidates import load

OUT = f"{P.NAS}/manuscript/figures_2026-12-04_지도3안"
os.makedirs(OUT, exist_ok=True)
INK = P.INK
gu, gdf = V.gu, V.gdf
OUTL = V.outline.iloc[0]
YEARS = V.YEARS
from shapely.geometry import Polygon
DOWNTOWN = Polygon(gu.loc[["종로구", "중구"]].union_all().buffer(60).buffer(-60).exterior)  # 종로·중구 사이 선 없이 바깥 테두리만
HALO = [pe.withStroke(linewidth=2.4, foreground="white")]


# ---------- 방위표·축척 ----------
def furniture(ax, scale, how="nw"):
    """방위표 + 축척(0·5·10 km). 글자는 슬라이드에서 약 8.5pt, 선은 시 외곽선과 같은 굵기."""
    x0, y0, x1, y1 = OUTL.bounds
    w, h = x1 - x0, y1 - y0
    if how == "ne":
        panel_scale_bar(ax, x0_frac=0.04, y_frac=0.02)
        MS.north_arrow(ax, 0.98, 0.98, 0.10, scale=scale, corner="ne")
        return
    # 북서쪽 여백에 작게 한 묶음: 방위표를 0–5 km 축척 막대 가운데 위에 세움
    fs, seg, bh, ah = 7.5 / scale, 2500, 0.011 * h, 0.085 * h
    bx, by = x0 + 0.03 * w, y1 - 0.25 * h
    if how == "nw_row":  # 방위표 | 축척을 가로 한 줄
        MS.north_arrow_at(ax, bx + 0.02 * w, by, ah, scale)
        bx += 0.06 * w
        top = by + ah
    else:
        MS.north_arrow_at(ax, bx + seg, by + bh + 0.06 * h, ah, scale)
        top = by + bh + 0.06 * h + ah
    for i in range(2):
        ax.add_patch(mpatches.Rectangle((bx + i * seg, by), seg, bh, facecolor=INK if i == 0 else "white",
                                        edgecolor=INK, linewidth=0.5 / scale, zorder=8))
    ax.text(bx, by + bh * 1.8, "0", ha="center", va="bottom", fontsize=fs, color=INK, zorder=8)
    ax.text(bx + 2 * seg, by + bh * 1.8, "5 km", ha="center", va="bottom", fontsize=fs, color=INK, zorder=8)
    grp = box(bx - 0.01 * w, by, bx + 2 * seg + 0.03 * w, top)
    if grp.intersects(OUTL.buffer(300)):
        P.pr(f"  [경고] 방위표·축척({how})이 서울 경계와 300m 이내로 겹침")


def gu_labels(ax, names, fs):
    for name, r in gu.iterrows():
        if names is None or name in names:
            p = r.geometry.representative_point()
            ax.text(p.x, p.y, name, fontsize=fs, ha="center", va="center", color=INK, fontweight="bold",
                    path_effects=HALO, zorder=9)


def downtown(ax, scale):
    gpd.GeoSeries([DOWNTOWN], crs=gu.crs).boundary.plot(ax=ax, color="#111111", linewidth=1.6 / scale,
                                                        linestyle=(0, (3, 1.5)), zorder=8)


def save(fig, name, tight=False):
    fp = f"{OUT}/{name}.png"
    fig.savefig(fp, dpi=250, facecolor="white", **({"bbox_inches": "tight", "pad_inches": 0.04} if tight else {}))
    plt.close(fig)
    P.pr("저장", fp)


# ---------- p4 연구지역 ----------
def study_all():
    _, st, s24 = load()
    st = {y: (s if s.crs == gu.crs else s.to_crs(gu.crs)) for y, s in st.items()}
    s24 = s24 if s24.crs == gu.crs else s24.to_crs(gu.crs)
    old_c, new_c = "#1a1a1a", "#d7191c"

    def dots(ax, p, c, s):
        ax.scatter(p.geometry.x, p.geometry.y, s=s, facecolor=c, edgecolor="white", linewidth=0.3, zorder=4)

    for v in (1, 2):
        fig, axes = plt.subplots(2, 2, figsize=(12, 10.2))
        prev = set()
        for ax, y in zip(axes.flat, YEARS):
            V.outline.plot(ax=ax, facecolor="#f4f4f2", edgecolor="none", zorder=1)
            MS.frame(ax, gu, scale=0.49, zorder=2)
            s = st[y]
            new = s.station_id.isin(prev) == False if y > YEARS[0] else np.zeros(len(s), bool)  # noqa: E712
            dots(ax, s[~new], old_c, 10)
            dots(ax, s[new], new_c, 13)
            ax.set_title(f"{y}년", fontsize=18, fontweight="bold", loc="left", color=INK, pad=2)
            if v == 2:  # 교수님 대안: 부제를 짧게 '개소·기'만
                ax.set_title(f"{len(s):,}개소 · {int(s.fast_count.sum()):,}기", fontsize=14, loc="right",
                             color="#555555", pad=4)
            if y == YEARS[0]:
                furniture(ax, 0.49)
            prev = set(s.station_id)
        h = [Line2D([], [], marker="o", ls="", markersize=10, markerfacecolor=old_c, markeredgecolor="white",
                    label="기존 충전소"),
             Line2D([], [], marker="o", ls="", markersize=10, markerfacecolor=new_c, markeredgecolor="white",
                    label="그해 신규 충전소")]
        fig.legend(handles=h, loc="lower center", ncol=2, frameon=False, fontsize=15)
        fig.subplots_adjust(left=0.01, right=0.99, top=0.96, bottom=0.06, wspace=0.03, hspace=0.08)
        save(fig, f"p4_연구지역_안{v}_{'2x2' if v == 1 else '2x2_개소기'}", tight=True)

    # 안3: 지도 1장 — 설치 연도별 색(오래된 것 회색 → 최근 진한 빨강)
    yc = {2021: "#8a8a8a", 2022: "#fcae91", 2023: "#fb6a4a", 2024: "#b30000"}
    lab = {2021: "2021년 이전", 2022: "2022년 신규", 2023: "2023년 신규", 2024: "2024년 신규"}
    fig, ax = plt.subplots(figsize=(8, 7.4))
    V.outline.plot(ax=ax, facecolor="#f4f4f2", edgecolor="none", zorder=1)
    MS.frame(ax, gu, scale=0.74, zorder=2)
    for y in YEARS:
        dots(ax, s24[s24["first"] == y], yc[y], 16)
    furniture(ax, 0.74)
    h = [Line2D([], [], marker="o", ls="", markersize=9, markerfacecolor=yc[y], markeredgecolor="white",
                label=f"{lab[y]} ({(s24['first'] == y).sum():,}개소)") for y in YEARS]
    fig.legend(handles=h, loc="lower center", ncol=2, frameon=False, fontsize=12, columnspacing=1.5)
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0.11)
    save(fig, "p4_연구지역_안3_지도1장_설치연도", tight=True)


# ---------- p6·p7 접근성 ----------
_cache = {}


def classes(kind):
    if kind == "nb6":
        return V.access_classes()
    pooled = np.concatenate([V.scores[y] for y in YEARS])
    edges = np.quantile(pooled, np.linspace(0, 1, 6))
    edges[0] = 0
    return edges, plt.cm.Greys(np.linspace(0.08, 0.85, 5))


def dslv(key, values):
    if key not in _cache:
        _cache[key] = V.dissolve_by(values)
    return _cache[key]


def access(layout, mode, kind="nb6", how="nw", name=None):
    edges, cols = classes(kind)
    n = len(cols)
    if layout == "row":
        fig, axes = plt.subplots(1, 4, figsize=(17, 5.2)); sc, gfs, tfs = 0.74, 8.5, 20
    else:
        fig, axes = plt.subplots(2, 2, figsize=(11, 9.6)); sc, gfs, tfs = 0.55, 11, 20
    for ax, y in zip(axes.flat, YEARS):
        cls = np.clip(np.digitize(V.scores[y], edges[1:-1], right=True), 0, n - 1)
        for v, r in dslv((kind, y), cls).iterrows():
            gpd.GeoSeries([r.geometry], crs=gdf.crs).plot(ax=ax, color=cols[int(v)], linewidth=0)
        if mode != "plain":
            gi = P.gi_year(y)
            d = dslv(("gi", y), gi)
            for c, colr, hatch in [("Hot Spot", V.HOT, "////"), ("Cold Spot", V.COLD, "\\\\\\\\")]:
                if c not in d.index:
                    continue
                g = gpd.GeoSeries([d.loc[c].geometry], crs=gdf.crs)
                if mode == "fill":
                    g.plot(ax=ax, color=colr, alpha=0.55, linewidth=0)
                elif mode == "hatch":
                    g.plot(ax=ax, facecolor="none", edgecolor=colr, hatch=hatch, linewidth=0)
                g.boundary.plot(ax=ax, color=colr, linewidth=(2.0 if mode == "outline" else 1.1) * 0.74 / sc)
            hp, cp = (gi == "Hot Spot").mean() * 100, (gi == "Cold Spot").mean() * 100
            ax.text(0.5, -0.02, f"Hot {hp:.0f}%   Cold {cp:.0f}%", transform=ax.transAxes, ha="center",
                    va="top", fontsize=13 if layout == "row" else 15, color=INK)
            gu_labels(ax, V.KEY_GU, gfs)
        MS.frame(ax, gu, scale=sc, zorder=7)
        ax.set_title(f"{y}년", fontsize=tfs, fontweight="bold", color=INK, pad=2)
    furniture(axes.flat[0], sc, how)
    bottom = 0.2 if layout == "row" else 0.12
    if mode == "plain":
        rect = [0.30, 0.07, 0.40, 0.045] if layout == "row" else [0.2, 0.045, 0.6, 0.025]
        cax = fig.add_axes(rect)
        cax.imshow(np.arange(n)[None, :], cmap=ListedColormap(cols), aspect="auto", extent=(0, n, 0, 1))
        cax.set_yticks([])
        cax.set_xticks(np.arange(n + 1), [f"{e:.2f}" for e in edges], fontsize=11)
        cax.tick_params(length=3)
        for s in cax.spines.values():
            s.set_linewidth(0.5)
        cax.set_title("접근성 (낮 생활인구 1,000명당 급속 충전기)", fontsize=12, loc="left", pad=4)
        if kind == "q5":
            cax.text(-0.15, 0.5, "낮음", transform=cax.transData, ha="right", va="center", fontsize=12)
            cax.text(n + 0.15, 0.5, "높음", transform=cax.transData, ha="left", va="center", fontsize=12)
    else:
        a = 0.55 if mode == "fill" else 1
        if mode == "hatch":
            h = [mpatches.Patch(facecolor="white", edgecolor=V.HOT, hatch="////", label="Hot Spot (p < 0.05)"),
                 mpatches.Patch(facecolor="white", edgecolor=V.COLD, hatch="\\\\\\\\", label="Cold Spot (p < 0.05)")]
        elif mode == "outline":
            h = [Line2D([], [], color=V.HOT, lw=2.5, label="Hot Spot 경계 (p < 0.05)"),
                 Line2D([], [], color=V.COLD, lw=2.5, label="Cold Spot 경계 (p < 0.05)")]
        else:
            h = [mpatches.Patch(facecolor=V.HOT, alpha=a, label="Hot Spot (p < 0.05)"),
                 mpatches.Patch(facecolor=V.COLD, alpha=a, label="Cold Spot (p < 0.05)")]
        fig.legend(handles=h, loc="lower center", ncol=2, frameon=False, fontsize=14, bbox_to_anchor=(0.5, 0.0))
    if layout == "row":
        fig.subplots_adjust(left=0.005, right=0.995, top=0.93, bottom=bottom, wspace=0.02)
    else:
        fig.subplots_adjust(left=0.005, right=0.995, top=0.96, bottom=bottom, wspace=0.02, hspace=0.1 if mode == "plain" else 0.22)
    save(fig, name)


# ---------- p8 Hot 전이 ----------
def transition_all(tr, h21, h24):
    leg = [mpatches.Patch(facecolor=MW_COLOR[l], edgecolor="#bbb", label=l) for l in LABELS]
    for v in (1, 2):
        fig, ax = plt.subplots(figsize=(9, 8.4))
        cmap = dict(MW_COLOR)
        if v == 2:
            cmap["그 외"] = "#f7f7f7"
        P.fill(ax, tr, cmap)
        MS.frame(ax, gu, scale=0.70)
        if v == 1:
            gu_labels(ax, None, 9.5)
        else:
            downtown(ax, 0.70)
            gu_labels(ax, ["양천구", "영등포구", "강서구", "노원구", "송파구"], 11)
            x0, y0, x1, y1 = OUTL.bounds
            c = DOWNTOWN.centroid
            ax.annotate("도심(종로·중구)\nHot Spot 감소", xy=(c.x, c.y + 1500), xytext=(c.x - 2500, y1 - 0.08 * (y1 - y0)),
                        fontsize=14, fontweight="bold", color="#1b4f8a", ha="center", va="center", path_effects=HALO,
                        arrowprops=dict(arrowstyle="-", color="#333", lw=0.9), zorder=10)
            sw = gu.loc[["양천구", "영등포구"]].union_all().centroid
            ax.text(x0 + 0.07 * (x1 - x0), y0 + 0.13 * (y1 - y0), "서남권\nHot Spot 확대", fontsize=14, fontweight="bold", color="#a50f15",
                    ha="center", va="center", path_effects=HALO, zorder=10)
        furniture(ax, 0.70)
        fig.legend(handles=leg, loc="lower center", ncol=4, frameon=False, fontsize=13,
                   title="2021→2024년 Hot Spot 전이 (k=20)", title_fontsize=13)
        fig.subplots_adjust(left=0, right=1, top=1, bottom=0.11)
        save(fig, f"p8_Hot전이_안{v}_{'전체구라벨' if v == 1 else '도심서남권강조'}", tight=True)

    # 안3: 2021·2024년 Hot Spot만 나란히
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.9))
    for ax, y, hs in zip(axes, (2021, 2024), (h21, h24)):
        P.fill(ax, np.where(hs, "Hot", "그 외"), {"Hot": V.HOT, "그 외": "#efefef"})
        MS.frame(ax, gu, scale=0.6)
        downtown(ax, 0.6)
        gu_labels(ax, ["종로구", "중구", "양천구", "영등포구", "노원구", "강서구"], 10)
        ax.set_title(f"{y}년 Hot Spot  ({hs.mean() * 100:.0f}%)", fontsize=17, fontweight="bold", loc="left",
                     color=INK, pad=2)
    furniture(axes[0], 0.6)
    h = [mpatches.Patch(facecolor=V.HOT, label="Hot Spot (p < 0.05, k=20)"),
         Line2D([], [], color="#111", lw=1.6, ls=(0, (3, 1.5)), label="도심(종로·중구)")]
    fig.legend(handles=h, loc="lower center", ncol=2, frameon=False, fontsize=13)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.93, bottom=0.09, wspace=0.03)
    save(fig, "p8_Hot전이_안3_2021_2024_Hot만")


# ---------- p10 Palma 집단 ----------
def palma_all():
    g = {y: groups(V.scores[y], pop(y)) for y in (2021, 2024)}
    for v in (1, 2):
        fig, axes = plt.subplots(1, 2, figsize=(13, 5.6))
        cm = dict(G_COLOR) if v == 1 else {"하위 40%": "#2166ac", "중위 50%": "#f4f4f4", "상위 10%": "#d73027"}
        for ax, y in zip(axes, (2021, 2024)):
            P.fill(ax, g[y], cm)
            MS.frame(ax, gu, scale=0.65)
            if v == 2:
                downtown(ax, 0.65)
                gu_labels(ax, ["종로구", "중구", "양천구", "영등포구", "노원구", "강서구"], 10)
            ax.set_title(f"{y}년", fontsize=16, fontweight="bold", color=INK, loc="left")
        furniture(axes[0], 0.65)
        h = [mpatches.Patch(facecolor=cm[k], edgecolor="#bbb", label=f"접근성 {k}") for k in GROUPS[::-1]]
        if v == 2:
            h.append(Line2D([], [], color="#111", lw=1.6, ls=(0, (3, 1.5)), label="도심(종로·중구)"))
        fig.legend(handles=h, loc="lower center", ncol=len(h), frameon=False, fontsize=13, bbox_to_anchor=(0.5, -0.01))
        fig.subplots_adjust(left=0.01, right=0.99, top=0.90, bottom=0.08, wspace=0.03)
        save(fig, f"p10_Palma집단_안{v}_{'3집단' if v == 1 else '도심강조'}")

    # 안3: 상위 10%의 이동만 지도 1장(p8 Hot 전이와 같은 색 약속)
    t21, t24 = g[2021] == "상위 10%", g[2024] == "상위 10%"
    lab = np.select([t21 & t24, t21 & ~t24, ~t21 & t24], ["상위 10% 유지", "상위 10% 이탈", "신규 상위 10%"], "그 외")
    cm = {"상위 10% 유지": MW_COLOR["Hot 유지"], "상위 10% 이탈": MW_COLOR["Hot 이탈"],
          "신규 상위 10%": MW_COLOR["신규 Hot"], "그 외": "#f2f2f2"}
    fig, ax = plt.subplots(figsize=(10.5, 6.6))
    P.fill(ax, lab, cm)
    MS.frame(ax, gu, scale=0.55)
    downtown(ax, 0.55)
    gu_labels(ax, ["종로구", "중구", "양천구", "영등포구", "노원구", "강서구"], 11)
    furniture(ax, 0.55)
    h = [mpatches.Patch(facecolor=cm[k], edgecolor="#bbb", label=f"{k} ({(lab == k).sum():,})")
         for k in ["상위 10% 유지", "상위 10% 이탈", "신규 상위 10%"]]
    h.append(Line2D([], [], color="#111", lw=1.6, ls=(0, (3, 1.5)), label="도심(종로·중구)"))
    ax.legend(handles=h, loc="center left", bbox_to_anchor=(1.0, 0.5), frameon=False, fontsize=13,
              title="2021→2024년 상위 10%\n(집계구 수)", title_fontsize=13)
    fig.subplots_adjust(left=0, right=0.72, top=1, bottom=0)
    save(fig, "p10_Palma집단_안3_상위10_이동", tight=True)
    P.pr(pd.Series(lab).value_counts().to_dict())


if __name__ == "__main__":
    tr = np.array([P.transition(a, b) for a, b in zip(P.gi_year(2021), P.gi_year(2024))])
    h21, h24 = P.gi_year(2021) == "Hot Spot", P.gi_year(2024) == "Hot Spot"

    # 방위표 배치 비교(같은 1×4 지도에 3가지)
    for how in ("ne", "nw", "nw_row"):
        access("row", "plain", how=how, name=f"방위표배치_{how}")

    study_all()
    access("row", "plain", name="p6_접근성_안1_1x4_6단계")
    access("grid", "plain", name="p6_접근성_안2_2x2_6단계")
    access("row", "plain", kind="q5", name="p6_접근성_안3_1x4_5분위_낮음높음")
    access("row", "fill", name="p7_HotCold_안1_채움")
    access("row", "hatch", name="p7_HotCold_안2_빗금")
    access("row", "outline", name="p7_HotCold_안3_경계선만")
    access("grid", "fill", name="p7_HotCold_안2짝_2x2_채움")
    transition_all(tr, h21, h24)
    palma_all()
    P.pr("저장:", OUT)
