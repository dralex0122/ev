"""
2026-11-30 교수님 구성표 v4.4 코멘트 반영: 그림 3(연도별 접근성 + Gi* k=20 Hot/Cold)에 구 경계·구 이름 추가.
범례는 PPT(발표 덱)에서 단위가 드러나게 직접 만들기 위해 그림에서는 빼고, 등급 경계값을 csv로 저장.
입력·분류·색은 presentation_2sfca_weekday_grid_k20_2x2.py와 동일(15등급 Natural Breaks, 4개 연도 통합).
"""
import os

import numpy as np
import pandas as pd
import map_style as MS
import geopandas as gpd
import mapclassify
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.cm import Greys
from matplotlib.colors import Normalize

from presentation_2sfca_weekday_grid_k20_2x2 import (
    NAS, GI_FP, SCORE_PATH, YEARS, K_CLASSES, BORDER, HOT_COLOR, COLD_COLOR, INK,
    load_boundary, north_arrow, scale_bar,
)

# 2026-12-02: 위에서 가져온 GI_FP(gi_k20_3ver.csv)는 11/13 이전 Gi/90% 결과. 채택본 Gi*/95%로 교체
GI_FP = f"{NAS}/output/recheck_2026-10-13/gistar95/gi_k20_gistar95.csv"

plt.rcParams["font.family"] = "NanumGothic"
plt.rcParams["axes.unicode_minus"] = False

OUT_DIR = f"{NAS}/manuscript/figures_2026-11-30_fig3"
GU_NAMES = {
    "11010": "종로구", "11020": "중구", "11030": "용산구", "11040": "성동구", "11050": "광진구",
    "11060": "동대문구", "11070": "중랑구", "11080": "성북구", "11090": "강북구", "11100": "도봉구",
    "11110": "노원구", "11120": "은평구", "11130": "서대문구", "11140": "마포구", "11150": "양천구",
    "11160": "강서구", "11170": "구로구", "11180": "금천구", "11190": "영등포구", "11200": "동작구",
    "11210": "관악구", "11220": "서초구", "11230": "강남구", "11240": "송파구", "11250": "강동구",
}


def main(figsize=(11, 10), label_fs=7.5, tag="논문", stroke=2.2, share=False):
    os.makedirs(OUT_DIR, exist_ok=True)
    gdf = load_boundary()
    gdf["gu"] = gdf["TOT_REG_CD"].str[:5]
    gu = MS.clean_gu(gdf.dissolve(by="gu"))  # 12/4: 빈틈·겹침 없는 구 분할
    pts = gu.geometry.representative_point()
    for code, p in pts.items():
        print(code, GU_NAMES.get(code, "?"), round(p.x), round(p.y))

    gi = pd.read_csv(GI_FP, dtype={"oa_code": str}).rename(columns={"nonpublic": "gi_class"})
    scores = {y: pd.read_csv(SCORE_PATH(y), dtype={"oa_code": str}).set_index("oa_code")["accessibility_score"]
              for y in YEARS}
    pooled = np.concatenate([scores[y].reindex(gdf["TOT_REG_CD"]).fillna(0).values for y in YEARS])
    np.random.seed(0)  # NaturalBreaks는 표본 추출을 써서 실행마다 경계가 조금 달라짐 → 고정
    bins = mapclassify.NaturalBreaks(pooled, k=K_CLASSES).bins
    norm = Normalize(vmin=0, vmax=K_CLASSES - 1)
    # 범례용: 등급별 상한(1,000명당)과 색
    pd.DataFrame({"class": range(K_CLASSES), "upper_per1000": np.round(bins * 1000, 4),
                  "gray_hex": [matplotlib_hex(Greys(norm(i))) for i in range(K_CLASSES)]}) \
        .to_csv(f"{OUT_DIR}/legend_breaks.csv", index=False, encoding="utf-8-sig")

    fig, axes = plt.subplots(2, 2, figsize=figsize)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.96, bottom=0.01, wspace=0.03, hspace=0.08)
    for ax, year in zip(axes.flat, YEARS):
        g = gdf.copy()
        g["score"] = scores[year].reindex(g["TOT_REG_CD"]).fillna(0).values
        g["cls"] = np.digitize(g["score"], bins[:-1], right=True)
        g.plot(ax=ax, color=[Greys(norm(v)) for v in g["cls"]], edgecolor=BORDER, linewidth=0.05)
        gu.boundary.plot(ax=ax, color="#7a7a7a", linewidth=0.6)

        sub = gi[gi["year"] == year].set_index("oa_code")
        g["gi_class"] = g["TOT_REG_CD"].map(sub["gi_class"])
        dissolved = g.dissolve(by="gi_class")
        dissolved["geometry"] = dissolved.geometry.buffer(1).buffer(-1)
        if "Hot Spot" in dissolved.index:
            dissolved.loc[["Hot Spot"]].boundary.plot(ax=ax, color=HOT_COLOR, linewidth=1.6)
        if "Cold Spot" in dissolved.index:
            dissolved.loc[["Cold Spot"]].boundary.plot(ax=ax, color=COLD_COLOR, linewidth=1.6)
        for code, p in pts.items():
            ax.text(p.x, p.y, GU_NAMES.get(code, code), ha="center", va="center", fontsize=label_fs,
                    color=INK, fontweight="bold",
                    path_effects=[pe.withStroke(linewidth=stroke, foreground="white")])
        ax.set_axis_off()
        ax.set_aspect("equal")
        if share:  # 2026-12-02 교수님 피드백: 연도별 Hot·Cold Spot 비율을 그림에서 바로 읽히게
            vc = g["gi_class"].value_counts()
            hp, cp = vc.get("Hot Spot", 0) / len(g) * 100, vc.get("Cold Spot", 0) / len(g) * 100
            print(year, f"Hot {hp:.1f}% Cold {cp:.1f}%")
            ax.set_title(f"{year}", fontsize=17, color=INK, fontweight="bold", pad=24)
            ax.text(0.5, 1.005, f"Hot Spot {hp:.1f}%", transform=ax.transAxes, ha="right", va="bottom",
                    fontsize=12.5, color=HOT_COLOR, fontweight="bold")
            ax.text(0.5, 1.005, f"   ·   Cold Spot {cp:.1f}%", transform=ax.transAxes, ha="left", va="bottom",
                    fontsize=12.5, color=COLD_COLOR, fontweight="bold")
        else:
            ax.set_title(f"{year}", fontsize=17, color=INK, fontweight="bold", pad=4)
        if year == 2021:
            north_arrow(ax)
            scale_bar(ax)

    out = f"{OUT_DIR}/그림3_연도별접근성_GiStar_k20_구라벨_범례없음_{tag}.png"
    fig.savefig(out, dpi=220, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print("bins_per1000", np.round(bins * 1000, 4).tolist())
    print("saved", out)


def matplotlib_hex(rgba):
    from matplotlib.colors import to_hex
    return to_hex(rgba)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "share":
        main(label_fs=5.5, tag="발표_HotCold비율_GiStar95_1202", stroke=1.6, share=True)
    elif len(sys.argv) > 1 and sys.argv[1] == "small":
        # 2026-12-01: 구 이름이 구 경계를 넘어 보여 글자 축소(7.5 → 5.5)
        main(label_fs=5.5, tag="논문_구라벨축소_GiStar95_1202", stroke=1.6)
    else:
        main()
        main(figsize=(8, 7.3), label_fs=9, tag="발표")
