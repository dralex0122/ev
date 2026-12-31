"""
2026-12-02 교수님 피드백(발표 v2.15 노트) 그림 — 새 분석 없음, 기존 최종 결과(week_낮_normal, Gi* k=20 양측 95%)만 다시 그림.

1. p8용: k=20 Hot 전이 단독 지도(구 라벨, 발표 MW색) — k별 5패널은 부록으로
2. p9 후보: 2021년 접근성 집단(낮인구 가중 하위 40%·중위 50%·상위 10%)별 2021→2024 상승 배율 상자그림
   (집단 정의는 local_change_decomposition.py와 같음, 굵은 점 = 낮인구 가중 평균 기준 배율)
3. p9 후보: Palma 비의 두 집단(하위 40%·상위 10%)이 어디인지 2021·2024 지도

출력: NAS manuscript/figures_2026-12-02_feedback/
"""
import os

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

import paper_figures_v5 as P
from g2sfca_final_supply import D1_FP
from fig5_gu_labels import MW_COLOR, label_gu
from knn_transition_k10_30 import LABELS, panel_scale_bar
import map_style as MS
GU = MS.clean_gu(P.gu_poly)

OUT = f"{P.NAS}/manuscript/figures_2026-12-02_feedback"
os.makedirs(OUT, exist_ok=True)
GROUPS = ["하위 40%", "중위 50%", "상위 10%"]
G_COLOR = {"하위 40%": "#2166ac", "중위 50%": "#e6e6e6", "상위 10%": "#d73027"}


def pop(y):
    d1 = pd.read_csv(D1_FP, dtype={"집계구코드": str})
    return d1[d1.year == y].set_index("집계구코드")["낮_avg"].astype(float).reindex(P.codes).fillna(0).values


def groups(score, w):
    """낮인구 가중 누적 분위로 하위 40%·중위 50%·상위 10%."""
    o = np.argsort(score)
    q = np.empty(len(score))
    q[o] = np.cumsum(w[o]) / w.sum()
    return np.where(q <= 0.4, GROUPS[0], np.where(q > 0.9, GROUPS[2], GROUPS[1]))


def k20_map():
    tr = np.array([P.transition(a, b) for a, b in zip(P.gi_year(2021), P.gi_year(2024))])
    fig, ax = plt.subplots(figsize=(9, 8))
    P.fill(ax, tr, MW_COLOR)
    MS.frame(ax, GU, scale=0.70)
    label_gu(ax, 10.5)
    panel_scale_bar(ax, x0_frac=0.05, y_frac=0.03)
    MS.north_arrow(ax, 0.98, 0.98, 0.055, scale=0.68, corner="ne")
    h = [mpatches.Patch(facecolor=MW_COLOR[l], edgecolor="#bbb", label=l) for l in LABELS]
    ax.legend(handles=h, loc="upper left", frameon=False, fontsize=13, title="2021→2024 (k=20)",
              title_fontsize=13, bbox_to_anchor=(0.0, 1.0))
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
    fig.savefig(f"{OUT}/p8_Hot전이_k20_단독_구라벨.png", dpi=250, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    P.pr("p8 k=20 지도 저장", pd.Series(tr).value_counts().to_dict())


def growth_box():
    s21 = P.score(2021).reindex(P.codes).fillna(0).values
    s24 = P.score(2024).reindex(P.codes).fillna(0).values
    w21, w24 = pop(2021), pop(2024)
    g = groups(s21, w21)
    ok = s21 > 0
    P.pr("2021 점수 0 집계구(배율 계산 불가, 상자그림 제외):", int((~ok).sum()))
    ratio = s24[ok] / s21[ok]
    gg = g[ok]
    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    data = [ratio[gg == k] for k in GROUPS]
    bp = ax.boxplot(data, widths=0.5, showfliers=False, patch_artist=True, medianprops=dict(color="#2b2b2b", lw=1.6))
    for patch, k in zip(bp["boxes"], GROUPS):
        patch.set_facecolor(G_COLOR[k]); patch.set_alpha(0.85 if k != "중위 50%" else 1); patch.set_edgecolor("#555")
    rows = []
    for i, k in enumerate(GROUPS, 1):
        m = g == k
        r_mean = np.average(s24[m], weights=w24[m] + 1e-9) / np.average(s21[m], weights=w21[m] + 1e-9)
        med = np.median(ratio[gg == k])
        rows.append({"group": k, "n_oa": int(m.sum()), "weighted_mean_ratio": round(r_mean, 2), "median_ratio": round(med, 2)})
        ax.plot(i, r_mean, "D", color="#2b2b2b", ms=7, zorder=5)
        ax.annotate(f"{r_mean:.1f}배", (i + 0.27, r_mean), xytext=(6, 0), textcoords="offset points", va="center",
                    fontsize=12, fontweight="bold", color="#2b2b2b")
    ax.set_xticks([1, 2, 3], GROUPS, fontsize=11)
    ax.set_xlabel("2021년 접근성 집단(낮인구 가중)", fontsize=10.5)
    ax.set_xlim(0.5, 3.75)
    ax.set_ylabel("2021→2024 접근성 상승 배율", fontsize=11)
    ax.axhline(1, color="#bbb", lw=0.8, ls=":")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#eee", lw=0.6); ax.set_axisbelow(True)
    ax.text(0.99, 0.98, "◆ 낮인구 가중 평균 기준 배율\n상자: 집계구별 배율(이상치 생략)", transform=ax.transAxes,
            ha="right", va="top", fontsize=8.5, color="#666")
    fig.tight_layout()
    fig.savefig(f"{OUT}/p9후보_집단별_상승배율_상자그림.png", dpi=250, facecolor="white")
    plt.close(fig)
    t = pd.DataFrame(rows)
    t.to_csv(f"{OUT}/p9후보_집단별_상승배율.csv", index=False, encoding="utf-8-sig")
    P.pr(t.to_string(index=False))


def palma_map():
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.6))
    for ax, y in zip(axes, (2021, 2024)):
        s = P.score(y).reindex(P.codes).fillna(0).values
        g = groups(s, pop(y))
        P.fill(ax, g, G_COLOR)
        MS.frame(ax, GU, scale=0.65)
        ax.set_title(f"{y}년", fontsize=16, fontweight="bold", color=P.INK, loc="left")
        P.pr(y, pd.Series(g).value_counts().to_dict())
    panel_scale_bar(axes[0], x0_frac=0.04, y_frac=0.03)
    MS.north_arrow(axes[0], 0.98, 0.98, 0.10, scale=0.65, corner="ne")
    # 12/4: 중위 50%는 '그 외'(8쪽과 같은 표현), 맨 오른쪽으로
    order = ["상위 10%", "하위 40%", "중위 50%"]
    h = [mpatches.Patch(facecolor=G_COLOR[k], edgecolor="#bbb", label="그 외" if "중위" in k else f"접근성 {k}") for k in order]
    fig.legend(handles=h, loc="lower center", ncol=3, frameon=False, fontsize=13, bbox_to_anchor=(0.5, -0.01))
    fig.subplots_adjust(left=0.01, right=0.99, top=0.93, bottom=0.08, wspace=0.03)
    fig.savefig(f"{OUT}/p9후보_Palma집단_지도_2021_2024.png", dpi=250, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    k20_map()
    growth_box()
    palma_map()
    P.pr("저장:", OUT)
