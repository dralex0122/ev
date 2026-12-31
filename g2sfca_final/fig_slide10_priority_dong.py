"""
2026-12-02: 발표 슬라이드 10(결론·정책적 함의)용 작은 위치 지도.
지속 Cold(2021·2024 모두 Cold Spot, Gi* k=20 양측 95%) 집계구 + 우선 검토 행정동 6곳 강조.
dong_cold_priority.py와 같은 기존 결과를 그리기만 함. 새 분석 없음.

출력: NAS manuscript/figures_2026-12-02_slide10/ (배경 투명 PNG)
"""
import os

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

import paper_figures_v5 as P
import rerun_gistar95 as G

OUT = f"{P.NAS}/manuscript/figures_2026-12-02_slide10"
os.makedirs(OUT, exist_ok=True)

PRIORITY = {"강동구": ["강일동", "상일동", "고덕2동"], "노원구": ["상계3·4동", "상계5동"]}
GROUP_LABEL = {"강동구": "강동구\n강일·상일·고덕2동", "노원구": "노원구\n상계3·4·5동"}
COLD = "#9ecae1"
EDGE = "#2166ac"


def main():
    gdf = P.gdf.copy()
    gdf["gu"] = gdf["TOT_REG_CD"].str[:5].map(G.R.GU_MAP)
    c21, c24 = P.gi_year(2021), P.gi_year(2024)
    gdf["cold_both"] = (c21 == "Cold Spot") & (c24 == "Cold Spot")

    fig, ax = plt.subplots(figsize=(5.2, 4.6))
    P.gu_poly.plot(ax=ax, color="#f4f4f4", edgecolor="none")
    cold = gdf[gdf.cold_both].dissolve().buffer(5).buffer(-5)
    cold.plot(ax=ax, color=COLD, edgecolor="none")
    P.gu_poly.boundary.plot(ax=ax, color="#9a9a9a", linewidth=0.45)

    # 2026-12-02: 라벨이 위·아래로 흩어져 보여 두 곳 모두 지도 오른쪽으로 가로 지시선을 빼서 정렬
    x0, x1 = ax.get_xlim()
    w = x1 - x0
    lab_x = x1 + w * 0.06
    for gu, dongs in PRIORITY.items():
        sub = gdf[(gdf.gu == gu) & gdf["ADM_NM"].isin(dongs)]
        assert sub["ADM_NM"].nunique() == len(dongs), (gu, sorted(sub["ADM_NM"].unique()))
        dd = sub.dissolve(by="ADM_NM").buffer(5).buffer(-5)
        dd.plot(ax=ax, color=EDGE, edgecolor="white", linewidth=0.5)
        u = dd.union_all()
        c = u.representative_point()
        start = (u.bounds[2], c.y)  # 강조 동의 오른쪽 끝에서 수평으로
        ax.annotate(GROUP_LABEL[gu], xy=start, xytext=(lab_x, c.y), fontsize=11, color=P.INK,
                    ha="left", va="center", fontweight="bold", linespacing=1.25,
                    arrowprops=dict(arrowstyle="-", color="#555", lw=0.8, shrinkA=3, shrinkB=1))
    ax.set_xlim(x0 - w * 0.02, x1 + w * 0.42)
    ax.set_axis_off()
    handles = [mpatches.Patch(facecolor=COLD, label="지속 Cold Spot (2021·2024)"),
               mpatches.Patch(facecolor=EDGE, label="우선 검토 행정동")]
    ax.legend(handles=handles, loc="lower right", frameon=False, fontsize=9.5,
              bbox_to_anchor=(1.06, -0.03))
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
    fp = f"{OUT}/슬라이드10_우선검토동_위치.png"
    fig.savefig(fp, dpi=300, transparent=True, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    P.pr("저장:", fp)


if __name__ == "__main__":
    main()
