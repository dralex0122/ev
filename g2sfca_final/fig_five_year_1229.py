"""2026-12-29: 교수님 면담용 그림 2장(5개년 Gi* 지도, 불평등 추이). five_year_2021_2025.py 결과만 읽음."""
import os
import sys
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import paper_figures_v5 as P
import map_style as MS

D = f"{P.NAS}/output/five_year_2026-12-29" + ("/" + os.environ.get("EV_FINAL", "corrected_final") if "corrected" in sys.argv else "")  # corrected: 좌표 수정·6곳 제외 최종판
YEARS = [2021, 2022, 2023, 2024, 2025]


def maps():
    t = pd.read_csv(f"{D}/집계구별_점수_분류.csv", dtype={"oa_code": str}, usecols=["version", "year", "oa_code", "p05", "fdr01"])
    t = t[t.version == "base"]
    poly = MS.clean_gu(P.gu_poly)
    fig, axes = plt.subplots(2, 5, figsize=(20, 7.6))
    for i, (m, lab) in enumerate((("p05", "p < 0.05 (현재)"), ("fdr01", "FDR 1%"))):
        for j, y in enumerate(YEARS):
            ax = axes[i, j]; c = t[t.year == y].set_index("oa_code")[m].reindex(P.codes).values
            P.fill(ax, c, P.CLS_COLOR); MS.frame(ax, poly, scale=0.5)
            ax.text(0.5, -0.01, f"Hot {(c == 'Hot Spot').mean() * 100:.1f}%  Cold {(c == 'Cold Spot').mean() * 100:.1f}%",
                    transform=ax.transAxes, ha="center", va="top", fontsize=19, color="black")
            if i == 0: ax.set_title(f"{y}년", fontsize=25, fontweight="bold", color="black", pad=6)
        axes[i, 0].text(-0.04, 0.5, lab, transform=axes[i, 0].transAxes, rotation=90, ha="center", va="center",
                        fontsize=22, fontweight="bold", color="black")
    fig.legend(handles=[mpatches.Patch(facecolor=P.CLS_COLOR[k], edgecolor="#999", label=l) for k, l in
                        (("Hot Spot", "Hot Spot"), ("Cold Spot", "Cold Spot"), ("Not Sig", "유의하지 않음"))],
               loc="lower center", ncol=3, frameon=False, fontsize=21)
    fig.subplots_adjust(left=0.03, right=0.998, top=0.93, bottom=0.14, wspace=0.02, hspace=0.13)
    fig.savefig(f"{D}/그림1_5개년_GiStar_기준비교.png", dpi=180, facecolor="white"); plt.close(fig)


def ineq():
    t = (pd.read_csv(f"{D}/불평등_수정전후.csv").rename(columns={"gini_new": "gini_pop", "palma_new": "palma_pop"}) if "corrected" in sys.argv
         else pd.read_csv(f"{D}/불평등_연도별.csv"))
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.9))
    for ax, col, lab in ((axes[0], "gini_pop", "지니계수"), (axes[1], "palma_pop", "Palma 비")):
        A = {v: t[t.version == v].sort_values("year")[col].values for v in ("base", "fixed24")}
        for v, c, ls, mk, name in (("base", "black", "-", "o", "해마다 그 해 도로망 (기존 방식)"),
                                   ("fixed24", "#1f5fa8", "--", "s", "2024년 도로망으로 고정")):
            ax.plot(YEARS, A[v], color=c, ls=ls, marker=mk, ms=8, lw=2.2, label=name)
            o = A["fixed24" if v == "base" else "base"]
            for x, a, b in zip(YEARS, A[v], o):
                if v == "fixed24" and x == 2024: continue  # 두 값이 같은 해
                up = a > b or (a == b and v == "base")
                dx = 0
                if v == "base" and x == 2022: up, dx = False, 24  # V자 바닥: 선을 피해 오른쪽 아래로
                if v == "base" and x == 2024: dx = 26         # 내려오는 선을 피해 오른쪽 위로
                if v == "fixed24" and x == 2021: dx = -12
                if "inbound" in D:                            # 집계구 -> 충전소 판: 두 선이 가까워 자리를 따로 정함
                    up, dx = {("base", 2021): (False, -22), ("fixed24", 2021): (True, 8), ("base", 2022): (False, 24), ("fixed24", 2022): (False, -30),
                              ("base", 2024): (False, 0)}.get((v, x), (up, dx))
                ax.annotate(f"{a:.3f}", (x, a), xytext=(dx, 11 if up else -12), textcoords="offset points", ha="center",
                            va="bottom" if up else "top", fontsize=14, color=c)
        lo, hi = min(map(min, A.values())), max(map(max, A.values())); pad = (hi - lo) * .28
        ax.set_ylim(lo - pad, hi + pad); ax.set_xlim(2020.45 if "inbound" in D else 2020.6, 2025.4); ax.set_xticks(YEARS)
        ax.tick_params(labelsize=14, colors="black"); ax.set_title(lab, fontsize=18, fontweight="bold", color="black")
        ax.spines[["top", "right"]].set_visible(False)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=2, frameon=False, fontsize=15)
    fig.tight_layout(rect=[0, .09, 1, 1], w_pad=3)
    fig.savefig(f"{D}/그림2_불평등_도로망고정비교.png", dpi=180, facecolor="white"); plt.close(fig)


{"maps": maps, "ineq": ineq}[sys.argv[1]]()
