"""
2026-12-05 v4.1: 9쪽 도심 Cold Spot 지도 다듬기(fig_v4_downtown_1205.py 개정판). 새 분석 없음 —
downtown_cold_decomposition.csv(2024) 재시각화.
  - 슬라이드 표시 크기(7.3 x 5.25 in)로 그려 글자 pt가 슬라이드에서 그대로 보이게 함
  - 회색 4단계 → 중앙값 미만은 무채색 2단계, 중앙값 이상은 주황 2단계(중앙값 기준 위·아래가 바로 읽히게)
  - Cold Spot 경계: 진한 파랑 + 흰 테두리, 주변 구 조각 선 제거, 축척·방위표 추가
"""
import os, sys
import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.patheffects as pe
from matplotlib.lines import Line2D
import map_style as MS

plt.rcParams["font.family"] = ["NanumGothic", "Nanum Gothic"]
# 12/5: 보통 굵기는 획이 가늘어 슬라이드에서 회색처럼 보임 → 지도 안 글자 모두 나눔고딕 Bold(검정)
import glob, tempfile
from matplotlib import font_manager as fm
if not any(f.name in ("NanumGothic", "Nanum Gothic") and f.weight in (700, "bold") for f in fm.fontManager.ttflist):
    _ttc = glob.glob("/System/Library/AssetsV2/*/*/AssetData/NanumGothic.ttc")  # macOS: ttc 안 Bold(1번) 꺼내 등록
    if _ttc:
        from fontTools.ttLib import TTCollection
        _fp = os.path.join(tempfile.gettempdir(), "NanumGothicBold_fromttc.ttf")
        TTCollection(_ttc[0]).fonts[1].save(_fp)
        fm.fontManager.addfont(_fp)
plt.rcParams["font.weight"] = "bold"
NAS = "/mnt/cowork/EV" if os.path.exists("/mnt/cowork/EV") else "/Volumes/cowork/EV"
OUT = sys.argv[1] if len(sys.argv) > 1 else "downtown_cold_supply_demand_v41.png"
DT = ["종로구", "중구"]
INK, COLD = "#000000", "#08519c"
BINS = [0, 0.75, 1.0, 1.5, np.inf]
LABS = ["0.75 미만", "0.75–1", "1–1.5", "1.5 이상"]
PAL = ["#f2f2f2", "#c8c8c8", "#fdae6b", "#e6550d"]
W, H = 7.3, 5.25

d = pd.read_csv(f"{NAS}/output/recheck_2026-10-13/gistar95/downtown_cold_decomposition.csv", dtype={"oa_code": str})
d["as_r"] = d.AS / d.AS.median()
d["c_r"] = d.C / d.C.median()
dc = d[d.gu.isin(DT) & (d.cls == "Cold Spot")]
assert len(dc) == 239, len(dc)
print(f"도심 Cold {len(dc)}곳: 도달 공급 {dc.AS.median() / d.AS.median():.3f}배, 경쟁 수요 {dc.C.median() / d.C.median():.3f}배; "
      f"공급≥중앙값 {(dc.as_r >= 1).sum()}곳, 경쟁 수요≥중앙값 {(dc.c_r >= 1).sum()}곳")

oa = gpd.read_file(f"{NAS}/input/raw/집계구_2016/집계구.shp").set_crs(epsg=5179, allow_override=True)
oa["oa_code"] = oa["TOT_REG_CD"].astype(str)
oa = oa.merge(d[["oa_code", "gu", "cls", "as_r", "c_r"]], on="oa_code", how="inner")
assert len(oa) == len(d) == 19153
gu = MS.clean_gu(oa.dissolve(by="gu").reset_index()[["gu", "geometry"]])
gdt = gu[gu.gu.isin(DT)]
dt_oa = oa[oa.gu.isin(DT)]
cold = dt_oa[dt_oa.cls == "Cold Spot"].dissolve().buffer(0)
# 12/5: 집계구 원본의 이웃 집계구 사이 미세 틈(폭 0, 넓이 < 0.1㎡) 때문에 dissolve 결과에 가짜 구멍 79개가 생겨
# 종로 산지 등에 파란 무늬로 보였음. 실제 비Cold 집계구로 둘러싸인 구멍(1,000㎡ 이상)은 없음 → 작은 구멍만 제거.
from shapely.geometry import Polygon, MultiPolygon
def _fill_slivers(g, min_area=1000):
    ps = list(g.geoms) if g.geom_type == "MultiPolygon" else [g]
    out = [Polygon(p.exterior, [r for r in p.interiors if Polygon(r).area >= min_area]) for p in ps]
    return MultiPolygon(out) if len(out) > 1 else out[0]
_n_holes = sum(len(p.interiors) for p in (cold.iloc[0].geoms if cold.iloc[0].geom_type == "MultiPolygon" else [cold.iloc[0]]))
cold = gpd.GeoSeries([_fill_slivers(cold.iloc[0].buffer(1).buffer(-1))], crs=cold.crs)
assert sum(len(p.interiors) for p in (cold.iloc[0].geoms if cold.iloc[0].geom_type == "MultiPolygon" else [cold.iloc[0]])) == 0
print(f"Cold 경계 가짜 구멍 {_n_holes}개 제거")
xmin, ymin, xmax, ymax = gdt.total_bounds
pad = 120
_c = gdt.set_index("gu").geometry
# 12/5: 중심점+임의 이동은 이름이 경계 위·밖에 놓여서, 경계에서 가장 먼 안쪽 점(polylabel)에 둠
from shapely.ops import polylabel
def _inner(g):
    g = max(g.geoms, key=lambda p: p.area) if g.geom_type == "MultiPolygon" else g
    pt = polylabel(g, tolerance=10); return pt.x, pt.y
LAB = {g: _inner(_c[g]) for g in DT}
# 12/5: 중구 이름이 Cold Spot 띠와 (a)의 1–1.5 조각 사이에 끼어 좁아 보여 서쪽(왼쪽)으로 옮김
LAB["중구"] = (LAB["중구"][0] - 2000, LAB["중구"][1] + 100)
for g, (x, y) in LAB.items():
    assert _c[g].buffer(-300).contains(gpd.points_from_xy([x], [y])[0]), g  # 경계에서 300m 이상 안쪽

fig = plt.figure(figsize=(W, H), dpi=300)
LEG_H = 0.82 / H                       # 아래 범례 자리
axes = [fig.add_axes([0.0, LEG_H, 0.5, 1 - LEG_H - 0.07]), fig.add_axes([0.5, LEG_H, 0.5, 1 - LEG_H - 0.07])]
for ax, col, title in [(axes[0], "as_r", "(a) 15분 내 도달 공급"), (axes[1], "c_r", "(b) 충전기당 경쟁 수요")]:
    k = pd.cut(dt_oa[col], BINS, labels=False, right=False).astype(int)
    dt_oa.plot(ax=ax, color=[PAL[i] for i in k], edgecolor=[PAL[i] for i in k], lw=0.15)
    gdt.boundary.plot(ax=ax, color="#3a3a3a", lw=0.9)
    cold.boundary.plot(ax=ax, color="white", lw=3.0)
    cold.boundary.plot(ax=ax, color=COLD, lw=1.5)
    for g, xy in LAB.items():
        ax.text(*xy, g, fontsize=13, color=INK, ha="center", va="center", fontweight="bold",
                path_effects=[pe.withStroke(linewidth=2.6, foreground="white")])
    ax.set_xlim(xmin - pad, xmax + pad); ax.set_ylim(ymin - 650, ymax + pad)  # 아래 650m = 축척 자리
    ax.set_aspect("equal"); ax.set_axis_off()
    fig.text(ax.get_position().x0 + 0.03, 0.985, title, fontsize=14, color=INK, ha="left", va="top")

# 축척(왼쪽 지도 왼쪽 아래)과 방위표(오른쪽 지도 오른쪽 위)
ax = axes[0]
x0, y0 = xmin + 100, ymin - 560  # 12/5: 중구 남쪽 끝보다 아래로
for i, c in enumerate(["#000000", "white"]):
    ax.add_patch(mpatches.Rectangle((x0 + i * 1000, y0), 1000, 120, facecolor=c, edgecolor="#000000", lw=0.6, zorder=6))
for xx, t in [(0, "0"), (1000, "1"), (2000, "2 km")]:
    ax.text(x0 + xx, y0 + 220, t, fontsize=11, color=INK, ha="center" if t != "2 km" else "left", va="bottom")
MS.north_arrow(axes[1], 0.97, 0.97, 0.09, corner="ne")

h = [mpatches.Patch(facecolor=c, edgecolor="#8c8c8c", lw=0.5, label=l) for c, l in zip(PAL, LABS)]
h.append(Line2D([0], [0], color=COLD, lw=2.0, label="2024년 Cold Spot"))
fig.legend(handles=h, loc="lower center", ncol=5, frameon=False, fontsize=12.5, handlelength=1.3,
           columnspacing=0.9, handletextpad=0.4, bbox_to_anchor=(0.5, 0.0),
           title="서울 집계구 중앙값 대비(배)", title_fontsize=12.5)
fig.savefig(OUT, dpi=300, facecolor="white")
print("저장:", OUT)
