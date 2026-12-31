"""
2026-12-05 v4 (12/4 교수님 코멘트, 8쪽): '도심 Cold Spot 239곳, 그러나 15분 내 공급은 서울 중앙값보다 12% 많음'을
같은 슬라이드에서 보여 주는 지도. 새 분석 없음 — analyze_downtown_cold.py 결과(downtown_cold_decomposition.csv, 2024) 재시각화.
  (a) 15분 내 도달 공급 AS_i = Σ_j w_ij·S_j       ÷ 서울 집계구 중앙값
  (b) 충전기당 경쟁 수요 C_i = AS_i / A_i          ÷ 서울 집계구 중앙값
  두 패널 모두 2024년 Cold Spot(Gi*, k=20, 95%) 경계를 겹침. 범위 = 종로·중구.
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
NAS = "/mnt/cowork/EV" if os.path.exists("/mnt/cowork/EV") else "/Volumes/cowork/EV"
OUT = sys.argv[1] if len(sys.argv) > 1 else "downtown_cold_supply_demand.png"
DT = ["종로구", "중구"]
INK, COLD = "#000000", "#2166ac"
BINS = [0, 0.75, 1.0, 1.5, np.inf]
LABS = ["0.75 미만", "0.75–1", "1–1.5", "1.5 이상"]
PAL = ["#f7f7f7", "#cccccc", "#8c8c8c", "#3a3a3a"]

d = pd.read_csv(f"{NAS}/output/recheck_2026-10-13/gistar95/downtown_cold_decomposition.csv", dtype={"oa_code": str})
d["as_r"] = d.AS / d.AS.median()
d["c_r"] = d.C / d.C.median()
dc = d[d.gu.isin(DT) & (d.cls == "Cold Spot")]
assert len(dc) == 239, len(dc)
print(f"도심 Cold {len(dc)}곳: 도달 공급 중앙값 {dc.AS.median() / d.AS.median():.3f}배, 경쟁 수요 {dc.C.median() / d.C.median():.3f}배 (서울 중앙값 대비)")

oa = gpd.read_file(f"{NAS}/input/raw/집계구_2016/집계구.shp").set_crs(epsg=5179, allow_override=True)
oa["oa_code"] = oa["TOT_REG_CD"].astype(str)
oa = oa.merge(d[["oa_code", "gu", "cls", "as_r", "c_r"]], on="oa_code", how="inner")
assert len(oa) == len(d) == 19153
gu = MS.clean_gu(oa.dissolve(by="gu").reset_index()[["gu", "geometry"]])
dt_oa = oa[oa.gu.isin(DT)]
cold = dt_oa[dt_oa.cls == "Cold Spot"].dissolve().buffer(0)
xmin, ymin, xmax, ymax = gu[gu.gu.isin(DT)].total_bounds
pad = 300
_c = gu[gu.gu.isin(DT)].set_index("gu").geometry
LAB = {"종로구": (_c["종로구"].centroid.x + 600, _c["종로구"].centroid.y + 2600),  # 북쪽 산지 쪽(지도 위)에 둠
       "중구": (_c["중구"].centroid.x, _c["중구"].centroid.y - 1500)}

fig, axes = plt.subplots(1, 2, figsize=(6.4, 5.0), dpi=300)
for ax, col, title in [(axes[0], "as_r", "(a) 15분 내 도달 공급"), (axes[1], "c_r", "(b) 충전기당 경쟁 수요")]:
    cls = pd.cut(dt_oa[col], BINS, labels=False, right=False)
    dt_oa.assign(c=[PAL[int(i)] for i in cls]).plot(ax=ax, color=dt_oa.assign(c=[PAL[int(i)] for i in cls]).c, lw=0)
    gu[~gu.gu.isin(DT)].plot(ax=ax, facecolor="white", edgecolor="#8c8c8c", lw=0.4)
    gu[gu.gu.isin(DT)].boundary.plot(ax=ax, color="#3a3a3a", lw=0.7)
    cold.boundary.plot(ax=ax, color=COLD, lw=1.3)
    for g, xy in LAB.items():
        ax.text(*xy, g, fontsize=10, color=INK, ha="center", va="center", fontweight="bold",
                path_effects=[pe.withStroke(linewidth=2.2, foreground="white")])
    ax.set_xlim(xmin - pad, xmax + pad); ax.set_ylim(ymin - pad, ymax + pad)
    ax.set_aspect("equal"); ax.set_axis_off()
    ax.set_title(title, fontsize=13, color=INK, loc="left", pad=4)
h = [mpatches.Patch(facecolor=c, edgecolor="#8c8c8c", lw=0.4, label=l) for c, l in zip(PAL, LABS)]
h.append(Line2D([0], [0], color=COLD, lw=1.6, label="2024년 Cold Spot"))
fig.legend(handles=h, loc="lower center", ncol=3, frameon=False, fontsize=11, handlelength=1.2,
           columnspacing=0.9, handletextpad=0.35, bbox_to_anchor=(0.5, -0.01),
           title="서울 집계구 중앙값 대비(배)", title_fontsize=11)
fig.subplots_adjust(left=0.01, right=0.99, top=0.9, bottom=0.17, wspace=0.04)
fig.savefig(OUT, dpi=300, facecolor="white")
print("저장:", OUT)
