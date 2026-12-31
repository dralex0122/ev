"""2026-12-05 v4.4: 7쪽(연도별 Hot/Cold 1x4)·14쪽(2x2) 지도의 Hot/Cold 경계에서 '집계구가 하나도 없는 구멍' 제거.
dissolve_by의 3m 버퍼가 메우지 못한 원본 집계구 shp 빈틈(연도별 Hot 2–3개, 122–231㎡)이 경계선으로 그려지던 것.
Hot·Cold가 아닌 집계구(조각 포함)가 들어 있는 진짜 구멍은 그대로 둠. 새 분석 없음 — 그림 내용·배치는 v3.21(7쪽)·v3.17(14쪽)과 같음."""
import os
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from shapely.geometry import Polygon, MultiPolygon
import map_style as MS
import paper_figures_v5 as P

P.gu_poly = MS.clean_gu(P.gu_poly)
import fig_v3_1202 as V

OUT = f"{P.NAS}/manuscript/figures_2026-12-05_v44"
os.makedirs(OUT, exist_ok=True)
V.OUT = OUT
V.N_CLS = 5
_sidx = V.gdf.sindex
_orig = V.dissolve_by
LOG = []


def _has_oa(h):
    """구멍 안에 집계구 면적이 조금이라도(1㎡ 초과) 있으면 진짜 구멍으로 보고 남김.
    (여러 조각짜리 Not Sig 집계구의 한 조각이 Hot·Cold 안에 들어간 경우가 있어서 '집계구 절반 이상' 기준은 쓰지 않음)"""
    idx = _sidx.query(h, predicate="intersects")
    return bool(V.gdf.geometry.iloc[idx].intersection(h).area.sum() > 1)


def dissolve_by(values):
    d = _orig(values)
    geoms = []
    for v, g in zip(d.index, d.geometry):
        ps = list(g.geoms) if g.geom_type == "MultiPolygon" else [g]
        new, drop = [], 0
        for p in ps:
            keep = []
            for r in p.interiors:
                if _has_oa(Polygon(r)):
                    keep.append(r)
                else:
                    drop += 1
            new.append(Polygon(p.exterior, keep))
        LOG.append((v, drop))
        geoms.append(MultiPolygon(new) if len(new) > 1 else new[0])
    d["geometry"] = geoms
    return d


V.dissolve_by = dissolve_by

# 7쪽: 연도별 Hot/Cold 1x4 (fig_v321_1204.py의 row_maps("fill")과 같음)
V.row_maps("fill")
print("7쪽 제거한 빈틈:", [x for x in LOG if x[0] in ("Hot Spot", "Cold Spot")])

# 14쪽: 2x2 (fig_v317_1204.py (1)과 같음)
LOG.clear()
SC = 6.55 / 10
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
fig.savefig(f"{OUT}/감사_접근성HotCold_2x2.png", dpi=220, facecolor="white")
plt.close(fig)
print("14쪽 제거한 빈틈:", [x for x in LOG if x[0] in ("Hot Spot", "Cold Spot")])
P.pr("저장:", OUT)
